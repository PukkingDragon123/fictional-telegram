// [v34 sfx] What the recorded voices, music and ambience are made of (credits: SOUNDS_CREDITS.txt).
// Every file is a recording downloaded from freesound.org / opengameart.org (CC0); nothing here is synthesised.

// ---- babble: syllable sprites (samples/bab_*.mp3) ------------------------------------------------------------
// Gibberish recordings cut into single syllables and laid out with silence between them.
//   segs: [offset s, length s, spectral centroid Hz]  (the centroid sorts syllables into dark / mid / bright
//   vowels, so the babble of a line follows its vowels a little)
//   onset: where the first syllable starts in the file; at decode time the engine compares it with the decoded
//   buffer, so a decoder that keeps the MP3 priming delay still cuts the syllables in the right place.
export const BABBLE_BANKS = {
  // unfa, "Cartoony nonsence talk 01": his lower syllables
  bear: {
    id: 'bab_bear',
    onset: 0.0848,
    segs: [[0.06, 0.236, 1667], [0.376, 0.227, 1495], [0.683, 0.186, 1640], [0.949, 0.257, 1320], [1.286, 0.227, 1504], [1.593, 0.186, 1561], [1.859, 0.137, 2039], [2.076, 0.216, 1643], [2.372, 0.157, 2006], [2.6089, 0.207, 1720], [2.8959, 0.226, 1750], [3.2019, 0.166, 1463], [3.4479, 0.247, 1121], [3.7749, 0.267, 1441], [4.1219, 0.207, 1359], [4.4089, 0.147, 1277]],
  },
  // unfa: his middle syllables
  fox: {
    id: 'bab_fox',
    onset: 0.0616,
    segs: [[0.06, 0.167, 1790], [0.307, 0.257, 1611], [0.644, 0.177, 1878], [0.901, 0.257, 1480], [1.238, 0.226, 1647], [1.544, 0.256, 2035], [1.88, 0.127, 1082], [2.0869, 0.186, 1721], [2.3529, 0.246, 1361], [2.679, 0.236, 1387], [2.995, 0.236, 2329], [3.311, 0.256, 1787], [3.6469, 0.187, 1867], [3.9139, 0.227, 1630], [4.2209, 0.157, 1543], [4.4579, 0.186, 1742]],
  },
  // unfa: his highest syllables (played fast and high: squeaky beavers, cubs)
  beaver: {
    id: 'bab_beaver',
    onset: 0.0624,
    segs: [[0.06, 0.197, 2036], [0.337, 0.216, 2172], [0.633, 0.167, 2334], [0.88, 0.237, 1918], [1.197, 0.147, 1246], [1.424, 0.257, 1768], [1.761, 0.257, 1673], [2.098, 0.257, 1471], [2.435, 0.237, 1422], [2.752, 0.266, 1534], [3.098, 0.256, 1802], [3.434, 0.237, 1876], [3.751, 0.197, 1311], [4.028, 0.186, 1742]],
  },
  // esperar, "Hmms various 1 / 2": thinking "hmm"s (played slow and low for Old Longneck)
  hmm: {
    id: 'bab_hmm',
    onset: 0.1001,
    segs: [[0.06, 0.606, 1238], [0.746, 0.625, 1026], [1.451, 0.626, 1319], [2.1571, 0.566, 1245], [2.803, 0.536, 1128], [3.419, 0.545, 1251], [4.044, 0.775, 1032], [4.899, 0.526, 858], [5.505, 0.546, 773]],
  },
};

// One random syllable per call: the SFX names the game plays while somebody talks.
//   rate  playback rate (pitch and speed)      j  random rate spread (+-)      len  longest syllable heard, s
//   g     level trim (calibrated against the old synthesised voices)            wet  reverb send
export const TALK_SFX = {
  fox_talk: { bank: 'fox', rate: 1.3, j: 0.07, len: 0.17, g: 1.5, wet: 0.05 },
  bear_talk: { bank: 'bear', rate: 0.8, j: 0.05, len: 0.22, g: 0.94, wet: 0.05 },
  st_blip: { bank: 'beaver', rate: 1.55, j: 0.09, len: 0.11, g: 0.156, wet: 0.04 },
  ln_word: { bank: 'hmm', rate: 0.62, j: 0.04, len: 1.05, g: 0.8, wet: 0.3 },
};

// The babble() voices: bank + playback rate; speed = syllables per second relative to the text speed.
export const BABBLE_VOICES = {
  fox: { bank: 'fox', rate: 1.3, speed: 1, trim: 0.47 },
  bear: { bank: 'bear', rate: 0.8, speed: 0.94, trim: 0.63 },
  cub: { bank: 'beaver', rate: 1.62, speed: 1.12, trim: 0.33 },
  ceo: { bank: 'bear', rate: 0.64, speed: 0.7, trim: 0.47 },
  // [v35 sfx] the animal voices the game already asks for (silent before): same recorded banks, own pitch
  beaver: { bank: 'beaver', rate: 1.45, speed: 1.08, trim: 0.33 },
  moose: { bank: 'bear', rate: 0.58, speed: 0.72, trim: 0.5 },
  turtle: { bank: 'bear', rate: 0.7, speed: 0.6, trim: 0.42 },
  duck: { bank: 'fox', rate: 1.7, speed: 1.15, trim: 0.38 },
  otter: { bank: 'beaver', rate: 1.3, speed: 1.1, trim: 0.36 },
  deer: { bank: 'fox', rate: 1.1, speed: 0.9, trim: 0.42 },
};

// ---- music: one seamless loop per mood group (music/*.mp3) ----------------------------------------------------
// Each file is [last `pad` s of the loop][the loop, `loop` s][first `pad` s]: it plays with loop = true,
// loopStart = pad, loopEnd = pad + loop, which is seamless whether or not the decoder trims the MP3 priming.
export const MUSIC_TRACKS = {
  mus_campfire: { loop: 32.0, pad: 0.3 }, // "A Small Fire Will Do" - calm acoustic guitar
  mus_workday: { loop: 35.56, pad: 0.3 }, // "Cozy Puzzle In-Game 3" - guitar, mallets, winds
  mus_rush: { loop: 24.4, pad: 0.3 }, // "Cozy Puzzle In-Game 1" - bossa: sax, flute, mallets
  mus_tinker: { loop: 28.8, pad: 0.3 }, // "Cozy Puzzle Stage Select" - relaxed sax and keys
  mus_lullaby: { loop: 34.28, pad: 0.3 }, // "Music Box: cute tune"
};

// mood -> track + level (calibrated so each mood sits where the old synthesised one did). Moods that share a
// track keep playing it across the switch (title -> morning, day -> sheet ...) instead of restarting.
export const MOOD_MUSIC = {
  title: { track: 'mus_campfire', level: 0.97 },
  morning: { track: 'mus_campfire', level: 0.93 },
  day: { track: 'mus_workday', level: 1.35 },
  sheet: { track: 'mus_workday', level: 0.94 },
  rush: { track: 'mus_rush', level: 1.5 },
  feast: { track: 'mus_rush', level: 1.41 },
  lab: { track: 'mus_tinker', level: 1.2 },
  night: { track: 'mus_lullaby', level: 1.15 },
  sleep: { track: 'mus_lullaby', level: 0.59 },
};

// ---- ambience: looped field recordings (ambience/*.mp3), crossfaded by the clock and the darkness -------------
export const AMB_BEDS = {
  day: { id: 'amb_day', loop: 24, pad: 0.3, level: 1.45 }, // summer meadow: birds, breeze, a few crickets
  evening: { id: 'amb_evening', loop: 20, pad: 0.3, level: 1.1 }, // summer evening: crickets and cicadas
  night: { id: 'amb_night', loop: 24, pad: 0.3, level: 1.35 }, // frogs and crickets by a pond at 1 am
  water: { id: 'amb_water', loop: 16, pad: 0.3, level: 0.45 }, // lake water lapping on the shore
};
