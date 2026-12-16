export default function(component) {
  const {parentElement, data} = component;
  const root = parentElement.querySelector('.music-grid');
  const error = parentElement.querySelector('.playback-error');
  const controller = player(), track = data.preview;
  const context = data.context || 'query';
  controller.sync(context, new Set(track ? [track.track_id] : []), data.epoch);
  root.replaceChildren(); root.hidden = !track;
  if (!track) { error.textContent = ''; return; }
  const card = document.createElement('div'); card.className = 'query-preview' + (data.compact ? ' compact' : '');
  card.dataset.trackId = track.track_id;
  const metadata = document.createElement('div'); metadata.className = 'query-metadata';
  const heading = document.createElement('span'); heading.className = 'query-heading';
  heading.textContent = 'Query reference';
  const title = document.createElement('strong'); title.textContent = track.title;
  const caption = document.createElement('span');
  caption.textContent = [track.artist, track.source, 'first up to 30 seconds'].filter(Boolean).join(' · ');
  metadata.append(heading, title, caption);
  const controls = document.createElement('div'); controls.className = 'query-controls';
  const play = document.createElement('button'); play.className = 'play'; play.type = 'button';
  const stop = document.createElement('button'); stop.className = 'stop'; stop.type = 'button'; stop.textContent = '■';
  stop.setAttribute('aria-label', 'Stop query reference'); stop.title = 'Stop and rewind query';
  const clock = document.createElement('span'); clock.className = 'tile-time';
  play.onclick = () => controller.toggle(track, context);
  stop.onclick = () => { if (controller.track?.track_id === track.track_id) controller.stop(); };
  controls.append(play, stop, clock); if (!data.compact) card.append(metadata); card.append(controls); root.append(card);
  const update = () => {
    const active = controller.track?.track_id === track.track_id;
    const playing = active && !controller.audio.paused && !controller.audio.ended;
    play.textContent = playing ? 'Pause query' : 'Play query';
    play.setAttribute('aria-label', `${playing ? 'Pause' : 'Play'} query reference: ${track.title}`);
    stop.disabled = !active;
    clock.textContent = `${time(active ? controller.audio.currentTime : 0)} / ${time(track.duration)}`;
    error.textContent = controller.track?.context === 'query' ? controller.error : '';
  };
  controller.listeners.add(update); update();
  return () => controller.listeners.delete(update);
}
