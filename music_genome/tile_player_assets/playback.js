// Query previews and both grids share one audio element.
function player() {
  if (window.__musicGenomePlayer?.version === 2) return window.__musicGenomePlayer;
  window.__musicGenomePlayer?.stop(true);
  const audio = new Audio();
  audio.preload = 'none';
  const controller = {
    version: 2, audio, track: null, epoch: null, error: '', listeners: new Set(),
    notify() { this.listeners.forEach(listener => listener()); },
    stop(clear=false) {
      audio.pause();
      if (audio.readyState) audio.currentTime = 0;
      this.error = '';
      if (clear) { this.track = null; audio.removeAttribute('src'); audio.load(); }
      this.notify();
    },
    sync(context, ids, epoch) {
      if (this.epoch !== null && this.epoch !== epoch) this.stop(true);
      this.epoch = epoch;
      // A grid rerender cannot stop a query song excluded from its results.
      if (this.track?.context === context && !ids.has(this.track.track_id)) this.stop(true);
    },
    toggle(track, context) {
      this.error = '';
      const same = this.track?.track_id === track.track_id;
      if (same) this.track.context = context;
      if (same && !audio.paused) {
        audio.pause(); this.notify(); return;
      }
      if (!same) {
        audio.pause(); this.track = {...track, context}; audio.src = track.audio_url;
      }
      if (audio.ended || audio.currentTime >= track.duration) audio.currentTime = 0;
      audio.play().catch(error => {
        if (this.track?.track_id === track.track_id && error.name !== 'AbortError') {
          this.error = 'Playback could not start. Press Play to retry.';
          this.notify();
        }
      });
      this.notify();
    }
  };
  ['playing', 'pause', 'timeupdate', 'ended', 'loadedmetadata'].forEach(event =>
    audio.addEventListener(event, () => {
      if (controller.track && audio.currentTime >= controller.track.duration && !audio.paused) audio.pause();
      controller.notify();
    }));
  audio.addEventListener('error', () => {
    if (controller.track) { controller.error = 'This excerpt is unavailable.'; controller.notify(); }
  });
  window.addEventListener('pagehide', () => controller.stop(true));
  window.__musicGenomePlayer = controller;
  return controller;
}

function time(seconds) {
  const value = Math.max(0, Math.floor(seconds || 0));
  return `${Math.floor(value / 60)}:${String(value % 60).padStart(2, '0')}`;
}
