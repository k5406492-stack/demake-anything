// Bakes the original's wall boxes into sim/src/walls.rs, with a short list of nearby walls for every track cell.
import { walls } from '../compare/walls.mjs';
import { TRACK_CELLS } from '../compare/ref/js/Track.js';
import { readFileSync, writeFileSync } from 'node:fs';
const C = 9.99 * 0.75, X0 = - 3, Z0 = - 3, NX = 4, NZ = 6, REACH = 0.5 + 0.35;
const W = walls(), q16 = v => Math.round( v * 65536 ), q14 = v => Math.round( v * 16384 );
const lists = [];
for ( let gz = Z0; gz < Z0 + NZ; gz ++ ) for ( let gx = X0; gx < X0 + NX; gx ++ ) {
	const near = [];
	W.forEach( ( [ cx, cz, c, s, ht, hl ], i ) => {
		// Closest gap between the cell's square and points sampled along the wall.
		let best = 1e9;
		for ( let k = 0; k <= 40; k ++ ) for ( const side of [ - ht, 0, ht ] ) {
			const l = hl * ( k / 20 - 1 ), x = cx + side * c + l * s, z = cz - side * s + l * c;
			const dx = Math.max( gx * C - x, 0, x - ( gx + 1 ) * C ), dz = Math.max( gz * C - z, 0, z - ( gz + 1 ) * C );
			best = Math.min( best, Math.hypot( dx, dz ) );
		}
		if ( best < REACH ) near.push( i );
	} );
	lists.push( near );
}
// Cells a lap must pass through: every track cell except the finish.
const must = TRACK_CELLS.filter( c => c[ 2 ] !== 'track-finish' ).reduce( ( m, c ) => m | 1 << ( ( c[ 1 ] - Z0 ) * NX + c[ 0 ] - X0 ), 0 );
// The title screen replays one recorded drive: [ticks, steer, gas].
const drive = []; for ( const [ x, z ] of JSON.parse( readFileSync( new URL( '../compare/runs/bot0.json', import.meta.url ) ) ) ) { const l = drive.at( - 1 ); if ( l && l[ 1 ] === x && l[ 2 ] === z ) l[ 0 ] ++; else drive.push( [ 1, x, z ] ); }
const starts = [ 0 ]; lists.forEach( l => starts.push( starts.at( - 1 ) + l.length ) );
writeFileSync( new URL( '../sim/src/walls.rs', import.meta.url ), `// Made by bake/walls.mjs. Do not edit.
use crate::Wall;
pub const X0: i32 = ${ X0 };
pub const Z0: i32 = ${ Z0 };
pub const NX: i32 = ${ NX };
pub const NZ: i32 = ${ NZ };
pub const CELL: i32 = ${ q16( C ) };
pub const MUST_VISIT: u32 = ${ must };
pub static DEMO: [(u16, i8, i8); ${ drive.length }] = [${ drive.map( d => `(${ d })` ).join( ', ' ) }];
pub static WALLS: [Wall; ${ W.length }] = [
${ W.map( w => `    Wall { x: ${ q16( w[ 0 ] ) }, z: ${ q16( w[ 1 ] ) }, c: ${ q14( w[ 2 ] ) }, s: ${ q14( w[ 3 ] ) }, thick: ${ q16( w[ 4 ] ) }, len: ${ q16( w[ 5 ] ) } },` ).join( '\n' ) }
];
pub static START: [u16; ${ starts.length }] = [${ starts.join( ', ' ) }];
pub static NEAR: [u8; ${ starts.at( - 1 ) }] = [${ lists.flat().join( ', ' ) }];
` );
console.log( W.length, 'walls; most near one cell:', Math.max( ...lists.map( l => l.length ) ) );
