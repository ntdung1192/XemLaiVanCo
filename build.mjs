// Gộp thư viện vào một file HTML duy nhất: node build.mjs
import fs from 'fs'; import {buildSync} from 'esbuild';
const r=(f,e='utf8')=>fs.readFileSync('node_modules/'+f,e);
const js=buildSync({stdin:{contents:"import {Chess} from 'chess.js';globalThis.Chess=Chess",resolveDir:'.'},bundle:true,format:'iife',write:false}).outputFiles[0].text;
let sf=r('stockfish.js/stockfish.wasm.js'); const mark='locateFile:function(e){return e}';
if(!sf.includes(mark)) throw Error('engine changed');
sf=`self.__w=Uint8Array.from(atob("${r('stockfish.js/stockfish.wasm','base64')}"),c=>c.charCodeAt(0));\n`+sf.replace(mark,'wasmBinary:self.__w,'+mark);
const pc=r('cm-chessboard/assets/pieces/standard.svg').replace(/^[\s\S]*?<\/desc>/,'').replace(/<\/svg>\s*$/,'').replace(/\s+id="Shape"/g,'');
for(const s of [js,sf]) if(/<\/script/i.test(s)) throw Error('script tag');
fs.writeFileSync('index.html',fs.readFileSync('src/index.html','utf8').replace('/*PIECES*/',()=>pc).replace('/*ENGINE*/',()=>sf).replace('/*CHESSJS*/',()=>js));
