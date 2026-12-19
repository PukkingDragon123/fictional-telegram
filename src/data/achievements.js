// Trophies: checked about once a second; each pays a one-off coin reward.
// [v33 steam] 45 trophies. Each id is also its Steam achievement API name (desktop/main.js), so never
// rename an id (saves keep their trophies by id). Extra fields:
//   cat     badge enamel colour (src/ui/achBadge.js CATS)
//   icon    the game sprite in the middle of the badge (src/ui/sprites.js / ui/icons/*)
//   hidden  a spoiler: name and description stay "???" until it is earned (Steam: spoiler)
//   look    { shape } for the 3D trophy cabinet (src/entities/trophyModels.js), tier comes from the reward
// Tests read real state and are guarded (optional chaining); Game.checkAchievements also try/catches them.
const sum = (o) => Object.values(o || {}).reduce((a, n) => a + (+n || 0), 0);
const tail = (list, suffix) => (list || []).some((k) => String(k).endsWith(':' + suffix));
const kinds = (list) => new Set((list || []).map((k) => String(k).split(':').pop()));
const EGG_MORPHS = ['albino', 'melanistic', 'calico', 'ghost', 'golden', 'rainbow'];
const hybrids = (g) => (g.state.discovered || []).filter((id) => g.speciesById(id)?.unlock === 'hybrid').length;

export const ACHIEVEMENTS = [
  // ---- the original fifteen (ids unchanged)
  { id: 'a_first', name: 'First Customer', desc: 'Serve your first bear.', reward: 15, cat: 'bears', icon: 'yum', test: (g) => g.stats.bearsServed >= 1 },
  { id: 'a_love', name: 'Love Is in the Water', desc: '10 fish couples fall in love.', reward: 25, cat: 'fish', icon: 'heart', test: (g) => g.stats.courtships >= 10 },
  { id: 'a_full', name: 'Full House', desc: 'Fill the pond to capacity.', reward: 30, cat: 'fish', icon: 'fish', test: (g) => g.fish.count >= g.fish.capacity() },
  { id: 'a_happy10', name: 'Crowd Pleaser', desc: '10 bears leave 4+ star reviews.', reward: 60, cat: 'bears', icon: 'star', test: (g) => g.state.reviews.filter((r) => r.stars >= 4).length >= 10 },
  { id: 'a_research5', name: 'Mad Scientist', desc: 'Research 5 upgrades in the Lab.', reward: 60, cat: 'lab', icon: 'flask', test: (g) => g.state.research.length >= 5 },
  { id: 'a_hybrid', name: 'Hybrid Theory', desc: 'Discover a hybrid fish.', reward: 120, cat: 'fish', icon: 'dna', test: (g) => g.state.discovered.some((id) => g.speciesById(id)?.unlock === 'hybrid') },
  { id: 'a_golden', name: 'Midas Fin', desc: 'Hatch a golden fish.', reward: 150, cat: 'gold', icon: 'fish_gold', test: (g) => g.fish.list.some((f) => f.g.morph === 'golden') },
  { id: 'a_dams', name: 'Beaver Fever', desc: 'Have 8 dams built.', reward: 100, cat: 'build', icon: 'dam', test: (g) => g.structures.countBuilt('dam') >= 8 },
  { id: 'a_big', name: 'Great Lake', desc: 'Grow the pond to 130 water tiles.', reward: 180, cat: 'water', icon: 'pond', test: (g) => g.grid.countWater() >= 130 },
  { id: 'a_rating', name: 'Five-Star Fox', desc: 'Reach a 4.5 star rating.', reward: 200, cat: 'bears', icon: 'sticker_star', test: (g) => g.state.rating >= 4.5 },
  { id: 'a_ceo', name: 'CEO Approved', desc: 'The CEO leaves a 5-star review.', reward: 300, cat: 'money', icon: 'briefcase', test: (g) => g.state.reviews.some((r) => r.type === 'ceo' && r.stars >= 5) },
  { id: 'a_week', name: 'One Week Wonder', desc: 'Stay in business for 7 days.', reward: 250, cat: 'time', icon: 'calendar', test: (g) => g.state.day >= 8 },
  { id: 'a_rich', name: 'Fat Cat Fox', desc: 'Earn 10,000 coins in total.', reward: 500, cat: 'money', icon: 'coins', test: (g) => g.state.totalEarned >= 10000 },
  { id: 'a_month', name: 'Pond Legend', desc: 'Stay in business for 28 days.', reward: 1500, cat: 'time', icon: 'crown', test: (g) => g.state.day >= 29 },
  { id: 'a_dex', name: 'Know-It-All', desc: 'Discover every fish species.', reward: 2500, cat: 'lab', icon: 'book', test: (g) => g.state.discovered.length >= g.speciesCount() },

  // ---- [v33 steam] fish, breeding, morphs, mutations, hybrids
  { id: 'a_hatch100', name: 'Egg-cellent Work', desc: 'Hatch 100 fish.', reward: 80, cat: 'fish', icon: 'egg', look: { shape: 'fishcup' }, test: (g) => (g.stats?.hatched || 0) >= 100 },
  { id: 'a_prism', name: 'Once in a Lifetime', desc: 'Hatch a Prismatic fish.', reward: 400, cat: 'gold', icon: 'sparkle', look: { shape: 'star' }, test: (g) => tail(g.state?.morphsSeen, 'rainbow') },
  { id: 'a_morphs', name: 'Fashion Week', desc: 'See every egg morph, from Albino to Prismatic.', reward: 600, cat: 'gold', icon: 'palette', look: { shape: 'goldfish' }, test: (g) => { const k = kinds(g.state?.morphsSeen); return EGG_MORPHS.every((m) => k.has(m)); } },
  { id: 'a_galaxy', name: 'Space Bass', desc: 'Hatch a Galaxy fish. It is full of stars.', reward: 450, cat: 'night', icon: 'moon', look: { shape: 'star' }, test: (g) => tail(g.state?.mutationsSeen, 'galaxy') },
  { id: 'a_hybridall', name: 'Frankenfish', desc: 'Discover every hybrid fish.', reward: 1200, cat: 'lab', icon: 'magnifier', look: { shape: 'helix' }, test: (g) => hybrids(g) >= 10 },

  // ---- bears, the feast, reviews
  { id: 'a_served100', name: 'Rush Hour', desc: 'Serve 100 bears.', reward: 120, cat: 'bears', icon: 'necktie', look: { shape: 'paw' }, test: (g) => (g.stats?.bearsServed || 0) >= 100 },
  { id: 'a_rampage', name: 'Hangry Hangry Bears', desc: 'Live through a bear rampage.', reward: 30, cat: 'danger', icon: 'fe_rampage', look: { shape: 'paw' }, test: (g) => (g.stats?.rampages || 0) >= 1 },
  { id: 'a_feast', name: 'Party Planner', desc: 'Deal with 25 feast emergencies.', reward: 200, cat: 'bears', icon: 'fe_cake', look: { shape: 'brimming' }, test: (g) => (g.state?.feast?.stats?.handled || 0) >= 25 },
  { id: 'a_critic', name: 'Everyone\'s a Critic', desc: 'Get a one-star review. Ouch.', reward: 10, cat: 'danger', icon: 'fe_critic', look: { shape: 'plaque' }, test: (g) => (g.state?.reviews || []).some((r) => r.stars <= 1) },
  { id: 'a_boss', name: 'Big Boss Energy', desc: 'Beat a boss bear.', reward: 400, cat: 'danger', icon: 'fe_boss', look: { shape: 'briefcase' }, test: (g) => (g.state?.bossWins || 0) >= 1 },
  { id: 'a_bloodmoon', name: 'Once in a Blood Moon', desc: 'Survive a blood moon.', reward: 350, cat: 'danger', icon: 'blood', look: { shape: 'star' }, test: (g) => (g.state?.bloodMoons || 0) >= 1 },

  // ---- building, beavers, the lab, the valley
  { id: 'a_beavers', name: 'Union Rep', desc: 'Have 10 beavers on the payroll.', reward: 150, cat: 'build', icon: 'lodge', look: { shape: 'beaver' }, test: (g) => (g.beavers?.count?.() || 0) >= 10 },
  { id: 'a_research20', name: 'Peer Reviewed', desc: 'Research 20 upgrades in the Lab.', reward: 250, cat: 'lab', icon: 'clipboard', look: { shape: 'flask' }, test: (g) => (g.state?.research?.length || 0) >= 20 },

  // ---- THE DIG
  { id: 'a_fossil', name: 'Bone Appetit', desc: 'Clean your first find at Snapp\'s lab bench.', reward: 60, cat: 'dig', icon: 'find_ammonite', look: { shape: 'book' }, test: (g) => sum(g.state?.dig?.found) >= 1 },
  { id: 'a_amber', name: 'Mosquito Not Included', desc: 'Clean a piece of amber.', reward: 80, cat: 'dig', icon: 'find_amberbug', look: { shape: 'star' }, test: (g) => (g.state?.dig?.cleanedAmber || 0) >= 1 },
  { id: 'a_ancient', name: 'Jurassic Pond', desc: 'Wake a prehistoric fish with the Primordial Vial.', reward: 500, cat: 'dig', icon: 'dig_fang', look: { shape: 'goldfish' }, test: (g) => (g.state?.dig?.ancient?.length || 0) >= 1 || (g.fish?.list || []).some((f) => f.g?.morph === 'ancient') },

  // ---- THE DIVE
  { id: 'a_dive', name: 'Deep Thoughts', desc: 'Take your first look under Loon Lake.', reward: 60, cat: 'water', icon: 'dv_lake', look: { shape: 'wave' }, test: (g) => (g.state?.dive?.dives || 0) >= 1 }, // [v36 lake] reworded: no more diving
  // [v36 lake] retired with swimming: { id: 'a_helmet', name: 'Brass Tacks', desc: 'Get the brass diving helmet.', reward: 250, cat: 'water', icon: 'dv_helmet', look: { shape: 'wave' }, test: (g) => (g.state?.research || []).includes('r_dv_helmet') },
  // [v36 lake] retired with swimming: { id: 'a_farm', name: 'Underwater Gardening', desc: 'Harvest your lake-bottom farms 10 times.', reward: 200, cat: 'water', icon: 'dv_kelp', look: { shape: 'brimming' }, test: (g) => (g.state?.dive?.harvests || 0) >= 10 },
  // [v36 lake] retired with swimming: { id: 'a_pearl', name: 'Pearl Jam', desc: 'Collect 5 pearls from your mussel beds.', reward: 250, cat: 'water', icon: 'dv_pearl', look: { shape: 'star' }, test: (g) => (g.state?.dive?.pearls || 0) >= 5 },
  { id: 'a_whiskers', name: 'The Big Noodle', desc: 'Come face to face with Old Whiskers.', reward: 400, cat: 'night', icon: 'dv_whiskers', hidden: true, look: { shape: 'goldfish' }, test: (g) => !!g.state?.dive?.seenWhiskers },

  // ---- FLINT & STEEL
  { id: 'a_mine', name: 'Diggy Diggy Hole', desc: 'Open the mine.', reward: 120, cat: 'industry', icon: 'mine', look: { shape: 'plaque' }, test: (g) => !!g.state?.mining?.mine?.built },
  { id: 'a_factory', name: 'Some Assembly Required', desc: 'Fabricate 50 parts in your factory.', reward: 350, cat: 'industry', icon: 'ind_gear', look: { shape: 'cup' }, test: (g) => sum(g.state?.ind?.made) >= 50 },
  { id: 'a_smog', name: 'Smog Monster', desc: 'Let the pollution go toxic. Shame.', reward: 5, cat: 'danger', icon: 'ind_smog', hidden: true, look: { shape: 'plaque' }, test: (g) => (g.state?.ind?.pol || 0) >= 75 },

  // ---- the resort, the seasons
  { id: 'a_resort', name: 'Spa Day', desc: 'Bears enjoy the resort 50 times.', reward: 200, cat: 'resort', icon: 'rs_spa', face: { who: 'bear', type: 'tourist', expr: 'happy' }, look: { shape: 'heartcup' }, test: (g) => (g.state?.resort?.visits || 0) >= 50 },
  { id: 'a_winter', name: 'Brrr-illiant', desc: 'Keep the pond open into winter.', reward: 200, cat: 'winter', icon: 'season_winter', look: { shape: 'star' }, test: (g) => g.seasons?.season === 'winter' || (g.state?.day || 0) >= 22 },

  // ---- money, secrets
  { id: 'a_rich100k', name: 'One Percenter', desc: 'Earn 100,000 coins in total.', reward: 2000, cat: 'money', icon: 'tophat', look: { shape: 'moneybag' }, test: (g) => (g.state?.totalEarned || 0) >= 100000 },
  { id: 'a_secret', name: 'Curious Fox', desc: 'Find a secret.', reward: 25, cat: 'secret', icon: 'question', look: { shape: 'book' }, test: (g) => (g.state?.secrets?.length || 0) >= 1 },
  { id: 'a_secrets', name: 'Nothing to See Here', desc: 'Find all nine secrets.', reward: 500, cat: 'secret', icon: 'eye', hidden: true, look: { shape: 'grandcup' }, test: (g) => (g.state?.secrets?.length || 0) >= 9 },
  { id: 'a_longneck', name: 'Long Story Short', desc: 'Hear Old Longneck out. Every. Single. Word.', reward: 300, cat: 'secret', icon: 'speech', hidden: true, look: { shape: 'book' }, test: (g) => g.state?.longneck?.phase === 'done' },
];
