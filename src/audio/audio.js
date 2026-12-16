/**
 * The Bear Must Eat - audio engine.
 *
 * [v34 sfx] Every sound is a recording downloaded from freesound.org / opengameart.org (CC0, credits in
 * src/audio/SOUNDS_CREDITS.txt); nothing is synthesised any more:
 *   - sound effects: clips in src/audio/samples/*.mp3, mapped per name in sampleMap.js, played by samples.js;
 *   - talking (fox_talk / bear_talk / st_blip / ln_word and babble()): recorded gibberish and "hmm" syllables
 *     (samples/bab_*.mp3 sprites, recordings.js), one random syllable per letter, pitched by playback rate;
 *   - music: one seamless recorded loop per group of moods (src/audio/music/*.mp3, decoded lazily, recordings.js);
 *   - ambience: looped field recordings (day meadow, evening crickets, night frogs + crickets, lake water;
 *     src/audio/ambience/*.mp3) crossfaded by the clock and the darkness, plus recorded loon / owl / water plips;
 *   - reverb: a recorded forest impulse response (samples/ir_forest.mp3).
 *
 *   import audio from './audio/audio.js';
 *
 *   audio.unlock()                       create/resume the AudioContext. Call from a user gesture; idempotent.
 *                                        (The module also hooks pointerdown/pointerup/touchend/click/keydown
 *                                        itself, so iOS Safari and interruption recovery work regardless.)
 *   audio.play(name, { volume = 1, pitch = 1, pan = 0, delay = 0 })
 *                                        silent no-op while locked / muted / tab hidden / unknown name; never throws.
 *   audio.babble(voice, text, { cps, pitch, volume }) -> seconds       gibberish for a line ('fox' 'bear' 'cub' 'ceo')
 *   audio.setMuted(bool)  audio.isMuted()  audio.toggleMute() -> bool        localStorage 'tbme.muted'
 *   audio.setVolumes({ master, sfx, music, ambience })  audio.getVolumes()   0..1, localStorage 'tbme.volumes'
 *   audio.setMusic('title' | 'morning' | 'day' | 'rush' | 'night' | 'lab' | 'feast' | 'sheet' | 'sleep' | null)
 *                                        1.5 s crossfade, same mood = no-op
 *   audio.setAmbience({ hour: 0..24, night: 0..1 })                           cheap, call it every frame
 *   audio.update(dt)                     optional per-frame hook (gives the scheduler extra chances to run)
 *
 * Architecture
 *   - SFX builders are pure functions (ctx, destination, opts) -> absolute end time, so the very same code renders
 *     into an OfflineAudioContext: audio._debugRenderSfx / _debugRenderMix / _debugRenderMusic /
 *     _debugRenderAmbience / _debugRenderBabble (used by tools/audio-check.mjs; call _debugLoadSamples first).
 *   - Chain: buses (sfx / music / ambience, each with a dry and a reverb-send gain) -> master ->
 *     DynamicsCompressor (gentle limiting) -> soft-knee safety limiter -> destination.
 *   - Voice limiting per SFX name (sfxLimits.js) and globally (48); every voice disconnects its nodes when its last
 *     source ends.
 *   - Music loops, ambience beds, random ambience events and babble syllables are driven by a lookahead scheduler
 *     (setInterval 25 ms, 250 ms ahead of ctx.currentTime); it pauses while muted or while the tab is hidden, and
 *     the context is suspended meanwhile.
 */

/* ========================================================================== *
 *  constants & tiny helpers
 * ========================================================================== */

import { SAMPLE_MAP, SAMPLE_GAIN, SAMPLE_MIX } from './sampleMap.js'; // [v33 sfx]
import { makeSampleSfx, loadAllSamples, loadSample, releaseSample, specIds, sampleIds, sampleBuffer, sampleFailures, playedIds } from './samples.js'; // [v33 sfx]
import { SFX_LIMITS } from './sfxLimits.js'; // [v34 sfx]
import { BABBLE_BANKS, TALK_SFX, BABBLE_VOICES, MUSIC_TRACKS, MOOD_MUSIC, AMB_BEDS } from './recordings.js'; // [v34 sfx]

const LS_MUTED = 'tbme.muted';
const LS_VOLUMES = 'tbme.volumes';
const DEFAULT_VOLUMES = Object.freeze({ master: 0.8, sfx: 0.9, music: 0.5, ambience: 0.6 });

const LOOKAHEAD = 0.25; // seconds scheduled ahead of the audio clock (absorbs main-thread hitches)
const TICK_MS = 25; // scheduler tick
const XFADE = 1.5; // music crossfade, seconds
const MAX_VOICES = 48; // global cap of concurrently sounding SFX
const OFFLINE_SR = 44100;

// Per-bus trims (constants folded into the bus gain so that the default slider
// positions land at sensible loudness).
const TRIM = { sfx: 1.35, music: 1.6, amb: 1.6 };

const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
const rr = (a, b) => a + Math.random() * (b - a);
const pick = (a) => a[(Math.random() * a.length) | 0];
const chance = (p) => Math.random() < p;
const num = (v, d) => (typeof v === 'number' && isFinite(v) ? v : d);
const noop = () => {};
const smooth = (a, b, x) => {
  const t = clamp((x - a) / (b - a), 0, 1);
  return t * t * (3 - 2 * t);
};
/** slider position (0..1) -> linear gain. Squared feels closer to even loudness steps. */
const gainCurve = (v) => v * v;

const HAS_DOC = typeof document !== 'undefined';

function lsGet(key) {
  try {
    return window.localStorage.getItem(key);
  } catch (e) {
    return null;
  }
}
function lsSet(key, val) {
  try {
    window.localStorage.setItem(key, val);
  } catch (e) {
    /* private mode / blocked storage */
  }
}
function loadVolumes() {
  const v = { ...DEFAULT_VOLUMES };
  try {
    const raw = lsGet(LS_VOLUMES);
    if (raw) {
      const o = JSON.parse(raw);
      for (const k of Object.keys(v)) if (typeof o[k] === 'number' && isFinite(o[k])) v[k] = clamp(o[k], 0, 1);
    }
  } catch (e) {
    /* corrupt JSON -> defaults */
  }
  return v;
}

// debug counters (also used by the leak check in tools/audio-check.mjs)
const stats = { voices: 0, disposed: 0, notes: 0, dropped: 0, droppedBy: {} };
const drop = (name) => {
  stats.dropped++;
  stats.droppedBy[name] = (stats.droppedBy[name] || 0) + 1;
};
let lastVoice = null;

function makeCurve(n, fn) {
  const c = new Float32Array(n);
  for (let i = 0; i < n; i++) c[i] = fn((i / (n - 1)) * 2 - 1);
  return c;
}
/**
 * Transparent safety limiter after the compressor. A WaveShaper only sees inputs in [-1, 1], so the chain is
 * gain 0.5 -> shaper -> gain 2: the curve below is defined for the *pre-attenuated* signal and behaves like
 * a soft-knee limiter over input +-2 (+6 dB over full scale): identity up to 0.7, then a tanh knee that
 * settles at 0.95.
 */
const SAFE_CURVE = makeCurve(4097, (x) => {
  const v = x * 2;
  const a = Math.abs(v);
  const y = a <= 0.7 ? a : 0.7 + 0.25 * Math.tanh((a - 0.7) / 0.25);
  return (Math.sign(v) * y) / 2;
});

/* ========================================================================== *
 *  Voice (tracked, self-cleaning graph fragment)
 * ========================================================================== */

/**
 * A Voice owns the output gain (volume / pan / reverb send) of one sound plus every node
 * created for it. When the last source node ends, the whole fragment is disconnected.
 */
class Voice {
  constructor(ctx, dest, o, wet = 0, jit = 0) {
    this.ctx = ctx;
    this.t0 = o.when != null ? o.when : ctx.currentTime;
    this.k = (o.pitch > 0 ? o.pitch : 1) * (jit ? 1 + (Math.random() * 2 - 1) * jit : 1);
    this.nodes = [];
    this.live = 0;
    this.end = this.t0;
    this.dead = false;
    this._ended = () => {
      if (--this.live <= 0) this.dispose();
    };
    stats.voices++;
    const out = ctx.createGain();
    out.gain.value = o.volume != null ? o.volume : 1;
    this.nodes.push(out);
    this.out = out;
    let tail = out;
    if (o.pan && ctx.createStereoPanner) {
      const p = ctx.createStereoPanner();
      p.pan.value = clamp(o.pan, -1, 1);
      out.connect(p);
      this.nodes.push(p);
      tail = p;
    }
    tail.connect(dest);
    if (o.rev && wet > 0) this.send(tail, o.rev, wet);
    if (o.sends) for (const s of o.sends) if (s && s[0]) this.send(tail, s[0], s[1]);
    lastVoice = this;
  }

  send(from, to, amt) {
    const g = this.ctx.createGain();
    g.gain.value = amt;
    from.connect(g);
    g.connect(to);
    this.nodes.push(g);
    return g;
  }

  dispose() {
    if (this.dead) return;
    this.dead = true;
    stats.disposed++;
    for (const n of this.nodes) {
      try {
        n.disconnect();
      } catch (e) {
        /* already gone */
      }
    }
    this.nodes.length = 0;
  }

  /** register any node for cleanup */
  add(n) {
    this.nodes.push(n);
    return n;
  }

  gn(v) {
    const g = this.ctx.createGain();
    g.gain.value = v;
    this.nodes.push(g);
    return g;
  }

  /** start + schedule stop of a source node; tracks its lifetime */
  begin(src, t0, t1, off) {
    this.live++;
    src.onended = this._ended;
    this.nodes.push(src);
    if (off != null) src.start(t0, off);
    else src.start(t0);
    src.stop(t1);
    if (t1 > this.end) this.end = t1;
    return src;
  }
}

/* ========================================================================== *
 *  VOICES: recorded syllables (talk SFX + the babble API)
 * ========================================================================== */

// How far the decoder's start differs from the file (MP3 priming kept or trimmed), per babble bank, in seconds.
const bankShift = {};

/** the decoded sprite of a babble bank, its syllables sorted into dark / mid / bright vowel groups */
function bankOf(key, ctx) {
  const B = BABBLE_BANKS[key];
  if (!B) return null;
  const buf = sampleBuffer(B.id);
  if (!buf) {
    if (ctx) loadSample(B.id, ctx);
    return null;
  }
  if (!B.groups) {
    const segs = B.segs.map(([o, d, cen], i) => ({ i, o, d, cen }));
    const byCen = [...segs].sort((a, b) => a.cen - b.cen), n = byCen.length;
    B.groups = { dark: byCen.slice(0, Math.ceil(n / 3)), mid: byCen.slice(Math.floor(n / 3), Math.ceil((2 * n) / 3)), bright: byCen.slice(Math.floor((2 * n) / 3)) };
    B.all = segs;
    B.last = -1;
  }
  if (bankShift[B.id] == null) {
    // first sample above 5 % of the peak = the first syllable's onset; the difference to the file is the delay
    const d = buf.getChannelData(0);
    let pk = 0;
    for (let i = 0; i < d.length; i++) if (Math.abs(d[i]) > pk) pk = Math.abs(d[i]);
    let on = 0;
    while (on < d.length && Math.abs(d[on]) <= pk * 0.05) on++;
    const shift = on / buf.sampleRate - B.onset;
    bankShift[B.id] = shift > 0.004 && shift < 0.1 ? shift : 0;
  }
  return { B, buf, shift: bankShift[B.id] };
}

const VOWEL_GROUP = { i: 'bright', e: 'bright', x: 'bright', a: 'mid', n: 'mid', o: 'dark', u: 'dark' };

/** a random syllable (of the vowel group of `vw` when given), never the same one twice in a row */
function pickSyllable(bank, vw) {
  const B = bank.B;
  const list = (vw && B.groups[VOWEL_GROUP[vw]]) || B.all;
  let s = pick(list);
  if (s.i === B.last && list.length > 1) s = list[(list.indexOf(s) + 1 + ((Math.random() * (list.length - 1)) | 0)) % list.length];
  B.last = s.i;
  return s;
}

/**
 * Plays one recorded syllable as a Voice at absolute time `when`.
 *   rate: playback rate (r1 = rate at the end, for a rising / falling contour), len: longest length heard (s),
 *   fade: release at the cut. Returns the Voice.
 */
function playSyllable(ctx, dest, when, bank, seg, o) {
  const v = new Voice(ctx, dest, { when, volume: o.volume, pan: o.pan, rev: o.rev }, o.wet || 0, 0);
  const r0 = Math.max(0.1, o.rate), r1 = Math.max(0.1, o.r1 || o.rate);
  const off = Math.min(seg.o + bank.shift, bank.buf.duration - 0.02);
  const dur = Math.max(0.02, Math.min((seg.d * 2) / (r0 + r1), o.len || 9));
  const src = ctx.createBufferSource();
  src.buffer = bank.buf;
  src.playbackRate.setValueAtTime(r0, v.t0);
  if (r1 !== r0) src.playbackRate.linearRampToValueAtTime(r1, v.t0 + dur);
  const g = v.gn(1);
  const fade = Math.min(o.fade || 0.03, dur * 0.5);
  if (dur < (seg.d * 2) / (r0 + r1) - 0.005) {
    g.gain.setValueAtTime(1, v.t0 + dur - fade);
    g.gain.linearRampToValueAtTime(0.0001, v.t0 + dur);
  }
  src.connect(g);
  g.connect(v.out);
  v.begin(src, v.t0, v.t0 + dur + 0.005, off);
  const pid = bank.B.id + '#' + seg.i;
  playedIds[pid] = (playedIds[pid] || 0) + 1;
  return v;
}

/** fox_talk / bear_talk / st_blip / ln_word: one random syllable of a bank (o.pitch scales the rate) */
function makeTalkSfx(t) {
  return function talkSfx(ctx, dest, o) {
    const when = o.when != null ? o.when : ctx.currentTime;
    const bank = bankOf(t.bank, ctx);
    if (!bank) return when + 0.1; // sprite still decoding: a missed syllable of chatter is fine
    const rate = t.rate * (o.pitch > 0 ? o.pitch : 1) * (1 + (Math.random() * 2 - 1) * t.j);
    const v = playSyllable(ctx, dest, when, bank, pickSyllable(bank, null), { rate, len: t.len, volume: o.volume, pan: o.pan, rev: o.rev, wet: t.wet, fade: Math.min(0.05, t.len * 0.3) });
    return v.end;
  };
}

/* ---- the babble planner: text -> timeline of syllables ------------------------------------------ */

const VOICES = BABBLE_VOICES;
const BABBLE_VOICE_NAMES = Object.freeze(Object.keys(VOICES));
const VOWEL_KEYS = ['a', 'e', 'i', 'o', 'u', 'x', 'n'];
const BABBLE_MAX = 1500; // characters considered per call
const LETTER_RE = /[\p{L}\p{N}]/u;

/**
 * Turns a text into a list of syllable events (one per letter/digit; spaces and punctuation only make gaps).
 * Deterministic in timing so `total` is exactly what the caller is told; pitch/loudness get an intonation:
 * a question rises at the end, an exclamation is louder and higher, a statement falls, commas lift slightly.
 * -> { evs: [{ t, dur, rel, c, vw, pm, g, arc }], total }
 */
function planBabble(voice, text, cps) {
  const P = VOICES[voice];
  if (!P) return null;
  const chars = Array.from(String(text == null ? '' : text).slice(0, BABBLE_MAX));
  const period = 1 / (clamp(cps, 2, 40) * P.speed);
  const sents = [], evs = [];
  let cur = null, word = null, shift = 0, pause = 0, t = 0;
  for (let ci = 0; ci < chars.length; ci++) {
    const ch = chars[ci];
    if (LETTER_RE.test(ch)) {
      if (!cur || cur.closed) {
        cur = { evs: [], kind: '', closed: false };
        sents.push(cur);
      }
      if (!word) {
        word = [];
        shift = clamp(shift * 0.6 + rr(-1.6, 1.6), -3, 3);
      }
      t += pause * period;
      pause = 0;
      const ev = { t, ch: ch.toLowerCase(), upper: ch !== ch.toLowerCase(), word, wi: word.length, shift, sent: cur, si: cur.evs.length, phraseEnd: false };
      word.push(ev);
      cur.evs.push(ev);
      evs.push(ev);
      t += period;
    } else if ((ch === "'" || ch === '’') && word && ci + 1 < chars.length && LETTER_RE.test(chars[ci + 1])) {
      continue; // don't => one word
    } else {
      word = null;
      if (ch === ',' || ch === ';' || ch === ':' || ch === '—' || ch === '–') {
        pause = Math.max(pause, 2.2);
        if (evs.length) evs[evs.length - 1].phraseEnd = true;
      } else if (ch === '.' || ch === '!' || ch === '?' || ch === '…' || ch === '\n') {
        pause = Math.max(pause, ch === '\n' ? 4 : 4.5);
        if (cur) {
          cur.closed = true;
          if (ch === '!') cur.kind = '!';
          else if (ch === '?') cur.kind = cur.kind === '!' ? '!' : '?';
          else if (!cur.kind) cur.kind = '.';
        }
      } else if (/\s/.test(ch)) pause = Math.max(pause, 0.45);
      else pause = Math.max(pause, 0.3);
    }
  }
  const rel = clamp(period * 0.5, 0.02, 0.06);
  for (const ev of evs) {
    const c0 = ev.ch, isV = 'aeiou'.includes(c0);
    // vowel quality from the letter; consonants borrow the vowel that follows (or precedes) them in the word
    let vw = null, c = null;
    if (isV) vw = c0 === 'a' && chance(0.3) ? 'x' : c0;
    else if (c0 === 'y' && ev.wi > 0) vw = 'i';
    else {
      c = /[a-z]/.test(c0) ? c0 : null;
      const w = ev.word;
      for (let d = 1; d <= 3 && !vw; d++) {
        const nx = w[ev.wi + d];
        if (nx && 'aeiou'.includes(nx.ch)) vw = nx.ch;
      }
      for (let d = 1; d <= 2 && !vw; d++) {
        const pv = w[ev.wi - d];
        if (pv && 'aeiou'.includes(pv.ch)) vw = pv.ch;
      }
      if (!vw) vw = c ? 'n' : VOWEL_KEYS[c0.charCodeAt(0) % VOWEL_KEYS.length];
    }
    // intonation
    const s = ev.sent, L = s.evs.length, x = L > 1 ? ev.si / (L - 1) : 1;
    let semi = ev.shift + (((c0.charCodeAt(0) * 7) % 5) - 2) * 0.45 + rr(-0.35, 0.35), g = 1, arc = 0;
    if (ev.wi === 0) {
      semi += 1.5;
      g *= 1.15;
    } else if (ev.wi === 1) semi += 0.5;
    if (s.kind === '?') {
      semi += 5.5 * smooth(0.5, 1, x);
      if (x > 0.8) arc = 1;
    } else if (s.kind === '!') {
      semi += 1 + 2.5 * smooth(0.55, 1, x);
      g *= 1.18 + 0.3 * smooth(0.5, 1, x);
      arc = x > 0.85 ? -1 : 0;
    } else if (s.kind === '.') semi -= 0.8 * x + 2.6 * smooth(0.75, 1, x);
    else semi -= 0.5 * x;
    if (ev.phraseEnd) {
      semi += 1.2;
      arc = 1;
    }
    if (ev.upper && ev.word.length > 1 && ev.word.every((e) => e.upper)) g *= 1.3;
    if (!isV) g *= 0.88;
    ev.pm = Math.pow(2, semi / 12);
    ev.g = g;
    ev.arc = arc;
    ev.vw = vw;
    ev.c = c;
    ev.dur = clamp(period * (isV ? 0.78 : 0.62), 0.03, 0.17);
    ev.rel = rel;
    if (ev.t > 0) ev.t = Math.max(0, ev.t + rr(-0.04, 0.04) * period);
  }
  const last = evs[evs.length - 1];
  return { evs, total: last ? last.t + last.dur + rel : 0, rel };
}

/** plays one planned syllable at absolute time `when` (shared by the live scheduler and the offline renderer) */
function babbleSyllable(ctx, dest, when, ev, name, pitch, volume, rev) {
  const P = VOICES[name];
  const bank = bankOf(P.bank, ctx);
  if (!bank) return null;
  const base = P.rate * pitch * ev.pm * (1 + (Math.random() * 2 - 1) * 0.025);
  const c = ev.arc > 0 ? [0.98, 1.1] : ev.arc < 0 ? [1.04, 0.9] : [1.01, 0.98];
  return playSyllable(ctx, dest, when, bank, pickSyllable(bank, ev.vw), {
    rate: base * c[0], r1: base * c[1], len: ev.dur + ev.rel, fade: ev.rel, volume: volume * ev.g * P.trim, rev, wet: 0.05,
  });
}

/* ========================================================================== *
 *  SFX table: every name plays recordings
 * ========================================================================== */

const SFX_KIT = { Voice, rr };
const SFX = {};
const limits = (name) => SFX_LIMITS[name] || [3, 0.05];
const addSampled = (name) => {
  const spec = SAMPLE_MAP[name], [max, gap] = limits(name);
  SFX[name] = { max, gap, g: (SAMPLE_GAIN[name] ?? 1) * (SAMPLE_MIX[name] ?? 1), fn: makeSampleSfx(spec, SFX_KIT), ids: specIds(spec) };
};
const addTalk = (name) => {
  const t = TALK_SFX[name], [max, gap] = limits(name);
  SFX[name] = { max, gap, g: t.g, fn: makeTalkSfx(t), ids: [BABBLE_BANKS[t.bank].id] };
};
for (const name of Object.keys(SFX_LIMITS)) {
  if (SAMPLE_MAP[name]) addSampled(name);
  else if (TALK_SFX[name]) addTalk(name);
}
for (const name of Object.keys(SAMPLE_MAP)) if (!SFX[name]) addSampled(name);
for (const name of Object.keys(TALK_SFX)) if (!SFX[name]) addTalk(name);
// the clips of the most-used names (and the babble sprites + reverb) decode first after the unlock
const SAMPLE_FIRST = [
  'ir_forest',
  ...Object.values(BABBLE_BANKS).map((b) => b.id),
  ...['click', 'hover', 'open', 'close', 'coin', 'coins', 'splash', 'plop', 'pop_in', 'paper', 'page', 'grab', 'drop', 'whoosh', 'error', 'buy', 'chomp', 'heart'].flatMap((n) => (SFX[n] && SFX[n].ids) || []),
];
const SFX_NAMES = Object.freeze(Object.keys(SFX));

/* ========================================================================== *
 *  MUSIC: recorded loops, one per mood group
 * ========================================================================== */

const MOODS = MOOD_MUSIC;
const MOOD_NAMES = Object.freeze(Object.keys(MOODS));
const KEEP_TRACKS = 2; // decoded music loops kept in memory (the playing one + the last one)
const recentTracks = [];

/** mark a track as used; forget the decoded PCM of tracks that dropped out of the recent list */
function touchTrack(id) {
  const i = recentTracks.indexOf(id);
  if (i >= 0) recentTracks.splice(i, 1);
  recentTracks.unshift(id);
  while (recentTracks.length > KEEP_TRACKS) {
    const old = recentTracks.pop();
    if (!(S.cur && S.cur.track === old) && !S.fading.some((m) => m.track === old)) releaseSample(old);
  }
}

/** instantiate a mood on a music bus: gains start at 0 (see fadeMood); the loop starts once it is decoded */
function createMood(name, ctx, bus) {
  const def = MOODS[name], tr = MUSIC_TRACKS[def.track];
  const dry = ctx.createGain(), wet = ctx.createGain(); // crossfade gains (0 -> 1); wet is unused (the recordings carry their own room)
  const ld = ctx.createGain(); // level trim
  dry.gain.value = 0;
  wet.gain.value = 0;
  ld.gain.value = def.level;
  dry.connect(ld);
  ld.connect(bus.dry);
  const nodes = [];
  let src = null, born = ctx.currentTime;
  if (!sampleBuffer(def.track)) loadSample(def.track, ctx);
  if (ctx.state !== 'closed' && S.ctx === ctx) touchTrack(def.track);
  const gen = {
    stepDur: 0.25,
    nodes,
    step(i, t) {
      if (src) return;
      const buf = sampleBuffer(def.track);
      if (!buf) return;
      src = ctx.createBufferSource();
      src.buffer = buf;
      src.loop = true;
      src.loopStart = tr.pad;
      src.loopEnd = tr.pad + tr.loop;
      const sg = ctx.createGain();
      const late = t - born > 0.4; // decoded after the crossfade began: fade it in instead of a hard start
      sg.gain.setValueAtTime(late ? 0 : 1, t);
      if (late) sg.gain.linearRampToValueAtTime(1, t + 1.2);
      src.connect(sg);
      sg.connect(dry);
      nodes.push(src, sg);
      src.start(t, tr.pad);
      stats.notes++;
      playedIds[def.track] = (playedIds[def.track] || 0) + 1;
    },
    stop() {
      try {
        if (src) src.stop();
      } catch (e) {
        /* already stopped */
      }
    },
  };
  return { name, track: def.track, gen, out: { dry, wet }, dry, wet, trim: [ld], i: 0, nextTime: 0, disposeAt: Infinity };
}

/** equal-power-ish fade using chained linear ramps (robust across browsers) */
function fadeMood(m, ctx, from, to, dur, at) {
  const t = at != null ? at : ctx.currentTime;
  for (const g of [m.dry.gain, m.wet.gain]) {
    try {
      g.cancelScheduledValues(t);
      g.setValueAtTime(from, t);
      const N = 12;
      for (let j = 1; j <= N; j++) {
        const x = j / N;
        const e = to > from ? Math.sin((x * Math.PI) / 2) : Math.cos((x * Math.PI) / 2);
        g.linearRampToValueAtTime(to > from ? from + (to - from) * e : to + (from - to) * e, t + dur * x);
      }
    } catch (e) {
      /* ignore */
    }
  }
}

function disposeMood(m) {
  if (m.gen.stop) m.gen.stop();
  const all = [m.dry, m.wet, ...m.trim, ...(m.gen.nodes || [])];
  for (const n of all) {
    try {
      n.disconnect();
    } catch (e) {
      /* ignore */
    }
  }
}

/* ========================================================================== *
 *  AMBIENCE: looped field recordings crossfaded by hour + darkness, recorded one-shots (loon, owl, water)
 * ========================================================================== */

/** how much of each bed plays for a clock + darkness (equal-power mix of day / evening / night, water always) */
function ambMix(hour, night) {
  const day = (1 - night) * smooth(4.5, 7, hour) * (1 - smooth(18, 20.5, hour));
  const nightW = smooth(0.45, 0.9, night);
  const dusk = smooth(16.5, 18.5, hour) * (1 - smooth(21.5, 23.5, hour));
  const evening = Math.max(dusk, smooth(0.12, 0.5, night)) * (1 - nightW);
  let d = day * (1 - 0.6 * evening), e = evening, n = nightW;
  const p = Math.sqrt(d * d + e * e + n * n);
  if (p < 0.05) n = 1;
  else {
    d /= p;
    e /= p;
    n /= p;
  }
  return { day: d, evening: e, night: n, water: 1 - 0.15 * night };
}

function createBeds(ctx, bus) {
  const nodes = [];
  const out = ctx.createGain();
  out.gain.value = 1;
  out.connect(bus.dry); // dry only: keeps the reverb tail idle when nothing else plays
  nodes.push(out);
  const beds = Object.entries(AMB_BEDS).map(([key, d]) => {
    const g = ctx.createGain();
    g.gain.value = 0;
    g.connect(out);
    nodes.push(g);
    if (!sampleBuffer(d.id)) loadSample(d.id, ctx);
    return { key, d, g, src: null, target: 0, applied: -1 };
  });
  let connected = true;
  return {
    out,
    nodes,
    /** disconnect from the graph while the ambience volume is zero: nothing gets processed then */
    setEnabled(on) {
      if (on === connected) return;
      connected = on;
      try {
        if (on) out.connect(bus.dry);
        else out.disconnect();
      } catch (e) {
        /* ignore */
      }
    },
    /** new clock / darkness: the beds glide to their new levels on the next update */
    setLevels(hour, night) {
      const mix = ambMix(hour, night);
      for (const b of beds) b.target = mix[b.key] * b.d.level;
    },
    mix: () => Object.fromEntries(beds.map((b) => [b.key, +b.target.toFixed(3)])),
    /** start the loops once decoded and glide their gains; cheap, call from the scheduler tick */
    update(now, instant) {
      for (const b of beds) {
        if (!b.src) {
          const buf = sampleBuffer(b.d.id);
          if (!buf) continue;
          const s = ctx.createBufferSource();
          s.buffer = buf;
          s.loop = true;
          s.loopStart = b.d.pad;
          s.loopEnd = b.d.pad + b.d.loop;
          s.connect(b.g);
          s.start(now + 0.01, b.d.pad + (instant ? 0 : Math.random() * b.d.loop)); // random phase: beds never line up
          nodes.push(s);
          b.src = s;
          playedIds[b.d.id] = (playedIds[b.d.id] || 0) + 1;
          b.applied = -1;
        }
        if (Math.abs(b.target - b.applied) > 0.002) {
          try {
            if (instant) b.g.gain.setValueAtTime(b.target, now);
            else b.g.gain.setTargetAtTime(b.target, now, b.applied < 0 ? 0.6 : 2.5);
          } catch (e) {
            b.g.gain.value = b.target;
          }
          b.applied = b.target;
        }
      }
    },
  };
}

const OWL = makeSampleSfx({ s: 'amb_owl', j: 0.05, rev: 0.4 }, SFX_KIT);

function ambOwl(ctx, bus, t) {
  return OWL(ctx, bus.dry, { when: t, volume: 0.55, pitch: rr(0.95, 1.04), pan: rr(-0.7, 0.7), rev: bus.wet });
}

function ambLoon(ctx, bus, t) {
  return SFX.loon.fn(ctx, bus.dry, { when: t, volume: 0.6 * SFX.loon.g, pitch: rr(0.94, 1.06), pan: rr(-0.7, 0.7), rev: bus.wet });
}

function ambPlip(ctx, bus, t) {
  return SFX.bubble.fn(ctx, bus.dry, { when: t, volume: rr(0.3, 0.6) * SFX.bubble.g, pitch: rr(0.8, 1.2), pan: rr(-0.8, 0.8), rev: bus.wet });
}

/** event rates (per second) derived from the clock + darkness */
function ambFactors(hour, night) {
  const dusk = smooth(16.5, 18.5, hour) * (1 - smooth(20.5, 21.5, hour));
  return {
    owl: 0.05 * smooth(0.6, 0.95, night),
    loon: 0.012 * Math.max(dusk * 0.6, smooth(0.35, 0.8, night)), // rarer than the game's own scripted loons
  };
}

function newAmbState() {
  return { hour: 12, night: 0, lastApply: 0, lastTick: 0, owlCool: 0, loonCool: 0 };
}

/** one scheduler step of the random ambience one-shots (shared by live + offline) */
function ambStep(ctx, bus, A, now, dt) {
  if (dt <= 0) return;
  const f = ambFactors(A.hour, A.night);
  const T = now + 0.02;
  if (f.owl > 0 && now > A.owlCool && Math.random() < f.owl * dt) {
    ambOwl(ctx, bus, T);
    A.owlCool = now + 12;
  }
  if (f.loon > 0 && now > A.loonCool && Math.random() < f.loon * dt) {
    ambLoon(ctx, bus, T);
    A.loonCool = now + 30;
  }
  if (Math.random() < 0.07 * dt) ambPlip(ctx, bus, T);
}

/* ========================================================================== *
 *  RIG: master chain, buses, reverb
 * ========================================================================== */

const REVERB_RETURN = 0.55;
const irCache = new WeakMap();

/** the decoded impulse response at the sample rate of `ctx` (a ConvolverNode needs both to match) */
function irFor(ctx) {
  const src = sampleBuffer('ir_forest');
  if (!src) return null;
  if (src.sampleRate === ctx.sampleRate) return src;
  let ir = irCache.get(ctx);
  if (ir) return ir;
  const k = src.sampleRate / ctx.sampleRate, n = Math.floor(src.length / k);
  ir = ctx.createBuffer(src.numberOfChannels, n, ctx.sampleRate);
  for (let c = 0; c < src.numberOfChannels; c++) {
    const a = src.getChannelData(c), b = ir.getChannelData(c);
    for (let i = 0; i < n; i++) {
      const x = i * k, j = x | 0, f = x - j;
      b[i] = a[j] * (1 - f) + (a[j + 1] || 0) * f;
    }
  }
  irCache.set(ctx, ir);
  return ir;
}

/**
 * sfx/music/amb buses each have a dry and a wet (reverb send) gain that follow the same volume.
 * master -> DynamicsCompressor (gentle limiting) -> [transparent soft-knee safety limiter] -> destination
 */
function createRig(ctx, opts = {}) {
  const master = ctx.createGain();
  const comp = ctx.createDynamicsCompressor();
  comp.threshold.value = -10;
  comp.knee.value = 14;
  comp.ratio.value = 3.5;
  comp.attack.value = 0.005;
  comp.release.value = 0.25;
  master.connect(comp);
  let last = comp;
  if (opts.safety !== false) {
    const pre = ctx.createGain(), safe = ctx.createWaveShaper(), post = ctx.createGain();
    pre.gain.value = 0.5;
    post.gain.value = 2;
    safe.curve = SAFE_CURVE;
    comp.connect(pre);
    pre.connect(safe);
    safe.connect(post);
    last = post;
  }
  last.connect(ctx.destination);

  const revIn = ctx.createGain();
  const hp = ctx.createBiquadFilter();
  hp.type = 'highpass';
  hp.frequency.value = 320;
  hp.Q.value = 0.5;
  const conv = ctx.createConvolver();
  // the recorded forest impulse response (samples/ir_forest.mp3); the reverb stays silent until it is decoded
  const attachReverb = () => {
    if (conv.buffer) return true;
    const ir = irFor(ctx);
    if (ir) conv.buffer = ir;
    return !!ir;
  };
  if (!opts.deferReverb) attachReverb();
  const revOut = ctx.createGain();
  revOut.gain.value = REVERB_RETURN;
  revIn.connect(hp);
  hp.connect(conv);
  conv.connect(revOut);
  revOut.connect(master);

  const bus = () => {
    const dry = ctx.createGain(), wet = ctx.createGain();
    dry.connect(master);
    wet.connect(revIn);
    return { dry, wet };
  };
  return { ctx, master, comp, last, revIn, revOut, attachReverb, buses: { sfx: bus(), music: bus(), amb: bus() } };
}

/** push volume settings into the rig (tc = smoothing time constant, 0 = immediate) */
function applyRigVolumes(rig, vols, tc, silent) {
  const t = rig.ctx.currentTime;
  const set = (p, v) => {
    try {
      if (tc > 0) p.setTargetAtTime(v, t, tc);
      else p.value = v;
    } catch (e) {
      /* ignore */
    }
  };
  set(rig.master.gain, silent ? 0 : gainCurve(vols.master));
  const s = TRIM.sfx * gainCurve(vols.sfx), m = TRIM.music * gainCurve(vols.music), a = TRIM.amb * gainCurve(vols.ambience);
  set(rig.buses.sfx.dry.gain, s);
  set(rig.buses.sfx.wet.gain, s);
  set(rig.buses.music.dry.gain, m);
  set(rig.buses.music.wet.gain, m);
  set(rig.buses.amb.dry.gain, a);
  set(rig.buses.amb.wet.gain, a);
}


/* ========================================================================== *
 *  ENGINE (singleton state + public API)
 * ========================================================================== */

const S = {
  ctx: null,
  rig: null,
  beds: null,
  unlocked: false,
  muted: lsGet(LS_MUTED) === '1',
  hidden: HAS_DOC ? !!document.hidden : false,
  resumeUntil: 0,
  vols: loadVolumes(),
  want: null, // requested mood
  cur: null, // sounding mood instance
  fading: [], // moods fading out
  timer: 0,
  suspendTimer: 0,
  suspending: false, // a ctx.suspend() is in flight (state still reads 'running' until it lands)
  live: [], // sounding SFX: { name, end }
  babbles: [], // talking characters: { name, plan, i, t0, pitch, volume, voices }
  counts: {},
  lastStart: {},
  amb: newAmbState(),
  analyser: null,
  samples: null, // [v33 sfx] result of the background clip decode
};

let warned = false;
/** a real bug in a timer/builder must not fail silently, but must never spam the console either */
function reportOnce(e) {
  if (warned) return;
  warned = true;
  try {
    console.warn('[audio]', e);
  } catch (err) {
    /* no console */
  }
}

const nowMs = () => (typeof performance !== 'undefined' && performance.now ? performance.now() : Date.now());
const wantRunning = () => S.unlocked && !S.muted && !S.hidden;
const AUDIBLE = 0.001; // slider positions below this count as "off": skip the work entirely
const sfxOn = () => S.vols.master > AUDIBLE && S.vols.sfx > AUDIBLE;
const musicOn = () => S.vols.master > AUDIBLE && S.vols.music > AUDIBLE;
const ambienceOn = () => S.vols.master > AUDIBLE && S.vols.ambience > AUDIBLE;

function ensureContext() {
  if (S.ctx) return S.ctx;
  const AC = typeof window !== 'undefined' ? window.AudioContext || window.webkitAudioContext : null;
  if (!AC) return null;
  let ctx = null;
  try {
    ctx = new AC({ latencyHint: 'interactive' });
  } catch (e) {
    try {
      ctx = new AC();
    } catch (e2) {
      return null;
    }
  }
  S.ctx = ctx;
  S.rig = createRig(ctx, { safety: true, deferReverb: true });
  applyRigVolumes(S.rig, S.vols, 0, S.muted || S.hidden);
  S.amb.lastTick = ctx.currentTime;
  try {
    // the system may suspend/interrupt us (autoplay policy, iOS calls...): try to come back on our own
    ctx.onstatechange = () => {
      if (wantRunning() && !S.suspending && ctx.state !== 'running' && ctx.state !== 'closed') safeResume();
    };
  } catch (e) {
    /* ignore */
  }
  // Fetching + decoding the recordings is kept out of the user-gesture handler, in small timer tasks: the clips
  // (reverb impulse and babble sprites first), then the ambience loops. Until then: no reverb / no beds.
  setTimeout(() => {
    try {
      loadAllSamples(ctx, SAMPLE_FIRST).then((r) => (S.samples = r)); // [v33 sfx]
      loadSample('ir_forest', ctx).then(() => {
        if (S.rig && S.ctx === ctx) S.rig.attachReverb();
      });
    } catch (e) {
      reportOnce(e);
    }
    setTimeout(() => {
      try {
        if (S.ctx === ctx && !S.beds) {
          S.beds = createBeds(ctx, S.rig.buses.amb);
          S.beds.setLevels(S.amb.hour, S.amb.night);
          S.beds.setEnabled(ambienceOn());
        }
      } catch (e) {
        reportOnce(e);
      }
    }, 0);
  }, 0);
  return ctx;
}

function safeResume() {
  const c = S.ctx;
  if (!c || c.state === 'closed') return;
  try {
    S.resumeUntil = nowMs() + 500; // sounds requested during the first moments after a gesture are allowed
    const p = c.resume();
    if (p && p.catch) p.catch(noop);
  } catch (e) {
    /* ignore */
  }
}

function startTimer() {
  if (S.timer || typeof setInterval === 'undefined') return;
  S.timer = setInterval(tick, TICK_MS);
}
function stopTimer() {
  if (S.timer) clearInterval(S.timer);
  S.timer = 0;
}

/** reconcile context running state, master gain and scheduler with unlocked/muted/hidden */
function syncRun() {
  const ctx = S.ctx;
  if (!ctx) return;
  try {
    const on = wantRunning();
    applyRigVolumes(S.rig, S.vols, 0.02, !on);
    if (S.suspendTimer) {
      clearTimeout(S.suspendTimer);
      S.suspendTimer = 0;
    }
    if (on) {
      // resume() queues behind an in-flight suspend(), so mute -> quick unmute always ends up running
      if (ctx.state !== 'running' || S.suspending) safeResume();
      S.amb.lastTick = ctx.currentTime;
      startTimer();
      syncMusic();
    } else {
      stopTimer();
      S.babbles.length = 0; // a line of dialogue must not resume mid-sentence after a mute / tab switch
      S.suspendTimer = setTimeout(() => {
        S.suspendTimer = 0;
        if (!wantRunning() && S.ctx && S.ctx.state === 'running') {
          try {
            S.suspending = true;
            const done = () => {
              S.suspending = false;
            };
            const p = S.ctx.suspend();
            if (p && p.then) p.then(done, done);
            else done();
          } catch (e) {
            S.suspending = false;
          }
        }
      }, 300);
    }
  } catch (e) {
    /* never throw */
  }
}

function syncMusic() {
  const ctx = S.ctx;
  if (!ctx || !S.unlocked) return;
  const cur = S.cur ? S.cur.name : null;
  if (cur === S.want) return;
  const now = ctx.currentTime;
  const track = S.want ? MOODS[S.want].track : null;
  if (S.cur && S.cur.track === track) {
    // [v34 sfx] same recording (title -> morning, day -> sheet ...): keep it playing, only glide to the new level
    S.cur.name = S.want;
    S.cur.trim[0].gain.setTargetAtTime(MOODS[S.want].level, now, XFADE / 3);
    return;
  }
  const back = track ? S.fading.find((f) => f.track === track) : null;
  if (S.cur) {
    const old = S.cur;
    fadeMood(old, ctx, clamp(old.dry.gain.value, 0, 1), 0, XFADE, now);
    old.disposeAt = now + XFADE + 0.4;
    S.fading.push(old);
    S.cur = null;
  }
  while (S.fading.length > 3) disposeMood(S.fading.shift());
  if (S.want && back && S.fading.includes(back)) {
    // [v34 sfx] the wanted recording is still fading out: bring it back instead of restarting it
    const m = S.fading.splice(S.fading.indexOf(back), 1)[0];
    m.name = S.want;
    m.disposeAt = Infinity;
    m.trim[0].gain.setTargetAtTime(MOODS[S.want].level, now, XFADE / 3);
    fadeMood(m, ctx, clamp(m.dry.gain.value, 0, 1), 1, XFADE, now);
    touchTrack(m.track);
    S.cur = m;
  } else if (S.want) {
    const m = createMood(S.want, ctx, S.rig.buses.music);
    fadeMood(m, ctx, 0, 1, XFADE, now);
    m.nextTime = now + 0.06;
    S.cur = m;
  }
}

/** lookahead scheduler: runs every TICK_MS, schedules music + ambience events ahead of the audio clock */
function tick() {
  const ctx = S.ctx;
  if (!ctx || ctx.state !== 'running') return; // frozen clock -> nothing to schedule
  try {
    const now = ctx.currentTime;
    for (let i = S.fading.length - 1; i >= 0; i--) {
      if (now >= S.fading[i].disposeAt) {
        disposeMood(S.fading[i]);
        S.fading.splice(i, 1);
      }
    }
    pumpBabbles(ctx, now);
    const m = S.cur;
    if (m && !musicOn()) {
      m.nextTime = now + 0.05; // music slider at zero: no notes, no CPU; picks up again when raised
    } else if (m) {
      if (m.nextTime < now - 0.35) m.nextTime = now + 0.05; // main thread stalled: resync instead of a note burst
      const horizon = now + LOOKAHEAD;
      let guard = 0;
      while (m.nextTime < horizon && guard++ < 40) {
        // A step that is already clearly late (main thread stalled) is skipped instead of being played in a
        // flam-like burst; bar starts always run so chords/motifs stay in sync with the bar grid.
        if (m.nextTime > now - 0.06 || m.i % (m.gen.bar || 16) === 0) m.gen.step(m.i, Math.max(m.nextTime, now + 0.01));
        m.i++;
        m.nextTime += m.gen.stepDur;
      }
    }
    if (S.beds) {
      S.beds.update(now);
      if (ambienceOn()) {
        const A = S.amb;
        ambStep(ctx, S.rig.buses.amb, A, now, clamp(now - A.lastTick, 0, 0.25));
      }
    }
    S.amb.lastTick = now;
  } catch (e) {
    reportOnce(e); /* never throw from a timer */
  }
}

/* ---- public API -------------------------------------------------------- */

/**
 * Call from any user gesture (pointerdown / keydown / click ...). Creates the AudioContext on first use and
 * resumes it inside the gesture (required by iOS Safari and Chrome's autoplay policy). Safe to call any number of
 * times; later calls only recover a context that the system suspended or interrupted.
 */
function unlock() {
  try {
    const ctx = ensureContext();
    if (!ctx) return;
    if (!S.unlocked) {
      S.unlocked = true;
      safeResume();
      try {
        // iOS Safari: a started (silent) source inside the gesture fully unlocks output
        const b = ctx.createBuffer(1, 1, 22050), src = ctx.createBufferSource();
        src.buffer = b;
        src.connect(ctx.destination);
        src.start(0);
      } catch (e) {
        /* ignore */
      }
      syncMusic();
      syncRun();
    } else if (wantRunning() && ctx.state !== 'running') {
      safeResume(); // e.g. iOS 'interrupted' after a phone call / backgrounding
    }
  } catch (e) {
    /* never throw */
  }
}

function prune(now) {
  const L = S.live;
  let j = 0;
  for (let i = 0; i < L.length; i++) {
    if (L[i].end > now) L[j++] = L[i];
    else S.counts[L[i].name]--;
  }
  L.length = j;
}

function play(name, opts) {
  try {
    const ctx = S.ctx;
    if (!ctx || !S.unlocked || S.muted || S.hidden || !sfxOn()) return;
    if (ctx.state !== 'running' && nowMs() > S.resumeUntil) return;
    const def = SFX[name];
    if (!def) return;
    const o = opts || {};
    const volume = clamp(num(o.volume, 1), 0, 2);
    if (volume < 0.0005) return;
    const pitch = clamp(num(o.pitch, 1), 0.25, 4); // keeps every partial below Nyquist
    const pan = clamp(num(o.pan, 0), -1, 1);
    const delay = clamp(num(o.delay, 0), 0, 60);
    const now = ctx.currentTime;
    const when = now + delay + 0.004;
    prune(now);
    if (S.live.length >= MAX_VOICES || (S.counts[name] || 0) >= def.max) {
      drop(name);
      return;
    }
    const last = S.lastStart[name];
    if (last != null && Math.abs(when - last) < def.gap) {
      drop(name);
      return;
    }
    S.lastStart[name] = when;
    const bus = S.rig.buses.sfx;
    let end;
    try {
      end = def.fn(ctx, bus.dry, { when, volume: volume * def.g, pitch, pan, rev: bus.wet });
    } catch (e) {
      reportOnce(e);
      if (lastVoice) lastVoice.dispose(); // half-built graph -> release it
      return;
    }
    S.live.push({ name, end: num(end, when + 1) });
    S.counts[name] = (S.counts[name] || 0) + 1;
  } catch (e) {
    /* never throw */
  }
}

/* ---- babble: talking characters --------------------------------------------------------------------- */

/** schedules the syllables of every talking character that fall inside the lookahead window */
function pumpBabbles(ctx, now) {
  const B = S.babbles;
  if (!B.length) return;
  const bus = S.rig.buses.sfx, horizon = now + LOOKAHEAD;
  for (let j = B.length - 1; j >= 0; j--) {
    const b = B[j], evs = b.plan.evs;
    let guard = 0;
    while (b.i < evs.length && b.t0 + evs[b.i].t < horizon && guard++ < 24) {
      const ev = evs[b.i++], at = b.t0 + ev.t;
      if (at < now - 0.04) continue; // already in the past (stalled main thread): skip it, stay in sync with the text
      const v = babbleSyllable(ctx, bus.dry, Math.max(at, now + 0.004), ev, b.name, b.pitch, b.volume, bus.wet);
      if (v) b.voices.push(v); // (null while the voice's syllables are still decoding)
    }
    if (b.voices.length > 12) b.voices = b.voices.filter((v) => v.end > now);
    if (b.i >= evs.length && now > b.t0 + b.plan.total + 0.1) B.splice(j, 1);
  }
}

/** quick fade-out of everything a talking character has scheduled */
function hushBabble(b, now) {
  for (const v of b.voices) {
    try {
      v.out.gain.cancelScheduledValues(now);
      v.out.gain.setTargetAtTime(0, now, 0.008);
    } catch (e) {
      /* voice already gone */
    }
  }
}

/**
 * Animal-Crossing style gibberish for a line of dialogue: one syllable per letter, longer pauses at . , ! ?
 * A new line of the same voice replaces its previous one, up to three characters talk at once.
 * Returns how many seconds the line takes (also while muted or locked, so callers can time their text boxes).
 */
function babble(voice, text, opts) {
  try {
    const o = opts && typeof opts === 'object' ? opts : {};
    const name = typeof voice === 'string' ? voice : '';
    const plan = planBabble(name, text, num(o.cps, 16));
    if (!plan) return 0;
    const ctx = S.ctx;
    const volume = clamp(num(o.volume, 1), 0, 2), pitch = clamp(num(o.pitch, 1), 0.25, 4);
    if (!plan.evs.length || !ctx || !S.unlocked || S.muted || S.hidden || !sfxOn() || volume < 0.0005) return plan.total;
    if (ctx.state !== 'running' && nowMs() > S.resumeUntil) return plan.total;
    const now = ctx.currentTime;
    for (let j = S.babbles.length - 1; j >= 0; j--) {
      if (S.babbles[j].name === name) {
        hushBabble(S.babbles[j], now);
        S.babbles.splice(j, 1);
      }
    }
    while (S.babbles.length >= 3) hushBabble(S.babbles.shift(), now);
    S.babbles.push({ name, plan, i: 0, t0: now + 0.02, pitch, volume, voices: [] });
    pumpBabbles(ctx, now);
    return plan.total;
  } catch (e) {
    return 0; /* never throw */
  }
}

/** shut everybody up (scene change, skipped dialogue) */
function stopBabble() {
  try {
    const now = S.ctx ? S.ctx.currentTime : 0;
    for (const b of S.babbles) hushBabble(b, now);
    S.babbles.length = 0;
  } catch (e) {
    /* never throw */
  }
}

function setMuted(m) {
  try {
    const next = !!m;
    if (next === S.muted) return;
    S.muted = next;
    lsSet(LS_MUTED, next ? '1' : '0');
    if (!next && S.ctx && S.unlocked) safeResume(); // usually inside the click that toggled it
    syncRun();
  } catch (e) {
    /* never throw */
  }
}
const isMuted = () => S.muted;
function toggleMute() {
  setMuted(!S.muted);
  return S.muted;
}

function setVolumes(v) {
  try {
    if (!v || typeof v !== 'object') return;
    for (const k of ['master', 'sfx', 'music', 'ambience']) {
      if (v[k] != null) {
        const n = Number(v[k]);
        if (isFinite(n)) S.vols[k] = clamp(n, 0, 1);
      }
    }
    lsSet(LS_VOLUMES, JSON.stringify(S.vols));
    if (S.rig) applyRigVolumes(S.rig, S.vols, 0.03, S.muted || S.hidden || !S.unlocked);
    if (S.beds) S.beds.setEnabled(ambienceOn());
  } catch (e) {
    /* never throw */
  }
}
const getVolumes = () => ({ master: S.vols.master, sfx: S.vols.sfx, music: S.vols.music, ambience: S.vols.ambience });

function setMusic(mood) {
  try {
    const m = mood && MOODS[mood] ? mood : null;
    if (m === S.want) return;
    S.want = m;
    syncMusic();
  } catch (e) {
    /* never throw */
  }
}

/** called every frame: only stores values and (throttled) retargets the ambience bed levels */
function setAmbience(p) {
  try {
    if (!p) return;
    const A = S.amb;
    const h = +p.hour, n = +p.night;
    if (h === h) A.hour = ((h % 24) + 24) % 24;
    if (n === n) A.night = n < 0 ? 0 : n > 1 ? 1 : n;
    const t = nowMs();
    if (t - A.lastApply < 250) return; // throttle the (already trivial) bed update
    A.lastApply = t;
    if (S.beds) S.beds.setLevels(A.hour, A.night);
  } catch (e) {
    /* never throw */
  }
}

/**
 * Optional per-frame hook. The lookahead scheduler already runs on its own timer; calling tick() here as well
 * just gives it extra chances to run when the timer is starved by a busy main thread (tick is idempotent).
 */
function update() {
  if (S.timer) tick();
}

if (HAS_DOC) {
  document.addEventListener('visibilitychange', () => {
    S.hidden = !!document.hidden;
    syncRun();
  });

  // Belt and braces: unlock() is idempotent, so also hook the gestures that count as user activation on touch
  // devices (iOS only unlocks audio on touchend/click, not on pointerdown) and use them to recover from system
  // interruptions later on. Nearly free: the handler returns immediately while the context is healthy.
  const onGesture = () => {
    if (!S.unlocked || (S.ctx && wantRunning() && S.ctx.state !== 'running')) unlock();
  };
  for (const g of ['pointerdown', 'pointerup', 'touchend', 'click', 'keydown']) window.addEventListener(g, onGesture, { capture: true, passive: true });
}

/* ---- debug / verification helpers ---------------------------------------- */

function renderOffline(seconds, build, safety) {
  const OAC = typeof window !== 'undefined' ? window.OfflineAudioContext || window.webkitOfflineAudioContext : null;
  if (!OAC) return Promise.reject(new Error('OfflineAudioContext unavailable'));
  try {
    const ctx = new OAC(2, Math.ceil(clamp(num(seconds, 4), 0.05, 120) * OFFLINE_SR), OFFLINE_SR);
    // by default the safety limiter is bypassed so headroom problems of the sounds themselves stay visible
    const rig = createRig(ctx, { safety: !!safety });
    applyRigVolumes(rig, DEFAULT_VOLUMES, 0, false);
    build(ctx, rig);
    return ctx.startRendering();
  } catch (e) {
    return Promise.reject(e);
  }
}

let debugDecoder = null;
/** decode the given clips first (offline renders only use clips that are already decoded) */
function need(ids) {
  const OAC = typeof window !== 'undefined' ? window.OfflineAudioContext || window.webkitOfflineAudioContext : null;
  const dc = S.ctx || debugDecoder || (debugDecoder = OAC ? new OAC(1, 1, OFFLINE_SR) : null);
  return Promise.all(ids.map((id) => loadSample(id, dc)));
}

/** render several SFX at once (worst-case pile-up); `opts.safety` adds the final soft limiter to the chain */
function _debugRenderMix(names, seconds = 4, opts = {}) {
  return need(['ir_forest', ...names.flatMap((n) => (SFX[n] && SFX[n].ids) || [])]).then(() => renderOffline(
    seconds,
    (ctx, rig) => {
      const bus = rig.buses.sfx;
      for (const n of names) {
        const def = SFX[n];
        if (def) def.fn(ctx, bus.dry, { when: 0.02, volume: num(opts.volume, 1) * def.g, pitch: 1, pan: 0, rev: bus.wet });
      }
    },
    opts.safety,
  ));
}

/** render one SFX through the full master chain (default volumes, no safety limiter) */
function _debugRenderSfx(name, seconds = 4, opts = {}) {
  const def = SFX[name];
  if (!def) return Promise.reject(new Error('unknown sfx ' + name));
  return need(['ir_forest', ...def.ids]).then(() => renderOffline(seconds, (ctx, rig) => {
    const bus = rig.buses.sfx;
    def.fn(ctx, bus.dry, { when: 0.02, volume: num(opts.volume, 1) * (opts.raw ? 1 : def.g), pitch: clamp(num(opts.pitch, 1), 0.25, 4), pan: num(opts.pan, 0), rev: bus.wet });
  }));
}

/** render a line of babble through the full master chain (o = { cps, pitch, volume, seconds, raw }) */
function _debugRenderBabble(voice, text, o = {}) {
  const plan = planBabble(String(voice), text, num(o.cps, 16));
  if (!plan) return Promise.reject(new Error('unknown voice ' + voice));
  const pitch = clamp(num(o.pitch, 1), 0.25, 4), volume = clamp(num(o.volume, 1), 0, 2);
  return need(['ir_forest', BABBLE_BANKS[VOICES[voice].bank].id]).then(() => renderOffline(num(o.seconds, plan.total + 0.6), (ctx, rig) => {
    const bus = rig.buses.sfx;
    for (const ev of plan.evs) babbleSyllable(ctx, bus.dry, 0.04 + ev.t, ev, voice, pitch, volume, bus.wet);
  }));
}

/**
 * Calls pump(now) every 100 ms of *rendered* time (OfflineAudioContext.suspend), so generators are driven
 * just-in-time exactly like the live lookahead scheduler instead of building the whole graph up front.
 */
function driveOffline(ctx, seconds, pump) {
  pump(0);
  for (let t = 0.1; t < seconds - 0.05; t += 0.1) {
    ctx.suspend(t).then(() => {
      pump(t);
      ctx.resume();
    });
  }
}

/** render `seconds` of a music mood (no crossfade), scheduled with the same lookahead as the live engine */
function _debugRenderMusic(mood, seconds = 8) {
  if (!MOODS[mood]) return Promise.reject(new Error('unknown mood ' + mood));
  return need([MOODS[mood].track]).then(() => renderOffline(seconds, (ctx, rig) => {
    const m = createMood(mood, ctx, rig.buses.music);
    m.dry.gain.value = 1;
    m.wet.gain.value = 1;
    let i = 0, t = 0.05;
    driveOffline(ctx, seconds, (now) => {
      while (t < now + LOOKAHEAD && t < seconds) {
        m.gen.step(i++, t);
        t += m.gen.stepDur;
      }
    });
  }));
}

/** render beds + random events for a given clock/darkness; `force` guarantees one of each event */
function _debugRenderAmbience(seconds = 8, o = {}) {
  const hour = num(o.hour, 12), night = clamp(num(o.night, 0), 0, 1);
  const ids = ['ir_forest', 'amb_owl', ...Object.values(AMB_BEDS).map((b) => b.id), ...SFX.loon.ids, ...SFX.bubble.ids];
  return need(ids).then(() => renderOffline(seconds, (ctx, rig) => {
    const bus = rig.buses.amb;
    const beds = o.beds !== false ? createBeds(ctx, bus) : null;
    if (beds) {
      beds.setLevels(hour, night);
      beds.update(0, true);
    }
    const A = newAmbState();
    A.hour = hour;
    A.night = night;
    let last = 0;
    driveOffline(ctx, seconds, (now) => {
      if (beds) beds.update(now);
      if (o.events !== false) ambStep(ctx, bus, A, now, now - last);
      last = now;
    });
    if (o.events === false) return;
    if (o.force !== false) {
      if (night > 0.5) ambOwl(ctx, bus, 1.5);
      if (night > 0.3 || hour > 17) ambLoon(ctx, bus, 0.3);
      ambPlip(ctx, bus, 0.9);
    }
  }));
}

/** [v33 sfx] decode every clip now, the music and ambience loops too (offline renders need them);
 *  resolves to { loaded, total, failed } */
function _debugLoadSamples() {
  const OAC = typeof window !== 'undefined' ? window.OfflineAudioContext || window.webkitOfflineAudioContext : null;
  const ctx = S.ctx || debugDecoder || (debugDecoder = OAC ? new OAC(1, 1, OFFLINE_SR) : null);
  return loadAllSamples(ctx, SAMPLE_FIRST, { all: true });
}
/** [v33 sfx] which names play recordings (all of them since v34; `synth` stays for the tools), which clips are not
 *  decoded yet */
function sampleInfo() {
  const sampled = [], synth = [], missing = [];
  for (const n of SFX_NAMES) {
    const d = SFX[n];
    if (!d.ids) synth.push(n);
    else {
      sampled.push(n);
      for (const id of d.ids) if (!sampleBuffer(id)) missing.push(n + ':' + id);
    }
  }
  return { sampled, synth, missing, clips: sampleIds().length, failed: sampleFailures() };
}

function _debugState() {
  const c = S.ctx;
  if (c) prune(c.currentTime); // the live-voice list is pruned lazily, report the true count
  return {
    ctxState: c ? c.state : 'none',
    currentTime: c ? c.currentTime : 0,
    sampleRate: c ? c.sampleRate : 0,
    unlocked: S.unlocked,
    muted: S.muted,
    hidden: S.hidden,
    want: S.want,
    mood: S.cur ? S.cur.name : null,
    fading: S.fading.length,
    liveVoices: S.live.length,
    babbling: S.babbles.length,
    music: S.cur ? S.cur.track : null,
    amb: { hour: S.amb.hour, night: S.amb.night, mix: S.beds ? S.beds.mix() : null },
    played: { ...playedIds }, // [v34 sfx] how often each recording (or babble syllable 'bab_x#i') has started
    timer: !!S.timer,
    stats: { ...stats, droppedBy: { ...stats.droppedBy } },
    volumes: getVolumes(),
  };
}

/** current output level (RMS/peak of the last analyser window, compressor gain reduction in dB) - for live tests */
function _debugLevel() {
  const c = S.ctx;
  if (!c || !S.rig) return { rms: 0, peak: 0, reduction: 0 };
  if (!S.analyser) {
    S.analyser = c.createAnalyser();
    S.analyser.fftSize = 2048;
    S.rig.last.connect(S.analyser); // what actually reaches the speakers
    return { rms: 0, peak: 0, reduction: 0 };
  }
  const d = new Float32Array(S.analyser.fftSize);
  S.analyser.getFloatTimeDomainData(d);
  let s = 0, p = 0;
  for (let i = 0; i < d.length; i++) {
    s += d[i] * d[i];
    const a = Math.abs(d[i]);
    if (a > p) p = a;
  }
  return { rms: Math.sqrt(s / d.length), peak: p, reduction: S.rig.comp.reduction }; // reduction: compressor gain change in dB
}

export const audio = {
  unlock,
  play,
  setMuted,
  isMuted,
  toggleMute,
  setVolumes,
  getVolumes,
  setMusic,
  setAmbience,
  update,
  babble,
  stopBabble,
  isUnlocked: () => S.unlocked,
  getMusic: () => S.want,
  sfxNames: SFX_NAMES,
  moods: MOOD_NAMES,
  voices: BABBLE_VOICE_NAMES,
  _debugRenderSfx,
  _debugRenderMix,
  _debugRenderMusic,
  _debugRenderAmbience,
  _debugRenderBabble,
  _debugState,
  _debugLevel,
  _debugLoadSamples,
  sampleInfo,
};

export { SFX_NAMES, MOOD_NAMES };
export default audio;
