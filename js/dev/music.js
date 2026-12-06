// 30-second original score synthesised with Web Audio (no samples): a slow pad, a plucked
// arpeggio that enters as the camera starts moving, soft drums for the trade-route section, and a held final chord.
export async function renderMusic(seconds = 30, rate = 48000) {
  const ctx = new OfflineAudioContext(2, Math.ceil(seconds * rate), rate);
  const master = ctx.createGain(); master.gain.value = 0.8;
  const comp = ctx.createDynamicsCompressor(); comp.threshold.value = -16; comp.ratio.value = 3;
  master.connect(comp).connect(ctx.destination);
  // simple feedback-delay "room"
  const delay = ctx.createDelay(1); delay.delayTime.value = 0.375;
  const fb = ctx.createGain(); fb.gain.value = 0.32;
  const wet = ctx.createGain(); wet.gain.value = 0.25;
  delay.connect(fb).connect(delay); delay.connect(wet).connect(master);

  const midi = n => 440 * Math.pow(2, (n - 69) / 12);
  const BPM = 96, beat = 60 / BPM, bar = beat * 4;
  // D dorian-flavoured progression, two bars each
  const chords = [[50, 57, 62, 65, 69], [46, 53, 58, 62, 65], [48, 55, 60, 64, 67], [45, 52, 57, 61, 64], [50, 57, 62, 65, 69], [43, 50, 55, 59, 62], [50, 57, 62, 66, 69]];

  function pad(t0, dur, notes, level) {
    for (const n of notes) for (const det of [-6, 5]) {
      const o = ctx.createOscillator(); o.type = 'sawtooth'; o.frequency.value = midi(n); o.detune.value = det;
      const f = ctx.createBiquadFilter(); f.type = 'lowpass'; f.frequency.setValueAtTime(500, t0); f.frequency.linearRampToValueAtTime(1400, t0 + dur * 0.5); f.frequency.linearRampToValueAtTime(700, t0 + dur); f.Q.value = 0.7;
      const g = ctx.createGain(); g.gain.setValueAtTime(0, t0); g.gain.linearRampToValueAtTime(level, t0 + 1.2); g.gain.setValueAtTime(level, t0 + dur - 0.6); g.gain.linearRampToValueAtTime(0, t0 + dur + 0.4);
      o.connect(f).connect(g).connect(master); g.connect(delay);
      o.start(t0); o.stop(t0 + dur + 0.5);
    }
  }
  function pluck(t, n, level = 0.12) {
    const o = ctx.createOscillator(); o.type = 'triangle'; o.frequency.value = midi(n);
    const o2 = ctx.createOscillator(); o2.type = 'sine'; o2.frequency.value = midi(n + 12);
    const g = ctx.createGain(); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(level, t + 0.008); g.gain.exponentialRampToValueAtTime(0.0008, t + 0.9);
    const g2 = ctx.createGain(); g2.gain.value = 0.3;
    o.connect(g); o2.connect(g2).connect(g); g.connect(master); g.connect(delay);
    o.start(t); o2.start(t); o.stop(t + 1); o2.stop(t + 1);
  }
  function kick(t) {
    const o = ctx.createOscillator(); o.frequency.setValueAtTime(120, t); o.frequency.exponentialRampToValueAtTime(42, t + 0.18);
    const g = ctx.createGain(); g.gain.setValueAtTime(0.55, t); g.gain.exponentialRampToValueAtTime(0.001, t + 0.35);
    o.connect(g).connect(master); o.start(t); o.stop(t + 0.4);
  }
  const noise = ctx.createBuffer(1, rate, rate);
  { const d = noise.getChannelData(0); let s = 1; for (let i = 0; i < d.length; i++) { s = (s * 16807) % 2147483647; d[i] = s / 1073741823.5 - 1; } }
  function hat(t, level = 0.07) {
    const src = ctx.createBufferSource(); src.buffer = noise;
    const f = ctx.createBiquadFilter(); f.type = 'highpass'; f.frequency.value = 7000;
    const g = ctx.createGain(); g.gain.setValueAtTime(level, t); g.gain.exponentialRampToValueAtTime(0.001, t + 0.06);
    src.connect(f).connect(g).connect(master); src.start(t, Math.random() * 0.5); src.stop(t + 0.08);
  }
  function drum(t) {
    const src = ctx.createBufferSource(); src.buffer = noise;
    const f = ctx.createBiquadFilter(); f.type = 'bandpass'; f.frequency.value = 220; f.Q.value = 1.4;
    const g = ctx.createGain(); g.gain.setValueAtTime(0.35, t); g.gain.exponentialRampToValueAtTime(0.001, t + 0.25);
    src.connect(f).connect(g).connect(master); src.start(t); src.stop(t + 0.3);
  }

  const span = bar * 2; // 5 s per chord
  chords.forEach((ch, i) => { const t0 = i * span; if (t0 < seconds) pad(t0, Math.min(span, seconds - t0 + (i === chords.length - 1 ? 0 : 0)), ch.slice(0, 4), 0.022); });
  // arpeggio from 5 s
  for (let t = 5, k = 0; t < seconds - 2.5; t += beat / 2, k++) {
    const ch = chords[Math.min(chords.length - 1, Math.floor(t / span))];
    const pat = [0, 2, 3, 4, 3, 2, 1, 2];
    pluck(t, ch[pat[k % 8]] + 12, t > 17 ? 0.13 : 0.1);
  }
  // drums from 11 s, hats from 17 s, break at 23 s
  for (let t = 11; t < seconds - 3; t += beat) {
    const b = Math.round((t - 11) / beat) % 4;
    if (t > 23 && t < 25) continue;
    if (b === 0 || b === 2) kick(t);
    if (b === 1 || b === 3) drum(t);
    if (t >= 17) { hat(t + beat / 2); hat(t + beat * 0.75, 0.035); }
  }
  // closing bell
  for (const [n, d] of [[62, 0], [69, 0.12], [74, 0.24], [78, 0.36]]) pluck(seconds - 3 + d, n, 0.16);
  const fade = ctx.createGain();
  master.disconnect(); master.connect(fade).connect(comp);
  fade.gain.setValueAtTime(1, seconds - 2); fade.gain.linearRampToValueAtTime(0, seconds - 0.05);
  return ctx.startRendering();
}

export function wavBlob(buf) {
  const ch = buf.numberOfChannels, len = buf.length, rate = buf.sampleRate;
  const out = new DataView(new ArrayBuffer(44 + len * ch * 2));
  const w = (o, s) => [...s].forEach((c, i) => out.setUint8(o + i, c.charCodeAt(0)));
  w(0, 'RIFF'); out.setUint32(4, 36 + len * ch * 2, true); w(8, 'WAVEfmt '); out.setUint32(16, 16, true); out.setUint16(20, 1, true);
  out.setUint16(22, ch, true); out.setUint32(24, rate, true); out.setUint32(28, rate * ch * 2, true); out.setUint16(32, ch * 2, true); out.setUint16(34, 16, true);
  w(36, 'data'); out.setUint32(40, len * ch * 2, true);
  const data = [...Array(ch)].map((_, i) => buf.getChannelData(i));
  let o = 44;
  for (let i = 0; i < len; i++) for (let c = 0; c < ch; c++) { out.setInt16(o, Math.max(-1, Math.min(1, data[c][i])) * 32767, true); o += 2; }
  return new Blob([out], { type: 'audio/wav' });
}
