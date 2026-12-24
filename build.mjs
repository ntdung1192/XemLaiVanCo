// Gộp thư viện vào một file HTML duy nhất: node build.mjs
import fs from 'fs'; import {buildSync} from 'esbuild';
const r=(f,e='utf8')=>fs.readFileSync('node_modules/'+f,e);
const js=buildSync({stdin:{contents:"import {Chess} from 'chess.js';globalThis.Chess=Chess",resolveDir:'.'},bundle:true,format:'iife',write:false}).outputFiles[0].text;
let sf=r('stockfish/bin/stockfish-19-lite-single.js'); const mark='.instantiateWasm=function(e,r){';   // bản đơn luồng: GitHub Pages không gửi header mà bản đa luồng cần
if(sf.split(mark).length!==2) throw Error('engine changed');
sf=`self.__w=Uint8Array.from(atob("${r('stockfish/bin/stockfish-19-lite-single.wasm','base64')}"),c=>c.charCodeAt(0));\n`+sf.replace(mark,mark+'return WebAssembly.instantiate(self.__w,e).then(function(t){return r(t.instance,t.module),t.instance.exports});');
const pc=r('cm-chessboard/assets/pieces/standard.svg').replace(/^[\s\S]*?<\/desc>/,'').replace(/<\/svg>\s*$/,'').replace(/\s+id="Shape"/g,'');
for(const s of [js,sf]) if(/<\/script/i.test(s)) throw Error('script tag');
fs.writeFileSync('index.html',fs.readFileSync('src/index.html','utf8').replace('/*PIECES*/',()=>pc).replace('/*ENGINE*/',()=>sf).replace('/*CHESSJS*/',()=>js));
