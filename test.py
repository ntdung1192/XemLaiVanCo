import time
from pathlib import Path
from playwright.sync_api import sync_playwright
# bản sao có thêm cửa T(...) để kiểm tra biến bên trong
SRC=Path('/tmp/xlvc-test.html'); SRC.write_text(Path('index.html').read_text().replace('/* ---- Khởi động ---- */','window.T=x=>eval(x);'))
PGN='''[Event "Live Chess"]
[White "alice"]
[Black "bob"]
[WhiteElo "800"]
[BlackElo "812"]
[Result "1-0"]

1. e4 {[%clk 0:09:58]} 1... e5 {[%clk 0:09:55]} 2. Bc4 {[%clk 0:09:50]} 2... Nc6 {[%clk 0:09:50]} 3. Qh5 {[%clk 0:09:40]} 3... Nf6 {[%clk 0:09:30]} 4. Qxf7# {[%clk 0:09:30]} 1-0'''
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={'width':390,'height':844}); errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)))
    H={'access-control-allow-origin':'*'}
    game=lambda r:{'rules':r,'pgn':PGN,'end_time':1766600000,'white':{'username':'alice','rating':800,'result':'win'},'black':{'username':'<b>bob','rating':812,'result':'checkmated'}}
    def api(rt):
        u=rt.request.url
        if 'nobody' in u: return rt.fulfill(status=404,json={},headers=H)
        if u.endswith('archives'): return rt.fulfill(json={'archives':['https://api.chess.com/pub/player/bob/games/2026/11','https://api.chess.com/pub/player/bob/games/2026/12']},headers=H)
        rt.fulfill(json={'games':[game('chess'),game('chess960')]},headers=H)
    pg.route('https://api.chess.com/**',api); pg.route('https://fonts.*/**',lambda r:r.abort())
    pg.goto(SRC.as_uri()); t=time.time()
    pg.wait_for_selector('#prog',state='hidden',timeout=120000); print('sample',round(time.time()-t,1),'s'); print(pg.inner_text('#sum'))
    pg.click('#err'); print(pg.inner_text('#tell')); pg.screenshot(path='/tmp/m1.png',full_page=True)
    pg.set_viewport_size({'width':1280,'height':800}); pg.screenshot(path='/tmp/d1.png')
    pg.set_viewport_size({'width':390,'height':844})
    pg.fill('#user','nobody'); pg.click('#uform button'); pg.wait_for_timeout(300); print(pg.inner_text('#msg'))
    pg.fill('#user','bob' ); pg.click('#uform button'); pg.wait_for_selector('#games button'); print(pg.inner_text('#games'),pg.inner_text('#month'))
    pg.click('#games button'); pg.wait_for_selector('#prog',state='hidden',timeout=60000); print(pg.inner_text('#sum'))
    for i in range(7):
        pg.click('#next')
        if i>=4: print('--',pg.inner_text('#tell'),'|',pg.inner_text('#score'))
    assert pg.locator('#moves svg.ic').count()==7 and pg.locator('#moves [aria-label="Sai nghiêm trọng"]').count()==1
    pg.reload(); assert pg.is_hidden('#prog'); print('restored',pg.inner_text('#pTop'))
    pg.screenshot(path='/tmp/m0.png'); pg.click('#again'); pg.click('#pbox summary'); pg.fill('#pgn','rác'); pg.click('#pform button'); print(pg.inner_text('#msg'))
    pg.reload()
    for i in range(6): pg.click('#next')
    x=pg.inner_text('#tell'); assert 'Nước này:' in x and 'Nên đi' in x and 'Vì sao chưa tốt' in x,x
    # hiệu ứng: đi tới, đi lùi, ăn quân, nhập thành, bắt Tốt qua đường
    pg.click('#again'); pg.evaluate("document.getElementById('pbox').open=true"); pg.fill('#pgn','1. e4 Nf6 2. e5 d5 3. exd6 e5 4. Nf3 Nc6 5. Bc4 Bxd6 6. O-O O-O'); pg.click('#pform button'); pg.wait_for_selector('#prog',state='hidden',timeout=60000)
    moving="[...document.querySelectorAll('#men use')].filter(e=>e.getAnimations().length).length"; seen=[]
    for i in range(12): seen.append(pg.evaluate(f"(()=>{{document.getElementById('next').click();return {moving}}})()")); pg.wait_for_timeout(260)
    assert seen==[1,1,1,1,2,1,1,1,1,2,2,2],seen
    assert pg.evaluate("document.querySelectorAll('#men use').length")==30   # quân bị ăn đã biến mất
    assert pg.evaluate(f"(()=>{{document.getElementById('prev').click();return {moving}}})()")==2
    # thử nước khác: chạm, kéo, chấm điểm, quay lại, phong cấp
    T=lambda x: pg.evaluate('x=>window.T(x)',x)
    def pt(q): 
        r=pg.evaluate("(()=>{const r=document.getElementById('board').getBoundingClientRect();return [r.left,r.top,r.width/8]})()"); fl=T("flip"); x,y=ord(q[0])-97,8-int(q[1]); x,y=(7-x,7-y) if fl else (x,y); return r[0]+(x+.5)*r[2],r[1]+(y+.5)*r[2]
    tap=lambda q: pg.mouse.click(*pt(q))
    def dragp(a,b): pg.mouse.move(*pt(a)); pg.mouse.down(); pg.mouse.move(*pt(b),steps=6); pg.mouse.up()
    ok=lambda n: pg.wait_for_function(f"T('!!G.cls[{n-1}]&&ply==={n}')",timeout=30000)
    T('scrollTo(0,0);go(2)'); pg.wait_for_timeout(300); keep=T("[G.mv.length,ply,JSON.stringify(G.ev)]"); old=T("G.mv.length")
    tap('e4'); assert pg.locator('#dots circle').count()==1; tap('e4'); assert pg.locator('#dots circle').count()==0
    tap('b1'); tap('b5'); assert T('main===null')          # nước sai luật thì bỏ qua
    tap('b1'); tap('c3'); ok(3); assert 'Đang thử' in pg.inner_text('#tell') and 'Nước này:' in pg.inner_text('#tell'); assert pg.inner_text('#err')=='Quay lại ván'
    dragp('d7','d5'); ok(4); assert pg.locator('#moves .mine').count()==2; pg.screenshot(path='/tmp/try.png')
    pg.click('#prev'); pg.wait_for_timeout(250); tap('e7'); tap('e5'); ok(4); assert T("G.mv.map(m=>m.san).join(' ')")=='e4 Nf6 Nc3 e5'
    pg.click('#err'); assert T("[G.mv.length,ply,JSON.stringify(G.ev)]")==keep and pg.inner_text('#err')=='Lỗi kế tiếp'
    tap('e4'); tap('e5'); assert T('main===null&&ply===3')      # đúng nước trong ván thì đi tiếp trong ván
    T("load('[SetUp \"1\"]\\n[FEN \"8/P6k/8/8/8/8/8/K7 w - - 0 1\"]\\n\\n1. Kb2 Kg6 *')"); pg.wait_for_selector('#prog',state='hidden',timeout=60000); tap('a7'); tap('a8'); pg.click('#promo [data-p=r]'); ok(1); assert T("G.mv[0].san")=='a8=R'
    T("load('1. e4 Nf6 2. e5 d5')"); pg.wait_for_selector('#prog',state='hidden',timeout=60000)
    pg.click('#moves button[data-i="3"]'); r=pg.evaluate("(()=>{const b=document.getElementById('board').getBoundingClientRect();return [b.top,b.bottom,innerHeight]})()"); assert r[0]>=0 and r[1]<=r[2],r   # bấm nước đi thì quay về bàn cờ
    pg.wait_for_timeout(300); pg.evaluate('scrollTo(0,0)')
    pg.click('#again'); pg.evaluate("document.getElementById('pbox').open=true"); pg.fill('#pgn',PGN); pg.click('#pform button'); pg.wait_for_selector('#prog',state='hidden',timeout=60000)
    for i in range(6): pg.click('#next')
    pg.wait_for_timeout(300)
    before=pg.inner_html('#board'); key="[...document.querySelectorAll('#men use')].map(e=>e.dataset.sq+e.getAttribute('href')).sort().join()"; b0=pg.evaluate(key); pg.click('#peek'); assert pg.evaluate(key)!=b0; pg.click('#peek'); assert pg.evaluate(key)==b0
    assert pg.locator('#marks .arrow').count()==2; pg.uncheck('#arrow'); assert pg.locator('#marks .arrow').count()==1; pg.check('#arrow')
    pg.click('#tell > details > summary'); pg.click('#tell details details summary'); assert 'Qxf7#' in pg.inner_text('#tell details details'); pg.screenshot(path='/tmp/m2.png',full_page=True)
    pg.click('#next'); assert 'chiếu hết' in pg.inner_text('#tell')
    pg.screenshot(path='/tmp/m3.png')
    for w,h in [(320,568),(360,740),(390,844),(412,915),(768,1024),(844,390),(1280,800)]:
        pg.set_viewport_size({'width':w,'height':h}); pg.evaluate('scrollTo(0,0)'); r=pg.evaluate("(()=>{const b=document.getElementById('board').getBoundingClientRect(),n=document.getElementById('nav').getBoundingClientRect();return [b.width,b.height,b.bottom,n.top,document.documentElement.scrollWidth].map(Math.round)})()")
        print(w,h,r); assert abs(r[0]-r[1])<=1 and r[4]<=w
        pg.screenshot(path=f'/tmp/s{w}.png')
    print('overflow',pg.evaluate('document.documentElement.scrollWidth'),'errs',errs); b.close()
