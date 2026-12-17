// Full-screen zoom uses a transform, keeping the configured grid and tile targets aligned.
function gridViewport(shell, root, data, send, controller) {
  const cleanupControls=gridControls(shell,data,send,controller);
  const panes = [...shell.querySelectorAll('.grid-viewport')];
  let viewport = panes[0];
  const toolbar = shell.querySelector('.grid-toolbar');
  const events = new AbortController();
  const on = (element, event, handler, options={}) => element.addEventListener(event, handler, {...options, signal:events.signal});
  // Keep native full screen on the document while Streamlit swaps the grid module.
  const slot=data.fullscreen_slot || 'primary';
  const active=window.__soundAtlasFullscreen;
  const view=viewport.gridView ||= active?.slot===slot ? active.view : {zoom:1,x:0,y:0};
  shell.popover='manual';
  panes.forEach(pane=>pane.setAttribute('role','region'));
  const fullscreen = () => document.fullscreenElement===document.documentElement && window.__soundAtlasFullscreen?.slot===slot;
  const button = (label, text, action) => {
    const element = document.createElement('button');
    element.type='button'; element.textContent=text; element.title=label;
    element.setAttribute('aria-label', label); element.onclick=action;
    return element;
  };

  // Compact controls appear only in full screen; the slider has a spoken scale.
  const caption=document.createElement('span');caption.textContent='Ordered collection';
  const actions=document.createElement('div');actions.className='grid-view-actions';
  const zoomControls=document.createElement('div');zoomControls.className='grid-zoom';
  zoomControls.setAttribute('role','group');zoomControls.setAttribute('aria-label','Grid zoom');
  const slider=document.createElement('input');slider.type='range';slider.min=1;slider.max=4;slider.step=.05;
  slider.setAttribute('aria-label','Grid zoom level');slider.title='Zoom · scroll over the grid to zoom, drag to pan';
  const amount=document.createElement('output');amount.setAttribute('aria-hidden','true');
  const minus=button('Zoom out','−',()=>zoomTo(view.zoom-.25));
  const plus=button('Zoom in','+',()=>zoomTo(view.zoom+.25));
  const fit=button('Fit grid to screen','Fit',()=>{view.x=view.y=0;zoomTo(1);});
  fit.className='grid-fit';
  zoomControls.append(minus,slider,plus,amount,fit);
  const expand=button('Full screen ordered collection','Full screen',async()=>{
    if(fullscreen()) await document.exitFullscreen();
    else {
      window.__soundAtlasFullscreen={slot,view};
      try {
        await document.documentElement.requestFullscreen();
      } catch(error) {window.__soundAtlasFullscreen=null;throw error;}
    }
    sync();
  });
  expand.className='grid-fullscreen';actions.append(expand);toolbar.replaceChildren(caption,actions);
  shell.querySelector('.grid-zoom-slot').append(zoomControls);

  // Clamp the pan so zooming cannot lose the grid beyond the viewport edges.
  function draw() {
    // Clamp around the top-left fitted grid, rather than assuming a centred canvas.
    const clamp=(value,size,available,center)=>size<available ? size/2-center : Math.max(available-center-size/2,Math.min(size/2-center,value));
    view.x=clamp(view.x,root.offsetWidth*view.zoom,viewport.clientWidth,root.offsetLeft+root.offsetWidth/2);
    view.y=clamp(view.y,root.offsetHeight*view.zoom,viewport.clientHeight,root.offsetTop+root.offsetHeight/2);
    // Temper label growth while the recording images keep their full zoom.
    for(const pane of panes) {
      const canvas=pane.querySelector('.music-grid');
      canvas.style.setProperty('--tile-text-scale',fullscreen()?Math.pow(view.zoom,-.45):1);
      canvas.style.transform=fullscreen()?`translate(${view.x}px,${view.y}px) scale(${view.zoom})`:'';
      pane.classList.toggle('is-zoomed',fullscreen() && view.zoom>1);
      pane.tabIndex=fullscreen()?0:-1;
    }

    slider.value=view.zoom;slider.setAttribute('aria-valuetext',`${Math.round(view.zoom*100)}% of fitted grid`);
    amount.value=`${Math.round(view.zoom*100)}%`;minus.disabled=view.zoom<=1;plus.disabled=view.zoom>=4;
  }
  function zoomTo(value, point=null) {
    const next=Math.max(1,Math.min(4,value));
    // Keep the location under the pointer stationary while wheel-zooming.
    if(point) {
      const bounds=viewport.getBoundingClientRect(),factor=next/view.zoom;
      const x=point.x-bounds.left-root.offsetLeft-root.offsetWidth/2,y=point.y-bounds.top-root.offsetTop-root.offsetHeight/2;
      view.x=x-(x-view.x)*factor;view.y=y-(y-view.y)*factor;
    }
    view.zoom=next;draw();
  }
  slider.oninput=()=>zoomTo(Number(slider.value));
  // Either panel can drive the linked zoom and pan.
  const activatePane=pane=>{viewport=pane;root=pane.querySelector('.music-grid');};
  let pointer=null,dragged=false;
  const release=()=>{pointer=null;panes.forEach(pane=>pane.classList.remove('is-panning'));};
  for(const pane of panes) {
    on(pane,'wheel',event=>{
      if(!fullscreen()) return;
      activatePane(pane);
      event.preventDefault();
      const delta=event.deltaY*(event.deltaMode===1?16:event.deltaMode===2?viewport.clientHeight:1);
      zoomTo(view.zoom*Math.exp(-delta*.0015),{x:event.clientX,y:event.clientY});
    },{passive:false});

    // A drag pans; a click still selects and plays a tile normally.
    on(pane,'dragstart',event=>{if(fullscreen() && view.zoom>1) event.preventDefault();});
    on(pane,'pointerdown',event=>{
      activatePane(pane);
      dragged=false;
      if(fullscreen() && view.zoom>1 && event.button===0) pointer={id:event.pointerId,x:event.clientX,y:event.clientY,startX:view.x,startY:view.y};
    });
    on(pane,'pointermove',event=>{
      if(!pointer || event.pointerId!==pointer.id) return;
      const dx=event.clientX-pointer.x,dy=event.clientY-pointer.y;
      if(!dragged && Math.hypot(dx,dy)<5) return;
      dragged=true;event.preventDefault();viewport.setPointerCapture(pointer.id);
      viewport.classList.add('is-panning');view.x=pointer.startX+dx;view.y=pointer.startY+dy;draw();
    });
    on(pane,'pointerup',release);on(pane,'pointercancel',release);
    on(pane,'click',event=>{if(dragged){event.preventDefault();event.stopImmediatePropagation();dragged=false;}},{capture:true});
  }
  on(shell,'keydown',event=>{
    if(!fullscreen() || event.target.closest('input,select,textarea,.spectral-lens') || event.ctrlKey || event.metaKey || event.altKey) return;
    if(['+','=','-','0'].includes(event.key)) {
      event.preventDefault();
      if(event.key==='0') fit.click();else zoomTo(view.zoom+(event.key==='-'?-.25:.25));
    } else if(view.zoom>1 && ['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(event.key)) {
      event.preventDefault();
      view.x+=event.key==='ArrowLeft'?60:event.key==='ArrowRight'?-60:0;
      view.y+=event.key==='ArrowUp'?60:event.key==='ArrowDown'?-60:0;draw();
    }
  });
  const sync=()=>{
    // A replaced component can receive one last full-screen event before cleanup.
    if(!shell.isConnected) return;
    const opened=fullscreen();
    shell.classList.toggle('is-fullscreen',opened);
    if(opened) {
      const owner=window.__soundAtlasFullscreen;
      if(owner.shell && owner.shell!==shell) {
        if(owner.shell.matches(':popover-open')) owner.shell.hidePopover();
        owner.shell.classList.remove('is-fullscreen');
      }
      owner.shell=shell;shell.popover='manual';
    }
    if(opened && !shell.matches(':popover-open')) shell.showPopover();
    if(!opened && shell.matches(':popover-open')) shell.hidePopover();
    // Non-popover content stays visible in the regular explorer.
    if(!opened) shell.removeAttribute('popover');else shell.popover='manual';
    expand.textContent=opened?'Exit full screen':'Full screen';
    if(!opened){view.zoom=1;view.x=view.y=0;release();activatePane(panes[0]);}
    if(!document.fullscreenElement) window.__soundAtlasFullscreen=null;
    draw();
  };
  on(document,'fullscreenchange',sync);
  const resize=new ResizeObserver(draw);
  panes.forEach(pane=>{resize.observe(pane);resize.observe(pane.querySelector('.music-grid'));});sync();
  return ()=>{events.abort();resize.disconnect();cleanupControls();if(shell.matches(':popover-open')) shell.hidePopover();};
}
