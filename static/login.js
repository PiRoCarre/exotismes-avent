'use strict';
let csrf='';const q=s=>document.querySelector(s);
function error(message){q('#auth-error').textContent=message;q('#auth-error').hidden=false;}
async function api(path,data){const res=await fetch('/api/'+path,{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf},body:JSON.stringify(data)});const body=await res.json();if(!res.ok)throw Error(body.error||'Une erreur est survenue.');return body;}
function passwordView(){q('#login-form').hidden=true;q('#password-form').hidden=false;q('#auth-title').textContent='Votre mot de passe, rien qu’à vous.';q('#auth-intro').textContent='Choisissez votre mot de passe personnel avant de rejoindre le calendrier.';q('input[name=current]').focus();}
async function submit(form,action){const button=form.querySelector('[type=submit]');button.disabled=true;q('#auth-error').hidden=true;try{await action();}catch(e){error(e.message);}finally{button.disabled=false;}}
q('#login-form').addEventListener('submit',e=>{e.preventDefault();void submit(e.target,async()=>{const b=Object.fromEntries(new FormData(e.target));const r=await api('login',b);csrf=r.csrf;if(r.user.must_change)passwordView();else location.replace('/');});});
q('#password-form').addEventListener('submit',e=>{e.preventDefault();void submit(e.target,async()=>{const b=Object.fromEntries(new FormData(e.target));if(b.password!==b.confirm)throw Error('Les deux nouveaux mots de passe ne correspondent pas.');await api('password',b);location.replace('/');});});
q('#auth-logout').addEventListener('click',async()=>{await api('logout',{});location.replace('/login');});
fetch('/api/me').then(r=>r.json()).then(r=>{if(r.user){csrf=r.csrf;if(r.user.must_change)passwordView();else location.replace('/');}}).catch(()=>error('Le serveur est momentanément inaccessible.'));
