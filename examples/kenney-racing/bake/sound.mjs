// Bakes sounds to 18157 Hz mono WAV. The engine and crashes come from the original's own synth code,
// the skid from its recording.
import { mkdirSync, writeFileSync } from 'node:fs';
import { EngineCore, RPM_IDLE, RPM_MAX } from '../compare/ref/js/EngineWorklet.js';
import { fillImpact } from '../compare/ref/js/ImpactSound.js';
import { withPage } from './chrome.mjs';
const RATE = 18157, OUT = new URL( '../gba/sfx/', import.meta.url ); mkdirSync( OUT, { recursive: true } );
function wav( name, d, peak = 0.95 ) {
	const top = d.reduce( ( m, v ) => Math.max( m, Math.abs( v ) ), 0 ), b = Buffer.alloc( 44 + d.length * 2 );
	b.write( 'RIFF' ); b.writeUInt32LE( 36 + d.length * 2, 4 ); b.write( 'WAVEfmt ', 8 ); b.writeUInt32LE( 16, 16 ); b.writeUInt16LE( 1, 20 ); b.writeUInt16LE( 1, 22 );
	b.writeUInt32LE( RATE, 24 ); b.writeUInt32LE( RATE * 2, 28 ); b.writeUInt16LE( 2, 32 ); b.writeUInt16LE( 16, 34 ); b.write( 'data', 36 ); b.writeUInt32LE( d.length * 2, 40 );
	d.forEach( ( v, i ) => b.writeInt16LE( Math.round( v / top * peak * 32767 ), 44 + i * 2 ) );
	writeFileSync( new URL( name + '.wav', OUT ), b ); console.log( name, ( d.length / RATE ).toFixed( 2 ) + ' s' );
}
// Joins the end of a recording to its start with an equal-power fade.
function loop( d, n, fade ) { const o = d.slice( 0, n ); for ( let i = 0; i < fade; i ++ ) { const t = i / fade; o[ i ] = d[ i ] * Math.sqrt( t ) + d[ n + i ] * Math.sqrt( 1 - t ); } return o; }
for ( const [ name, rpm, load, cycles ] of [ [ 'engine_low', 2200, 1, 20 ], [ 'engine_high', 4400, 1, 40 ], [ 'engine_coast', 2200, 0.06, 20 ] ] ) {
	const e = new EngineCore( RATE ), per = 120 / rpm * RATE, n = Math.round( per * cycles ), fade = Math.round( per * 2 ), skip = Math.round( per * 40 ), d = new Float32Array( skip + n + fade );
	for ( let i = 0; i < d.length; i += 128 ) { const s = d.subarray( i, i + 128 ); e.process( s, s.length, rpm, load ); }
	wav( name, loop( d.slice( skip ), n, fade ) );
}
for ( const [ name, seed, hard ] of [ [ 'knock', 2, 0.4 ], [ 'crash1', 4, 1 ], [ 'crash2', 5, 1 ] ] ) { const d = new Float32Array( Math.floor( 0.6 * RATE ) ); fillImpact( d, RATE, seed, hard ); wav( name, d ); }
const skid = await withPage( '/bake/blank.html', page => page.evaluate( async rate => {
	const a = await ( await fetch( '/compare/ref/audio/skid.ogg' ) ).arrayBuffer(), b = await new OfflineAudioContext( 1, 1, rate ).decodeAudioData( a );
	return Array.from( b.getChannelData( 0 ) );
}, RATE ) );
const n = Math.min( skid.length - 1500, RATE * 3 ); wav( 'skid', loop( Float32Array.from( skid ), n, 1500 ) );
console.log( 'idle to top rpm', RPM_IDLE, RPM_MAX );
