// [v34 cine] The physics module: springs, rigid props, ragdoll-lite tumbles and hanging lines.
// game.physics is a PhysicsWorld (installed by src/game/ext/physics.js); see World.js for the API.
export { PhysicsWorld, STEP } from './World.js';
export { Body, stepBody, GRAV } from './body.js';
export { Spring, Spring3, kickRig } from './spring.js';
export { Tumble } from './tumble.js';
export { Hangers, HangLine } from './hangers.js';
export { PROP_KINDS } from './props.js';
