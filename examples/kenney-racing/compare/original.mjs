// Runs the ORIGINAL game's own physics and driving code with no graphics.
// Usage: node original.mjs inputs.json trace.json      inputs.json: [[x, z], ...] one pair per 60 Hz tick
import * as THREE from 'three';
import { createWorldSettings, createWorld, addBroadphaseLayer, addObjectLayer, enableCollision, registerAll, updateWorld, rigidBody, box, MotionType } from 'crashcat';
import { Vehicle } from './ref/js/Vehicle.js';
import { computeTrackBounds } from './ref/js/Track.js';
import { buildWallColliders, createSphereBody } from './ref/js/Physics.js';
import { readFileSync, writeFileSync } from 'node:fs';

registerAll();

export function createGame() {
	const s = createWorldSettings();
	s.gravity = [ 0, - 9.81, 0 ];
	const bm = addBroadphaseLayer( s ), bs = addBroadphaseLayer( s );
	const om = addObjectLayer( s, bm ), os = addObjectLayer( s, bs );
	enableCollision( s, om, os ); enableCollision( s, om, om );
	const world = createWorld( s ); world._OL_MOVING = om; world._OL_STATIC = os;
	const b = computeTrackBounds( null ), half = ( Math.max( b.halfWidth, b.halfDepth ) * 2 + 20 ) / 2;
	buildWallColliders( world, null, null );
	rigidBody.create( world, { shape: box.create( { halfExtents: [ half, 0.01, half ] } ), motionType: MotionType.STATIC,
		objectLayer: os, position: [ b.centerX, - 0.125, b.centerZ ], friction: 5, restitution: 0 } );
	const sphere = createSphereBody( world, null );
	const v = new Vehicle(); v.rigidBody = sphere; v.physicsWorld = world;
	const model = new THREE.Group();
	for ( const n of [ 'body', 'wheel-front-left', 'wheel-front-right', 'wheel-back-left', 'wheel-back-right' ] ) {
		const o = new THREE.Object3D(); o.name = n; model.add( o );
	}
	v.init( model );
	let hits = 0;
	const f = new THREE.Vector3();
	const listener = { onContactAdded( a, c ) { if ( a === sphere || c === sphere ) hits ++; } };
	return { v, step( x, z, dt = 1 / 60 ) {
		hits = 0;
		updateWorld( world, listener, dt );
		v.update( dt, { x, z, touchActive: false } );
		f.set( 0, 0, 1 ).applyQuaternion( v.container.quaternion );
		return { x: v.spherePos.x, z: v.spherePos.z, y: v.spherePos.y, heading: Math.atan2( f.x, f.z ), speed: v.linearSpeed,
			vx: v.sphereVel.x, vz: v.sphereVel.z, drift: v.driftIntensity, roll: v.bodyNode.rotation.z, hits };
	} };
}

if ( process.argv[ 1 ].endsWith( 'original.mjs' ) && process.argv[ 2 ] ) {
	const g = createGame();
	const inputs = JSON.parse( readFileSync( process.argv[ 2 ] ) );
	writeFileSync( process.argv[ 3 ], JSON.stringify( inputs.map( ( [ x, z ] ) => g.step( x, z ) ) ) );
}
