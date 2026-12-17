function spectralLens(root,data) {
  root.replaceChildren();
  const top=document.createElement('div');top.className='lens-top';
  const title=document.createElement('strong');title.textContent=data.transform;
  const status=document.createElement('span');top.append(title,status);
  const stage=document.createElement('div');stage.className='lens-stage';stage.tabIndex=0;
  stage.setAttribute('role','group');stage.setAttribute('aria-label','Interactive recording spectrogram. Hover to inspect; click to seek. Left and right arrows seek one second while this recording is playing.');
  const img=document.createElement('img');img.src=data.image;img.alt='Recording spectrogram, low frequencies at bottom and time increasing to the right.';
  const canvas=document.createElement('canvas');stage.append(img,canvas);
  const scale=document.createElement('div');scale.className='lens-scale';
  for(const text of ['0 s','Time →',data.duration.toFixed(0)+' s']) {const s=document.createElement('span');s.textContent=text;scale.append(s);}
  const readout=document.createElement('div');readout.className='lens-readout';
  root.append(top,stage,scale,readout);
  const rows=data.values.length,cols=data.values[0].length;
  let pointer=null,frame;
  function activePlayer() {
    const p=window.__musicGenomePlayer;
    return p?.track?.track_id===data.track_id ? p : null;
  }
  function seek(t) {const p=activePlayer();if(p) p.audio.currentTime=Math.max(0,Math.min(data.valid,t));}
  canvas.onpointermove=e=>{
    const r=canvas.getBoundingClientRect();pointer={x:Math.max(0,Math.min(1,(e.clientX-r.left)/r.width)),y:Math.max(0,Math.min(1,(e.clientY-r.top)/r.height))};
    const row=Math.min(rows-1,Math.floor((1-pointer.y)*rows)), col=Math.min(cols-1,Math.floor(pointer.x*cols));
    const db=(data.values[row][col]/255-1)*data.top_db;
    readout.textContent=`${(pointer.x*data.duration).toFixed(2)} s · frequency band ${row+1}/${rows} (low → high) · ≈ ${db.toFixed(1)} dB`;
  };
  canvas.onpointerleave=()=>{pointer=null;readout.textContent='';};
  canvas.onclick=e=>{const r=canvas.getBoundingClientRect();seek((e.clientX-r.left)/r.width*data.duration);};
  stage.onkeydown=e=>{const p=activePlayer();if(p && ['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();seek(p.audio.currentTime+(e.key==='ArrowRight'?1:-1));}};
  function draw() {
    const r=canvas.getBoundingClientRect(),dpr=window.devicePixelRatio||1;
    const w=Math.round(r.width*dpr),h=Math.round(r.height*dpr);
    if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}
    const ctx=canvas.getContext('2d');ctx.clearRect(0,0,w,h);
    const p=activePlayer();status.textContent=p ? `${p.audio.paused?'Paused':'Playing'} · ${p.audio.currentTime.toFixed(1)} s` : '';
    if(p){
      const x=Math.min(1,p.audio.currentTime/data.duration)*w;
      const glow=ctx.createLinearGradient(x-12*dpr,0,x+12*dpr,0);glow.addColorStop(0,'#ddc49a00');glow.addColorStop(.5,'#ddc49a45');glow.addColorStop(1,'#ddc49a00');
      ctx.fillStyle=glow;ctx.fillRect(x-12*dpr,0,24*dpr,h);ctx.fillStyle='#f1dfb5';ctx.fillRect(x,0,1.5*dpr,h);
    }
    if(pointer){
      ctx.strokeStyle='#eeeae1a0';ctx.lineWidth=dpr;ctx.setLineDash([4*dpr,4*dpr]);ctx.beginPath();ctx.moveTo(pointer.x*w,0);ctx.lineTo(pointer.x*w,h);ctx.moveTo(0,pointer.y*h);ctx.lineTo(w,pointer.y*h);ctx.stroke();ctx.setLineDash([]);
    }
    frame=requestAnimationFrame(draw);
  }
  draw();return()=>cancelAnimationFrame(frame);
}
