// Starts the installed Chrome without a window and serves this example's folder to it.
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
export const ROOT = fileURLToPath( new URL( '..', import.meta.url ) );
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.png': 'image/png', '.glb': 'model/gltf-binary' };
const CHROME = process.env.CHROME ?? { win32: 'C:/Program Files/Google/Chrome/Application/chrome.exe', darwin: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' }[ process.platform ] ?? '/usr/bin/google-chrome';

export async function withPage( url, work ) {
	const puppeteer = ( await import( pathToFileURL( createRequire( path.join( ROOT, 'compare/package.json' ) ).resolve( 'puppeteer-core' ) ) ) ).default;
	const srv = createServer( async ( q, r ) => {
		try {
			const f = path.join( ROOT, decodeURIComponent( new URL( q.url, 'http://x' ).pathname ) );
			if ( ! f.startsWith( ROOT ) ) throw 0;
			const b = await readFile( f ); r.setHeader( 'content-type', TYPES[ path.extname( f ) ] ?? 'application/octet-stream' ); r.end( b );
		} catch { r.statusCode = 404; r.end(); }
	} );
	await new Promise( ok => srv.listen( 0, '127.0.0.1', ok ) );
	const browser = await puppeteer.launch( { executablePath: CHROME, headless: true, args: [ '--enable-gpu', '--ignore-gpu-blocklist' ] } );
	try {
		const page = await browser.newPage();
		page.on( 'pageerror', e => console.error( 'page:', e.message ) ); page.on( 'console', m => [ 'error', 'log' ].includes( m.type() ) && console.error( 'page:', m.text() ) );
		await page.goto( `http://127.0.0.1:${ srv.address().port }${ url }` );
		return await work( page );
	} finally { await browser.close(); srv.close(); }
}
