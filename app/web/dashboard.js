(function(){
'use strict';
function tileLabel(app){
 var labels={Files:'Files',Settings:'Settings'};
 return app.name===app.id&&Object.prototype.hasOwnProperty.call(labels,app.id)?labels[app.id]:app.name;
}
var VERSION=document.querySelector('meta[name=revision]').content;
function $(id){return document.getElementById(id);}
function fit(){
 var w=innerWidth,h=innerHeight;
 if(w>h){w=Math.max(800,w);h=Math.max(480,h);}
 document.documentElement.style.fontSize=(w>h?Math.min(w/87,Math.max(8,h/54)):Math.max(8,Math.min(w/50,h/92)))+'px';
 var size=Math.floor(Math.min($('cover').clientWidth,$('cover').clientHeight));
 $('art').style.height=$('art').style.width=size+'px';
 fitHeader();
}
// Give the space of the date, then of the name, to the tabs when a header is too full.
function fitHeader(){
 var name=$('name'),date=$('date');
 name.hidden=date.hidden=false;
 function cut(){return name.scrollWidth>name.clientWidth;}
 if(cut())date.hidden=true;
 if(cut()&&name.clientWidth<8*parseFloat(document.documentElement.style.fontSize))name.hidden=true;
}
window.addEventListener('resize',fit);
fit();
if(location.hash)history.replaceState(null,'','/'); // A paired tablet scanned the QR code again.

  function make(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined) e.textContent = text;
    return e;
  }
  function svg(inner) { return '<svg viewBox="0 0 24 24" aria-hidden="true">' + inner + '</svg>'; }

  var SPEAKER = '<path d="M4 9.5v5h3.5L12 18.5v-13L7.5 9.5z"/>';
  var ICON = {
    note: svg('<path d="M9 18V6l10-2v12"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="16.5" cy="16" r="2.5"/>'),
    play: svg('<path d="M7 4.5v15l12-7.5z"/>'),
    pause: svg('<path d="M8 5v14M16 5v14" stroke-width="4"/>'),
    sound: svg(SPEAKER + '<path d="M15.5 9a4.2 4.2 0 0 1 0 6M18 6.5a7.8 7.8 0 0 1 0 11"/>'),
    mute: svg(SPEAKER + '<path d="M16.5 9.5l5 5M21.5 9.5l-5 5"/>'),
    mic: svg('<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v3"/>'),
    micoff: svg('<path d="M9 9v2a3 3 0 0 0 4.6 2.5M15 10V6a3 3 0 0 0-5.8-1M5.5 11.5a6.5 6.5 0 0 0 10.2 5.3M18.5 11.5a6.5 6.5 0 0 1-.6 2.7M12 18v3M4 4l16 16"/>'),
    gear: svg('<path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="17" r="2"/>'),
    star: svg('<path d="M12 4l2.4 5 5.4.7-4 3.8 1 5.4-4.8-2.7-4.8 2.7 1-5.4-4-3.8 5.4-.7z"/>')
  };

  var toastTimer;
  function toast(text) {
    $('toast').classList.toggle('musicToast',page==='music');
    $('toast').textContent = text;
    $('toast').hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { $('toast').hidden = true; }, 3500);
  }
  function post(path, body) {
    if($('offline').hidden===false)return Promise.reject(new Error('Waiting for the PC.'));
    if(access.role==='view')return Promise.reject(new Error('View-only device.'));

    return deckRequest(path, {
      method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Deck': '1' }, body: JSON.stringify(body)
    }).then(function (r) {
      return r.json().then(function (d) { if (!r.ok) throw new Error(d.error); return d; });
    });
  }
  function act(id, value) {
    if(page==='music'&&['playpause','previous','next','shuffle','repeat'].indexOf(id)>=0)id='player_'+id;
    if(/^(player_)?(playpause|previous|next)$/.test(id))value=playingSource&&playingSource.app;
    return post('/api/action', { id: id, value: value }).then(function (d) {
      if (d.note) toast(d.note);
      if(d.ctx)showContext(d.ctx);
      setTimeout(refresh, 450);
    }).catch(function (e) { toast(e instanceof TypeError ? 'Computer not responding' : e.message); });
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-act], [data-close]');
    if (!b) return;
    if (b.hasAttribute('data-close')) closePanels();
    else if(b.id==='dc_mute'||b.id==='dc_deaf'){
      if(b.getAttribute('aria-busy')==='true')return;
      b.setAttribute('aria-busy','true');
      act(b.id).then(function(){b.removeAttribute('aria-busy');});
    }else if(b.closest('#transport')){
      if(b.getAttribute('aria-busy')==='true')return;
      b.setAttribute('aria-busy','true');
      act(b.getAttribute('data-act')).then(function(){b.removeAttribute('aria-busy');});
    }else act(b.getAttribute('data-act'));
  });


  function slider(input, output, sendValue) {
    var busyUntil = 0, timer = null;
    function paint() { input.style.setProperty('--v', input.value + '%'); output.textContent = input.value + '%'; }
    input.addEventListener('input', function () {
      busyUntil = Date.now() + 1250;
      paint();
      if (!timer) timer = setTimeout(function () { timer = null; sendValue(Number(input.value)); }, 125);
    });
    return function (v) { if (Date.now() > busyUntil) { input.value = v; paint(); } };
  }


  var song = { playing: false, pos: 0, dur: 0, at: 0 }, artShown = null, playShown = null;
  function two(n) { return (n < 10 ? '0' : '') + n; }
  function mmss(ms) { var s = Math.floor(ms / 1000); return Math.floor(s / 60) + ':' + two(s % 60); }
  function tick() {
    var d = new Date();
    $('clock').textContent = two(d.getHours()) + ':' + two(d.getMinutes());
    var today = d.toLocaleDateString('en-GB', { weekday: 'long', day: 'numeric', month: 'long' });
    if ($('date').textContent !== today) { $('date').textContent = today; fitHeader(); }
    if (song.playing) { song.pos = Math.min(song.dur, song.pos + Date.now() - song.at); song.at = Date.now(); }
    drawProgress();
  }
  function drawProgress() {
    var ratio=song.dur?Math.max(0,Math.min(1,song.pos/song.dur)):0;
    var vinyl=page==='music'&&appearance.musicStyle==='vinyl';
    var changed=$('home').classList.contains('vinyl')!==vinyl;
    $('home').classList.toggle('vinyl',vinyl);
    if(changed)fit();
    $('home').classList.toggle('playing',vinyl&&song.playing&&!document.hidden);
    if(vinyl){
      // Intersect a fixed-length arm with the current groove on the platter plane.
      var distance=Math.sqrt(.483*.483+.215*.215),length=.53,radius=.327-.19*ratio;
      var angle=Math.atan2(.483,.215)-Math.acos((distance*distance+length*length-radius*radius)/(2*distance*length));
      $('tonearm').style.transform='rotate('+(playingSource&&playingSource.app?angle:0)+'rad)';
    }
    $('pos').textContent = mmss(song.pos);
    $('dur').textContent = mmss(song.dur);
    $('fill').style.transform = 'scaleX(' + ratio + ')';
  }
  function showArt(url) {
    if (url === artShown) return;
    artShown = url;
    var box = $('art');
    function blank() { $('labelArt').style.backgroundImage = box.style.backgroundImage = ''; box.innerHTML = ICON.note+pill; setAccent(null); }
    if (!url) { blank(); return; }
    var img = new Image();
    img.onload = function () {
      if (url !== artShown) return;
      box.innerHTML = pill;
      $('labelArt').style.backgroundImage = box.style.backgroundImage = 'url("' + url + '")';
      setAccent(img);
    };
    img.onerror = function () {
      if (url !== artShown) return;
      blank();
      setTimeout(function(){if(url===artShown){artShown=null;showArt(url);}},3200);
    };
    img.src = url;
  }

  function setAccent(img) {
    var root = document.documentElement.style;
    if (!img) { coverColor=null;applyColor(); return; }
    var c = document.createElement('canvas'), n = 24;
    c.width = c.height = n;
    var x = c.getContext('2d');
    x.drawImage(img, 0, 0, n, n);
    var p = x.getImageData(0, 0, n, n).data, r = 0, g = 0, b = 0, sum = 0, i;
    for (i = 0; i < p.length; i += 4) {
      var hi = Math.max(p[i], p[i + 1], p[i + 2]), lo = Math.min(p[i], p[i + 1], p[i + 2]), w = (hi - lo) * (hi - lo);
      r += p[i] * w; g += p[i + 1] * w; b += p[i + 2] * w; sum += w;
    }
    if (sum / (n * n) < 150) { coverColor=null;applyColor(); return; }
    r /= sum; g /= sum; b /= sum;
    var max = Math.max(r, g, b), d = (max - Math.min(r, g, b)) || 1;
    var h = max === r ? ((g - b) / d + 6) % 6 : max === g ? (b - r) / d + 2 : (r - g) / d + 4;
    coverColor='hsl(' + Math.round(h * 60) + ', 68%, 68%)';applyColor();
  }
  var EMPTY = {
    closed: ['Nothing playing', 'Tap play to open Spotify'],
    idle: ['Nothing playing', 'Play a track to get started'],
    permission: ['Permission needed', 'Allow Spotify control on the PC']
  };
  var playingSource=null;
  function showModes(s){
    playingSource=s;
    ['shuffle','repeat'].forEach(function(key){
      var btn=$(key),value=s[key],on=key==='shuffle'?value===true:value==='all'||value==='one';
      var title=key==='shuffle'?'Shuffle': 'Repeat';
      if(value==null)title+=' · Unavailable';
      else if(key==='shuffle')title+=on?' · On':' · Off';
      else title+=value==='all'?' · All':value==='one'?' · One track':' · Off';
      btn.classList.toggle('enabled',on);
      btn.setAttribute('aria-pressed',String(on));
      btn.setAttribute('aria-label',title);
      btn.title=title;
      btn.disabled=value==null;
    });
    $('repeatOne').hidden=s.repeat!=='one';
  }
  ['shuffle','repeat'].forEach(function(key){
    var btn=$(key);
    btn.onclick=function(){
      var s=playingSource;
      if(!s||s[key]==null||btn.getAttribute('aria-busy')==='true')return;
      var mode=key==='shuffle'?!s.shuffle:({off:'all',all:'one',one:'off'})[s.repeat];
      btn.setAttribute('aria-busy','true');
      act(key,{app:s.app,mode:mode}).then(function(){
        setTimeout(function(){btn.removeAttribute('aria-busy');refresh();},520);
      });
    };
  });
  function showSong(s) {
    var service=playerName();
    EMPTY.closed[1]='Tap play to open '+service;
    var coverLabel=service==='Spotify'?'Browse Spotify library':'Open '+service;
    $('cover').setAttribute('aria-label',coverLabel);
    $('cover').title=coverLabel;
    var title=s.status==='playing'?'Pause':s.app?'Play':'Open '+service;
    ['play','turntable'].forEach(function(id){$(id).setAttribute('aria-label',title);});
    ['previous','next'].forEach(function(id){
      document.querySelector('[data-act="'+id+'"]').disabled=!s.app||s[id]===false;
    });
    showModes(s);
    var empty = EMPTY[s.status];
    $('title').textContent = empty ? empty[0] : s.title;
    var by = s.artist || s.album || '';
    if (s.app && s.app !== service) by += (by ? ' · ' : '') + s.app;
    $('artist').textContent = empty ? empty[1] : by;
    $('progress').style.visibility = empty || !s.dur ? 'hidden' : 'visible';
    showArt(empty ? '' : s.art);
    song = { playing: s.status === 'playing', pos: s.pos || 0, dur: s.dur || 0, at: Date.now() };
    if (playShown !== song.playing) {
      playShown = song.playing;
      $('play').innerHTML = song.playing ? ICON.pause : ICON.play;
    }
    drawProgress();
  }

var LOGOS={};
['Discord','Spotify'].forEach(function(app){
 LOGOS[app]='<img class="appicon" alt="" src="/icons/'+app.replace(' ','')+'.png">';
});
ICON.phones=svg('<path d="M3 16v-4a9 9 0 0 1 18 0v4"/><rect x="3" y="12" width="5" height="9" rx="2"/><rect x="16" y="12" width="5" height="9" rx="2"/>');
ICON.deaf=svg('<path d="M3 16v-4q0-3 2-5m3-3a9 9 0 0 1 13 8v5M3 3l18 18"/><rect x="3" y="12" width="5" height="9" rx="2"/><path d="M16 15v-1q0-2 2-2h1q2 0 2 2v4"/>');
ICON.close=svg('<path d="M6 6l12 12M6 18 18 6"/>');
$('voiceTitle').innerHTML=LOGOS.Discord+'Discord';
$('libtitle').innerHTML=LOGOS.Spotify+'Your library';

$('reload').innerHTML=svg('<path d="M20 11a8 8 0 1 0-2 7M20 4v7h-7"/>');
var spotifyPill='<span class="pill">'+LOGOS.Spotify+'Library</span>';
var pill=spotifyPill,launcherList=null,launcherSig='',playerNames={spotify:'Spotify',apple:'Apple Music',youtube:'YouTube Music'};
var defaults={musicStyle:'normal',prefer_player:'spotify',truckGame:'auto',mcLauncher:'auto',webSession:'named',homeMedia:'active'};
function playerName(){return playerNames[appearance.prefer_player]||'Spotify';}
function sourceBadge(){
 var service=playerName();
 pill=service==='Spotify'?spotifyPill:'';
 ['goMusic','musicSource'].forEach(function(id){
  $(id).innerHTML=service==='Spotify'?LOGOS.Spotify:ICON.note;
  $(id).appendChild(document.createTextNode(service));
 });
 if(artShown!==null)$('art').innerHTML=($('art').style.backgroundImage?'':ICON.note)+pill;
 fitHeader();
}
function currentLauncher(){
 var key=appearance.mcLauncher;
 return (launcherList||[]).filter(function(a){return key==='auto'||key===a.id;})[0];
}
function syncLaunchers(list){
 var key=(draft||appearance).mcLauncher,sig=JSON.stringify([list,key]);
 if(launcherSig===sig)return;
 launcherSig=sig;launcherList=list;mcSignature='';
 var menu=$('mcChoice');
 menu.textContent='';
 menu.add(new Option(!list?'Searching on PC…':list.length?'Automatic'+' · '+list[0].name:'No launcher found','auto'));
 (list||[]).forEach(function(a){menu.add(new Option(a.name,a.id));});
 if(key&&key!=='auto'&&!(list||[]).some(function(a){return a.id===key;}))menu.add(new Option(key+' · '+'Unavailable',key));
 menu.value=key;
}
var selectors={languageChoice:'language',playerChoice:'prefer_player',truckChoice:'truckGame',mcChoice:'mcLauncher',webChoice:'webSession',homeChoice:'homeMedia'};
Object.keys(selectors).forEach(function(id){
 $(id).onchange=function(){
  if(!draft)return;
  draft[selectors[id]]=this.value;
  if(id==='playerChoice'){draft.webSession='named';draft.homeMedia='preferred';}
  paintPrefs();
 };
});
var appearance={name:'PawDeck',theme:'dark',accentMode:'cover',color:'#8eefca'},draft=null,coverColor=null,appearanceSig='';
function applyColor(){
 var p=draft||appearance,root=document.documentElement.style;
 root.setProperty('--accent',p.accentMode==='fixed'?p.color:coverColor||'#8eefca');
}
function paintPrefs(){
 var p=draft||appearance;
 document.documentElement.setAttribute('data-theme',p.theme);
 document.querySelector('meta[name=theme-color]').setAttribute('content',p.theme==='light'?'#eef1f6':'#101215');
 document.title=$('name').textContent=p.name||'PawDeck';applyColor();
 if(!draft){sourceBadge();return;}
 syncLaunchers(launcherList);
 Object.keys(selectors).forEach(function(id){$(id).value=p[selectors[id]];});
 $('webOptions').hidden=p.prefer_player==='spotify';
 ['chooseTheme','chooseSource','palette','chooseStyle'].forEach(function(group,i){
  var active=[p.theme,p.accentMode,p.accentMode==='fixed'?p.color:'',p.musicStyle][i];
  Array.prototype.forEach.call($(group).children,function(b){b.setAttribute('aria-pressed',String(b.getAttribute('data-choice')===active));});
 });
}
function syncPrefs(p){
 if(!p||JSON.stringify(p)===appearanceSig)return;
 appearanceSig=JSON.stringify(p);
 appearance=Object.assign({},defaults,p);truckSig='';mcSignature='';
 if(!draft){drawProgress();paintPrefs();}
}
['#8eefca','#83c5ff','#b7a3ff','#ff9ec7','#ff968c','#ffbf69','#ffe589','#adf184'].forEach(function(color,i){
 var b=make('button'),label=['Mint','Sky','Lavender','Pink','Coral','Orange','Yellow','Lime'][i];
 b.type='button';b.setAttribute('data-choice',color);b.setAttribute('aria-label',label);
 b.title=label;b.style.backgroundColor=color;
 b.innerHTML=svg('<path d="m5 12 4 4 10-10"/>');$('palette').appendChild(b);
});
['chooseTheme','chooseSource','palette','chooseStyle'].forEach(function(group,i){
 $(group).onclick=function(e){
  var b=e.target.closest('button');
  if(!b||!draft)return;
  draft[['theme','accentMode','color','musicStyle'][i]]=b.getAttribute('data-choice');
  if(i===2)draft.accentMode='fixed';
  paintPrefs();
 };
});
$('logo').onclick=function(){
 hideMenu(false);gamesMenu(false);
 draft=Object.assign({},defaults,appearance);$('personalize').scrollTop=0;
 $('deckName').value=draft.name;$('preferences').hidden=false;paintPrefs();
};
$('deckName').oninput=function(){if(draft){draft.name=this.value.trim();paintPrefs();}};
function cancelPrefs(){
 if(!draft)return;
 draft=null;$('preferences').hidden=true;paintPrefs();$('logo').focus();
}
$('cancelPref').onclick=cancelPrefs;
$('preferences').onclick=function(e){if(e.target===this)cancelPrefs();};
$('personalize').onsubmit=function(e){
 e.preventDefault();
 if(!draft||$('savePref').disabled)return;
 draft.name=$('deckName').value.trim();
 if(!draft.name){toast('Enter a name');return;}
 $('savePref').disabled=true;
 post('/api/appearance',draft).then(function(d){
   draft=null;$('preferences').hidden=true;appearanceSig='';syncPrefs(d);refresh();
   toast('Settings saved');$('logo').focus();
 }).catch(function(e){toast(e.message);}).then(function(){$('savePref').disabled=false;});
};

var picked=null,pickLimit=8,pickSelected=null,pickButtons=[],pickSeen=null;
if(window.IntersectionObserver)pickSeen=new IntersectionObserver(function(list){
 list.forEach(function(e){if(e.isIntersecting){pickSeen.unobserve(e.target);e.target.showIcon();}});
},{root:$('pickList'),rootMargin:'200px'});
function pickIndex(id){
 for(var i=0;i<picked.length;i++)if(picked[i].id===id)return i;
 return -1;
}
function paintPick(){
 var row=$('pickRow'),at=pickIndex(pickSelected);
 row.textContent='';
 picked.forEach(function(app){
  var b=make('button');
  b.appendChild(appIcon(app));b.appendChild(make('span','cut',tileLabel(app)));
  b.setAttribute('aria-pressed',String(app.id===pickSelected));
  b.onclick=function(){pickSelected=pickSelected===app.id?null:app.id;paintPick();};
  row.appendChild(b);
 });
 row.style.setProperty('--count',String(pickLimit));
 $('pickCount').textContent=picked.length+' of '+pickLimit;
 $('pickHint').hidden=at>=0;
 ['pickLeft','pickRight','pickRemove'].forEach(function(id){$(id).hidden=at<0;});
 $('pickLeft').disabled=at===0;$('pickRight').disabled=at===picked.length-1;
 $('pickDone').disabled=!picked.length;
 pickButtons.forEach(function(b){b.setAttribute('aria-pressed',String(pickIndex(b.app.id)>=0));});
}
function togglePick(app){
 var at=pickIndex(app.id);
 if(at>=0)picked.splice(at,1);
 else if(picked.length>=pickLimit){toast('The row holds '+pickLimit+' apps. Remove one first.');return;}
 else picked.push(app);
 if(app.id===pickSelected)pickSelected=null;
 paintPick();
}
function movePick(step){
 var at=pickIndex(pickSelected),to=at+step;
 if(at<0||to<0||to>=picked.length)return;
 picked.splice(to,0,picked.splice(at,1)[0]);paintPick();
}
function filterPick(){
 var words=$('pickSearch').value.toLowerCase().split(/\s+/),count=0;
 pickButtons.forEach(function(b){
  var name=tileLabel(b.app).toLowerCase();
  b.hidden=!words.every(function(w){return name.indexOf(w)>=0;});
  if(!b.hidden)count++;
 });
 $('pickStatus').textContent=count||!pickButtons.length?'':'No app with this name in the Start menu.';
}
function listPick(apps){
 var list=$('pickList');list.textContent='';
 pickButtons=apps.map(function(app){
  var b=make('button'),place=make('i');
  b.app=app;b.appendChild(place);b.appendChild(make('span','cut',tileLabel(app)));
  b.insertAdjacentHTML('beforeend',svg('<path d="m5 12 4 4 10-10"/>'));
  b.showIcon=function(){b.replaceChild(appIcon(app),place);};
  b.onclick=function(){togglePick(app);};
  list.appendChild(b);
  return b;
 });
 pickButtons.forEach(function(b){if(pickSeen)pickSeen.observe(b);else b.showIcon();});
}
function closePick(){$('picker').hidden=true;picked=null;}
$('chooseApps').onclick=function(){
 picked=[];pickSelected=null;pickButtons=[];
 $('pickSearch').value='';$('pickList').textContent='';$('pickStatus').textContent='Reading the Start menu…';
 $('picker').hidden=false;paintPick();$('pickDone').disabled=true;
 deckRequest('/api/apps').then(function(r){if(!r.ok)throw new Error();return r.json();}).then(function(d){
  if(!picked)return;
  pickLimit=d.limit;picked=d.row;listPick(d.apps);paintPick();filterPick();
 }).catch(function(){$('pickStatus').textContent='The PC did not send the list of apps. Try again.';});
};
$('pickClose').innerHTML=ICON.close;
$('pickClose').onclick=$('pickCancel').onclick=closePick;
$('picker').onclick=function(e){if(e.target===this)closePick();};
$('pickLeft').onclick=function(){movePick(-1);};
$('pickRight').onclick=function(){movePick(1);};
$('pickRemove').onclick=function(){togglePick(picked[pickIndex(pickSelected)]);};
$('pickSearch').oninput=filterPick;
$('pickSearch').onkeydown=function(e){if(e.key==='Enter')this.blur();};
function savePick(ids){
 $('pickDone').disabled=$('pickReset').disabled=true;
 post('/api/apps',{apps:ids}).then(function(){
  closePick();toast('Quick launch saved');setTimeout(refresh,300);
  if(JSON.stringify(draft)===JSON.stringify(appearance))cancelPrefs();
 }).catch(function(e){toast(e.message);if(picked)$('pickDone').disabled=!picked.length;}).then(function(){$('pickReset').disabled=false;});
}
$('pickDone').onclick=function(){savePick(picked.map(function(app){return app.id;}));};
$('pickReset').onclick=function(){savePick(null);};

function closePanels(){closePick();cancelPrefs();gamesMenu(false);$('mcDialog').hidden=true;waiting=null;$('library').hidden=true;fit();}
Array.prototype.forEach.call(document.querySelectorAll('.close'),function(b){b.innerHTML=ICON.close;b.onclick=closePanels;});
var deferredPage='',returnFocus=null,previousModal=null;
function modal(){
 var ids=['calibrate','picker','mcDialog','library','preferences'];
 for(var i=0;i<ids.length;i++)if(!$(ids[i]).hidden)return $(ids[i]);
 return null;
}
function focusables(m){
 return Array.prototype.slice.call(m.querySelectorAll('button:not([disabled]),input:not([disabled]),select:not([disabled]),[tabindex="0"]')).filter(function(el){return el.getClientRects().length;});
}
function focusDialog(){
 var m=modal();
 if(m===previousModal)return;
 if(m&&!previousModal)returnFocus=document.activeElement;
 previousModal=m;
 if(m){
  if(!m.contains(document.activeElement)){var first=focusables(m)[0];if(first)first.focus();}
 }else{
  if(returnFocus&&returnFocus.focus)returnFocus.focus();
  returnFocus=null;
  if(deferredPage){var dest=deferredPage;deferredPage='';switchPage(dest);}
 }
}
var observeModal=new MutationObserver(focusDialog);
Array.prototype.forEach.call(document.querySelectorAll('.overlay'),function(m){observeModal.observe(m,{attributes:true,attributeFilter:['hidden']});});
document.addEventListener('keydown',function(e){
 var m=modal();if(!m)return;
 if(e.key==='Escape'){
  if(m.id==='picker')closePick();
  else if(m.id==='calibrate')$('cancelCrop').click();
  else closePanels();
 }
 if(e.key==='Tab'){
  var els=focusables(m),first=els[0],last=els[els.length-1];
  if(!first){e.preventDefault();return;}
  if(!m.contains(document.activeElement)||(e.shiftKey&&document.activeElement===first)||(!e.shiftKey&&document.activeElement===last)){
   e.preventDefault();(e.shiftKey?last:first).focus();
  }
 }
});
var page='home',previousPage='home',returnWindowed=false;
var expand=svg('<path d="M3 9V4h5m8 0h5v5M3 15v5h5m8 0h5v-5"/>');
var shrink=svg('<path d="M3 9h6V3m6 0v6h6M3 15h6v6m6 0v-6h6"/>');
function isFull(){return !!(document.fullscreenElement||document.webkitFullscreenElement||document.webkitIsFullScreen);}
function fullIcon(){
 var active=isFull();
 ['options','musicFull'].forEach(function(id){
  $(id).innerHTML=active?shrink:expand;
  $(id).setAttribute('aria-label',active?'Exit full screen':'Full screen');
  $(id).setAttribute('aria-pressed',String(active));
 });
 if(!active)returnWindowed=false;
 setTimeout(fit,60);
}
function fullscreen(quiet){
 var on=isFull(),el=on?document:document.documentElement;
 var fn=on?(document.exitFullscreen||document.webkitExitFullscreen||document.webkitCancelFullScreen):
 (el.requestFullscreen||el.webkitRequestFullscreen||el.webkitRequestFullScreen);
 function failed(){if(!quiet)toast('Full screen unavailable in this browser');returnWindowed=false;}
 try{
  if(!fn)return failed();
  var req=fn.call(el);
  if(req&&req.catch)req.catch(failed);
 }catch(e){failed();}
}
$('options').onclick=$('musicFull').onclick=function(){fullscreen(false);};
document.addEventListener('fullscreenchange',fullIcon);
document.addEventListener('webkitfullscreenchange',fullIcon);
fullIcon();
function switchPage(to){
 gamesMenu(false);$('mcDialog').hidden=true;
 if(page===to)return;
 if(to==='music'){
  previousPage=page;
  $('backHome').setAttribute('aria-label',page==='truck'?'Back to '+$('truckName').textContent:page==='mine'?'Back to Minecraft':'Back to Home');
 }
 if(to==='music'&&!isFull()){returnWindowed=true;fullscreen(true);}
 if(page==='music'&&returnWindowed&&isFull())fullscreen(true);
 page=to;
 if(page==='mine')showMC(null);
 $('home').className=page;
 $('bigGPS').innerHTML=expand;
 $('bigGPS').setAttribute('aria-label','Enlarge GPS');
 ['goHome','goTruck','goMusic','goMinecraft','goButtons'].forEach(function(k,i){$(k).setAttribute('aria-pressed',String(['home','truck','music','mine','buttons'][i]===to));});
 $('goGames').setAttribute('aria-pressed',String(to==='truck'||to==='mine'));
 closeCrop();syncGPS();
 if(page==='music'&&previousPage==='buttons')$('backHome').setAttribute('aria-label','Back to Buttons');
 if(page==='music'&&(!playingSource||(!playingSource.preferred&&playingSource.app!==playerName())))showSong({status:'closed'});
 drawProgress();fit();refresh();
}
$('goHome').onclick=function(){switchPage('home');};
$('backHome').onclick=function(){switchPage(previousPage);};
$('goTruck').onclick=function(){switchPage('truck');};
$('goMusic').onclick=function(){switchPage('music');};
$('goButtons').onclick=function(){switchPage('buttons');};
$('bigGPS').innerHTML=expand;
$('bigGPS').onclick=function(){
 var big=$('home').classList.toggle('largeMap');
 this.innerHTML=big?shrink:expand;
 this.setAttribute('aria-label',big?'Shrink GPS':'Enlarge GPS');
};
var paths={
 engine:'M12 3v9M7 6a8.3 8.3 0 1 0 10 0',
 light:'M9 5Q2 6 2 12t7 7h3V5zM16 8l6-3m-6 8 6-3m-6 8 6-3',
 hblight:'M9 5Q2 6 2 12t7 7h3V5zM16 7h6m-6 5h6m-6 5h6',
 wipers:'M2 8q10-7 20 0l-4 10Q12 15 6 18zM12 20l5-10',
 flasher4way:'M2 20 12 3l10 17zM12 10v4m0 3v.1',
 navmap:'M3 6l6-3 6 3 6-3v15l-6 3-6-3-6 3zM9 3v15m6-12v15',
 advzoomout:'M16 10a6.5 6.5 0 1 1-13 0 6.5 6.5 0 1 1 13 0Zm-2 5 7 6M7 10h5m-2.5-2.5v5',
 showhud:'M3 5h18v14H3zM7 9h3M7 12h1m6 3h3',
 parkingbrake:'M20 12a8 8 0 1 1-16 0 8 8 0 1 1 16 0ZM10 16V8h2.5a2.5 2.5 0 0 1 0 5H10M2 6q-3 6 0 12M22 6q3 6 0 12',
 gauge:'M4 18a10 10 0 1 1 16 0H4M12 14l5-6M6 11l1 1m5-7v2',
 plus:'M4 12h16M12 4v16',minus:'M4 12h16',
 cruiectrlres:'M4 11a8 8 0 1 1 2 7M4 5v6h6m2-2v4l3 2',
 attach:'M9 14l6-6m-8 3-2 2a4 4 0 0 0 6 6l3-3m-4-8 3-3a4 4 0 0 1 6 6l-2 2',
 activate:'M20 5v10H4m6-6-6 6 6 6',
 diflock:'M3 5h6M15 5h6M4 2v6m16-6v6M9 5l3-3 3 3-3 3zM12 8v4M7 13h10v8H7zM10 13v-2a2 2 0 0 1 4 0v2',
 liftaxle:'M3 13h4v8H3zm14 0h4v8h-4zM7 17h10m-5-4V3m-4 4 4-4 4 4',
 motorbrake:'M6 9h3V7h7v3h3v7h-5l-2 2H7l-2-3V9zM10 4h5M2 11v4m20-5v7',
 lighthorn:'M14 2 4 14h7l-1 8 10-13h-7z',
 beacon:'M3 20h18M6 17l1-6a5.1 5.1 0 0 1 10 0l1 6zM12 1v2m-9 2 2 2m16-2-2 2M2 12h1m18 0h1',
 horn:'M3 9h5l7-5v16l-7-5H3zM19 9q3 3 0 6',
 airhorn:'M2 9h4l6-5v16l-6-5H2zm14 0q3 3 0 6m3-10q6 7 0 14',
 retarderup:'M3 17V7h4a3 3 0 0 1 0 6H3m3 0 5 5m3-6h8m-4-4v8',
 retarderdown:'M3 17V7h4a3 3 0 0 1 0 6H3m3 0 5 5m3-6h8',
 radio:'M3 8h18v12H3zm0 0 15-6M12 12h5m-5 4h2M9 14a1.5 1.5 0 1 1-3 0 1.5 1.5 0 0 1 3 0Z',
 radioprev:'M5 5v14m14 0L8 12l11-7z',radionext:'M19 5v14M5 19l11-7L5 5z',
 display:'M2 4h20v13H2zm10 13v3m-4 0h8M6 8h5m-5 4h11',
 showmirrors:'M3 6q0-2 2-2h4v12H5q-2 0-2-2zM21 6q0-2-2-2h-4v12h4q2 0 2-2zM5 16v4h3m11-4v4h-3',
 advoptions:'M7 4h10v16H4V4h3m1-2h5v4H8zM8 11h5m-5 4h5',
 services:'M21 5a6 6 0 0 1-7 8L6 21a2 2 0 0 1-3-3l8-8a6 6 0 0 1 8-7l-4 4 2 2z',
 adjuster:'M4 7h5m4 0h7M4 17h9m4 0h3M9 5h4v4H9zm4 10h4v4h-4z',
 cam:'M3 7h5l1-3h6l1 3h5v12H3zM16 13a4 4 0 1 1-8 0 4 4 0 0 1 8 0Z',
 menu:'M3 5h18M3 12h18M3 19h18',
 pause:'M7 5v14m10-14v14',
 advmouse:'M4 3l16 9-7 1 4 7-3 1-4-7-5 5z',
 gar_man:'M2 9l10-6 10 6v12h-4V11H6v10H2zM9 15h6m-6 4h6',
 screenshot:'M2 4h20v16H2zM2 17l6-6 5 5 4-4 5 4m-6-8h.1',
 cam1:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM3.2 11Q12 8.5 20.8 11M3.3 13Q10 13.5 10 20.6M20.7 13Q14 13.5 14 20.6M13.5 12.5a1.5 1.5 0 1 1-3 0 1.5 1.5 0 1 1 3 0Z',
 cam2:'M6.5 3.5h11v12h-11zM12 4v8.5m-5.5 0h11M8 16v1.5m8-1.5v1.5M4.5 13 1.8 21m17.7-8 2.7 8M12 18v3',
 cam3:'M7.5 6q0-3 2-3h5q2 0 2 3v15h-9zM8 8h8M8 11h8M4 3v3m0 4v4m0 4v3M20 3v3m0 4v4m0 4v3',
 cam4:'M5 21v-7l1.5-4h11l1.5 4v7M5 17h14M3 14v3m18-3v3M9 10V7h6v3m-7-6q4-3 8 0M11 20h2',
 cam5:'M11 21V4h6l4 7v10M11 13h10M15 16h1M5 6h3v7H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2Zm3 4h3m-4 6-4 4m0-4v4h4',
 cam6:'M3 14V8l2-4h14l2 4v6M4 9h16M6 12h2m8 0h2M2 15h20v4H2zm3 4v2m14-2v2m-9-4h4',
 cam7:'M16 12a6 9 0 1 1-12 0 6 9 0 1 1 12 0Zm-3.5 0a2.5 4 0 1 1-5 0 2.5 4 0 1 1 5 0ZM10 3h4a6 9 0 0 1 0 18h-4m5.4-14h3m-2.2 5h3.5m-4.3 5h3',
 cam8:'M2 7h3m-4 4h4m-3 4h2M8 15H7V5h8v10h-3M15 8h4l3 4v3h-1m-4 0h-2M12 16a2 2 0 1 1-4 0 2 2 0 1 1 4 0Zm9 0a2 2 0 1 1-4 0 2 2 0 1 1 4 0ZM3 20h18',
 camcycle:'M3 11a9 9 0 0 1 16-5l2 3m0-5v5h-5m5 4a9 9 0 0 1-16 5l-2-3m0 5v-5h5m7-2a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z'
};
var fixedKeys=[['engine','Engine'],['light','Lights'],['hblight','High beams'],['wipers','Wipers'],['flasher4way','Hazards']];
var mapKeys=[['navmap','Map'],['advzoomout','Zoom'],['showhud','HUD']];
var keyGroups={
 Driving:[['parkingbrake','Parking brake'],['diflock','Diff lock'],['liftaxle','Lift axle'],['cruiectrldec','Cruise −','minus'],['cruiectrl','Cruise','gauge'],['cruiectrlinc','Cruise +','plus'],['attach','Trailer'],['cruiectrlres','Resume'],['activate','Interact']],
 Truck:[['horn','Horn'],['lighthorn','Flash lights'],['airhorn','Air horn'],['retarderdown','Retarder −'],['motorbrake','Engine brake'],['retarderup','Retarder +']],
 Cab:[['display','Dashboard'],['showmirrors','Mirrors'],['beacon','Beacon'],['radioprev','Previous'],['radio','Radio'],['radionext','Next'],['adjuster','Adjustments'],['advoptions','Trip'],['services','Service']],
 Views:[['cam1','Cab'],['cam2','Chase'],['cam3','Top down'],['cam4','Roof'],['cam5','Window'],['cam6','Bumper'],['cam7','Wheel'],['cam8','Drive-by'],['camcycle','Cycle view']],
 Extra:[['menu','Menu'],['pause','Pause'],['advmouse','Cursor'],['gar_man','Garage'],['photo_mode','Photo','cam'],['screenshot','Screenshot']]
};

function gamesMenu(open){
 $('gameMenu').hidden=!open;
 $('goGames').setAttribute('aria-expanded',String(open));
}
$('goGames').onclick=function(){gamesMenu($('gameMenu').hidden);};
$('goMinecraft').onclick=function(){switchPage('mine');};
document.addEventListener('click',function(e){if(!$('gameSwitcher').contains(e.target))gamesMenu(false);});
document.addEventListener('keydown',function(e){if(e.key==='Escape')gamesMenu(false);});
var mcPaths={
 easy:'M12 3 3 8l9 5 9-5zM3 8v9l9 5v-9m4 5 2 2 4-6',
 pick:'M3 3l8 3-3 2 12 12M5 5q9-4 16 6l-7-1-4-4M7 9l-3 6m-2-2 2 3 3-2',
 prev:'M5 7h14M5 3h14m-7 7v11m-5-5 5 5 5-5',
 next:'M5 17h14M5 21h14m-7-7V3M7 8l5-5 5 5',
 here:'M3 12h4m10 0h4m-9-9v4m0 10v4m7-9a7 7 0 1 1-14 0 7 7 0 1 1 14 0ZM12 12h.1',
 left:'M10 4 3 8l7 4 7-4zM3 12l7 4m-7 0 7 4m10-7-5 4 5 4',
 right:'M14 4 7 8l7 4 7-4zM21 12l-7 4m7 0-7 4M4 13l5 4-5 4',
 folder:'M2 7V5h7l3 3h9v12H2zM2 11h20l-3 9',
 cube:'M12 2 3 7v10l9 5 9-5V7zM3 7l9 5 9-5M12 12v10',
 position:'M4 8V4h4m8 0h4v4m0 8v4h-4M8 20H4v-4M7 10l5-3 5 3v5l-5 3-5-3zM7 10l5 3 5-3M12 13v5',
 list:'M4 6h2m4 0h10M4 12h2m4 0h10M4 18h2m4 0h10',
 verify:'M18 10a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0ZM16 16l5 5M7 10l2 2 5-5',
 select:'M8 4h3m5 0h4v4m0 5v3M4 9v3m0 4v4h4m5 0h2M2 2h5v5H2zm15 15h5v5h-5z',
 area:'M4 3h16v16H4zm0 5h16M9 8v11m4-7h4m-4 3h2',
 eye:'M2 12q10-15 20 0-10 15-20 0Zm13 0a3 3 0 1 1-6 0 3 3 0 1 1 6 0Z',
 overlay:'M12 3 2 8l10 5 10-5zM2 12l10 5 10-5M2 16l10 5 10-5',
 trans:'M4 4h11v11H4zM9 9h11v11H9zM10 13l3-3',
 tool:'M4 20 19 5l-2-2L2 18zM6 3v5M3 5h6m8 10v6m-3-3h6',
 shield:'M12 2 4 5v7q0 6 8 10 8-4 8-10V5zM9 12l2 2 5-5',
 info:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM12 11v6m0-10v.2',
 boxes:'M3 4h12v4M3 4v12h4M8 9h13v12H8zM12 9v12m5-12v12M8 15h13'
};
var mainMC=[['easyPlaceToggle','Easy Place','easy'],['pickBlockToggle','Auto Pick','pick']];
var layersMC=[['layerPrevious','Previous layer','prev'],['layerNext','Next layer','next']];
var modesMC=[['layerModePrevious','Mode −','left'],['layerSetHere','Layer here','here'],['layerModeNext','Mode +','right']];
var schemeMC=[
 ['openGuiMainMenu','Menu','menu'],['openGuiLoadedSchematics','Loaded files','folder'],['openGuiSchematicPlacements','Placements','cube'],
 ['openGuiPlacementSettings','Position','position'],['openGuiMaterialList','Materials','list'],['openGuiSchematicVerifier','Verifier','verify'],
 ['openGuiSelectionManager','Selections','select'],['openGuiAreaSettings','Area','area'],['openGuiSettings','Settings','adjuster']
];
var visualMC=[
 ['toggleAllRendering','All rendering','eye'],['toggleSchematicRendering','Schematic','cube'],['toggleOverlayRendering','Overlay','overlay'],
 ['toggleTranslucentRendering','Translucency','trans'],['togglePlacementBoxesRendering','Placement boxes','boxes'],['toggleAreaSelectionBoxesRendering','Selection boxes','select'],
 ['toolEnabledToggle','Tool','tool'],['togglePlacementRestriction','Restrictions','shield'],['toggleInfoOverlayRendering','Block info','info']
];
var mcLabels={pickBlockLast:'Pick before placing'},mcData=null,mcSignature='';
mainMC.concat(layersMC,modesMC,schemeMC,visualMC).forEach(function(a){mcLabels[a[0]]=a[1];});
function keyLabel(combo){
 return (combo||'').replace(/MOUSE_MIDDLE/g,'Mouse 3').replace(/MOUSE_RIGHT/g,'Mouse 2').replace(/PAGE_DOWN/g,'PgDn').replace(/PAGE_UP/g,'PgUp').replace(/KP_MINUS/g,'Num −').replace(/KP_MULTIPLY/g,'Num ×').replace(/_/g,' ').replace(/,/g,' + ');
}
function fillMC(id,items){
 var box=$(id);box.textContent='';
 items.forEach(function(a){
  var b=make('button','mcKey');
  b.innerHTML=svg('<path d="'+(mcPaths[a[2]]||paths[a[2]])+'"/>');
  b.setAttribute('data-mc',a[0]);
  b.appendChild(make('span','',a[1]));b.appendChild(make('small'));
  b.disabled=true;
  b.onclick=function(){
   if(page!=='mine'||!mcData||!mcData.ready||!mcData.keys[a[0]])return;
   b.classList.add('hit');setTimeout(function(){b.classList.remove('hit');},175);
   act('litematica',a[0]);
  };
  box.appendChild(b);
 });
}
function mcTab(visual){
 $('mcSchemes').setAttribute('aria-pressed',String(!visual));
 $('mcVisual').setAttribute('aria-pressed',String(visual));
 fillMC('mcGrid',visual?visualMC:schemeMC);mcSignature='';showMC(mcData);
}
function showMC(d){
 var sig=JSON.stringify(d);
 if(sig===mcSignature)return;
 mcSignature=sig;mcData=d;
 var ready=!!(d&&d.focus&&d.ready);
 var launcher=currentLauncher();
 $('openLauncher').hidden=!launcher||!!(d&&d.running);
 $('launcherName').textContent=launcher?launcher.name:'';
 $('mcStatus').classList.toggle('ready',ready);
 $('mcStatus').textContent=ready?(d.name+(!d.indicators?' · Indicators offline':!d.auto?' · Set up Auto Pick':' · Indicators live')):
  d&&d.focus?(d.error||d.name+' · Litematica and MaLiLib required'):d&&d.running?'Focus Minecraft on the PC':'Waiting for Minecraft to be in focus';
 Array.prototype.forEach.call(document.querySelectorAll('.mcKey'),function(b){
  var id=b.getAttribute('data-mc'),key=ready&&d.keys[id],missing=ready&&(!key||(id==='pickBlockToggle'&&!d.auto));
  b.disabled=!key;b.classList.toggle('missing',missing);
  if(id==='easyPlaceToggle'||id==='pickBlockToggle'){
    var signal=d&&d.indicators&&d.indicators[id==='easyPlaceToggle'?'easy':'pick'];
    var known=typeof signal==='boolean';
    b.classList.toggle('observed',known);b.classList.toggle('enabled',known&&signal);
    if(known)b.setAttribute('aria-pressed',String(signal));else b.removeAttribute('aria-pressed');
  }
  b.querySelector('small').textContent=missing?(key?'Pick Block only':'Set up key'):keyLabel(key);
 });
}
$('openLauncher').onclick=function(){
 if(this.disabled)return;
 this.disabled=true;act('open_launcher');setTimeout(function(){$('openLauncher').disabled=false;},4000);
};
$('mcSchemes').onclick=function(){mcTab(false);};
$('mcVisual').onclick=function(){mcTab(true);};
fillMC('mcDirect',mainMC);fillMC('layerNav',layersMC);fillMC('modeNav',modesMC);mcTab(false);
$('mcSetup').onclick=function(){
 var list=$('mcInstances');
 $('mcDialog').hidden=false;
 list.textContent='';$('setupInfo').textContent='Looking for game folders…';
 post('/api/litematica',{}).then(function(d){
  $('setupInfo').textContent=d.instances.length?'Install Litematica and MaLiLib, then close Minecraft to add indicators and missing shortcuts. Your existing bindings stay in place.':'No game folders found. Add your Minecraft Java folder in app/minecraft-folders.json.';
  d.instances.forEach(function(row){
   var box=make('div','mcProfile'),keys=Object.keys(row.changes||{});
   box.appendChild(make('b','',row.name));list.appendChild(box);
   if(row.canBridge&&!row.busy){
    var bridge=make('button','btn bridge','Install Easy Place and Auto Pick indicators');
    box.appendChild(make('p','','Adds pawdeck.jar to this Fabric installation’s mods folder.'));
    box.appendChild(bridge);
    bridge.onclick=function(){
      bridge.disabled=true;
      post('/api/litematica',{apply:row.id,installBridge:true}).then(function(){
        bridge.textContent='Indicators installed';toast('Launch Minecraft to activate the indicators');
      }).catch(function(e){bridge.disabled=false;toast(e.message);});
    };
   }else if(row.bridge)box.appendChild(make('p','','Indicators installed'));
   if(row.missing.length||row.error||row.busy||!keys.length){
    box.appendChild(make('p','',row.error||(row.missing.length?'Missing · '+row.missing.map(function(m){return m==='litematica'?'Litematica':'MaLiLib';}).join(' and '):row.busy?'Close Minecraft before setting up keys.':'Keys already set up.')));return;
   }
   var details=make('details');details.appendChild(make('summary','',keys.length+' new shortcuts'));
   keys.forEach(function(k){details.appendChild(make('div','',(mcLabels[k]||k)+' · '+keyLabel(row.changes[k])));});
   box.appendChild(details);
   var btn=make('button','btn','Add shortcuts to '+row.name);box.appendChild(btn);
   btn.onclick=function(){
    btn.disabled=true;
    post('/api/litematica',{apply:row.id,preview:row.changes}).then(function(data){
      $('mcDialog').hidden=true;toast('Shortcuts added · '+data.count);refresh();
    }).catch(function(e){btn.disabled=false;toast(e.message);});
   };
  });
 }).catch(function(e){$('setupInfo').textContent=e.message;});
};
function truckIndicators(bits){
 var flags={engine:8,wipers:16,parkingbrake:32,beacon:64,flasher4way:128};
 Object.keys(flags).forEach(function(id){
  var b=document.querySelector('[data-truck="'+id+'"]'),flag=flags[id];
  if(!b)return;
  var known=(bits&(flag<<8))!==0,active=known&&(bits&flag)!==0;
  b.classList.toggle('isOn',active);
  if(known)b.setAttribute('aria-pressed',String(active));else b.removeAttribute('aria-pressed');
 });
}


var inGame=false;
function keyGrid(box,rows){
 box.classList.toggle('six',rows.length===6);
 box.classList.toggle('cameras',rows===keyGroups.Views);
 box.textContent='';
 rows.forEach(function(a){
  var b=make('button','truckKey');
  b.innerHTML=svg('<path d="'+paths[a[2]||a[0]]+'"/>');
  b.appendChild(make('span','',a[1]));
  if(a[0]==='light'||a[0]==='hblight'){
   b.id=a[0]==='light'?'lightKey':'highKey';
   var dots=make('div','lamps');
   dots.setAttribute('aria-hidden','true');
   dots.innerHTML=a[0]==='light'?'<i></i><i></i><i></i>':'<i></i>';
   b.appendChild(dots);
  }
  b.disabled=!inGame;
  b.setAttribute('data-truck',a[0]);
  b.onclick=function(){
   if(!inGame||page!=='truck')return;
   b.classList.add('hit');setTimeout(function(){b.classList.remove('hit');},175);
   act('truck',a[0]);
  };
  box.appendChild(b);
 });
 truckIndicators(lastLights||0);
}
keyGrid($('quickKeys'),fixedKeys);keyGrid($('mapKeys'),mapKeys);
Object.keys(keyGroups).forEach(function(name){
 var labels={Driving:'Driving',Truck:'Truck',Cab:'Cab',Views:'Views'};
 var b=make('button','',labels[name]||name);
 $('groups').appendChild(b);
 b.onclick=function(){
  Array.prototype.forEach.call($('groups').children,function(el){el.setAttribute('aria-pressed',String(el===b));});
  keyGrid($('truckKeys'),keyGroups[name]);
 };
});
$('groups').firstChild.click();

var initialBox=[.708,.626,.287,.367],gpsBox=initialBox,gpsTick=0,gpsBusy=false,gpsVersion=0,firstCorner=null;
var TRUCKS={ets2:['ETS2','Euro Truck Simulator 2'],ats:['ATS','American Truck Simulator']},truckGame='ets2',truckSig='';
function readCrop(game){
 return access.regions&&access.regions[game];
}
function showTrucks(game){
 var sig=game.game+' '+game.installed.join()+' '+appearance.truckGame;
 if(sig===truckSig)return;
 truckSig=sig;
 var choices=appearance.truckGame==='auto'?game.installed:[appearance.truckGame];
 var list=game.game?[game.game]:choices,box=$('startGame');
 truckGame=list[0];
 gpsBox=readCrop(truckGame)||initialBox;
 $('truckName').textContent=list.map(function(key){return TRUCKS[key][0];}).join(' and ');
 $('truckTitle').textContent=list.length>1?'Truck Simulator':TRUCKS[truckGame][1];
 box.textContent='';
 choices.forEach(function(key){
  var b=make('button','btn'),icon=make('img');
  icon.alt='';icon.src='/icons/Steam.png';
  b.appendChild(icon);b.appendChild(document.createTextNode('Start '+TRUCKS[key][0]));
  b.onclick=function(){b.disabled=true;act('truck','start_'+key);setTimeout(function(){b.disabled=false;},8000);};
  box.appendChild(b);
 });
 syncGPS();
}
var lastLights=-1,gameRunning=false;
function lampState(bits){
 if(bits===lastLights)return;
 lastLights=bits;
 truckIndicators(bits);
 var level=(bits&0x300)!==0x300?-1:(bits&2)?2:(bits&1)?1:0;
 var high=(bits&0x400)?(bits&4?1:0):-1;
 var lamp=$('lightKey'),beam=$('highKey');
 var label=['Off','Parking','Low beams'][level]||'Lights';
 lamp.querySelector('span').textContent=label;
 lamp.setAttribute('data-level',String(level));
 lamp.setAttribute('aria-label',level<0?'Lights · Waiting for telemetry':'Lights · '+label);
 beam.setAttribute('data-beam',String(high));
 beam.setAttribute('aria-label','High beams · '+(high<0?'Waiting for telemetry':high?'On':'Off'));
 if(high<0)beam.removeAttribute('aria-pressed');
 else beam.setAttribute('aria-pressed',String(high===1));
}
lampState(0);
var mineRunning=false;
function updateGame(game,mc){
 var hadTruck=gameRunning,hadMine=mineRunning;
 if(game){
  gameRunning=!!game.running;
  showTrucks(game);
  lampState(gameRunning?game.lights:0);
  setGame(gameRunning&&game.focus);
 }
 if(mc)mineRunning=!!mc.running;
 var destination='';
 if(gameRunning&&!hadTruck)destination='truck';
 if(mineRunning&&!hadMine&&(!destination||mc.focus))destination='mine';
 if(!destination&&((hadTruck&&!gameRunning)||(hadMine&&!mineRunning))){
  destination=gameRunning?'truck':mineRunning?'mine':'home';
 }
 if(!destination)return;
 if(modal()||draft||picked){deferredPage=destination;return;}
 hideMenu(false);closePanels();closeCrop();
 if(page===destination)syncGPS();
 else switchPage(destination);
}

function setGame(active){
 if(active===inGame)return;
 inGame=active;
 Array.prototype.forEach.call(document.querySelectorAll('.truckKey,#crop'),function(b){b.disabled=!inGame;});
 if(!active)closeCrop();
 syncGPS();
}
function gpsRequest(data){
 return deckRequest('/api/gps',{method:'POST',headers:{'X-Deck':'1','Content-Type':'application/json'},body:JSON.stringify(data)}).then(function(r){
  if(!r.ok)return r.json().then(function(d){throw new Error(d.error);});
  var signals=r.headers.get('X-Deck-Lights');
  if(signals!==null&&gameRunning&&inGame)lampState(Number(signals));
  return r.blob();
 });
}
function clearImage(img){
 if(img.src)URL.revokeObjectURL(img.src);
 img.removeAttribute('src');
}
function replaceImage(img,blob){
 var old=img.src;
 img.src=URL.createObjectURL(blob);
 if(old)URL.revokeObjectURL(old);
}
function streaming(){return access.role!=='view'&&page==='truck'&&inGame&&$('calibrate').hidden&&!document.hidden;}
function gpsMessage(title,hint){
 $('navMessage').textContent=title;
 $('navHint').textContent=hint;
 $('startGame').hidden=gameRunning;
 $('standby').hidden=false;
 $('gps').hidden=true;
}
function syncGPS(){
 clearTimeout(gpsTick);gpsVersion++;
 clearImage($('gps'));
 if(!streaming()){
  if(gameRunning)gpsMessage('GPS paused','Bring '+TRUCKS[truckGame][0]+' to the front to resume.');
  else gpsMessage($('truckTitle').textContent,'The GPS starts when the game is in focus.');
  return;
 }
 gpsMessage('Connecting to GPS…','Keep the in-game GPS visible.');
 nextGPS();
}
function nextGPS(){
 if(!streaming())return;
 if(gpsBusy){gpsTick=setTimeout(nextGPS,100);return;}
 var version=gpsVersion,delay=225;
 gpsBusy=true;
 gpsRequest({region:gpsBox}).then(function(blob){
  if(version!==gpsVersion||!streaming())return;
  replaceImage($('gps'),blob);
  $('standby').hidden=true;$('gps').hidden=false;
 }).catch(function(e){
  if(version===gpsVersion)gpsMessage('GPS paused',e.message||'Retrying shortly');
  delay=1800;
 }).then(function(){
  gpsBusy=false;
  if(version===gpsVersion&&streaming())gpsTick=setTimeout(nextGPS,delay);
 });
}
document.addEventListener('visibilitychange',function(){
 if(document.hidden)closeCrop();
 syncGPS();
});
function closeCrop(){
 $('calibrate').hidden=true;
 firstCorner=null;
 clearImage($('preview'));
}
$('cancelCrop').onclick=function(){closeCrop();syncGPS();};
function saveCrop(rect){
 post('/api/crop',{game:truckGame,region:rect}).then(function(){
  gpsBox=rect;closeCrop();syncGPS();toast('GPS crop saved');
 }).catch(function(e){toast(e.message);});
}
$('resetCrop').onclick=function(){saveCrop(initialBox);};
function boxStyle(el,x,y,w,h){
 el.style.left=x*100+'%';el.style.top=y*100+'%';
 if(w){el.style.width=w*100+'%';el.style.height=h*100+'%';}
 el.hidden=false;
}
$('crop').onclick=function(){
 if(!inGame||page!=='truck')return;
 $('calibrate').hidden=false;
 $('cropInfo').textContent='Loading the game window…';
 $('corner').hidden=$('region').hidden=true;
 syncGPS();
 var version=gpsVersion;
 gpsRequest({preview:true}).then(function(blob){
  if(version!==gpsVersion||$('calibrate').hidden)return;
  replaceImage($('preview'),blob);
  boxStyle($('region'),gpsBox[0],gpsBox[1],gpsBox[2],gpsBox[3]);
  $('cropInfo').textContent='Tap the top left corner of the GPS';
 }).catch(function(e){if(version===gpsVersion){closeCrop();syncGPS();toast(e.message);}});
};
$('preview').onclick=function(e){
 var r=this.getBoundingClientRect(),x=(e.clientX-r.left)/r.width,y=(e.clientY-r.top)/r.height;
 if(!firstCorner){
  firstCorner=[x,y];$('region').hidden=true;boxStyle($('corner'),x,y);
  $('cropInfo').textContent='Now tap the bottom right corner';
 }else{
  var w=x-firstCorner[0],h=y-firstCorner[1];
  if(w<.04||h<.04||w*h>.5){
   firstCorner=null;$('corner').hidden=true;
   $('cropInfo').textContent='Try again from the top left corner of the GPS';return;
  }
  saveCrop([firstCorner[0],firstCorner[1],w,h]);
 }
};
document.addEventListener('keydown',function(e){if(e.key==='Escape'&&!$('calibrate').hidden)$('cancelCrop').click();});


var menuOwner=null,menuAnchor=null;
function hideMenu(returnFocus){
  $('appShade').hidden=true;
  if(menuAnchor){
    menuAnchor.setAttribute('aria-expanded','false');
    if(returnFocus)menuAnchor.focus();
  }
  menuOwner=menuAnchor=null;
}
function openMenu(anchor,app,keyboard){
  if(menuAnchor===anchor)return;
  hideMenu(false);
  shadePressed=false;menuOwner=app.id;menuAnchor=anchor;
  anchor.setAttribute('aria-expanded','true');
  $('appName').textContent=tileLabel(app);
  $('appShade').hidden=false;
  var box=anchor.getBoundingClientRect(),menu=$('appMenu'),mid=box.left+box.width/2;
  var left=Math.max(9,Math.min(innerWidth-menu.offsetWidth-9,mid-menu.offsetWidth/2));
  menu.style.left=left+'px';
  menu.style.top=Math.min(innerHeight-menu.offsetHeight-8,box.bottom+11)+'px';
  menu.style.setProperty('--arrow',(mid-left-6)+'px');
  if(keyboard)$('appMin').focus();
}
function attachMenu(anchor,app){
  var timer=0,x=0,y=0,held=false,release=0;
  anchor.setAttribute('aria-haspopup','dialog');
  anchor.setAttribute('aria-expanded','false');
  anchor.title=tileLabel(app)+' · Hold for more actions';
  function stop(){
    clearTimeout(timer);timer=0;
    anchor.classList.remove('holding');
    if(held){
      clearTimeout(release);
      release=setTimeout(function(){anchor.blockClick=false;},650);
    }
  }
  function show(){
    held=true;anchor.blockClick=true;
    stop();openMenu(anchor,app,false);
  }
  function begin(e){
    if((e.button!=null&&e.button!==0)||e.isPrimary===false||menuOwner)return;
    if(e.touches&&e.touches.length!==1){stop();return;}
    stop();held=false;anchor.blockClick=false;clearTimeout(release);
    var point=e.touches?e.touches[0]:e;
    x=point.clientX;y=point.clientY;anchor.classList.add('holding');
    timer=setTimeout(show,550);
  }
  function move(e){
    if(!timer)return;
    var point=e.touches?e.touches[0]:e;
    if(!point||Math.abs(point.clientX-x)>12||Math.abs(point.clientY-y)>12){
      held=true;anchor.blockClick=true;stop();
    }
  }
  function end(e){
    if(held&&e.cancelable)e.preventDefault();
    stop();
  }
  if(window.PointerEvent){
    anchor.addEventListener('pointerdown',begin);
    anchor.addEventListener('pointermove',move);
    anchor.addEventListener('pointercancel',stop);
    anchor.addEventListener('pointerleave',stop);
    anchor.addEventListener('pointerup',end);
    // Chromium can retarget a synthesized tap to the backdrop after the hold.
    anchor.addEventListener('touchend',end,{passive:false});
  }else{
    anchor.addEventListener('touchstart',begin);
    anchor.addEventListener('touchmove',move);
    anchor.addEventListener('touchcancel',stop);
    anchor.addEventListener('touchend',end);
    anchor.addEventListener('mousedown',begin);
    anchor.addEventListener('mouseleave',stop);
    anchor.addEventListener('mouseup',end);
  }
  anchor.oncontextmenu=function(e){e.preventDefault();show();};
  anchor.onkeydown=function(e){
    if(e.key==='ContextMenu'||(e.key==='F10'&&e.shiftKey)){
      e.preventDefault();openMenu(anchor,app,true);
    }
  };
  window.addEventListener('blur',stop);
}
var shadePressed=false;
function shadeStart(e){shadePressed=e.target===$('appShade');}
$('appShade').addEventListener(window.PointerEvent?'pointerdown':'mousedown',shadeStart);
$('appShade').addEventListener('touchstart',shadeStart);
$('appShade').onclick=function(e){if(e.target===this&&shadePressed)hideMenu(false);shadePressed=false;};
$('appShade').oncontextmenu=function(e){e.preventDefault();};
function chooseWindowAction(action){
  var app=menuOwner;
  hideMenu(false);
  if(app)act(action,app);
}
$('appMin').onclick=function(){chooseWindowAction('minimize_app');};
$('appClose').onclick=function(){chooseWindowAction('close_app');};
document.addEventListener('keydown',function(e){
  if(!menuOwner)return;
  if(e.key==='Escape'){hideMenu(true);return;}
  if(e.key==='Tab'||e.key==='ArrowDown'||e.key==='ArrowUp'){
    e.preventDefault();
    (document.activeElement===$('appMin')?$('appClose'):$('appMin')).focus();
  }
});
window.addEventListener('resize',function(){hideMenu(false);});

function appIcon(app){
 var icon=make('img','appicon');
 icon.alt='';icon.src=app.icon;
 icon.onerror=function(){this.onerror=null;this.className='appicon none';this.src='/icons/PawDeck.png';};
 return icon;
}
var appsSig='',voiceSig='',appButtons={};
function showContext(c){
 if(!c)return;
 if(appsSig!==JSON.stringify(c.apps)){
  appsSig=JSON.stringify(c.apps);$('apps').textContent='';appButtons={};
  $('apps').style.setProperty('--count',String(c.apps.length));
  c.apps.forEach(function(a){
   var b=make('button');
   b.appendChild(appIcon(a));
   b.appendChild(make('span','cut',tileLabel(a)));
   attachMenu(b,a);
   b.onclick=function(e){
    if(b.blockClick||!$('appShade').hidden){e.preventDefault();return;}
    if(b.getAttribute('aria-busy')==='true')return;
    b.setAttribute('aria-busy','true');
    act('launch',a.id).then(function(){b.removeAttribute('aria-busy');});
   };
   $('apps').appendChild(b);appButtons[a.id]=b;
  });
 }
 c.apps.forEach(function(a){appButtons[a.id].classList.toggle('active',c.app===a.id);});
 var sig=JSON.stringify([c.discord,c.voice]);
 if(voiceSig===sig)return;
 voiceSig=sig;
 var v=c.voice||{};
 $('dcStatus').textContent=c.discord?'Active':'Inactive';
 $('dcStatus').classList.toggle('off',!c.discord);
 ['mute','deaf'].forEach(function(key,i){
  var b=$('dc_'+key),label=i?'Audio':'Microphone';
  var off=!c.discord||v[key]===true, known=!c.discord||typeof v[key]==='boolean';
  var status=known?(off?'Inactive':'Active'):'…';
  b.innerHTML=i?(off?ICON.deaf:ICON.phones):(off?ICON.micoff:ICON.mic);
  b.appendChild(make('span','',status));
  b.classList.toggle('off',off);b.disabled=!c.discord||!known;
  b.setAttribute('aria-label',label+' Discord, '+status);
  b.setAttribute('title',label+' Discord');
  b.setAttribute('aria-pressed',String(!off&&known));
 });
}
var setVol=slider($('vol'),$('volnum'),function(v){act('volume',v);}), mixSig='',mixControls=Object.create(null);
function outputMenu(show){
 $('outputMenu').hidden=!show;
 $('output').setAttribute('aria-expanded',String(show));
}
$('output').onclick=function(){
 if(!$('outputMenu').hidden)return outputMenu(false);
 deckRequest('/api/outputs').then(function(r){if(!r.ok)throw new Error();return r.json();}).then(function(d){
  var menu=$('outputMenu');menu.textContent='';
  d.outputs.forEach(function(item){
   var b=make('button');
   b.setAttribute('role','option');b.setAttribute('aria-selected',String(item.on));
   b.appendChild(make('span','cut',item.name));
   b.insertAdjacentHTML('beforeend',svg('<path d="m5 12 4 4 10-10"/>'));
   b.onclick=function(){outputMenu(false);if(!item.on)act('output',item.id);};
   menu.appendChild(b);
  });
  if(d.outputs.length)outputMenu(true);else toast('No audio output found');
 }).catch(function(){toast('The PC did not send its audio outputs');});
};
document.addEventListener('click',function(e){if(!e.target.closest('#mixHead'))outputMenu(false);});
document.addEventListener('keydown',function(e){if(e.key==='Escape')outputMenu(false);});
function showAudio(v,mix){
 $('master').hidden=!v;
 $('output').hidden=!v||!v.output;
 if($('output').hidden)outputMenu(false);
 if(v){
  $('outputName').textContent=v.output||'';
  setVol(v.level);
  $('master').classList.toggle('off',v.muted);
  $('mute').innerHTML=v.muted?ICON.mute:ICON.sound;
   $('mute').setAttribute('aria-label',v.muted?'Unmute Windows':'Mute Windows');
   $('mute').setAttribute('aria-pressed',String(v.muted));
 }
 var sig=JSON.stringify(mix.map(function(a){return [a.id,a.icon];}));
 if(sig!==mixSig){
  mixSig=sig;var list=$('mixlist');
  list.textContent='';mixControls=Object.create(null);
  $('count').textContent=mix.length+(mix.length===1?' app':' apps');$('empty').hidden=!!mix.length;list.hidden=!mix.length;
  mix.forEach(function(item){
   var row=make('div','mix'),btn=make('button'),input=make('input'),out=make('output');
   btn.onclick=function(){act('app_mute',item.id);};
   btn.setAttribute('aria-label','Mute '+item.name);
   if(item.icon){
    var appImage=make('img');appImage.alt='';
    appImage.onerror=function(){btn.textContent=item.name.charAt(0);};
    appImage.src=item.icon;btn.appendChild(appImage);
   }else btn.textContent=item.name.charAt(0);
   input.type='range';input.min=0;input.max=100;input.setAttribute('aria-label','Volume '+item.name);
   row.appendChild(btn);row.appendChild(make('span','cut',item.name));row.appendChild(out);row.appendChild(input);
   list.appendChild(row);
   mixControls[item.id]={set:slider(input,out,function(x){act('app_volume',{app:item.id,level:x});}),row:row,btn:btn};
  });
 }
 mix.forEach(function(a){
  var ctl=mixControls[a.id];ctl.set(a.level);
  if(a.muted!==ctl.muted){
   ctl.muted=a.muted;ctl.row.classList.toggle('off',a.muted);
   ctl.btn.setAttribute('aria-pressed',String(a.muted));
   ctl.btn.setAttribute('aria-label',(a.muted?'Unmute ':'Mute ')+a.name);
  }
 });
}
var statSig='',statMap={},samples={};
function stats(data){
 if(!data.length)return;
 var sig=data.map(function(a){return a.id;}).join();
 if(sig!==statSig){
  statSig=sig;$('stats').textContent='';
  data.forEach(function(a){
   var box=make('div','stat'),head=make('header','flex spread',a.label),extra=make('span'),big=make('div','cut'),value=make('strong'),note=make('small');
   head.appendChild(extra);big.appendChild(value);big.appendChild(note);
   box.appendChild(head);box.appendChild(big);
   var tile=statMap[a.id]={box:box,value:value,note:note,extra:extra};
   if(a.id==='cpu'||a.id==='gpu'||a.id==='net'){
    box.insertAdjacentHTML('beforeend','<svg viewBox="0 0 120 22" preserveAspectRatio="none"><path vector-effect="non-scaling-stroke"/></svg>');
    tile.path=box.querySelector('path');
   }else{
    var bar=make('div','bar');tile.fill=make('div');bar.appendChild(tile.fill);box.appendChild(bar);
   }
   $('stats').appendChild(box);
  });
 }
 data.forEach(function(a){
  var t=statMap[a.id];t.box.classList.toggle('hot',!!a.hot);
  t.value.textContent=a.value;t.note.textContent=a.note?' '+a.note:'';
  t.extra.textContent=a.temp?a.temp+'°':a.up!==undefined?'↑ '+String(a.up):'';
  if(t.fill)t.fill.style.transform='scaleX('+a.pct/100+')';
  if(t.path){
   var h=samples[a.id]=(samples[a.id]||[]).concat(a.id==='net'?Number(a.value):a.pct||0).slice(-61);
   var high=Math.max.apply(null,h.concat(a.id==='net'?1:100));
   t.path.setAttribute('d','M0 21 '+h.map(function(v,j){return 'L'+(120-2*(h.length-1-j))+' '+(21-v*20/high);}).join(' '));
  }
 });
}
var buttonSig=null;
function drawButtons(list){
 var grid=$('buttonGrid'),total=list.length;
 $('stopMacro').hidden=!list.length;
 var wide=total<9?4:total<16?5:6,tall=total<7?2:total<13?3:4;
 grid.textContent='';
 grid.hidden=!list.length;$('noButtons').hidden=!!list.length;
 grid.style.setProperty('--wide',String(wide));grid.style.setProperty('--wide-rows',String(Math.max(2,Math.ceil(total/wide))));
 grid.style.setProperty('--tall',String(tall));grid.style.setProperty('--tall-rows',String(Math.max(3,Math.ceil(total/tall))));
 list.forEach(function(item){
  var b=make('button');
  b.disabled=!access.macros;
  b.innerHTML=svg('<path d="'+(SYMBOLS[item.symbol]||SYMBOLS.star)+'"/>');
  b.appendChild(make('span','cut',item.name));
  if(item.color)b.style.setProperty('--tone',item.color);
  b.onclick=function(){
   if(b.getAttribute('aria-busy')==='true')return;
   b.setAttribute('aria-busy','true');
   act('button',item.id).then(function(){setTimeout(function(){b.removeAttribute('aria-busy');},150);});
  };
  grid.appendChild(b);
 });
}
$('stopMacro').onclick=function(){act('cancel_button');};
function syncButtons(sig){
 if(sig===buttonSig)return;
 var last=buttonSig;buttonSig=sig;
 if(!sig){drawButtons([]);return;}
 deckRequest('/api/buttons').then(function(r){if(!r.ok)throw new Error();return r.json();}).then(function(d){drawButtons(d.buttons);}).catch(function(){buttonSig=last;});
}
var seen={},next=null,pending=false,playing=false,loadedAt=0;
function addItem(item){
 if(seen[item.id])return;
 seen[item.id]=true;
 var b=make('button'),line=make('div'),image=make('img','thumb');
 image.alt='';image.src=item.art||'/icons/Spotify.png';
 b.appendChild(image);
 line.appendChild(make('div','cut',item.title));
 line.appendChild(make('small','cut',item.by||'Spotify'));
 b.appendChild(line);b.insertAdjacentHTML('beforeend',ICON.play);
 b.onclick=function(){
  if(playing)return;
  if(pending){waiting=b;return;}
  playing=true;$('libstatus').textContent='Playing on Spotify…';
  post('/api/action',{id:'spotify_item',value:item.id}).then(function(d){
   playing=false;$('libstatus').textContent='';closePanels();toast(d.note||'Spotify');setTimeout(refresh,500);
  },function(e){playing=false;$('libstatus').textContent='';toast(e.message);});
 };
 $('items').appendChild(b);
}
var waiting=null;
function load(offset){
 if(pending||playing)return;
 pending=true;
 if(!offset){seen={};$('items').textContent='';$('scroll').scrollTop=0;loadedAt=0;next=null;}
 $('more').hidden=true;$('libstatus').textContent=offset?'':'Opening Spotify…';
 $('reload').disabled=true;
 function done(){
  pending=false;$('reload').disabled=false;
  var button=waiting;waiting=null;
  if(button&&!$('library').hidden)button.click();
 }
 post('/api/library',{kind:'all',offset:offset||0}).then(function(d){
  d.items.forEach(addItem);
  next=d.next;loadedAt=Date.now();$('libstatus').textContent='';
  $('more').hidden=next==null;done();
 },function(e){$('libstatus').textContent=e.message;$('more').hidden=next==null;done();});
}
$('turntable').onclick=function(){if(page==='music')$('play').click();};
$('cover').onclick=function(){
 if(playerName()!=='Spotify'){act('open_player');return;}
 $('library').hidden=false;
 if(Date.now()-loadedAt>90000)load(0);
};
$('more').onclick=function(){if(next!=null)load(next);};
$('scroll').onscroll=function(){
 var el=$('scroll');
 if(!pending&&!playing&&next!=null&&el.scrollHeight-el.scrollTop-el.clientHeight<el.clientHeight*.65)load(next);
};
$('reload').onclick=function(){load(0);};
var fails=0,inflight=null,refreshAgain=false,loopTimer,access={};
function connected(ok){
 var overlay=$('offline'),changed=overlay.hidden!==ok;
 overlay.hidden=ok;
 $('status').className=ok?'live':'lost';
 $('status').setAttribute('aria-label',ok?'Connected':'Disconnected');
 if(!changed)return;
 Array.prototype.forEach.call(document.querySelectorAll('#home,.overlay,#appShade'),function(e){e.inert=!ok;});
 if(ok){focusDialog();syncGPS();}
 else{song.playing=false;drawProgress();setGame(false);lampState(0);$('retry').focus();}
}
function showAccess(a){
 if(!a||JSON.stringify(access)===JSON.stringify(a))return;
 access=a;buttonSig=null;
 $('accessInfo').textContent='Device '+a.id+' · '+(a.role==='view'?'View only':a.role==='admin'?'PC administrator':'Control')+' · '+(a.macros?'Macros enabled':'Macros disabled');
 $('savePref').title=a.role==='view'?'View only':'';
 document.body.classList.toggle('viewOnly',a.role==='view');
 syncGPS();
}
function refresh(){
 if(inflight){refreshAgain=true;return inflight;}
 var requested=page;
 inflight=deckRequest('/api/state?v='+VERSION+(requested==='music'?'&player=preferred':requested==='mine'?'&game=minecraft':''),{},4500).then(function(r){
  if(r.status===401){location.reload();throw new Error('version');}
  if(!r.ok)throw new Error('offline');return r.json();
 }).then(function(d){
  fails=0;connected(true);showAccess(d.access);
  syncPrefs(d.appearance);syncLaunchers(d.launchers);syncButtons(d.buttons);
  if(requested!==page){refresh();return;}
  updateGame(d.ets2,d.minecraft);
  if(requested!==page)return;
  if(page==='mine')showMC(d.minecraft);
  showContext(d.ctx);showAudio(d.volume,d.mixer);showSong(d.media);stats(d.stats);
 }).catch(function(e){
  if(++fails>=2)connected(false);
 }).then(function(){
  inflight=null;
  if(refreshAgain){refreshAgain=false;return refresh();}
 });
 return inflight;
}
function loop(){
 clearTimeout(loopTimer);
 refresh().then(function(){clearTimeout(loopTimer);loopTimer=setTimeout(loop,Math.min(15000,Math.pow(2,Math.min(fails,4))*950));});
}
$('retry').onclick=function(){
 $('retry').disabled=true;
 refresh().then(function(){$('retry').disabled=false;});
};
window.addEventListener('online',loop);
document.addEventListener('visibilitychange',function(){
 if(!document.hidden){drawProgress();loop();}
 else $('home').classList.remove('playing');
});
tick();setInterval(tick,1000);loop();
})();
