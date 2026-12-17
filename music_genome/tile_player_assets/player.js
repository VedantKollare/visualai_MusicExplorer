export default function(component) {
  const {parentElement, data, setTriggerValue} = component;
  const error = parentElement.querySelector('.playback-error');
  const shell=parentElement.querySelector('.grid-shell');
  const controller = player();
  const visible = new Set(data.tiles.map(tile => tile.track_id));
  controller.sync('collection', visible, data.epoch);
  const controls = [], timelines=[];
  const canvases=shell.querySelector('.grid-canvases');canvases.replaceChildren();
  shell.classList.toggle('has-comparison',Boolean(data.comparison));

  // Both full-screen panels share the same tile renderer and audio controller.
  for(const [index,canvas] of [data,data.comparison].filter(Boolean).entries()) {
    const panel=document.createElement('section');panel.className='grid-panel'+(index?' grid-panel-comparison':'');
    const label=document.createElement('h4');label.className='grid-panel-label';label.textContent=canvas.label;
    const viewport=document.createElement('div');viewport.className='grid-viewport';
    viewport.setAttribute('aria-label',`${canvas.label} recording grid`);
    const root=document.createElement('div');root.className='music-grid';
    root.style.setProperty('--grid-aspect',canvas.width/canvas.height);
    root.classList.toggle('hover-overlay',Boolean(data.hover_overlay));
    viewport.append(root);panel.append(label,viewport);canvases.append(panel);
    const image = document.createElement('img');
    image.className = 'grid-image'; image.src = canvas.image; image.draggable=false;
    image.width = canvas.width; image.height = canvas.height;
    image.alt = data.hover_overlay ? 'Spectrogram grid. Focus or hover a tile for song details.' : 'Music metadata canvas. Select a tile to inspect it.';
    root.replaceChildren(image);

    // Transparent tile controls sit over the exact cells of the Pillow canvas.
    for (const tile of canvas.tiles) {
      const area = document.createElement('div');
      area.className = 'tile-area'; area.dataset.trackId = tile.track_id;
      for (const property of ['left', 'top', 'width', 'height']) area.style[property] = `${tile[property]}%`;
      const select = document.createElement('button');
      select.className = 'tile-select'; select.type = 'button';
      select.setAttribute('aria-label', `Select${tile.audio_url ? ' and play' : ''} ${tile.title} by ${tile.artist || 'unknown artist'}`);
      const bar = document.createElement('div'); bar.className = 'tile-controls';
      const play = document.createElement('button'); play.className = 'play'; play.type = 'button';
      const stop = document.createElement('button'); stop.className = 'stop'; stop.type = 'button'; stop.textContent = '■';
      stop.setAttribute('aria-label', `Stop ${tile.title}`); stop.title = 'Stop and return to the start';
      const timeline=queryTimeline(controller,tile,`Playback position for ${tile.title}`);
      timelines.push(timeline);
      const cursor=document.createElement('div');cursor.className='tile-playhead';area.append(cursor);
      if(Number.isFinite(tile.score)){
        const score=document.createElement('span');score.className='tile-score';
        score.textContent=`${tile.score_name} ${tile.score.toFixed(3)}`;
        score.title=tile.score_name==='Cosine'?'Cosine similarity to the active query':'Weighted handcrafted distance to the active query';area.append(score);
      }
      const progress=document.createElement('div');progress.className='tile-progress';
      const elapsed=document.createElement('i');progress.append(elapsed);area.append(progress);
      if (data.hover_overlay) {
        const metadata = document.createElement('div'); metadata.className = 'tile-overlay-label';
        const title = document.createElement('strong'); title.textContent = tile.title;
        const artist = document.createElement('span'); artist.textContent = tile.artist || 'Artist unavailable';
        metadata.append(title, artist); area.append(metadata);
      }
      const toggle = () => {
        if (tile.audio_url) controller.toggle(tile, 'collection');
        if (data.selected_id !== tile.track_id) setTriggerValue('selected', tile.track_id);
      };
      select.onclick = toggle; play.onclick = toggle;
      stop.onclick = () => { if (controller.track?.track_id === tile.track_id) controller.stop(); };
      bar.append(play, stop, timeline.element); area.append(select);
      if (tile.audio_url) area.append(bar);
      root.append(area);
      controls.push({tile, area, play, stop, cursor, elapsed});
    }
  }
  const cleanupViewport=gridViewport(shell,canvases.querySelector('.music-grid'),data,setTriggerValue,controller);
  const update = () => {
    error.textContent = controller.track?.context === 'collection' ? controller.error : '';
    for (const {tile, area, play, stop, cursor, elapsed} of controls) {
      const active = controller.track?.track_id === tile.track_id;
      const playing = active && !controller.audio.paused && !controller.audio.ended;
      area.dataset.selected = String(active || data.selected_id === tile.track_id);
      area.dataset.playing = String(playing);
      play.textContent = playing ? 'Pause' : 'Play';
      play.setAttribute('aria-label', `${playing ? 'Pause' : 'Play'} ${tile.title}`);
      play.disabled = !tile.audio_url; stop.disabled = !active;
      elapsed.style.width=`${active ? Math.min(100,controller.audio.currentTime/tile.duration*100) : 0}%`;
      cursor.hidden=!(data.hover_overlay && active);
      cursor.style.left=`${active ? Math.min(100,controller.audio.currentTime/tile.duration*100) : 0}%`;
    }
  };
  controller.listeners.add(update); update();
  // Rerenders remove listeners, not the shared audio element.
  return () => {controller.listeners.delete(update);cleanupViewport();timelines.forEach(timeline=>timeline.destroy());};
}
