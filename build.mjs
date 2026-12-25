// Gộp thư viện vào một file HTML duy nhất: node build.mjs
import fs from 'fs'; import {buildSync} from 'esbuild'; import {Chess} from 'chess.js';
const r=(f,e='utf8')=>fs.readFileSync('node_modules/'+f,e);
const js=buildSync({stdin:{contents:"import {Chess} from 'chess.js';globalThis.Chess=Chess",resolveDir:'.'},bundle:true,format:'iife',write:false}).outputFiles[0].text;
let sf=r('stockfish/bin/stockfish-19-lite-single.js'); const mark='.instantiateWasm=function(e,r){';   // bản đơn luồng: GitHub Pages không gửi header mà bản đa luồng cần
if(sf.split(mark).length!==2) throw Error('engine changed');
sf=`self.__w=Uint8Array.from(atob("${r('stockfish/bin/stockfish-19-lite-single.wasm','base64')}"),c=>c.charCodeAt(0));\n`+sf.replace(mark,mark+'return WebAssembly.instantiate(self.__w,e).then(function(t){return r(t.instance,t.module),t.instance.exports});');
const pc=r('cm-chessboard/assets/pieces/standard.svg').replace(/^[\s\S]*?<\/desc>/,'').replace(/<\/svg>\s*$/,'').replace(/\s+id="Shape"/g,'');
// sách khai cuộc: mã băm của mọi thế cờ nằm trong các khai cuộc đã đặt tên (hàm hash phải giống src/index.html)
const hash=s=>{ let h=2166136261; for(let i=0;i<s.length;i++) h=Math.imul(h^s.charCodeAt(i),16777619); return (h>>>0).toString(36); };
const names=[''], pos=new Map();
for(const l of fs.readFileSync('src/openings.tsv','utf8').trim().split('\n').slice(1)){ const [,name,pgn]=l.split('\t'), c=new Chess(); c.loadPgn(pgn); const mv=c.history({verbose:true}); mv.forEach((m,i)=>{ const h=hash(m.after.split(' ').slice(0,4).join(' ')); if(i===mv.length-1){ let n=names.indexOf(name); if(n<0) n=names.push(name)-1; pos.set(h,n); } else if(!pos.has(h)) pos.set(h,''); }); }
const op=JSON.stringify({names,pos:[...pos].map(([h,n])=>h+':'+n).join(' ')});
for(const s of [js,sf,op]) if(/<\/script/i.test(s)) throw Error('script tag');
fs.writeFileSync('index.html',fs.readFileSync('src/index.html','utf8').replace('/*PIECES*/',()=>pc).replace('/*ENGINE*/',()=>sf).replace('/*CHESSJS*/',()=>js).replace('/*OPENINGS*/',()=>op));
