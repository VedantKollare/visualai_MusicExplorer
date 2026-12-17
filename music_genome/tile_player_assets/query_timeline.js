// Both query previews follow the shared audio clock and seek without a server rerun.
function queryTimeline(controller,track,label='Query playback position') {
  const element=document.createElement('div');element.className='query-timeline';
  const seek=document.createElement('input');seek.type='range';seek.min=0;seek.max=track.duration;seek.step=.05;
  seek.className='query-seek';seek.setAttribute('aria-label',label);
  const times=document.createElement('div');times.className='query-timeline-times';
  const elapsed=document.createElement('span'),duration=document.createElement('span');
  duration.textContent=time(track.duration);times.append(elapsed,duration);element.append(seek,times);
  const active=()=>controller.track?.track_id===track.track_id;
  const update=()=>{
    const position=active()?Math.min(track.duration,controller.audio.currentTime):0;
    seek.disabled=!active() || controller.audio.readyState===0;
    seek.title=seek.disabled?'Play this recording to seek':'Seek within the recording';
    seek.value=position;seek.style.setProperty('--played',`${position/track.duration*100}%`);
    seek.setAttribute('aria-valuetext',`${time(position)} of ${time(track.duration)}`);
    elapsed.textContent=time(position);
  };
  const move=()=>{
    if(seek.disabled) return;
    controller.audio.currentTime=Math.min(Number(seek.value),controller.audio.duration,track.duration);
    controller.notify();
  };
  seek.oninput=move;
  seek.onkeydown=event=>{
    if(!['ArrowLeft','ArrowRight'].includes(event.key) || seek.disabled) return;
    event.preventDefault();seek.value=Number(seek.value)+(event.key==='ArrowRight'?1:-1);move();
  };
  controller.listeners.add(update);update();
  return {element,destroy:()=>controller.listeners.delete(update)};
}
