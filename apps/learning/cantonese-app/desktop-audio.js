"use strict";

window.YueDesktopAudio = (() => {
  const clips = JSON.parse(document.getElementById("desktop-clips").textContent);
  function playAudio(cardId) {
    const failed = error => {
      console.warn("Desktop audio failed", cardId, error);
      window.yueAudioFailed(cardId);
    };
    try {
      const bytes = atob(clips[cardId]);
      const samples = new Float32Array(bytes.length);
      waveAudio.decode(samples, 0, bytes);
      waveAudio.play(samples, 16000, failed);
    } catch (error) {
      failed(error);
    }
  }

  return {playAudio, stopAudio: () => waveAudio.stop()};
})();
