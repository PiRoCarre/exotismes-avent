import json
import sqlite3
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from server import create_app, password_ok, password_hash, score_for

class AdventTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.clock=[datetime(2026,12,1,9,tzinfo=ZoneInfo('Europe/Paris')).timestamp()]
        self.app=create_app(dict(TESTING=True,DATA_DIR=self.tmp.name,SEASON_YEAR=2026,NOW=lambda:self.clock[0]))
        self.admin=self.app.test_client();self.csrf={}
        self.login(self.admin,'Dodo','Dodo')
        r=self.post(self.admin,'/password',dict(current='Dodo',password='Dodo-change-2026!'))
        self.assertEqual(r.status_code,200);self.csrf[id(self.admin)]=r.json['csrf']
    def tearDown(self): self.tmp.cleanup()
    def login(self,client,login,password):
        r=client.post('/api/login',json=dict(login=login,password=password))
        if r.status_code==200:self.csrf[id(client)]=r.json['csrf']
        return r
    def post(self,client,path,data=None): return client.post('/api'+path,json=data or {},headers={'X-CSRF-Token':self.csrf.get(id(client),'')})
    def mutate(self,method,path,data):return self.admin.open('/api'+path,method=method,json=data,headers={'X-CSRF-Token':self.csrf[id(self.admin)]})
    def player(self,name='alice'):
        self.assertEqual(self.post(self.admin,'/admin/users',dict(login=name,name=name.title(),team_id=1)).status_code,200)
        c=self.app.test_client();self.login(c,name,name)
        r=self.post(c,'/password',dict(current=name,password=name+'-secret-2026!'))
        self.csrf[id(c)]=r.json['csrf'];return c
    def newrun(self,c,kind='official'):
        r=self.post(c,'/puzzle/runs',dict(kind=kind));self.assertEqual(r.status_code,200,r.json);return r.json
    def complete(self,c,run,times=(20,80)):
        for i,seconds in enumerate(times):
            r=self.post(c,f'/puzzle/runs/{run["id"]}/levels/{i}/start');self.assertEqual(r.status_code,200,r.json);run=r.json
            self.clock[0]+=seconds
            for p in run['levels'][i]['pieces']:
                r=self.post(c,f'/puzzle/runs/{run["id"]}/levels/{i}/place',dict(piece=p['id'],slot=p['index'],score=999999,elapsed=0,visit_token=run['levels'][i]['visit_token']));self.assertEqual(r.status_code,200,r.json)
            run=r.json['run']
        return run
    def test_password_hash_forced_change_and_no_retrieval(self):
        c=self.app.test_client();self.login(c,'Dodo','Dodo-change-2026!')
        self.assertEqual(self.post(self.admin,'/admin/users',dict(login='bob',name='Bob',team_id=1)).status_code,200)
        b=self.app.test_client();r=self.login(b,'BOB','bob');self.assertTrue(r.json['user']['must_change'])
        self.assertEqual(b.get('/api/calendar').status_code,428)
        self.assertEqual(self.post(b,'/password',dict(current='bob',password='bob')).status_code,400)
        con=sqlite3.connect(Path(self.tmp.name)/'avent.sqlite3');hashed=con.execute("SELECT password_hash FROM users WHERE login='bob'").fetchone()[0];con.close()
        self.assertNotEqual(hashed,'bob');self.assertTrue(password_ok('bob',hashed))
        self.assertNotIn('password_hash',json.dumps(self.admin.get('/api/admin').json))
    def test_dates_and_admin_switch_are_server_enforced(self):
        c=self.player();self.clock[0]=datetime(2026,11,30,23,59,tzinfo=ZoneInfo('Europe/Paris')).timestamp()
        self.assertEqual(self.post(c,'/gifts/1/open').status_code,403)
        self.assertEqual(self.post(c,'/puzzle/runs',dict(kind='official')).status_code,403)
        self.assertEqual(self.post(self.admin,'/gifts/16/open').status_code,200)
        self.post(self.admin,'/mode',dict(mode='user'))
        self.assertEqual(self.post(self.admin,'/gifts/1/open').status_code,403)
        self.assertEqual(self.admin.get('/api/admin').status_code,403)
        self.clock[0]+=60
        self.assertEqual(self.post(c,'/gifts/1/open').status_code,200)
        self.assertEqual(self.post(c,'/gifts/2/open').status_code,403)
    def test_csrf_and_origin_and_authorization(self):
        c=self.player()
        self.assertEqual(c.post('/api/gifts/1/open',json={}).status_code,403)
        r=c.post('/api/gifts/1/open',json={},headers={'X-CSRF-Token':self.csrf[id(c)],'Origin':'https://evil.invalid'});self.assertEqual(r.status_code,403)
        self.assertEqual(self.post(c,'/admin/teams',dict(name='Hack')).status_code,403)
        self.assertEqual(self.post(c,'/mode',dict(mode='admin')).status_code,403)
        self.assertEqual(self.app.test_client().get('/api/calendar').status_code,401)
        self.assertEqual(self.app.test_client().get('/').status_code,302)
    def test_official_score_server_timing_resume_and_duplicate(self):
        c=self.player();run=self.newrun(c);rid=run['id']
        self.assertEqual(self.post(c,f'/puzzle/runs/{rid}/levels/1/start').status_code,409)
        self.assertEqual(self.post(c,f'/puzzle/runs/{rid}/levels/0/place',dict(piece=run['levels'][0]['pieces'][0]['id'],slot=0)).status_code,409)
        self.assertEqual(self.newrun(c)['id'],rid)
        result=self.complete(c,run)
        self.assertEqual(result['total'],300);self.assertEqual(result['status'],'completed')
        before=c.get('/api/ranking').json
        p=result['levels'][1]['pieces'][0]
        r=self.post(c,f'/puzzle/runs/{rid}/levels/1/place',dict(piece=p['id'],slot=p['index']))
        self.assertEqual(r.json['run']['total'],300);self.assertEqual(before,c.get('/api/ranking').json)
        self.assertEqual(self.post(c,'/puzzle/runs',dict(kind='official')).status_code,409)
        self.assertEqual(c.get('/api/puzzle/runs/'+rid).json['total'],300)
    def test_wrong_piece_no_score_and_resume_progress(self):
        c=self.player();run=self.newrun(c)
        run=self.post(c,f'/puzzle/runs/{run["id"]}/levels/0/start').json
        p=run['levels'][0]['pieces'][0]
        r=self.post(c,f'/puzzle/runs/{run["id"]}/levels/0/place',dict(piece=p['id'],slot=(p['index']+1)%9,visit_token=run['levels'][0]['visit_token']))
        self.assertFalse(r.json['correct']);self.assertEqual(r.json['run']['total'],0)
        self.post(c,f'/puzzle/runs/{run["id"]}/levels/0/place',dict(piece=p['id'],slot=p['index'],visit_token=run['levels'][0]['visit_token']))
        self.clock[0]+=10
        restored=c.get('/api/puzzle/runs/'+run['id']).json
        self.assertEqual(restored['levels'][0]['locked'],[p['index']]);self.assertEqual(restored['levels'][0]['started_at'],self.clock[0]-10)
    def test_ownership(self):
        a=self.player();b=self.player('bob');r=self.newrun(a)
        self.assertEqual(b.get('/api/puzzle/runs/'+r['id']).status_code,404)
        self.assertEqual(self.post(b,f'/puzzle/runs/{r["id"]}/levels/0/start').status_code,404)
    def test_no_practice_and_free_replay_exclusion(self):
        c=self.player()
        self.assertEqual(self.post(c,'/puzzle/runs',dict(kind='practice')).status_code,403)
        self.assertEqual(self.post(c,'/puzzle/runs',dict(kind='free')).status_code,409)
        self.complete(c,self.newrun(c))
        before=c.get('/api/ranking').json
        self.complete(c,self.newrun(c,'free'),(1,1))
        self.assertEqual(before,c.get('/api/ranking').json)
    def test_dodo_best_reference_and_team_average(self):
        a=self.player();self.player('bob')
        self.complete(a,self.newrun(a),(20,60))
        self.complete(self.admin,self.newrun(self.admin,'reference'),(1,1))
        self.complete(self.admin,self.newrun(self.admin,'reference'),(500,500))
        rank=a.get('/api/ranking').json
        self.assertEqual(rank['teams'][0]['n'],2);self.assertEqual(rank['teams'][0]['score'],200)
        self.assertEqual(a.get('/api/calendar').json['reference'],790)
        self.assertNotIn('Dodo',[p['name'] for p in rank['players']])
    def test_admin_team_management_and_frozen_assignment(self):
        c=self.player();self.post(self.admin,'/admin/teams',dict(name='Webmarketing'))
        self.assertEqual(self.mutate('PATCH','/admin/teams/2',dict(name='Web')).status_code,200)
        self.assertEqual(self.mutate('DELETE','/admin/teams/1',{}).status_code,409)
        uid=c.get('/api/me').json['user']['id'];self.newrun(c)
        self.assertEqual(self.mutate('PATCH','/admin/users/'+str(uid),dict(name='Alice',team_id=2,active=True)).status_code,409)
        self.assertEqual(self.mutate('DELETE','/admin/teams/2',{}).status_code,200)
    def test_reset_invalidates_all_sessions(self):
        c=self.player();uid=c.get('/api/me').json['user']['id']
        r=self.post(self.admin,f'/admin/users/{uid}/reset-password');self.assertEqual(r.status_code,200)
        self.assertEqual(c.get('/api/calendar').status_code,401)
        self.assertEqual(self.login(c,'alice','alice-secret-2026!').status_code,401)
        self.assertTrue(self.login(c,'alice',r.json['temporary_password']).json['user']['must_change'])
    def test_disable_revokes_sessions(self):
        c=self.player();uid=c.get('/api/me').json['user']['id']
        self.assertEqual(self.mutate('PATCH',f'/admin/users/{uid}',dict(name='Alice',team_id=1,active=False)).status_code,200)
        self.assertEqual(c.get('/api/calendar').status_code,401)
        self.assertEqual(self.login(c,'alice','alice-secret-2026!').status_code,401)
    def test_score_formula_and_floor(self):
        self.assertEqual(score_for(0,0),300);self.assertEqual(score_for(0,1),295)
        self.assertEqual(score_for(0,20),200);self.assertEqual(score_for(1,20),400)
        self.assertEqual(score_for(0,1.99),295)
        self.assertEqual(sum(score_for(i,9999) for i in range(2)),200)
        self.assertEqual(score_for(0,9999,50),50)
        self.assertEqual(score_for(0,9999,200),0)
    def test_login_rate_limit(self):
        c=self.app.test_client()
        for _ in range(15):self.assertEqual(self.login(c,'wrong','bad').status_code,401)
        self.assertEqual(self.login(c,'wrong','bad').status_code,429)
        self.clock[0]+=901
        self.assertEqual(self.login(c,'wrong','bad').status_code,401)
    def test_gift_open_idempotence(self):
        c=self.player()
        for _ in range(3):self.assertEqual(self.post(c,'/gifts/1/open').status_code,200)
        con=sqlite3.connect(Path(self.tmp.name)/'avent.sqlite3');self.assertEqual(con.execute('SELECT COUNT(*) FROM gifts').fetchone()[0],1);con.close()
    def test_season_isolation(self):
        c=self.player();self.complete(c,self.newrun(c))
        self.app.config['SEASON_YEAR']=2027
        self.clock[0]=datetime(2027,12,1,tzinfo=ZoneInfo('Europe/Paris')).timestamp()
        self.login(c,'alice','alice-secret-2026!')
        self.assertEqual(c.get('/api/ranking').json['players'][0]['score'],0)
        self.assertIsNone(c.get('/api/puzzle/options').json['official'])
        self.assertEqual(self.newrun(c)['status'],'active')

    def test_onboarding_saved_for_user_across_sessions(self):
        c=self.player();self.assertFalse(c.get('/api/me').json['user']['onboarding_done'])
        self.assertEqual(self.post(c,'/onboarding/complete').status_code,200)
        self.login(c,'alice','alice-secret-2026!')
        self.assertTrue(c.get('/api/me').json['user']['onboarding_done'])
        self.assertFalse(self.admin.get('/api/me').json['user']['onboarding_done'])
    def started(self,c):
        run=self.newrun(c)
        return self.post(c,f'/puzzle/runs/{run["id"]}/levels/0/start').json
    def test_exit_once_resume_and_late_beacon(self):
        c=self.player();r=self.started(c);url=f'/puzzle/runs/{r["id"]}/levels/0';token=r['levels'][0]['visit_token'];p=r['levels'][0]['pieces'][0]
        self.post(c,url+'/place',dict(piece=p['id'],slot=p['index'],visit_token=token))
        self.clock[0]+=10
        result=self.post(c,url+'/leave',dict(visit_token=token));self.assertTrue(result.json['charged'])
        self.assertFalse(self.post(c,url+'/leave',dict(visit_token=token)).json['charged'])
        self.assertEqual(self.post(c,url+'/place',dict(piece=p['id'],slot=p['index'],visit_token=token)).status_code,409)
        r=self.post(c,url+'/enter').json
        self.assertEqual(r['levels'][0]['penalty'],50);self.assertEqual(r['levels'][0]['locked'],[p['index']])
        self.assertEqual(r['levels'][0]['started_at'],self.clock[0]-10)
        self.assertNotEqual(token,r['levels'][0]['visit_token'])
        self.assertFalse(self.post(c,url+'/leave',dict(visit_token=token)).json['charged'])
        r=self.post(c,url+'/leave',dict(visit_token=r['levels'][0]['visit_token'])).json['run']
        self.assertEqual(r['levels'][0]['penalty'],100);self.assertEqual(r['levels'][0]['exit_count'],2)
    def test_resume_fallback_if_no_exit_beacon(self):
        c=self.player();r=self.started(c);url=f'/puzzle/runs/{r["id"]}/levels/0'
        self.clock[0]+=61
        r=self.post(c,url+'/enter').json;self.assertEqual(r['levels'][0]['penalty'],50)
        self.assertEqual(self.post(c,url+'/enter').json['levels'][0]['penalty'],50)
        self.clock[0]+=1
        r=self.post(c,url+'/enter',dict(previous_exit_token=r['levels'][0]['visit_token'])).json
        self.assertEqual(r['levels'][0]['penalty'],100)
    def test_beacon_csrf_and_completed_level_protection(self):
        c=self.player();r=self.started(c);url=f'/api/puzzle/runs/{r["id"]}/levels/0/leave';token=r['levels'][0]['visit_token']
        self.assertEqual(c.post(url,json=dict(visit_token=token,csrf='wrong')).status_code,403)
        self.assertEqual(c.post(url,json=dict(visit_token=token,csrf=self.csrf[id(c)]),headers={'Origin':'https://evil.invalid'}).status_code,403)
        r=c.post(url,json=dict(visit_token=token,csrf=self.csrf[id(c)]));self.assertTrue(r.json['charged'])
        run=self.complete(c,r.json['run'],(1,1))
        total=run['total'];r=self.post(c,url[4:],dict(visit_token=token))
        self.assertFalse(r.json['charged']);self.assertEqual(r.json['run']['total'],total)
    def test_delete_requires_deactivation_then_erases_scores_and_data(self):
        c=self.player();other=self.player('bob');run=self.complete(c,self.newrun(c),(2,2));self.post(c,'/gifts/1/open');uid=c.get('/api/me').json['user']['id']
        self.assertEqual(self.mutate('DELETE',f'/admin/users/{uid}',dict(confirm_login='alice')).status_code,409)
        self.mutate('PATCH',f'/admin/users/{uid}',dict(name='Alice',team_id=1,active=False))
        self.assertEqual(self.mutate('DELETE',f'/admin/users/{uid}',dict(confirm_login='wrong')).status_code,400)
        self.assertEqual(self.mutate('DELETE',f'/admin/users/{uid}',dict(confirm_login='alice')).status_code,200)
        self.assertEqual(c.get('/api/calendar').status_code,401)
        rank=other.get('/api/ranking').json
        self.assertEqual(len(rank['players']),1);self.assertEqual(rank['players'][0]['name'],'Bob');self.assertEqual(rank['teams'][0]['score'],0)
        with sqlite3.connect(Path(self.tmp.name)/'avent.sqlite3') as con:
            for table,col in [('users','id'),('sessions','user_id'),('runs','user_id'),('gifts','user_id'),('audit','actor')]:
                self.assertEqual(con.execute('SELECT COUNT(*) FROM '+table+' WHERE '+col+'=?',(uid,)).fetchone()[0],0)
            self.assertEqual(con.execute('SELECT COUNT(*) FROM levels WHERE run_id=?',(run['id'],)).fetchone()[0],0)
    def test_dodo_and_other_players_cannot_be_deleted(self):
        c=self.player();uid=self.admin.get('/api/me').json['user']['id']
        self.assertEqual(self.mutate('DELETE',f'/admin/users/{uid}',dict(confirm_login='Dodo')).status_code,403)
        r=c.delete('/api/admin/users/'+str(uid),json=dict(confirm_login='Dodo'),headers={'X-CSRF-Token':self.csrf[id(c)]})
        self.assertEqual(r.status_code,403)
    def test_legacy_three_level_migration_and_backup(self):
        c=self.player();r=self.complete(c,self.newrun(c),(10,20));rid=r['id']
        path=Path(self.tmp.name)/'avent.sqlite3'
        with sqlite3.connect(path) as con:
            con.execute('PRAGMA user_version=1');con.execute('UPDATE runs SET rules_version=1')
            con.execute('UPDATE levels SET score=CASE level WHEN 0 THEN 300 ELSE 500 END')
            con.execute("INSERT INTO levels(run_id,level,started_at,finished_at,elapsed,score,locked,pieces) VALUES (?,2,1,2,1,800,'[]','[]')",(rid,))
        upgraded=create_app(dict(TESTING=True,DATA_DIR=self.tmp.name,SEASON_YEAR=2026))
        with sqlite3.connect(path) as con:
            self.assertEqual(con.execute('PRAGMA user_version').fetchone()[0],2)
            self.assertEqual(con.execute('SELECT COUNT(*) FROM levels WHERE run_id=?',(rid,)).fetchone()[0],2)
            self.assertEqual(con.execute('SELECT SUM(score) FROM levels WHERE run_id=?',(rid,)).fetchone()[0],650)
            self.assertEqual(con.execute('SELECT status FROM runs WHERE id=?',(rid,)).fetchone()[0],'completed')
        backups=list((Path(self.tmp.name)/'backups').glob('before-v2-*.sqlite3'));self.assertEqual(len(backups),1)
        with sqlite3.connect(backups[0]) as con:self.assertEqual(con.execute('SELECT SUM(score) FROM levels WHERE run_id=?',(rid,)).fetchone()[0],1600)
        create_app(dict(TESTING=True,DATA_DIR=self.tmp.name,SEASON_YEAR=2026))
        self.assertEqual(len(list((Path(self.tmp.name)/'backups').glob('before-v2-*.sqlite3'))),1)

    def test_reset_only_own_admin_progress_current_season(self):
        c=self.player();self.complete(c,self.newrun(c),(2,3))
        self.post(self.admin,'/gifts/1/open');self.complete(self.admin,self.newrun(self.admin,'reference'),(1,1))
        self.complete(self.admin,self.newrun(self.admin,'reference'),(20,20))
        before=c.get('/api/ranking').json
        with sqlite3.connect(Path(self.tmp.name)/'avent.sqlite3') as con:
            uid=self.admin.get('/api/me').json['user']['id']
            con.execute("INSERT INTO runs(id,user_id,day,season,kind,status,created_at,rules_version) VALUES ('old-season',?,1,2025,'reference','completed',1,2)",(uid,))
            con.execute("INSERT INTO levels(run_id,level,score,pieces) VALUES ('old-season',0,250,'[]')")
        result=self.post(self.admin,'/admin/me/reset-progress',dict(confirm_login='Dodo',user_id=c.get('/api/me').json['user']['id'],season=2025))
        self.assertEqual(result.status_code,200);self.assertEqual(result.json['deleted_runs'],2)
        self.assertEqual(before,c.get('/api/ranking').json)
        calendar=self.admin.get('/api/calendar').json
        self.assertEqual(calendar['personal'],0);self.assertIsNone(calendar['reference']);self.assertTrue(calendar['days'][0]['opened'])
        self.assertEqual(self.admin.get('/api/me').json['user']['login'],'Dodo')
        with sqlite3.connect(Path(self.tmp.name)/'avent.sqlite3') as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM runs WHERE id='old-season'").fetchone()[0],1)
            self.assertEqual(con.execute('SELECT COUNT(*) FROM runs WHERE user_id=? AND season=2026',(uid,)).fetchone()[0],0)
            self.assertEqual(con.execute("SELECT COUNT(*) FROM audit WHERE actor=? AND action='admin_own_progress_reset'",(uid,)).fetchone()[0],1)
        self.assertEqual(self.post(self.admin,'/admin/me/reset-progress',dict(confirm_login='Dodo')).json['deleted_runs'],0)
        self.assertEqual(self.newrun(self.admin,'reference')['total'],0)
    def test_admin_reset_requires_admin_mode_and_confirmation(self):
        c=self.player()
        self.assertEqual(self.post(c,'/admin/me/reset-progress',dict(confirm_login='alice')).status_code,403)
        self.assertEqual(self.post(self.admin,'/admin/me/reset-progress',dict(confirm_login='wrong')).status_code,400)
        self.assertEqual(self.admin.post('/api/admin/me/reset-progress',json=dict(confirm_login='Dodo')).status_code,403)
        self.post(self.admin,'/mode',dict(mode='user'))
        self.assertEqual(self.post(self.admin,'/admin/me/reset-progress',dict(confirm_login='Dodo')).status_code,403)

if __name__=='__main__': unittest.main()
