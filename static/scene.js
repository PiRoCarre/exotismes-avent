
'use strict';
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const icon=name=>`<svg class="icon" aria-hidden="true"><use href="#i-${name}"/></svg>`;
const bird=()=>'<span class="dodo-avatar"><svg viewBox="0 0 100 100" width="100%" height="100%"><use href="#dodo-portrait"/></svg></span>';
const fmt=n=>new Intl.NumberFormat('fr-FR',{maximumFractionDigits:1}).format(n);
const storage={get(k,fallback){try{return localStorage.getItem('exo-advent-v2-'+k)??fallback;}catch{return fallback;}},set(k,v){try{localStorage.setItem('exo-advent-v2-'+k,v);}catch{}}};
const palettes=[{color:'#9e2836',ribbon:'#e1c69a',pattern:'repeating-linear-gradient(45deg,transparent 0 9px,#ffffff12 9px 11px)'},{color:'#315449',ribbon:'#d7be85',pattern:'radial-gradient(#f4dfb966 1px,transparent 1.5px)',size:'10px 10px'},{color:'#ccae75',ribbon:'#9e2937',number:'#654625',pattern:'repeating-linear-gradient(0deg,transparent 0 9px,#fff5d92e 9px 10px),repeating-linear-gradient(90deg,transparent 0 9px,#fff5d92e 9px 10px)'},{color:'#bc5760',ribbon:'#f0dfbd',pattern:'radial-gradient(#fff6dc77 1px,transparent 1.5px)',size:'12px 12px'},{color:'#f0e3c5',ribbon:'#a2313e',number:'#83333c',pattern:'repeating-linear-gradient(45deg,transparent 0 7px,#b52c383b 7px 9px)'},{color:'#6e8574',ribbon:'#e9d5aa',pattern:'repeating-linear-gradient(135deg,transparent 0 12px,#fff4dc30 12px 14px)'},{color:'#792d39',ribbon:'#d9b872',pattern:'radial-gradient(#f4dfb94d 1px,transparent 1.5px)',size:'9px 9px'}];
function setTheme(theme){document.documentElement.dataset.theme=theme;$$('[data-theme-choice]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.themeChoice===theme)));storage.set('theme',theme);$('meta[name="theme-color"]').content=theme==='exo'?'#de542a':'#a42432';}
setTheme(storage.get('theme','noel')==='exo'?'exo':'noel');
$$('[data-theme-choice]').forEach(b=>b.addEventListener('click',()=>setTheme(b.dataset.themeChoice)));
document.body.classList.remove('animations-off');
$('#snow').innerHTML=Array.from({length:38},(_,i)=>`<i style="--size:${i%4+2}px;--left:${(i*37)%100}%;--speed:${8+i%8}s;--delay:-${i*.7}s;--opacity:${.16+(i%5)*.12}"></i>`).join('');
const firY=x=>8+Math.pow(Math.sin(x*Math.PI/200),2)*32;
const firPath=Array.from({length:141},(_,i)=>`${i?'L':'M'}${i*10} ${firY(i*10)}`).join(' ');
$('#garland-detail').innerHTML=`<path d="${firPath}" fill="none" stroke="#173c2a" stroke-width="13"/><path d="${firPath}" fill="none" stroke="#708054" stroke-width="1"/>`+Array.from({length:116},(_,i)=>{const x=i*12.2,y=firY(x),angle=Math.atan((firY(x+1)-firY(x-1))/2)*180/Math.PI;return `<use href="#fir-spray" transform="translate(${x} ${y}) rotate(${angle+(i%2?8:-8)})"/>`;}).join('')+Array.from({length:29},(_,i)=>{const x=20+i*49,y=firY(x)+5;return `<g class="garland-light" style="animation-delay:-${i%5*.5}s"><path d="M${x} ${y}v9" stroke="#867344" stroke-width="1.3"/><ellipse cx="${x}" cy="${y+15}" rx="6" ry="9" fill="#f8ce69" opacity=".4" filter="url(#warm-bulb-glow)"/><rect x="${x-2.5}" y="${y+7}" width="5" height="4" rx="1" fill="#8d793e"/><path d="M${x-3} ${y+10}q-1 11 3 11t3-11Z" fill="#f9dc8e"/><path d="M${x-1} ${y+12}v5" stroke="#fff6cf" stroke-width="1" stroke-linecap="round"/></g>`;}).join('')+Array.from({length:14},(_,i)=>{const x=48+i*100,y=firY(x);return `<g fill="#a72f3d"><circle cx="${x}" cy="${y}" r="3"/><circle cx="${x+4}" cy="${y+3}" r="3"/><circle cx="${x-2}" cy="${y+5}" r="3"/></g>`;}).join('');
function giftPalette(day){return palettes[(day-1)%palettes.length];}
function treeBackground(){
 const contour='M400 0 365 69 380 64 330 118 352 111 290 174 320 166 240 241 273 231 183 317 221 305 118 407 164 392 61 498 106 486 19 591q380 117 762 0l-88-105 46 12-104-106 45 15-102-102 39 12-91-86 34 10-81-75 31 8-62-63 23 7-51-54 16 5Z';
 const ornament=(x,y,r,color)=>`<g class="tree-bauble" style="animation-delay:-${(x+y)%7}s"><path d="M${x} ${y-r-17}v18" stroke="#c4ab76" stroke-width="1.2"/><rect x="${x-3}" y="${y-r-2}" width="6" height="5" rx="1" fill="#d5b875"/><circle cx="${x}" cy="${y}" r="${r}" fill="${color}"/><ellipse cx="${x-r*.3}" cy="${y-r*.35}" rx="${r*.27}" ry="${r*.4}" fill="#fff7d7" opacity=".38"/><path d="M${x-r*.75} ${y+r*.35}q${r*.75} ${r*.9} ${r*1.5} 0" fill="none" stroke="#000" stroke-width="1" opacity=".15"/></g>`;
 const ornaments=[[348,121,9,'#c83d49'],[446,147,10,'#e3bd70'],[304,230,11,'#e4c37a'],[481,249,12,'#b52b3b'],[236,355,12,'#bc3344'],[543,363,12,'#d9b36c'],[184,486,13,'#dec07c'],[606,491,13,'#bd2b40'],[292,554,11,'#c83d49'],[486,584,11,'#e1c583']];
 const paths=['M369 102Q411 134 453 149','M309 194Q403 247 496 251','M238 307Q408 372 567 371','M164 436Q402 503 637 500','M83 560Q396 636 716 575'];
 const lights=paths.map((d,i)=>`<path d="${d}" fill="none" stroke="#d2ae60" stroke-width="2"/><path d="${d}" fill="none" stroke="#f9dfa0" stroke-width="5" stroke-linecap="round" stroke-dasharray="1 19" class="tree-lights" style="animation-delay:-${i*.7}s"/>`).join('');
 const needles=Array.from({length:48},(_,i)=>{let side=i%2===0?-1:1;let y=60+Math.floor(i/2)*23;let x=400+side*(y*.61-8);return `<path d="M${x} ${y}q${side*18} 17 ${side*43} 11m${-side*31} -3 ${side*12} 7" fill="none" stroke="${i%3?'#467458':'#719064'}" stroke-width="2" opacity=".6"/>`;}).join('');
 return `<svg class="tree-silhouette decorated-tree" viewBox="0 0 800 720" preserveAspectRatio="none" aria-hidden="true"><defs><linearGradient id="calendar-pine" x2="1" y2=".8"><stop stop-color="#5d8161"/><stop offset=".45" stop-color="#315d46"/><stop offset="1" stop-color="#193f33"/></linearGradient><radialGradient id="calendar-tree-highlight"><stop stop-color="#a4b27f" stop-opacity=".25"/><stop offset="1" stop-color="#244a37" stop-opacity="0"/></radialGradient></defs><ellipse cx="400" cy="683" rx="316" ry="17" fill="#ceb98b" opacity=".15"/><path d="M375 575h50v111h-50Z" fill="#997650"/><path d="${contour}" fill="url(#calendar-pine)"/><path d="M332 121q69 34 137 21M274 224q123 36 250 25M207 351q193 39 386 26M130 477q262 44 533 24M54 603q340 64 686 5" fill="none" stroke="#153c2e" stroke-width="10" opacity=".32"/><path d="${contour}" fill="url(#calendar-tree-highlight)"/>${needles}<path d="M340 125q65 20 126 18M283 233q112 31 231 16M218 360q183 31 366 17M142 489q252 34 510 13" stroke="#abc09a" stroke-width="3" fill="none" opacity=".2"/>${lights}${ornaments.map(o=>ornament(...o)).join('')}<g class="calendar-tree-trimmings">
<g class="calendar-candy" transform="translate(327 168) rotate(15)"><path d="M0 36V6C0-9 17-9 17 6" stroke="#fff1d4" stroke-width="8" stroke-linecap="round" fill="none"/><path d="M0 36V6C0-9 17-9 17 6" stroke="#b43d48" stroke-width="8" stroke-linecap="butt" stroke-dasharray="5 8" fill="none"/></g>
<g class="calendar-candy" transform="translate(575 450) rotate(-13)"><path d="M0 32V5C0-8 15-8 15 5" stroke="#fff1d4" stroke-width="7" stroke-linecap="round" fill="none"/><path d="M0 32V5C0-8 15-8 15 5" stroke="#b43d48" stroke-width="7" stroke-dasharray="5 7" fill="none"/></g>
<g fill="#ac3947"><path d="m228 389-18-10v20l18-7 18 7v-20Z"/><path d="m570 327-17-9v19l17-7 17 7v-19Z"/><path d="m137 548-14-8v16l14-5 14 5v-16Z"/></g>
<g fill="#d8b66e"><circle cx="228" cy="390" r="4"/><circle cx="570" cy="328" r="4"/><circle cx="137" cy="549" r="3"/></g>
<g fill="#fff1bd" class="calendar-fairy-glints"><path class="calendar-glint" style="animation-delay:-1s" d="m369 91 2 7 7 2-7 2-2 7-2-7-7-2 7-2Z"/><path class="calendar-glint" style="animation-delay:-3s" d="m256 288 2 6 6 2-6 2-2 6-2-6-6-2 6-2Z"/><path class="calendar-glint" style="animation-delay:-5s" d="m563 409 2 7 7 2-7 2-2 7-2-7-7-2 7-2Z"/><path class="calendar-glint" style="animation-delay:-2s" d="m124 565 2 6 6 2-6 2-2 6-2-6-6-2 6-2Z"/><path class="calendar-glint" style="animation-delay:-4s" d="m671 573 2 7 7 2-7 2-2 7-2-7-7-2 7-2Z"/></g>
</g></svg>`;
}
// The hidden scenes run in their own state machine; scores and calendar progress are untouched.
const eggScene=$('#interactive-scene');
const snowUse=$('.snowman-surprise').querySelector('use');
const snowArt=document.createElementNS('http://www.w3.org/2000/svg','g');snowArt.innerHTML=$('#snowman-art').innerHTML;snowUse.replaceWith(snowArt);
const eggState={cupBusy:false,coconut:'none',palmHits:0,queuedDrink:false,queuedCoconut:false,redHits:0,goldHits:0,chaletHits:0,redBusy:false,goldBusy:false,chaletBusy:false,crackBusy:false};
const eggTimers=new Map();
const eggWait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const eggReduced=()=>document.body.classList.contains('animations-off')||matchMedia('(prefers-reduced-motion: reduce)').matches;
function eggAnnounce(message){$('#egg-announcement').textContent=message;}
function setCupState(value){eggScene.dataset.cupState=value;}
function setCoconutState(value){eggState.coconut=value;eggScene.dataset.coconut=value;}
function reclass(el,name,delay){el.classList.remove(name);void el.getBoundingClientRect();el.classList.add(name);const key=el.id+':'+name;clearTimeout(eggTimers.get(key));eggTimers.set(key,setTimeout(()=>{el.classList.remove(name);eggTimers.delete(key);},delay));}
async function eggMotion(el,frames,ms,options={}){
 if(eggReduced()){Object.assign(el.style,frames[frames.length-1]);return;}
 const animation=el.animate(frames,{duration:ms,fill:'forwards',easing:'ease-in-out',...options});
 try{await animation.finished;Object.assign(el.style,frames[frames.length-1]);}finally{animation.cancel();}
}
function wireEgg(id,fn){const el=$(id);el.addEventListener('click',e=>{e.stopPropagation();fn();});el.addEventListener('keydown',e=>{if((e.key==='Enter'||e.key===' ')&&!e.repeat){e.preventDefault();fn();}});}
async function dropCoconut(){
 if(eggState.coconut!=='none')return;
 if(eggState.cupBusy){eggState.queuedCoconut=true;return;}
 setCoconutState('falling');eggState.palmHits=0;
 const drop=$('#coconut-drop');drop.style.visibility='visible';
 eggAnnounce('Une noix de coco tombe du cocotier…');
 try{
  await eggMotion(drop,[{transform:'translate(585px,164px) rotate(0deg) scale(1)'},{transform:'translate(614px,224px) rotate(140deg) scale(.85)',offset:.45},{transform:'translate(581px,287px) rotate(340deg) scale(.17)'}],1300,{easing:'cubic-bezier(.35,.02,.68,.95)'});
  drop.style.visibility='hidden';$('#floating-coconut').style.opacity='1';setCoconutState('floating');
  reclass($('#cocoa-surface'),'cup-splash',550);
  eggAnnounce('La noix de coco flotte maintenant dans le chocolat.');
 }finally{
  drop.style.visibility='hidden';
  if(eggState.coconut==='falling')setCoconutState('none');
  if(eggState.queuedDrink){eggState.queuedDrink=false;void cocoaStory();}
 }
}
function palmClicked(){
 reclass($('#egg-palm'),'palm-rustle',650);
 if(eggState.coconut!=='none'||eggState.queuedCoconut)return;
 eggState.palmHits++;eggScene.dataset.palmHits=String(eggState.palmHits);
 if(eggState.palmHits>=5){eggState.palmHits=0;eggScene.dataset.palmHits='0';void dropCoconut();}
}
function makeCrackDrawing(){
 const cx=550,cy=294;let seed=8147;
 const rnd=()=>{seed=(seed*16807)%2147483647;return(seed-1)/2147483646;};
 let paths='',facets='';const rays=[];
 for(let i=0;i<17;i++){
  const angle=i*Math.PI*2/17+(rnd()-.5)*.1;const reach=340+rnd()*500;const points=[[cx,cy]];
  for(let j=1;j<=7;j++){const r=reach*j/7,side=(rnd()-.5)*(12+j*6);points.push([cx+Math.cos(angle)*r+Math.sin(angle)*side,cy+Math.sin(angle)*r-Math.cos(angle)*side]);}
  rays.push(points);paths+=`<path d="${points.map((p,j)=>`${j?'L':'M'}${p[0].toFixed(1)} ${p[1].toFixed(1)}`).join(' ')}"/>`;
  for(let j=2;j<6;j+=2){const a=points[j],direction=angle+(rnd()>.5?.55:-.55),length=25+rnd()*65;paths+=`<path d="M${a[0]} ${a[1]}l${Math.cos(direction)*length} ${Math.sin(direction)*length} ${Math.cos(direction+.2)*length*.6} ${Math.sin(direction+.2)*length*.6}"/>`;}
 }
 for(let ring=1;ring<=3;ring++){
  const radius=ring*28;let ringPoints=[];
  for(let i=0;i<17;i++){const angle=i*Math.PI*2/17;const r=radius*(.7+rnd()*.7);ringPoints.push([cx+Math.cos(angle)*r,cy+Math.sin(angle)*r]);}
  paths+=`<path d="${ringPoints.map((p,j)=>`${j?'L':'M'}${p[0]} ${p[1]}`).join(' ')}Z"/>`;
 }
 for(let i=0;i<rays.length;i+=2){const a=rays[i][3],b=rays[(i+1)%rays.length][4];facets+=`<path d="M${cx} ${cy}L${a[0]} ${a[1]}L${b[0]} ${b[1]}Z" fill="${i%4?'#ffffff':'#2d3336'}" opacity=".045"/>`;}
 $('#crack-drawing').innerHTML=`<defs><filter id="crack-shadow"><feDropShadow dx=".7" dy=".9" stdDeviation=".3" flood-color="#1b242c" flood-opacity=".7"/></filter></defs>${facets}<g fill="none" stroke="#e9f4ff" stroke-width="1.15" stroke-linecap="round" stroke-linejoin="miter" opacity=".9" filter="url(#crack-shadow)">${paths}</g><g fill="#ffffffb5"><path d="m550 283 5 9-6 8-8-7Z"/><path d="m561 291 10 6-5 8-5-5Z"/><path d="m538 298-4 11 8-5Z"/></g>`;
}
async function screenCrack(){
 const screen=$('#screen-crack');makeCrackDrawing();screen.hidden=false;screen.classList.remove('is-fading');void screen.offsetWidth;screen.classList.add('is-visible','impact');eggState.crackBusy=true;screen.dataset.phase='impact';screen.dataset.shownAt=String(performance.now());
 eggAnnounce('Le lutin a lancé la noix de coco ! Le verre se fissure pour quelques secondes.');
 try{await eggWait(300);screen.classList.remove('impact');screen.dataset.phase='hold';await eggWait(4700);screen.dataset.phase='fade';screen.dataset.fadeAt=String(performance.now());screen.classList.add('is-fading');await eggWait(eggReduced()?350:1650);}
 finally{screen.hidden=true;screen.classList.remove('is-visible','is-fading','impact');screen.dataset.phase='idle';screen.dataset.clearedAt=String(performance.now());eggState.crackBusy=false;}
}
async function throwAtScreen(){
 const source=$('#elf-held-coconut').getBoundingClientRect();
 const projectile=$('#coconut-projectile');projectile.hidden=false;
 const x=source.left+source.width/2-80,y=source.top+source.height/2-80;
 const tx=innerWidth*.55-80,ty=innerHeight*.42-80;
 try{await eggMotion(projectile,[{transform:`translate(${x}px,${y}px) scale(.12) rotate(0deg)`,opacity:1},{transform:`translate(${(x+tx)/2}px,${Math.min(y,ty)-120}px) scale(.55) rotate(240deg)`,opacity:1,offset:.5},{transform:`translate(${tx}px,${ty}px) scale(1.35) rotate(530deg)`,opacity:1}],650,{easing:'cubic-bezier(.45,.08,.8,.65)'});}
 finally{projectile.hidden=true;}
 return screenCrack();
}
async function refillCup(){
 const mug=$('#egg-mug');mug.classList.remove('mug-in-hand');mug.classList.add('cup-refilling');setCupState('refilling');
 await eggWait(1450);mug.classList.remove('cup-refilling','mug-empty');$('#cocoa-surface').style.opacity='';
}
let elfWalkTimer=null,mrsWaveTimer=null,teddyWaveTimer=null;
function setAtlasPose(id,index,columns){const image=$(id);image.setAttribute('x',String(-(index%columns)));image.setAttribute('y',String(-Math.floor(index/columns)));}
function elfPose(index){setAtlasPose('#elf-sprite',index,4);$('#elf-actor').dataset.pose=String(index);}
function startElfWalk(){clearInterval(elfWalkTimer);let step=1;elfPose(step);elfWalkTimer=setInterval(()=>{step=step===1?2:1;elfPose(step);},250);}
function stopElfWalk(){clearInterval(elfWalkTimer);elfWalkTimer=null;}
function sceneRightEdge(){const m=eggScene.getScreenCTM();return m?(innerWidth-m.e)/m.a:755;}
async function cocoaStory(){
 if(eggState.cupBusy)return;
 if(eggState.coconut==='falling'){eggState.queuedDrink=true;return;}
 eggState.cupBusy=true;
 const prank=eggState.coconut==='floating',actor=$('#elf-actor'),cup=$('#mug-carrier'),mug=$('#egg-mug'),held=$('#elf-held-coconut');
 const edge=sceneRightEdge(),off=edge+65,peek=edge+10,stand=641;
 let crackDone=Promise.resolve();
 try{
  elfPose(0);actor.style.transform=`translate(${off}px,398px)`;actor.style.opacity='1';
  setCupState('peeking');eggAnnounce('Un lutin jette un œil depuis le bord droit de l’écran.');
  await eggMotion(actor,[{transform:`translate(${off}px,398px)`},{transform:`translate(${peek}px,398px)`}],850);
  await eggWait(450);
  setCupState('arriving');eggAnnounce('Le lutin s’approche du chocolat chaud.');startElfWalk();
  await eggMotion(actor,[{transform:`translate(${peek}px,398px)`},{transform:`translate(${stand}px,398px)`}],1550);
  stopElfWalk();elfPose(3);setCupState('grasping');
  // In this pose the outstretched fingers meet the right-hand handle of the cup.
  await eggWait(650);mug.classList.add('mug-in-hand');setCupState('lifting');
  await eggMotion(cup,[{transform:'translate(0,0) rotate(0deg)'},{transform:'translate(19px,-6px) rotate(-7deg)',offset:.5},{transform:'translate(45px,-18px) rotate(-10deg)'}],700);
  // The drinking pose includes the same ivory mug held naturally by its handle.
  cup.style.opacity='0';elfPose(4);setCupState('drinking');eggAnnounce('Le lutin savoure le chocolat, sa tasse dans la main.');await eggWait(1900);
  if(prank){
   elfPose(5);setCupState('surprised');$('#floating-coconut').style.opacity='0';setCoconutState('held');
   await eggWait(850);
   // Mrs Santa's and the elf's image poses keep proportional arms and fingers.
   cup.style.transform='translate(24px,30px) rotate(-5deg)';cup.style.opacity='1';elfPose(3);
   await eggMotion(cup,[{transform:'translate(24px,30px) rotate(-5deg)'},{transform:'translate(0,0) rotate(0deg)'}],550);
   held.style.transform='translate(-33px,-91px) scale(.4)';held.style.opacity='1';elfPose(6);setCupState('throwing');await eggWait(160);
   const thrown=throwAtScreen();held.style.opacity='0';setCoconutState('none');crackDone=thrown;await eggWait(750);
  }else{mug.classList.add('mug-empty');}
  setCupState('leaving');startElfWalk();actor.classList.add('elf-heading-out');
  if(!prank){cup.style.opacity='1';cup.style.transform='translate(48px,41px) rotate(-4deg)';}
  const leave=eggMotion(actor,[{transform:`translate(${stand}px,398px)`},{transform:`translate(${off}px,398px)`}],1500);
  if(prank){await leave;}else{await Promise.all([leave,eggMotion(cup,[{transform:'translate(48px,41px) rotate(-4deg)'},{transform:`translate(${48+off-stand}px,41px) rotate(-4deg)`}],1500)]);}
  actor.style.opacity='0';stopElfWalk();actor.classList.remove('elf-heading-out');
  if(!prank){setCupState('returning');await eggMotion(cup,[{transform:`translate(${48+off-stand}px,41px) rotate(-4deg)`},{transform:'translate(65px,-30px) rotate(8deg)',offset:.5},{transform:'translate(0,0) rotate(0deg)'}],1000);}
  await refillCup();await crackDone;
  eggAnnounce(prank?'Le lutin est reparti. Le chocolat est prêt, et la vitre retrouve son aspect habituel.':'Le lutin est reparti. La tasse est revenue et le chocolat est à nouveau rempli.');
 }catch(error){console.error('Animation du chocolat',error);}
 finally{
  stopElfWalk();actor.style.opacity='0';actor.classList.remove('elf-heading-out');held.style.opacity='0';cup.style.opacity='1';cup.style.transform='translate(0,0) rotate(0deg)';mug.classList.remove('cup-refilling','mug-empty','mug-in-hand');
  if(eggState.coconut==='held')setCoconutState('none');eggState.cupBusy=false;setCupState('idle');
  if(eggState.queuedCoconut){eggState.queuedCoconut=false;void dropCoconut();}
 }
}
async function giftSurprise(kind){
 const busyKey=kind+'Busy',hitKey=kind+'Hits',el=$(kind==='red'?'#egg-red-gift':'#egg-gold-gift');
 if(eggState[busyKey])return;
 eggState[hitKey]++;reclass(el,'egg-tap',240);
 const timerKey=kind+'-hits';clearTimeout(eggTimers.get(timerKey));eggTimers.set(timerKey,setTimeout(()=>{eggState[hitKey]=0;},4000));
 if(eggState[hitKey]<3)return;
 eggState[hitKey]=0;eggState[busyKey]=true;clearTimeout(eggTimers.get(el.id+':egg-tap'));el.classList.remove('egg-tap');el.classList.add('egg-open');eggScene.dataset[kind+'Gift']='open';if(kind==='gold'){let pose=4;setAtlasPose('#teddy-sprite',pose,3);clearInterval(teddyWaveTimer);teddyWaveTimer=setInterval(()=>{pose=pose===4?3:4;setAtlasPose('#teddy-sprite',pose,3);},850);}
 eggAnnounce(kind==='red'?'Un bonhomme de neige sort du cadeau rouge et vous salue.':'Un nounours sort du cadeau doré et vous fait coucou.');
 try{await eggWait(7100);}finally{el.classList.remove('egg-open');if(kind==='gold'){clearInterval(teddyWaveTimer);teddyWaveTimer=null;setAtlasPose('#teddy-sprite',3,3);}eggState[busyKey]=false;eggScene.dataset[kind+'Gift']='closed';}
}
async function chaletClicked(){
 if(eggState.chaletBusy)return;
 eggState.chaletHits++;reclass($('#egg-chalet'),'chalet-tap',280);
 clearTimeout(eggTimers.get('chalet-hits'));eggTimers.set('chalet-hits',setTimeout(()=>{eggState.chaletHits=0;},4000));
 if(eggState.chaletHits<3)return;
 eggState.chaletHits=0;eggState.chaletBusy=true;
 const chalet=$('#egg-chalet'),mrs=$('#mrs-actor');chalet.classList.add('chalet-open');eggScene.dataset.chalet='open';
 try{
  await eggWait(550);mrs.style.opacity='1';
  await eggMotion(mrs,[{transform:'translate(91px,141px) scale(.65)',opacity:0},{transform:'translate(106px,151px) scale(.82)',opacity:1}],850);
  setAtlasPose('#mrs-sprite',1,3);let wave=1;clearInterval(mrsWaveTimer);mrsWaveTimer=setInterval(()=>{wave=wave===1?2:1;setAtlasPose('#mrs-sprite',wave,3);},650);mrs.classList.add('mrs-waving');eggAnnounce('La Mère Noël sort du chalet pour vous faire coucou.');await eggWait(3100);clearInterval(mrsWaveTimer);mrsWaveTimer=null;setAtlasPose('#mrs-sprite',0,3);mrs.classList.remove('mrs-waving');
  await eggMotion(mrs,[{transform:'translate(106px,151px) scale(.82)',opacity:1},{transform:'translate(91px,141px) scale(.65)',opacity:0}],850);
 }finally{clearInterval(mrsWaveTimer);mrsWaveTimer=null;setAtlasPose('#mrs-sprite',0,3);mrs.style.opacity='0';mrs.classList.remove('mrs-waving');chalet.classList.remove('chalet-open');eggState.chaletBusy=false;eggScene.dataset.chalet='closed';}
}
wireEgg('#egg-tree',()=>{reclass($('#egg-tree'),'tree-illuminated',8500);eggScene.dataset.treeLit='true';clearTimeout(eggTimers.get('tree-lit-state'));eggTimers.set('tree-lit-state',setTimeout(()=>{eggScene.dataset.treeLit='false';},8500));eggAnnounce('Le sapin s’illumine, ses guirlandes brillent et son étoile scintille.');});
wireEgg('#egg-mug',()=>void cocoaStory());wireEgg('#egg-palm',palmClicked);wireEgg('#egg-red-gift',()=>void giftSurprise('red'));wireEgg('#egg-gold-gift',()=>void giftSurprise('gold'));wireEgg('#egg-chalet',()=>void chaletClicked());

let santaGiftCount=0;
const santaParade=$('#santa-parade'),santaGiftLayer=$('#santa-gift-layer');
// Inline the six deer so the nose animation applies to every visible animal.
for(const deer of $$('.santa-flight .deer-bob use')){
 const art=document.createElementNS('http://www.w3.org/2000/svg','g');art.innerHTML=$('#flying-reindeer').innerHTML;deer.replaceWith(art);
}
function santaSnowBurst(x,y){
 for(let i=0;i<20;i++){
  const flake=document.createElement('i'),duration=1300+Math.random()*1500;
  flake.className='santa-click-snow'+(i%5===0?' star-flake':'');
  flake.style.cssText=`left:${x-50+Math.random()*260}px;top:${y-50+Math.random()*35}px;--snow-size:${1.5+Math.random()*3}px;--snow-time:${duration}ms;--snow-drift:${-35+Math.random()*80}px;--snow-fall:${100+Math.random()*150}px;`;
  santaGiftLayer.append(flake);setTimeout(()=>flake.remove(),duration+100);
 }
 while(santaGiftLayer.querySelectorAll('.santa-click-snow').length>240)santaGiftLayer.querySelector('.santa-click-snow')?.remove();
}
async function santaClicked(){
 santaGiftCount++;santaParade.dataset.giftsDropped=String(santaGiftCount);
 reclass(santaParade,'santa-clicked',3200);
 const hero=$('.hero').getBoundingClientRect(),sleigh=$('.santa-flight .sleigh-bob').getBoundingClientRect();
 const x=Math.max(24,Math.min(hero.width-48,sleigh.left+sleigh.width*.56-hero.left));
 const y=Math.max(35,Math.min(hero.height-80,sleigh.top+sleigh.height*.86-hero.top));
 const gift=document.createElement('div'),p=giftPalette(santaGiftCount),size=27+santaGiftCount%4*3;
 gift.className='santa-falling-gift';gift.style.cssText=`left:${x}px;top:${y}px;--gift-size:${size}px;--gift-color:${p.color};--ribbon:${p.ribbon};--pattern:${p.pattern};`;
 gift.innerHTML='<span class="santa-mini-box"></span><span class="santa-mini-lid"></span><span class="santa-mini-bow"></span>';
 santaGiftLayer.append(gift);santaSnowBurst(x,y);eggAnnounce('Le Père Noël laisse tomber un cadeau, les nez des rennes clignotent et la neige tourbillonne.');
 const dx=(santaGiftCount%2?1:-1)*(15+santaGiftCount%5*7),fall=Math.max(70,hero.height-y-size-20);
 try{
  await eggMotion(gift,[{transform:'translate(0,0) rotate(-9deg)',opacity:1},{transform:`translate(${dx*.3}px,${fall*.18}px) rotate(24deg)`,offset:.3},{transform:`translate(${dx*.85}px,${fall*.88}px) rotate(128deg)`,offset:.72},{transform:`translate(${dx}px,${fall}px) rotate(175deg)`,offset:.85},{transform:`translate(${dx}px,${fall-13}px) rotate(185deg)`,offset:.93},{transform:`translate(${dx}px,${fall}px) rotate(190deg)`}],1700,{easing:'linear'});
  await eggWait(950);await eggMotion(gift,[{opacity:1},{opacity:0}],550);
 }finally{gift.remove();}
}
wireEgg('#santa-parade',()=>void santaClicked());

$('#calendar-local-snow').innerHTML=Array.from({length:42},(_,i)=>`<i style="--x:${(i*37+8)%100}%;--flake:${1.5+i%3}px;--duration:${12+i%8}s;--delay:-${i*.91}s;--alpha:${.2+(i%3)*.12};--drift:${-18+i%5*9}px"></i>`).join('');

