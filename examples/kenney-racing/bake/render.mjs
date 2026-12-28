// Opens render.html in the installed Chrome (no window) and saves everything the art step needs into bake/raw/.
import { mkdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { ROOT, withPage } from './chrome.mjs';
const RAW = path.join( ROOT, 'bake/raw' );
export const SCALE = 16, W = 1216, H = 736, HEADINGS = 64, CENTRE = [ - 7.5, 0 ];
await mkdir( RAW, { recursive: true } );
await withPage( '/bake/render.html', async page => {
	await page.waitForFunction( 'window.READY', { timeout: 20000 } );
	console.log( await page.evaluate( o => BAKE.init( o ), { scale: SCALE, ss: 4 } ) );
	const save = async ( name, url ) => writeFile( path.join( RAW, name ), Buffer.from( url.split( ',' )[ 1 ], 'base64' ) );
	// Ground point seen at a map pixel: inverse of the flat projection.
	const right = SCALE * Math.SQRT1_2, down = SCALE * Math.SQRT1_2 * 9.18 / Math.hypot( 9.27 * Math.SQRT2, 9.18 );
	const at = ( px, py ) => { const a = ( px - W / 2 ) / right, b = ( py - H / 2 ) / down; return [ CENTRE[ 0 ] + ( a + b ) / 2, CENTRE[ 1 ] + ( b - a ) / 2 ]; };
	const B = 256, jobs = [];
	for ( let y = 0; y < H; y += B ) for ( let x = 0; x < W; x += B ) {
		const h = Math.min( B, H - y ), c = at( x + B / 2, y + h / 2 );
		await save( `map_${ x }_${ y }.png`, await page.evaluate( ( ...a ) => BAKE.color( ...a ), ...c, B, h ) );
	}
	for ( const k of [ 'scene', 'corridor' ] ) await writeFile( path.join( RAW, `depth_${ k }.bin` ), Buffer.from( await page.evaluate( ( ...a ) => BAKE.depth( ...a ), ...at( W / 2, H / 2 ), W, H, k ), 'base64' ) );
	for ( let s = - 1; s <= 1; s ++ ) for ( let i = 0; i < HEADINGS; i ++ ) await save( `truck_${ s + 1 }_${ String( i ).padStart( 2, '0' ) }.png`, await page.evaluate( ( ...a ) => BAKE.truck( ...a ), 'vehicle-truck-yellow', i / HEADINGS, s, 48, false ) );
	for ( let i = 0; i < HEADINGS; i ++ ) await save( `shadow_${ String( i ).padStart( 2, '0' ) }.png`, await page.evaluate( ( ...a ) => BAKE.truck( ...a ), 'vehicle-truck-yellow', i / HEADINGS, 0, 48, true ) );
	await writeFile( path.join( RAW, 'meta.json' ), JSON.stringify( { SCALE, W, H, HEADINGS, CENTRE, right, down, B } ) );
} );
