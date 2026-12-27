
(function(){
  var FRAMES=[{"src": "../images/concrete-geometry.jpg", "bw": true, "t": "Frame 1 \u2014 Concrete Geometry"}, {"src": "../images/walls/2026-12/0c33ec1555f2f0c1-2b.jpg", "bw": false, "t": "Frame 2 \u2014 December wall (color)"}, {"src": "../images/face-value.jpg", "bw": true, "t": "Frame 3 \u2014 Face Value"}, {"src": "../images/walls/2026-12/897763862ee83609-ed.jpg", "bw": false, "t": "Frame 4 \u2014 December wall (color)"}];
  var COLS=2, grid=document.getElementById('grid');
  var figs=[];
  FRAMES.forEach(function(f,i){
    var fig=document.createElement('figure');
    if(f.bw) fig.className='is-bw';
    var img=document.createElement('img'); img.src=f.src; img.alt=f.t;
    var cap=document.createElement('figcaption'); cap.textContent=f.t;
    fig.appendChild(img); fig.appendChild(cap); grid.appendChild(fig); figs.push(fig);
    fig.addEventListener('click',function(){ setCurrent(i); flash(i,'tap'); });
    img.addEventListener('animationend',function(){ fig.classList.remove('go'); });
  });
  var current=0, lastFlash=0;
  var degEl=document.getElementById('deg'), bubble=document.getElementById('bubble'),
      stateEl=document.getElementById('state'), logEl=document.getElementById('log');
  var degYEl=document.getElementById('degY');
  function setCurrent(i){ figs[current].classList.remove('current'); current=Math.max(0,Math.min(FRAMES.length-1,i)); figs[current].classList.add('current'); }
  setCurrent(0);
  function flash(i,why){
    var now=Date.now(); if(now-lastFlash<800) return; lastFlash=now;
    var fig=figs[i]; fig.classList.remove('go'); void fig.offsetWidth; fig.classList.add('go');
    logEl.innerHTML='<b>FLASH fired</b> on '+(i+1)+' ('+why+')';
  }
  function setState(main,sub){ stateEl.innerHTML=main+'<small>'+sub+'</small>'; }
  // unified tilt input: rx = left-right degrees relative to baseline
  var base=null, smG=null, smB=null, simRX=0, simRY=0, usingSim=false;
  var arm=true, armY=true, excursion=false, settleStart=0, lastMoveAt=0;
  var ROWS=Math.ceil(FRAMES.length/COLS);
  var lastRX=0, lastRY=0;
  function drive(rx,ry){
    lastRX=rx; lastRY=ry;
    // meter
    var clamped=Math.max(-30,Math.min(30,rx));
    bubble.style.left=(50+clamped/30*46)+'%';
    degEl.textContent=Math.round(rx)+'°';
    if(degYEl) degYEl.textContent=Math.round(ry)+'°';
    grid.style.setProperty('--px',Math.max(-6,Math.min(6,rx/12*6)).toFixed(1)+'px');
    grid.style.setProperty('--py',Math.max(-6,Math.min(6,ry/12*6)).toFixed(1)+'px');
    var now=Date.now(), c=current%COLS, r=Math.floor(current/COLS);
    if(Math.abs(rx)>8||Math.abs(ry)>8) excursion=true;
    if(arm&&now-lastMoveAt>380){
      if(rx>11&&c<COLS-1){ setCurrent(current+1); arm=false; lastMoveAt=now; flash(current,'tilt right'); }
      else if(rx<-11&&c>0){ setCurrent(current-1); arm=false; lastMoveAt=now; flash(current,'tilt left'); }
    }
    if(armY&&now-lastMoveAt>380){
      if(ry>11&&r<ROWS-1){ setCurrent(current+COLS); armY=false; lastMoveAt=now; flash(current,'tilt down'); }
      else if(ry<-11&&r>0){ setCurrent(current-COLS); armY=false; lastMoveAt=now; flash(current,'tilt up'); }
    }
    if(Math.abs(rx)<8) arm=true;
    if(Math.abs(ry)<8) armY=true;
    if(excursion&&Math.abs(rx)<2.5&&Math.abs(ry)<2.5){
      if(!settleStart) settleStart=now;
      setState('SETTLING…','back inside the green zone. Hold still a beat.');
      if(now-settleStart>300){ flash(current,'settled back to level'); excursion=false; settleStart=0; }
      else setTimeout(function(){ if(settleStart) drive(lastRX,lastRY); },110);
    } else {
      settleStart=0;
      if(Math.abs(rx)>=2.5) setState('TILTED','past the green zone. The look steps at 11°.');
      else setState('LEVEL','inside the green zone. Nothing fires here.');
    }
  }
  var lastSensorAt=0;
  window.addEventListener('deviceorientation',function(e){
    if(e.beta===null||e.gamma===null||usingSim) return;
    lastSensorAt=Date.now();
    if(smG===null){ smG=e.gamma; smB=e.beta; }
    smG=smG*0.8+e.gamma*0.2; smB=smB*0.8+e.beta*0.2;
    if(base===null) return;
    var rx=smG-base.g, ry=smB-base.b;
    var ang=(screen.orientation&&screen.orientation.angle)||0;
    if(Math.abs(ang)===90){ var t=rx; rx=ry*(ang>0?1:-1); ry=-t*(ang>0?1:-1); }
    drive(rx,ry);
  });
  document.getElementById('tiltBtn').addEventListener('click',function(){
    function grant(){ base={g:smG||0,b:smB||0};
      setTimeout(function(){
        if(Date.now()-lastSensorAt>2500){ logEl.innerHTML='<b>This window is not passing the gyroscope.</b> Open the page in Safari for the real sensor, or use the drag pad below.'; }
        else { setState('LEVEL','motion is live. This pose is level. Tilt away.'); flash(current,'tilt on'); }
      },700);
    }
    if(typeof DeviceOrientationEvent!=='undefined'&&typeof DeviceOrientationEvent.requestPermission==='function'){
      Promise.all([DeviceOrientationEvent.requestPermission(),
        (typeof DeviceMotionEvent!=='undefined'&&typeof DeviceMotionEvent.requestPermission==='function')?DeviceMotionEvent.requestPermission():Promise.resolve('granted')
      ]).then(function(r){ if(r[0]==='granted') grant(); else logEl.innerHTML='Motion declined. <b>Use the drag pad below</b> to fake a tilt instead.'; })
       .catch(function(){ logEl.innerHTML='Motion unavailable here. <b>Use the drag pad below</b> to fake a tilt instead.'; });
    } else if('DeviceOrientationEvent' in window){ grant(); }
    else logEl.innerHTML='No motion sensors here. <b>Use the drag pad below</b> to fake a tilt instead.';
  });
  document.getElementById('centreBtn').addEventListener('click',function(){
    if(smG!==null){ base={g:smG,b:smB}; logEl.innerHTML='<b>Re-centred.</b> This pose is level now.'; }
    simRX=0; drive(0,0);
  });
  // drag pad = simulated tilt; release springs back to level -> settle -> flash
  var dragX=null, dragY=null, pad=document.getElementById('pad');
  pad.addEventListener('pointerdown',function(e){ dragX=e.clientX; dragY=e.clientY; pad.setPointerCapture(e.pointerId); });
  pad.addEventListener('pointermove',function(e){
    if(dragX===null) return;
    usingSim=true;
    simRX=Math.max(-28,Math.min(28,(e.clientX-dragX)/6));
    simRY=Math.max(-28,Math.min(28,(e.clientY-dragY)/6));
    drive(simRX,simRY);
  });
  pad.addEventListener('pointercancel',function(){ if(dragX!==null){ dragX=null; dragY=null; simRX=0; simRY=0; drive(0,0); usingSim=false; } });
  pad.addEventListener('pointerup',function(){
    if(dragX===null) return;
    dragX=null; dragY=null;
    var step=function(){
      simRX*=0.55; simRY*=0.55;
      if(Math.abs(simRX)<0.4&&Math.abs(simRY)<0.4){ simRX=0; simRY=0; drive(0,0); setTimeout(function(){ usingSim=false; },1200); return; }
      drive(simRX,simRY); requestAnimationFrame(step);
    };
    step();
  });
})();
