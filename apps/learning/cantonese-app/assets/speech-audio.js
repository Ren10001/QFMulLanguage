"use strict";

// Shared waveform playback for bundled browser clips and composed Cantonese readings.
const waveAudio = (() => {
  const decoder = Float32Array.from({length: 256}, (_, code) => {
    const bits = code ^ 255;
    const magnitude = (((bits & 15) << 3) + 132) << ((bits >> 4) & 7);
    return ((bits & 128) ? 132 - magnitude : magnitude - 132) / 32768;
  });
  let context;
  let readingOutput;
  const active = new Set();
  let playhead = 0;

  function stop() {
    for (const source of active) {
      source.stop();
      source.disconnect();
    }
    active.clear();
    playhead = 0;
  }

  function decode(target, offset, bytes, start = 0, end = bytes.length) {
    for (let index = start; index < end; index++) {
      target[offset++] = decoder[bytes.charCodeAt(index)];
    }
  }

  function prepare() {
    context ||= new AudioContext();
    return context.resume();
  }

  function decodeFile(data) {
    return context.decodeAudioData(data);
  }

  function enqueue(samples, rate, output = context.destination) {
    const buffer = context.createBuffer(1, samples.length, rate);
    buffer.copyToChannel(samples, 0);
    const source = context.createBufferSource();
    source.buffer = buffer;
    source.connect(output);
    source.onended = () => {
      if (active.delete(source)) source.disconnect();
    };
    const start = playhead > context.currentTime ? playhead : context.currentTime + 0.02;
    source.start(start);
    active.add(source);
    playhead = start + buffer.duration;
    return source;
  }

  function play(samples, rate, onError, smoothReading = false) {
    stop();
    try {
      context ||= new AudioContext();
      if (smoothReading && !readingOutput) {
        try {
          const highpass = context.createBiquadFilter();
          highpass.type = "highpass";
          highpass.frequency.value = 65;
          highpass.Q.value = -3;
          const equalizer = context.createBiquadFilter();
          equalizer.type = "peaking";
          equalizer.frequency.value = 4600;
          equalizer.Q.value = 1.4;
          equalizer.gain.value = -3.5;
          highpass.connect(equalizer);
          equalizer.connect(context.destination);
          readingOutput = highpass;
        } catch (error) {
          console.warn("Reading filters unavailable", error);
          readingOutput = context.destination;
        }
      }
      const source = enqueue(samples, rate, smoothReading ? readingOutput : context.destination);
      context.resume().catch(error => {
        if (!active.has(source)) return;
        stop();
        onError(error);
      });
    } catch (error) {
      onError(error);
    }
  }

  return {decode, play, stop, prepare, decodeFile, enqueue};
})();

const assetAudio = (() => {
  let active;

  function stopAudio() {
    if (!active) return;
    const audio = active;
    active = null;
    audio.onended = audio.onerror = null;
    audio.pause();
    audio.removeAttribute("src");
  }

  function playAudio(clipId, onError) {
    stopAudio();
    const audio = new Audio(`audio/${encodeURIComponent(clipId)}.mp3`);
    active = audio;
    const failed = () => {
      if (active !== audio) return;
      stopAudio();
      onError();
    };
    audio.onerror = failed;
    audio.onended = () => { if (active === audio) stopAudio(); };
    try {
      Promise.resolve(audio.play()).catch(failed);
    } catch (error) {
      failed();
    }
  }

  return {playAudio, stopAudio};
})();

function stretchReading(samples, rate, speed) {
  if (speed === 1) return samples;
  // Match short overlapping waveform segments to change tempo without resampling pitch.
  const hop = Math.round(rate * 0.014);
  const frame = hop * 2;
  const search = Math.round(rate * 0.008);
  const length = Math.round(samples.length / speed);
  if (samples.length <= frame || length <= frame) return samples;
  const output = new Float32Array(length);
  output.set(samples.subarray(0, frame));
  for (let position = hop; position + hop < length; position += hop) {
    const expected = Math.min(samples.length - frame, Math.round(position * speed));
    const start = Math.max(0, expected - search);
    const end = Math.min(samples.length - frame, expected + search);
    let match = expected;
    let best = 0;
    for (let candidate = start; candidate <= end; candidate += 4) {
      let cross = 0;
      let energy = 0;
      for (let i = 0; i < hop; i += 4) {
        const sample = samples[candidate + i];
        cross += sample * output[position + i];
        energy += sample * sample;
      }
      const score = cross / Math.sqrt(energy + 0.000001);
      if (score > best) {
        best = score;
        match = candidate;
      }
    }
    for (let i = 0; i < hop; i++) {
      output[position + i] += (samples[match + i] - output[position + i]) * (i / hop);
    }
    output.set(samples.subarray(match + hop, match + Math.min(frame, length - position)), position + hop);
  }
  return output;
}

const readingAudio = (() => {
  let requestId = 0;
  let pending;

  function raiseLevel(samples, rate) {
    const blockSize = Math.max(1, Math.floor(rate / 100));
    const powers = [];
    let peak = 0;
    let strongest = 0;
    for (let start = 0; start < samples.length; start += blockSize) {
      const end = Math.min(samples.length, start + blockSize);
      let power = 0;
      for (let i = start; i < end; i++) {
        peak = Math.max(peak, Math.abs(samples[i]));
        power += samples[i] * samples[i];
      }
      power /= end - start;
      powers.push(power);
      strongest = Math.max(strongest, power);
    }
    if (peak >= .85) return;
    const threshold = Math.max(.002 ** 2, strongest * .0025);
    const active = powers.filter(power => power > threshold);
    if (!active.length) return;
    const rms = Math.sqrt(active.reduce((sum, power) => sum + power, 0) / active.length);
    const gain = Math.min(10 ** (9 / 20), 10 ** (-18 / 20) / rms, .85 / peak);
    if (gain > 1) {
      for (let i = 0; i < samples.length; i++) samples[i] *= gain;
    }
  }

  function encodePcm(samples, rate) {
    const outputRate = 24000;
    const frames = Math.ceil(samples.length * outputRate / rate);
    const bytes = new Uint8Array(frames * 2);
    const pcm = new DataView(bytes.buffer);
    for (let frame = 0; frame < frames; frame++) {
      const position = frame * rate / outputRate;
      const index = Math.floor(position);
      const first = samples[index];
      const second = samples[index + 1] ?? first;
      const sample = first + (second - first) * (position - index);
      pcm.setInt16(frame * 2, Math.round(Math.max(-1, Math.min(1, sample)) * 32767), true);
    }
    const chunks = [];
    for (let offset = 0; offset < bytes.length; offset += 8192) {
      chunks.push(String.fromCharCode(...bytes.subarray(offset, offset + 8192)));
    }
    return btoa(chunks.join(""));
  }

  window.yueReadingEnded = (id, success) => {
    if (pending?.id !== id) return;
    const {fallback} = pending;
    pending = null;
    if (!success) fallback();
  };

  function play(samples, rate, onError) {
    raiseLevel(samples, rate);
    const bridge = window.YueNative;
    if (bridge) {
      const boost = 10 ** (4 / 20);
      const knee = .68;
      const headroom = .84 - knee;
      for (let i = 0; i < samples.length; i++) {
        const amplified = samples[i] * boost;
        const excess = Math.abs(amplified) - knee;
        samples[i] = excess > 0 ? Math.sign(amplified) * (knee + headroom * excess / (headroom + excess)) : amplified;
      }
    }
    const fallback = () => waveAudio.play(samples, rate, onError, true);
    if (typeof bridge?.playReading === "function") {
      const id = ++requestId;
      try {
        if (bridge.playReading(id, encodePcm(samples, rate))) {
          pending = {id, fallback};
          return;
        }
      } catch (error) {
        console.warn("Could not send PCM to Android", error);
      }
    }
    fallback();
  }

  return {play, stop: () => { pending = null; }};
})();

const readCantonese = (() => {
  const bank = window.YueReadingBank;
  const indices = new Map(bank.keys.map((key, index) => [key, index]));
  const digits = ["ling4", "jat1", "ji6", "saam1", "sei3", "ng5", "luk6", "cat1", "baat3", "gau2"];
  const speeds = {slow: 0.75, normal: 1, fast: 1.25};
  let cachedVoice;
  let bytes;

  return function read(annotation, voice, speed, onError) {
    const {rate} = bank;
    const {offsets, samples} = bank.voices[voice];
    if (cachedVoice !== voice) {
      bytes = atob(samples);
      cachedVoice = voice;
    }
    let length = 0;
    let skipped = false;
    const segments = [];
    const gap = seconds => { length += Math.round(rate * seconds); };
    for (const item of annotation) {
      const {character, reading, unknown} = item;
      const tokens = reading ? reading.split(/\s+/) : /^[0-9]+$/.test(character) ? Array.from(character, digit => digits[Number(digit)]) : [];
      if (!tokens.length) {
        if (/[。！？.!?\n]/.test(character)) gap(.24);
        else if (/[，、；：,;:]/.test(character)) gap(.12);
        else if (unknown || /[a-z]/i.test(character)) {
          skipped = true;
          gap(.06);
        }
      }
      for (const token of tokens) {
        const index = indices.get(token);
        const start = offsets[index];
        const end = offsets[index + 1];
        if (!(end > start)) {
          skipped = true;
          continue;
        }
        segments.push({offset: length, start, end});
        length += end - start;
        gap(.016);
      }
    }
    if (!segments.length) return {played: false, skipped};
    const waveform = new Float32Array(length);
    for (const segment of segments) waveAudio.decode(waveform, segment.offset, bytes, segment.start, segment.end);
    readingAudio.play(stretchReading(waveform, rate, speeds[speed]), rate, onError);
    return {played: true, skipped};
  };
})();
