"""Internal Advent game. SQLite is authoritative for identities, dates and scores."""
import hashlib
import hmac
import json
import math
import os
import re
import secrets
import sqlite3
import time
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from flask import Flask, jsonify, request, g, redirect, render_template, make_response

ROOT = Path(__file__).resolve().parent
LEVELS = [dict(grid=3, maximum=300, reference=0), dict(grid=4, maximum=500, reference=0)]
EXIT_PENALTY = 50
PRESENCE_TIMEOUT = 60
PARIS = ZoneInfo('Europe/Paris')

class ApiError(Exception):
    def __init__(self, message, status=400): self.message, self.status = message, status

def password_hash(password):
    salt = secrets.token_bytes(16)
    key = hashlib.scrypt(password.encode(), salt=salt, n=32768, r=8, p=1, maxmem=64*1024*1024)
    return 'scrypt$32768$8$1$' + salt.hex() + '$' + key.hex()

def password_ok(password, encoded):
    try:
        _, n, r, p, salt, key = encoded.split('$')
        actual = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=int(n), r=int(r), p=int(p), maxmem=64*1024*1024)
        return hmac.compare_digest(actual.hex(), key)
    except (ValueError, TypeError): return False

def score_for(level, elapsed, penalty=0):
    cfg = LEVELS[level]
    return max(0, max(100, cfg['maximum'] - max(0, math.floor(elapsed)) * 5) - penalty)

def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(DATA_DIR=os.getenv('DATA_DIR', str(ROOT/'data')), COOKIE_SECURE=os.getenv('COOKIE_SECURE','false').lower()=='true', SEASON_YEAR=int(os.getenv('SEASON_YEAR', datetime.now(PARIS).year)), PUBLIC_ORIGIN=os.getenv('PUBLIC_ORIGIN','').rstrip('/'), MAX_CONTENT_LENGTH=65536)
    if test_config: app.config.update(test_config)
    data = Path(app.config['DATA_DIR']).resolve(); data.mkdir(parents=True, exist_ok=True, mode=0o700)
    db_path = data/'avent.sqlite3'

    def db():
        if 'db' not in g:
            g.db = sqlite3.connect(db_path, timeout=15, isolation_level=None)
            g.db.row_factory = sqlite3.Row
            g.db.execute('PRAGMA foreign_keys=ON')
            g.db.execute('PRAGMA busy_timeout=15000')
        return g.db

    @contextmanager
    def transaction():
        con = db(); con.execute('BEGIN IMMEDIATE')
        try: yield con; con.execute('COMMIT')
        except BaseException: con.execute('ROLLBACK'); raise

    @app.teardown_appcontext
    def close_db(error=None):
        con = g.pop('db', None)
        if con: con.close()

    with app.app_context():
        db().execute('PRAGMA journal_mode=WAL')
        os.chmod(db_path, 0o600)
        db().executescript('''
        CREATE TABLE IF NOT EXISTS teams(id INTEGER PRIMARY KEY,name TEXT NOT NULL UNIQUE COLLATE NOCASE, color TEXT NOT NULL DEFAULT '#a42432');
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,login TEXT NOT NULL UNIQUE COLLATE NOCASE,display_name TEXT NOT NULL,password_hash TEXT NOT NULL,role TEXT NOT NULL DEFAULT 'user' CHECK(role IN ('user','admin')),team_id INTEGER REFERENCES teams(id),active INTEGER NOT NULL DEFAULT 1,must_change INTEGER NOT NULL DEFAULT 1,created_at REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY,user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,csrf TEXT NOT NULL,mode TEXT NOT NULL DEFAULT 'user',expires REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS login_failures(id INTEGER PRIMARY KEY,login TEXT NOT NULL,ip TEXT NOT NULL,at REAL NOT NULL);
        CREATE INDEX IF NOT EXISTS login_limit ON login_failures(at,ip,login);
        CREATE TABLE IF NOT EXISTS gifts(user_id INTEGER NOT NULL REFERENCES users(id),day INTEGER NOT NULL,season INTEGER NOT NULL,opened_at REAL NOT NULL,PRIMARY KEY(user_id,day,season));
        CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY,user_id INTEGER NOT NULL REFERENCES users(id),day INTEGER NOT NULL,season INTEGER NOT NULL,kind TEXT NOT NULL CHECK(kind IN ('official','practice','free','reference','demo')),status TEXT NOT NULL DEFAULT 'active',created_at REAL NOT NULL,completed_at REAL);
        CREATE UNIQUE INDEX IF NOT EXISTS one_official ON runs(user_id,day,season) WHERE kind='official';
        CREATE INDEX IF NOT EXISTS runs_owner ON runs(user_id,season,day,kind,status);
        CREATE TABLE IF NOT EXISTS levels(run_id TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,level INTEGER NOT NULL,started_at REAL,finished_at REAL,elapsed REAL,score INTEGER,locked TEXT NOT NULL DEFAULT '[]',pieces TEXT NOT NULL,PRIMARY KEY(run_id,level));
        CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,actor INTEGER REFERENCES users(id),action TEXT NOT NULL,target TEXT,at REAL NOT NULL);
        ''')
        # Version 2 is an additive migration; the old database and its users are kept.
        # Back up before the first schema/rule migration, including current WAL data.
        version = db().execute('PRAGMA user_version').fetchone()[0]
        if version < 2 and db().execute('SELECT 1 FROM users').fetchone():
            backup_dir = data/'backups'; backup_dir.mkdir(exist_ok=True, mode=0o700)
            backup_path = backup_dir/('before-v2-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.sqlite3')
            with sqlite3.connect(backup_path) as dest: db().backup(dest)
            os.chmod(backup_path, 0o600)
        with transaction() as con:
            def add_column(table, name, declaration):
                if name not in {r['name'] for r in con.execute('PRAGMA table_info('+table+')')}:
                    con.execute('ALTER TABLE '+table+' ADD COLUMN '+name+' '+declaration)
            add_column('users','onboarding_done','INTEGER NOT NULL DEFAULT 0')
            add_column('runs','rules_version','INTEGER NOT NULL DEFAULT 1')
            add_column('levels','penalty','INTEGER NOT NULL DEFAULT 0')
            add_column('levels','exit_count','INTEGER NOT NULL DEFAULT 0')
            add_column('levels','visit_token','TEXT')
            add_column('levels','last_seen','REAL')
            add_column('levels','away','INTEGER NOT NULL DEFAULT 0')
            if version < 2:
                for run in con.execute("SELECT * FROM runs WHERE day=1 AND rules_version<2").fetchall():
                    con.execute('DELETE FROM levels WHERE run_id=? AND level>=2',(run['id'],))
                    for row in con.execute('SELECT * FROM levels WHERE run_id=?',(run['id'],)).fetchall():
                        if row['finished_at'] is not None:
                            con.execute('UPDATE levels SET score=? WHERE run_id=? AND level=?',(score_for(row['level'],row['elapsed'] or 0),run['id'],row['level']))
                    done=con.execute('SELECT COUNT(*) n,MAX(finished_at) at FROM levels WHERE run_id=? AND finished_at IS NOT NULL',(run['id'],)).fetchone()
                    status='archived' if run['kind']=='practice' else ('completed' if done['n']==len(LEVELS) else 'active')
                    con.execute('UPDATE runs SET status=?,completed_at=?,rules_version=2 WHERE id=?',(status,done['at'] if status=='completed' else None,run['id']))
                con.execute('PRAGMA user_version=2')
            if not con.execute('SELECT 1 FROM users').fetchone():
                con.execute('INSERT INTO teams(name) VALUES (?)', ('Informatique',))
                con.execute('INSERT INTO users(login,display_name,password_hash,role,team_id,created_at) VALUES (?,?,?,?,?,?)',('Dodo','Dodo',password_hash('Dodo'),'admin',1,time.time()))

    def now(): return app.config.get('NOW', time.time)()
    def season(): return app.config['SEASON_YEAR']
    def current_date(): return datetime.fromtimestamp(now(), PARIS).date()
    def available(day): return current_date() >= datetime(season(),12,day,tzinfo=PARIS).date()
    def audit(action, target=''): db().execute('INSERT INTO audit(actor,action,target,at) VALUES (?,?,?,?)',(g.user['id'] if g.get('user') else None,action,str(target),now()))
    def body():
        if not request.is_json: raise ApiError('Une requête JSON est attendue.',415)
        value=request.get_json(silent=True)
        if not isinstance(value,dict): raise ApiError('Données invalides.')
        return value
    def integer(value):
        if isinstance(value,bool) or not isinstance(value,int): raise ApiError('Identifiant invalide.')
        return value
    def text(value, name='Valeur', limit=80):
        if not isinstance(value,str) or not value.strip() or len(value.strip())>limit: raise ApiError(name+' invalide.')
        return value.strip()
    def authenticated():
        if not g.get('user'): raise ApiError('Connectez-vous pour continuer.',401)
        if g.user['must_change']: raise ApiError('Modifiez votre mot de passe pour continuer.',428)
    def admin():
        authenticated()
        if g.user['role']!='admin' or g.session['mode']!='admin': raise ApiError('Accès réservé au mode administrateur.',403)
    def access_day(day):
        authenticated()
        if not 1<=day<=16: raise ApiError('Cadeau inconnu.',404)
        if not (g.user['role']=='admin' and g.session['mode']=='admin') and not available(day): raise ApiError('Ce cadeau sera disponible le '+str(day)+' décembre.',403)
    def public_user(user):
        team=db().execute('SELECT name FROM teams WHERE id=?',(user['team_id'],)).fetchone()
        return dict(id=user['id'],login=user['login'],name=user['display_name'],role=user['role'],team_id=user['team_id'],team=team['name'] if team else 'Sans équipe',must_change=bool(user['must_change']),active=bool(user['active']),onboarding_done=bool(user['onboarding_done']))
    def login_response(user):
        raw=secrets.token_urlsafe(32); csrf=secrets.token_urlsafe(32)
        db().execute('INSERT INTO sessions VALUES (?,?,?,?,?)',(hashlib.sha256(raw.encode()).hexdigest(),user['id'],csrf,'admin' if user['role']=='admin' else 'user',now()+12*3600))
        response=jsonify(user=public_user(user),csrf=csrf)
        response.set_cookie('exo_session',raw,httponly=True,secure=app.config['COOKIE_SECURE'],samesite='Lax',max_age=12*3600,path='/')
        return response

    @app.before_request
    def security():
        g.user=None; g.session=None
        token=request.cookies.get('exo_session','')
        if token:
            g.session=db().execute('SELECT * FROM sessions WHERE token_hash=? AND expires>?',(hashlib.sha256(token.encode()).hexdigest(),now())).fetchone()
            if g.session:
                g.user=db().execute('SELECT * FROM users WHERE id=? AND active=1',(g.session['user_id'],)).fetchone()
        if request.path.startswith('/api/') and request.method not in ('GET','HEAD','OPTIONS'):
            if request.headers.get('Sec-Fetch-Site')=='cross-site': raise ApiError('Requête externe refusée.',403)
            origin=request.headers.get('Origin')
            allowed={request.host_url.rstrip('/')}
            if app.config['PUBLIC_ORIGIN']: allowed.add(app.config['PUBLIC_ORIGIN'])
            if origin and origin not in allowed: raise ApiError('Origine refusée.',403)
            if request.path!='/api/login':
                if not g.user: raise ApiError('Session expirée. Reconnectez-vous.',401)
                csrf_value=request.headers.get('X-CSRF-Token','')
                if not csrf_value and request.path.endswith('/leave') and request.is_json:
                    csrf_body=request.get_json(silent=True)
                    csrf_value=csrf_body.get('csrf','') if isinstance(csrf_body,dict) else ''
                if not isinstance(csrf_value,str) or not hmac.compare_digest(csrf_value,g.session['csrf']): raise ApiError('Session de formulaire invalide. Rechargez la page.',403)

    @app.after_request
    def headers(response):
        response.headers['X-Content-Type-Options']='nosniff'
        response.headers['Referrer-Policy']='same-origin'
        response.headers['X-Frame-Options']='DENY'
        response.headers['Content-Security-Policy']="default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; media-src 'self' blob:; object-src 'none'; base-uri 'self'; frame-ancestors 'none'"
        if not request.path.startswith('/static/'): response.headers['Cache-Control']='no-store'
        return response
    @app.errorhandler(ApiError)
    def api_error(error): return jsonify(error=error.message),error.status
    @app.errorhandler(413)
    def too_large(error): return jsonify(error='Requête trop volumineuse.'),413
    @app.errorhandler(sqlite3.IntegrityError)
    def conflict(error): return jsonify(error='Ce nom est déjà utilisé ou cette opération entre en conflit avec des données existantes.'),409

    @app.get('/health')
    def health(): db().execute('SELECT 1'); return jsonify(status='ok')
    @app.get('/')
    def index():
        if not g.user or g.user['must_change']: return redirect('/login')
        return render_template('index.html')
    @app.get('/login')
    def login_page(): return render_template('login.html')
    @app.post('/api/login')
    def login():
        b=body(); name=text(b.get('login'),'Identifiant',60); password=b.get('password','')
        if not isinstance(password,str) or len(password)>256: raise ApiError('Identifiants incorrects.',401)
        ip=request.remote_addr or 'unknown' # Do not trust arbitrary forwarding headers.
        with transaction() as con:
            con.execute('DELETE FROM login_failures WHERE at<?',(now()-900,))
            con.execute('DELETE FROM sessions WHERE expires<=?',(now(),))
            limited=con.execute('SELECT COUNT(*) n FROM login_failures WHERE at>? AND (login=? COLLATE NOCASE OR ip=?)',(now()-900,name,ip)).fetchone()['n']
            if limited>=15: raise ApiError('Trop de tentatives. Réessayez dans 15 minutes.',429)
            user=con.execute('SELECT * FROM users WHERE login=? COLLATE NOCASE AND active=1',(name,)).fetchone()
            # A fixed dummy hash keeps unknown user checks costly too.
            ok=password_ok(password,user['password_hash'] if user else dummy_hash)
            if not user or not ok:
                con.execute('INSERT INTO login_failures(login,ip,at) VALUES (?,?,?)',(name,ip,now()))
            else: con.execute('DELETE FROM login_failures WHERE login=? COLLATE NOCASE',(name,))
        if not user or not ok: raise ApiError('Identifiants incorrects.',401)
        return login_response(user)
    dummy_hash=password_hash(secrets.token_urlsafe(24))
    @app.get('/api/me')
    def me():
        if not g.user: return jsonify(user=None)
        return jsonify(user=public_user(g.user),csrf=g.session['csrf'],mode=g.session['mode'])
    @app.post('/api/onboarding/complete')
    def complete_onboarding():
        authenticated();body()
        db().execute('UPDATE users SET onboarding_done=1 WHERE id=?',(g.user['id'],))
        return jsonify(ok=True)
    @app.post('/api/password')
    def change_password():
        b=body(); old=b.get('current',''); new=b.get('password','')
        if not isinstance(old,str) or not password_ok(old,g.user['password_hash']): raise ApiError('Mot de passe actuel incorrect.')
        if not isinstance(new,str) or not 12<=len(new)<=128 or new.casefold()==g.user['login'].casefold() or new==old: raise ApiError('Choisissez un nouveau mot de passe de 12 à 128 caractères, différent de votre identifiant.')
        with transaction() as con:
            con.execute('UPDATE users SET password_hash=?,must_change=0 WHERE id=?',(password_hash(new),g.user['id']))
            con.execute('DELETE FROM sessions WHERE user_id=?',(g.user['id'],))
            audit('password_changed')
        return login_response(db().execute('SELECT * FROM users WHERE id=?',(g.user['id'],)).fetchone())
    @app.post('/api/logout')
    def logout():
        db().execute('DELETE FROM sessions WHERE token_hash=?',(g.session['token_hash'],))
        response=jsonify(ok=True);response.delete_cookie('exo_session',path='/');return response
    @app.post('/api/mode')
    def mode():
        authenticated()
        if g.user['role']!='admin': raise ApiError('Accès refusé.',403)
        value=body().get('mode')
        if value not in ('admin','user'): raise ApiError('Mode inconnu.')
        db().execute('UPDATE sessions SET mode=? WHERE token_hash=?',(value,g.session['token_hash']))
        return jsonify(ok=True)

    def ranking_data():
        rows=db().execute('''SELECT u.id,u.display_name name,u.team_id,t.name team,COALESCE(SUM(l.score),0) score
        FROM users u LEFT JOIN teams t ON t.id=u.team_id
        LEFT JOIN runs r ON r.user_id=u.id AND r.kind='official' AND r.season=?
        LEFT JOIN levels l ON l.run_id=r.id AND l.finished_at IS NOT NULL
        WHERE u.active=1 AND u.role='user' GROUP BY u.id ORDER BY score DESC,u.display_name''',(season(),)).fetchall()
        players=[dict(x) for x in rows]; teams=[]
        for team in db().execute('SELECT * FROM teams ORDER BY name'):
            members=[p for p in players if p['team_id']==team['id']];total=sum(p['score'] for p in members)
            teams.append(dict(id=team['id'],name=team['name'],n=len(members),total=total,score=round(total/len(members),2) if members else 0))
        teams.sort(key=lambda x:(-x['score'],x['name']))
        return dict(players=players,teams=teams)
    @app.get('/api/ranking')
    def ranking(): authenticated();return jsonify(ranking_data())
    @app.get('/api/calendar')
    def calendar():
        authenticated(); bypass=g.user['role']=='admin' and g.session['mode']=='admin'
        opened={r['day'] for r in db().execute('SELECT day FROM gifts WHERE user_id=? AND season=?',(g.user['id'],season()))}
        days=[]
        for day in range(1,17):
            best=db().execute('''SELECT COALESCE(SUM(l.score),0) score,r.id,r.status FROM runs r LEFT JOIN levels l ON l.run_id=r.id WHERE r.user_id=? AND r.day=? AND r.season=? AND r.kind=? AND (r.kind='official' OR r.status='completed') GROUP BY r.id ORDER BY score DESC LIMIT 1''',(g.user['id'],day,season(),'reference' if g.user['role']=='admin' else 'official')).fetchone()
            days.append(dict(day=day,date=f'{season()}-12-{day:02}',unlocked=available(day) or bypass,opened=day in opened,implemented=day==1,title='Puzzle de Noël' if day==1 else 'Surprise à venir',score=best['score'] if best else None,completed=bool(best and best['status']=='completed')))
        rank=ranking_data(); own=next((p for p in rank['players'] if p['id']==g.user['id']),None);team=next((t for t in rank['teams'] if t['id']==g.user['team_id']),None)
        reference=db().execute("SELECT COALESCE(SUM(l.score),0) score FROM runs r JOIN levels l ON l.run_id=r.id WHERE r.kind='reference' AND r.status='completed' AND r.season=? GROUP BY r.id ORDER BY score DESC LIMIT 1",(season(),)).fetchone()
        return jsonify(user=public_user(g.user),mode=g.session['mode'],days=days,server_now=now(),today=str(current_date()),season=season(),personal=own['score'] if own else sum(d['score'] or 0 for d in days),team=team,reference=reference['score'] if reference else None)
    @app.post('/api/gifts/<int:day>/open')
    def open_gift(day):
        access_day(day)
        db().execute('INSERT OR IGNORE INTO gifts VALUES (?,?,?,?)',(g.user['id'],day,season(),now()))
        return jsonify(ok=True)

    def own_run(run_id):
        authenticated();run=db().execute('SELECT * FROM runs WHERE id=? AND user_id=? AND season=?',(run_id,g.user['id'],season())).fetchone()
        if not run: raise ApiError('Partie introuvable.',404)
        access_day(run['day'])
        if run['kind']=='practice' or run['status']=='archived': raise ApiError('Les entraînements de l’ancienne version sont archivés.',410)
        if run['kind']=='reference' and g.session['mode']!='admin': raise ApiError('Revenez en mode admin pour cette partie.',403)
        return run
    def valid_level(level):
        if not 0<=level<len(LEVELS): raise ApiError('Niveau inconnu.',404)
    def enter_level(con, rid, level, previous_exit=None):
        row=con.execute('SELECT * FROM levels WHERE run_id=? AND level=?',(rid,level)).fetchone()
        if row['started_at'] is None or row['finished_at'] is not None: return
        missed_exit=bool(row['visit_token'] and not row['away'] and
                         ((row['last_seen'] is not None and now()-row['last_seen']>=PRESENCE_TIMEOUT) or previous_exit==row['visit_token']))
        if missed_exit:
            con.execute('UPDATE levels SET penalty=penalty+?,exit_count=exit_count+1,away=1 WHERE run_id=? AND level=?',(EXIT_PENALTY,rid,level))
        # Each visit has one token. Repeated or delayed beacons cannot charge twice.
        token=secrets.token_urlsafe(24) if row['away'] or missed_exit or not row['visit_token'] else row['visit_token']
        con.execute('UPDATE levels SET visit_token=?,last_seen=?,away=0 WHERE run_id=? AND level=?',(token,now(),rid,level))
    def run_view(run):
        levels=[]
        for row in db().execute('SELECT * FROM levels WHERE run_id=? ORDER BY level',(run['id'],)):
            d=dict(row);d.pop('run_id');d['locked']=json.loads(d['locked']);d['pieces']=json.loads(d['pieces']);levels.append(d)
        return dict(id=run['id'],kind=run['kind'],status=run['status'],levels=levels,total=sum(x['score'] or 0 for x in levels),server_now=now(),exit_penalty=EXIT_PENALTY,presence_timeout=PRESENCE_TIMEOUT)
    @app.get('/api/puzzle/options')
    def puzzle_options():
        access_day(1); official=db().execute("SELECT id,status FROM runs WHERE user_id=? AND day=1 AND season=? AND kind='official'",(g.user['id'],season())).fetchone()
        active=[dict(x) for x in db().execute("SELECT id,kind FROM runs WHERE user_id=? AND day=1 AND season=? AND status='active' AND kind!='practice' ORDER BY created_at DESC",(g.user['id'],season()))]
        return jsonify(official=dict(official) if official else None,active=active,levels=LEVELS,mode=g.session['mode'],admin=g.user['role']=='admin',exit_penalty=EXIT_PENALTY,presence_timeout=PRESENCE_TIMEOUT)
    @app.post('/api/puzzle/runs')
    def start_run():
        access_day(1);kind=body().get('kind')
        is_admin=g.user['role']=='admin'
        if is_admin:
            allowed=('reference',) if g.session['mode']=='admin' else ('demo',)
        else: allowed=('official','free')
        if kind not in allowed: raise ApiError('Ce mode de partie est indisponible.',403)
        if not is_admin and not g.user['team_id']: raise ApiError('Demandez à Dodo de vous attribuer une équipe avant de jouer.',409)
        with transaction() as con:
            active=con.execute("SELECT * FROM runs WHERE user_id=? AND season=? AND day=1 AND kind=? AND status='active'",(g.user['id'],season(),kind)).fetchone()
            if active: return jsonify(run_view(active))
            official=con.execute("SELECT * FROM runs WHERE user_id=? AND season=? AND day=1 AND kind='official'",(g.user['id'],season())).fetchone()
            if kind=='official' and official: raise ApiError('Votre participation officielle est déjà enregistrée.',409)
            if kind=='free' and (not official or official['status']!='completed'): raise ApiError('Terminez la partie officielle pour jouer librement.',409)
            rid=secrets.token_urlsafe(24)
            con.execute('INSERT INTO runs(id,user_id,day,season,kind,created_at,rules_version) VALUES (?,?,1,?,?,?,2)',(rid,g.user['id'],season(),kind,now()))
            for i,cfg in enumerate(LEVELS):
                pieces=[dict(id=secrets.token_hex(8),index=j) for j in range(cfg['grid']**2)]
                secrets.SystemRandom().shuffle(pieces)
                con.execute('INSERT INTO levels(run_id,level,pieces) VALUES (?,?,?)',(rid,i,json.dumps(pieces)))
        return jsonify(run_view(own_run(rid)))
    @app.get('/api/puzzle/runs/<rid>')
    def get_run(rid): return jsonify(run_view(own_run(rid)))
    @app.post('/api/puzzle/runs/<rid>/levels/<int:level>/start')
    def start_level(rid,level):
        run=own_run(rid);valid_level(level)
        with transaction() as con:
            row=con.execute('SELECT * FROM levels WHERE run_id=? AND level=?',(rid,level)).fetchone()
            if run['status']!='active' or row['finished_at'] is not None: raise ApiError('Ce niveau est déjà terminé.',409)
            if level and not con.execute('SELECT finished_at FROM levels WHERE run_id=? AND level=?',(rid,level-1)).fetchone()['finished_at']: raise ApiError('Terminez le puzzle précédent.',409)
            if row['started_at'] is None: con.execute('UPDATE levels SET started_at=? WHERE run_id=? AND level=?',(now(),rid,level))
            enter_level(con,rid,level)
        return jsonify(run_view(own_run(rid)))
    @app.post('/api/puzzle/runs/<rid>/levels/<int:level>/place')
    def place_piece(rid,level):
        run=own_run(rid);valid_level(level);b=body();piece=b.get('piece');slot=integer(b.get('slot'))
        with transaction() as con:
            row=con.execute('SELECT * FROM levels WHERE run_id=? AND level=?',(rid,level)).fetchone()
            if row['started_at'] is None: raise ApiError('Lancez le puzzle avant de déplacer une pièce.',409)
            if row['finished_at'] is None and (row['away'] or b.get('visit_token')!=row['visit_token']): raise ApiError('Reprenez la partie pour continuer.',409)
            if row['finished_at'] is None: con.execute('UPDATE levels SET last_seen=? WHERE run_id=? AND level=?',(now(),rid,level))
            pieces=json.loads(row['pieces']);match=next((p for p in pieces if p['id']==piece),None)
            if match is None or not 0<=slot<len(pieces): raise ApiError('Pièce ou emplacement invalide.')
            locked=json.loads(row['locked']);correct=match['index']==slot
            if row['finished_at'] is None and correct and slot not in locked:
                locked.append(slot)
                if len(locked)==len(pieces):
                    elapsed=max(0,now()-row['started_at']);score=score_for(level,elapsed,row['penalty'])
                    con.execute('UPDATE levels SET locked=?,finished_at=?,elapsed=?,score=? WHERE run_id=? AND level=?',(json.dumps(locked),now(),elapsed,score,rid,level))
                    if level==len(LEVELS)-1:
                        con.execute("UPDATE runs SET status='completed',completed_at=? WHERE id=?",(now(),rid));audit('puzzle_completed',rid)
                else: con.execute('UPDATE levels SET locked=? WHERE run_id=? AND level=?',(json.dumps(locked),rid,level))
        return jsonify(correct=correct,run=run_view(own_run(rid)))

    @app.post('/api/puzzle/runs/<rid>/levels/<int:level>/enter')
    def resume_level(rid,level):
        run=own_run(rid);valid_level(level);b=body()
        with transaction() as con:
            enter_level(con,rid,level,b.get('previous_exit_token'))
        return jsonify(run_view(own_run(rid)))
    @app.post('/api/puzzle/runs/<rid>/levels/<int:level>/heartbeat')
    def heartbeat(rid,level):
        own_run(rid);valid_level(level);b=body()
        changed=db().execute('UPDATE levels SET last_seen=? WHERE run_id=? AND level=? AND visit_token=? AND away=0 AND finished_at IS NULL',(now(),rid,level,b.get('visit_token'))).rowcount
        return jsonify(ok=bool(changed))
    @app.post('/api/puzzle/runs/<rid>/levels/<int:level>/leave')
    def leave_level(rid,level):
        own_run(rid);valid_level(level);b=body()
        with transaction() as con:
            changed=con.execute('UPDATE levels SET penalty=penalty+?,exit_count=exit_count+1,away=1 WHERE run_id=? AND level=? AND visit_token=? AND away=0 AND started_at IS NOT NULL AND finished_at IS NULL',(EXIT_PENALTY,rid,level,b.get('visit_token'))).rowcount
            if changed: audit('puzzle_exit',rid)
        return jsonify(charged=bool(changed),run=run_view(own_run(rid)))

    @app.get('/api/admin')
    def admin_data():
        admin()
        users=[]
        for user in db().execute('SELECT * FROM users ORDER BY role,display_name'):
            users.append(public_user(user))
        runs=[dict(x) for x in db().execute('''SELECT r.id,u.display_name name,r.kind,r.status,r.created_at,COALESCE(SUM(l.score),0) score FROM runs r JOIN users u ON u.id=r.user_id LEFT JOIN levels l ON l.run_id=r.id WHERE r.season=? GROUP BY r.id ORDER BY r.created_at DESC LIMIT 100''',(season(),))]
        return jsonify(users=users,teams=[dict(t) for t in db().execute('SELECT * FROM teams ORDER BY name')],runs=runs,season=season())
    @app.post('/api/admin/me/reset-progress')
    def reset_my_progress():
        admin();b=body()
        if b.get('confirm_login')!=g.user['login']:
            raise ApiError('Recopiez votre identifiant pour confirmer la réinitialisation.')
        with transaction() as con:
            uid=g.user['id'];year=season()
            count=con.execute('SELECT COUNT(*) n FROM runs WHERE user_id=? AND season=?',(uid,year)).fetchone()['n']
            con.execute("DELETE FROM audit WHERE actor=? AND action IN ('puzzle_exit','puzzle_completed') AND target IN (SELECT id FROM runs WHERE user_id=? AND season=?)",(uid,uid,year))
            # Scores and placed pieces belong to levels and cascade with their run.
            con.execute('DELETE FROM runs WHERE user_id=? AND season=?',(uid,year))
            audit('admin_own_progress_reset',year)
        return jsonify(ok=True,season=year,deleted_runs=count)
    @app.post('/api/admin/teams')
    def create_team():
        admin();b=body();name=text(b.get('name'),'Nom d’équipe')
        cur=db().execute('INSERT INTO teams(name) VALUES (?)',(name,));audit('team_created',cur.lastrowid);return jsonify(ok=True)
    @app.patch('/api/admin/teams/<int:tid>')
    def update_team(tid):
        admin();name=text(body().get('name'),'Nom d’équipe')
        if not db().execute('UPDATE teams SET name=? WHERE id=?',(name,tid)).rowcount: raise ApiError('Équipe introuvable.',404)
        audit('team_renamed',tid);return jsonify(ok=True)
    @app.delete('/api/admin/teams/<int:tid>')
    def delete_team(tid):
        admin()
        if db().execute('SELECT 1 FROM users WHERE team_id=?',(tid,)).fetchone(): raise ApiError('Réaffectez les membres de cette équipe avant de la supprimer.',409)
        db().execute('DELETE FROM teams WHERE id=?',(tid,));audit('team_deleted',tid);return jsonify(ok=True)
    @app.post('/api/admin/users')
    def create_user():
        admin();b=body();login=text(b.get('login'),'Identifiant',60);name=text(b.get('name'),'Nom affiché');team=integer(b.get('team_id'))
        if not re.fullmatch(r'[A-Za-z0-9._-]{2,60}',login): raise ApiError('Identifiant : 2 à 60 lettres sans accent, chiffres, point, tiret ou underscore.')
        if not db().execute('SELECT 1 FROM teams WHERE id=?',(team,)).fetchone(): raise ApiError('Choisissez une équipe existante.')
        cur=db().execute('INSERT INTO users(login,display_name,password_hash,team_id,created_at) VALUES (?,?,?,?,?)',(login,name,password_hash(login),team,now()))
        audit('user_created',cur.lastrowid);return jsonify(ok=True,temporary_password=login)
    @app.patch('/api/admin/users/<int:uid>')
    def update_user(uid):
        admin();b=body();user=db().execute('SELECT * FROM users WHERE id=?',(uid,)).fetchone()
        if not user: raise ApiError('Utilisateur introuvable.',404)
        name=text(b.get('name'),'Nom affiché');team=integer(b.get('team_id'));active=b.get('active')
        if not isinstance(active,bool): raise ApiError('État invalide.')
        if user['role']=='admin' and not active: raise ApiError('Dodo ne peut pas être désactivé.')
        if not db().execute('SELECT 1 FROM teams WHERE id=?',(team,)).fetchone(): raise ApiError('Équipe inconnue.')
        with transaction() as con:
            if team!=user['team_id'] and con.execute("SELECT 1 FROM runs WHERE user_id=? AND season=? AND kind='official'",(uid,season())).fetchone(): raise ApiError('L’équipe est figée dès la première partie officielle de la saison pour préserver le classement.',409)
            con.execute('UPDATE users SET display_name=?,team_id=?,active=? WHERE id=?',(name,team,int(active),uid))
            if not active: con.execute('DELETE FROM sessions WHERE user_id=?',(uid,))
            audit('user_updated',uid)
        return jsonify(ok=True)
    @app.delete('/api/admin/users/<int:uid>')
    def delete_user(uid):
        admin();b=body()
        with transaction() as con:
            user=con.execute('SELECT * FROM users WHERE id=?',(uid,)).fetchone()
            if not user: raise ApiError('Utilisateur introuvable.',404)
            if user['role']=='admin' or uid==g.user['id']: raise ApiError('Dodo ne peut pas être supprimé.',403)
            if user['active']: raise ApiError('Désactivez ce joueur avant de le supprimer.',409)
            if b.get('confirm_login')!=user['login']: raise ApiError('Recopiez exactement l’identifiant du joueur pour confirmer.')
            con.execute('DELETE FROM sessions WHERE user_id=?',(uid,))
            con.execute('DELETE FROM gifts WHERE user_id=?',(uid,))
            con.execute('DELETE FROM runs WHERE user_id=?',(uid,)) # Levels cascade.
            con.execute('DELETE FROM login_failures WHERE login=? COLLATE NOCASE',(user['login'],))
            con.execute("DELETE FROM audit WHERE actor=? OR (target=? AND action IN ('user_created','user_updated','password_reset'))",(uid,str(uid)))
            con.execute('DELETE FROM users WHERE id=?',(uid,))
            audit('user_deleted') # No identifying data is retained for the removed player.
        return jsonify(ok=True)
    @app.post('/api/admin/users/<int:uid>/reset-password')
    def reset_password(uid):
        admin();body()
        if uid==g.user['id']: raise ApiError('Utilisez « Modifier mon mot de passe » pour votre compte.')
        temp=secrets.token_urlsafe(12)
        with transaction() as con:
            if not con.execute('UPDATE users SET password_hash=?,must_change=1 WHERE id=?',(password_hash(temp),uid)).rowcount: raise ApiError('Utilisateur introuvable.',404)
            con.execute('DELETE FROM sessions WHERE user_id=?',(uid,));audit('password_reset',uid)
        return jsonify(temporary_password=temp)

    @app.cli.command('reset-dodo')
    def reset_dodo():
        """Recovery from the server console. Prints a one-use temporary credential."""
        temp=secrets.token_urlsafe(16)
        with transaction() as con:
            con.execute("UPDATE users SET password_hash=?,must_change=1,active=1 WHERE login='Dodo' COLLATE NOCASE",(password_hash(temp),))
            con.execute("DELETE FROM sessions WHERE user_id IN (SELECT id FROM users WHERE role='admin')")
        print('Mot de passe temporaire de Dodo : '+temp)
    return app

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--host',default='0.0.0.0')
    parser.add_argument('--port',type=int,default=int(os.getenv('PORT','3000')))
    parser.add_argument('--strictPort',action='store_true')
    args=parser.parse_args()
    create_app().run(host=args.host,port=args.port,debug=False)
