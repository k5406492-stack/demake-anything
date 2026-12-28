import { TRACK_CELLS, CELL_RAW, ORIENT_DEG, GRID_SCALE as S } from './ref/js/Track.js';
// The original's wall boxes, flattened to 2D: [cx, cz, cos, sin, halfThick, halfLen]. Same formulas as ref/js/Physics.js.
export function walls() {
	const H = CELL_RAW / 2, T = 0.25, out = [];
	const add = ( x, z, rad, l ) => out.push( [ x, z, Math.cos( rad ), Math.sin( rad ), T * S, l ] );
	for ( const [ gx, gz, key, o ] of TRACK_CELLS ) {
		const cx = ( gx + 0.5 ) * CELL_RAW * S, cz = ( gz + 0.5 ) * CELL_RAW * S;
		const rad = ( ORIENT_DEG[ o ] ?? 0 ) * Math.PI / 180, cr = Math.cos( rad ), sr = Math.sin( rad );
		if ( key === 'track-corner' ) {
			const wx = cx + ( - H * cr + H * sr ) * S, wz = cz + ( H * sr + H * cr ) * S;
			for ( const [ R, n ] of [ [ 2 * H - T, 8 ], [ T, 3 ] ] ) for ( let i = 0; i < n; i ++ ) {
				const a = - rad + ( i + 0.5 ) / n * - Math.PI / 2;
				add( wx + R * Math.cos( a ) * S, wz + R * Math.sin( a ) * S, - a, R * Math.PI / 2 / n / 2 * S );
			}
		} else for ( const side of [ - 1, 1 ] ) add( cx + side * 4.75 * cr * S, cz - side * 4.75 * sr * S, rad, H * S );
	}
	return out;
}
if ( process.argv[ 1 ].replaceAll( '\\', '/' ).endsWith( 'compare/walls.mjs' ) ) console.log( JSON.stringify( walls() ) );
