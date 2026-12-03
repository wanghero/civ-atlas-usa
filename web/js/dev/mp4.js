// Minimal MP4 (ISO BMFF) muxer for one H.264 video track and an optional AAC audio track.
// Input: encoded chunks from WebCodecs. Layout: ftyp | mdat | moov (one sample per chunk).

const enc = new TextEncoder();
function u32(n) { return [(n >>> 24) & 255, (n >>> 16) & 255, (n >>> 8) & 255, n & 255]; }
function u16(n) { return [(n >>> 8) & 255, n & 255]; }
function str(s) { return [...enc.encode(s)]; }
function cat(parts) {
  let len = 0;
  for (const p of parts) len += p.length;
  const out = new Uint8Array(len);
  let o = 0;
  for (const p of parts) { out.set(p, o); o += p.length; }
  return out;
}
function box(type, ...payload) {
  const body = cat(payload.map(p => p instanceof Uint8Array ? p : new Uint8Array(p)));
  return cat([new Uint8Array([...u32(body.length + 8), ...str(type)]), body]);
}
function full(type, version, flags, ...payload) { return box(type, [version, (flags >> 16) & 255, (flags >> 8) & 255, flags & 255], ...payload); }
const MATRIX = [...u32(0x00010000), ...u32(0), ...u32(0), ...u32(0), ...u32(0x00010000), ...u32(0), ...u32(0), ...u32(0), ...u32(0x40000000)];

function stts(durs) {
  const runs = [];
  for (const d of durs) { const r = runs[runs.length - 1]; if (r && r[1] === d) r[0]++; else runs.push([1, d]); }
  return full('stts', 0, 0, [...u32(runs.length), ...runs.flatMap(([c, d]) => [...u32(c), ...u32(d)])]);
}
function stbl(sampleEntry, samples, offsets, sync) {
  const parts = [
    full('stsd', 0, 0, u32(1), sampleEntry),
    stts(samples.map(s => s.dur)),
  ];
  if (sync) parts.push(full('stss', 0, 0, [...u32(sync.length), ...sync.flatMap(u32)]));
  parts.push(full('stsc', 0, 0, [...u32(1), ...u32(1), ...u32(1), ...u32(1)]));
  parts.push(full('stsz', 0, 0, [...u32(0), ...u32(samples.length), ...samples.flatMap(s => u32(s.data.length))]));
  parts.push(full('stco', 0, 0, [...u32(offsets.length), ...offsets.flatMap(u32)]));
  return box('stbl', ...parts);
}
function trak(id, kind, timescale, duration, movieDur, width, height, sampleEntry, samples, offsets, sync) {
  const tkhd = full('tkhd', 0, 3, [...u32(0), ...u32(0), ...u32(id), ...u32(0), ...u32(movieDur), ...u32(0), ...u32(0),
    ...u16(0), ...u16(0), ...u16(kind === 'soun' ? 0x0100 : 0), ...u16(0), ...MATRIX, ...u32(width << 16), ...u32(height << 16)]);
  const mdhd = full('mdhd', 0, 0, [...u32(0), ...u32(0), ...u32(timescale), ...u32(duration), ...u16(0x55c4), ...u16(0)]);
  const hdlr = full('hdlr', 0, 0, [...u32(0), ...str(kind), ...u32(0), ...u32(0), ...u32(0), ...str(kind === 'vide' ? 'VideoHandler' : 'SoundHandler'), 0]);
  const xmhd = kind === 'vide' ? full('vmhd', 0, 1, [0, 0, 0, 0, 0, 0, 0, 0]) : full('smhd', 0, 0, [0, 0, 0, 0]);
  const dinf = box('dinf', full('dref', 0, 0, u32(1), full('url ', 0, 1)));
  return box('trak', tkhd, box('mdia', mdhd, hdlr, box('minf', xmhd, dinf, stbl(sampleEntry, samples, offsets, sync))));
}
function avc1(width, height, avcC) {
  return box('avc1', [0, 0, 0, 0, 0, 0, ...u16(1), ...u16(0), ...u16(0), ...u32(0), ...u32(0), ...u32(0),
    ...u16(width), ...u16(height), ...u32(0x00480000), ...u32(0x00480000), ...u32(0), ...u16(1),
    ...new Array(32).fill(0), ...u16(0x0018), ...u16(0xffff)], box('avcC', new Uint8Array(avcC)));
}
function descr(tag, bytes) { return [tag, 0x80, 0x80, 0x80, bytes.length, ...bytes]; }
function mp4a(channels, rate, asc) {
  const dsi = descr(0x05, [...new Uint8Array(asc)]);
  const dcd = descr(0x04, [0x40, 0x15, 0, 0, 0, ...u32(192000), ...u32(128000), ...dsi]);
  const esd = descr(0x03, [...u16(2), 0, ...dcd, ...descr(0x06, [0x02])]);
  return box('mp4a', [0, 0, 0, 0, 0, 0, ...u16(1), ...u32(0), ...u32(0), ...u16(channels), ...u16(16), ...u16(0), ...u16(0), ...u32(rate << 16)],
    full('esds', 0, 0, esd));
}

/**
 * video: {width, height, timescale, avcC, samples:[{data:Uint8Array, dur, key}]}
 * audio: {rate, channels, asc, samples:[{data, dur}]} or null
 */
export function muxMP4(video, audio) {
  const ftyp = box('ftyp', str('isom'), u32(0x200), str('isomiso2avc1mp41'));
  const all = video.samples.concat(audio ? audio.samples : []);
  let mdatSize = 8;
  for (const s of all) mdatSize += s.data.length;
  let off = ftyp.length + 8;
  const vOff = video.samples.map(s => { const o = off; off += s.data.length; return o; });
  const aOff = audio ? audio.samples.map(s => { const o = off; off += s.data.length; return o; }) : [];
  const mdat = cat([new Uint8Array([...u32(mdatSize), ...str('mdat')]), ...all.map(s => s.data)]);
  const vDur = video.samples.reduce((a, s) => a + s.dur, 0);
  const movieDur = Math.round(vDur / video.timescale * 1000);
  const sync = video.samples.map((s, i) => s.key ? i + 1 : 0).filter(Boolean);
  const traks = [trak(1, 'vide', video.timescale, vDur, movieDur, video.width, video.height, avc1(video.width, video.height, video.avcC), video.samples, vOff, sync)];
  if (audio) {
    const aDur = audio.samples.reduce((a, s) => a + s.dur, 0);
    traks.push(trak(2, 'soun', audio.rate, aDur, movieDur, 0, 0, mp4a(audio.channels, audio.rate, audio.asc), audio.samples, aOff, null));
  }
  const mvhd = full('mvhd', 0, 0, [...u32(0), ...u32(0), ...u32(1000), ...u32(movieDur), ...u32(0x00010000), ...u16(0x0100), ...u16(0),
    ...u32(0), ...u32(0), ...MATRIX, ...new Array(24).fill(0), ...u32(audio ? 3 : 2)]);
  const moov = box('moov', mvhd, ...traks);
  return new Blob([ftyp, mdat, moov], { type: 'video/mp4' });
}
