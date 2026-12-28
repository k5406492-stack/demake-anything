// A simple bot that laps the original with on/off keys only, and records which keys it pressed.
// Usage: node driver.mjs out.json ticks [seed]     writes [[x, z], ...]
import { createGame } from './original.mjs';
import { writeFileSync } from 'node:fs';
const C = 9.99 * 0.75;
// Centre of each track cell in driving order, starting at the finish cell and heading +z.
export const ROUTE = [ [0,0],[0,1],[0,2],[-1,2],[-2,2],[-2,1],[-2,0],[-2,-1],[-3,-1],[-3,-2],[-3,-3],[-2,-3],[-1,-3],[0,-3],[0,-2],[0,-1] ]
	.map( ( [ a, b ] ) => [ ( a + 0.5 ) * C, ( b + 0.5 ) * C ] );
export function makeBot( seed = 0 ) {
	let i = 1, r = seed * 7919 + 1;
	const rnd = () => ( r = ( r * 1103515245 + 12345 ) % 2147483648 ) / 2147483648;
	let wob = 0, coast = 0;
	return s => {
		const t = ROUTE[ i ], n = ROUTE[ ( i + 1 ) % ROUTE.length ];
		const d = Math.hypot( t[ 0 ] - s.x, t[ 1 ] - s.z );
		if ( d < C * 0.62 ) i = ( i + 1 ) % ROUTE.length;
		const k = Math.max( 0, 1 - d / C ) * 0.6;
		const ax = t[ 0 ] + ( n[ 0 ] - t[ 0 ] ) * k, az = t[ 1 ] + ( n[ 1 ] - t[ 1 ] ) * k;
		let e = Math.atan2( ax - s.x, az - s.z ) - s.heading;
		while ( e > Math.PI ) e -= 2 * Math.PI; while ( e < - Math.PI ) e += 2 * Math.PI;
		if ( seed && rnd() < 0.02 ) wob = ( rnd() - 0.5 ) * 0.8;
		if ( seed && rnd() < 0.01 ) coast = 10 + rnd() * 25 | 0;
		e += seed ? wob : 0;
		const v = Math.hypot( s.vx, s.vz );
		let gas = Math.abs( e ) > 0.7 && v > 7 ? 0 : 1;
		if ( coast > 0 ) { coast --; gas = 0; }
		return [ e > 0.12 ? - 1 : e < - 0.12 ? 1 : 0, gas ];
	};
}
if ( process.argv[ 1 ].endsWith( 'driver.mjs' ) ) {
	const [ , , out, ticks, seed ] = process.argv;
	const g = createGame(), bot = makeBot( + seed || 0 ), keys = [];
	let s = g.step( 0, 0 ), laps = 0, pz = s.z, hits = 0; keys.push( [ 0, 0 ] );
	for ( let i = 1; i < + ticks; i ++ ) {
		const k = bot( s ); keys.push( k ); s = g.step( ...k ); hits += s.hits;
		const L = 0.5 * C; if ( pz < L && s.z >= L && s.x > 0 ) { laps ++; if ( laps < 4 ) console.log( 'crossed line at tick', i ); } pz = s.z;
	}
	writeFileSync( out, JSON.stringify( keys ) ); console.log( 'seed', seed || 0, 'line crossings', laps, 'wall contacts', hits );
}
