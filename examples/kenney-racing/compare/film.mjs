// Films the ORIGINAL, unmodified, with a scripted clock and keyboard: one 1/60 s tick at a time.
// node compare/film.mjs keys.json outdir firstTick lastTick every [pixel scale]
import { mkdirSync, readFileSync } from 'node:fs';
import path from 'node:path';
import { ROOT, withPage } from '../bake/chrome.mjs';
const [ keysFile, out, first, last, every, scale = 1 ] = [ process.argv[ 2 ], process.argv[ 3 ], ...process.argv.slice( 4 ).map( Number ) ];
const keys = JSON.parse( readFileSync( keysFile ) ); mkdirSync( out, { recursive: true } );
const NM = path.join( ROOT, 'compare/node_modules' ), CDN = { 'https://cdn.jsdelivr.net/npm/three@0.185.1/': NM + '/three/', 'https://esm.sh/crashcat@0.0.3': NM + '/crashcat/dist/index.js', 'https://esm.sh/mathcat/': NM + '/mathcat/dist/' };
const body = f => f.includes( 'crashcat/dist' ) ? readFileSync( f, 'utf8' ).replace( /from\s*(['"])mathcat\1/g, "from 'https://esm.sh/mathcat/index.js'" ) : readFileSync( f );
await withPage( '/bake/blank.html', async page => {
	await page.setViewport( { width: 480, height: 320, deviceScaleFactor: scale } );
	page.on( 'response', r => r.status() >= 400 && console.error( r.status(), r.url() ) );
	await page.setRequestInterception( true );
	page.on( 'request', q => { for ( const [ u, f ] of Object.entries( CDN ) ) if ( q.url().startsWith( u ) ) return q.respond( { contentType: 'text/javascript', headers: { 'access-control-allow-origin': '*' }, body: body( f.endsWith( '/' ) ? f + q.url().slice( u.length ) : f ) } ); q.continue(); } );
	await page.evaluateOnNewDocument( () => {
		let now = 0, next = null; performance.now = () => now; window.requestAnimationFrame = f => ( next = f, 1 );
		const down = {}, set = ( code, on ) => { if ( !! down[ code ] !== on ) { down[ code ] = on; window.dispatchEvent( new KeyboardEvent( on ? 'keydown' : 'keyup', { code, key: code } ) ); } };
		window.ready = () => !! next;
		window.tick = list => { for ( const [ x, z ] of list ) { set( 'ArrowLeft', x < 0 ); set( 'ArrowRight', x > 0 ); set( 'ArrowUp', z > 0 ); set( 'ArrowDown', z < 0 ); now += 1000 / 60; const f = next; next = null; f( now ); } };
	} );
	await page.goto( new URL( '/compare/ref/index.html', page.url() ).href ); await page.waitForFunction( 'ready()', { timeout: 10000, polling: 50 } );
	await page.addStyleTag( { content: '.corner-link{display:none!important}' } );
	for ( let t = 0; t < last; ) {
		const n = t < first ? first - t : every; await page.evaluate( l => tick( l ), keys.slice( t, t + n ) ); t += n;
		await page.screenshot( { path: path.join( out, `o${ String( t ).padStart( 5, '0' ) }.png` ) } );
	}
} );
