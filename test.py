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
    b=p.chromium.launch(); c=b.new_context(viewport={'width':390,'height':760},has_touch=True); pg=c.new_page(); errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)))
    H={'access-control-allow-origin':'*'}
    game=lambda r:{'rules':r,'pgn':PGN,'end_time':1766600000,'white':{'username':'<b>alice','rating':800,'result':'win'},'black':{'username':'bob','rating':812,'result':'checkmated'}}
    def api(rt):
        u=rt.request.url
        if 'nobody' in u: return rt.fulfill(status=404,json={},headers=H)
        if u.endswith('archives'): return rt.fulfill(json={'archives':['https://api.chess.com/pub/player/bob/games/2026/11','https://api.chess.com/pub/player/bob/games/2026/12']},headers=H)
        rt.fulfill(json={'games':[game('chess'),game('chess960')]},headers=H)
    pg.route('https://api.chess.com/**',api); pg.route('https://fonts.*/**',lambda r:r.abort())
    T=lambda x: pg.evaluate('x=>window.T(x)',x)
    ready=lambda: pg.wait_for_function("T('!pool.length&&!main&&G.cls.filter(Boolean).length===G.mv.length')",timeout=120000)
    view=lambda: pg.evaluate('document.body.dataset.view')
    pg.goto(SRC.as_uri()); assert view()=='pick'
    # tìm ván
    pg.fill('#user','nobody'); pg.click('#uform button'); pg.wait_for_function("document.getElementById('msg').textContent.includes('Không tìm thấy')")
    pg.fill('#user','bob'); pg.click('#uform button'); pg.wait_for_selector('#games button'); assert pg.locator('#games button').count()==1 and '<b>alice' in pg.inner_text('#games')
    pg.click('#pbox summary'); pg.fill('#pgn','rác'); pg.click('#pform button'); assert 'Không đọc được PGN' in pg.inner_text('#msg')
    # tổng kết: đúng màu quân, đúng ván thua
    pg.click('#games button'); ready(); assert pg.evaluate('scrollY')==0; assert view()=='sum' and T('G.mine')=='b' and T('flip')
    assert 'Ván này bạn thua' in pg.inner_text('#says') and '3... Nf6' in pg.inner_text('#says'),pg.inner_text('#says')
    assert T("G.cls.map(c=>c.k).join()").endswith('blun,best') and T('G.cls[0].k')=='book',T("G.cls.map(c=>c.k).join()")
    pg.click('#more'); assert 'Khai cuộc' in pg.inner_text('#sum')
    # bấm vào từng giai đoạn để xem độ chính xác
    assert pg.locator('#phase .sub').count()==0; pg.locator('#phase tr').nth(0).locator('td').first.click(); assert pg.locator('#phase .sub').count()==1
    x=pg.locator('#phase .sub span').all_inner_texts(); y=pg.locator('#sum .acc span').all_inner_texts(); assert x==y,(x,y)   # ván ngắn chỉ có khai cuộc nên bằng độ chính xác cả ván
    pg.click('#phase [data-ph="2"]'); assert 'ván chưa tới đây' in pg.inner_text('#phase') and pg.locator('#phase .sub').count()==2; pg.click('#phase [data-ph="2"]'); assert pg.locator('#phase .sub').count()==1
    # xem lại
    pg.click('#start'); assert view()=='play'
    for i in range(6): pg.click('#aGo')
    x=pg.inner_text('#say2'); assert 'là sai lầm nghiêm trọng' in x and 'Đối thủ có thể đáp Qxf7#' in x,x
    x=pg.inner_text('#tell'); assert 'Nước này:' in x and 'Nên đi' in x and 'Vì sao chưa tốt' in x,x
    assert pg.locator('#marks .arrow').count()==2
    pg.click('#gear'); pg.uncheck('#arrow'); pg.click('#ok'); assert pg.locator('#marks .arrow').count()==1
    pg.click('#gear'); pg.check('#arrow'); pg.click('#ok')
    ok=lambda n: pg.wait_for_function(f"T('!!G.cls[{n-1}]&&ply==={n}')",timeout=30000)
    pg.click('#aBest'); ok(6); assert T('!!main') and T('G.cls[5].k') in ('best','great') and pg.inner_text('#aGo')=='Quay lại ván'
    pg.click('#aGo'); assert T('main===null&&ply===6&&G.mv.length===7')
    pg.click('#aTry'); assert T('quest===5&&ply===5') and 'Tìm nước tốt hơn' in pg.inner_text('#say2') and pg.locator('#marks .arrow').count()==0
    T("play('g7','g6')"); ok(6); assert T('!BAD.includes(G.cls[5].k)'); pg.click('#aTry'); assert T('quest===5&&main===null'); T("play('a7','a6')"); ok(6); assert T('BAD.includes(G.cls[5].k)'); pg.click('#aGo'); assert T('ply===6&&main===null')
    T('go(2)'); n=T('G.mv.length'); pg.click('#aShow'); pg.wait_for_function("T('!!main&&ply===G.mv.length')",timeout=15000); pg.click('#aGo'); assert T('ply===2&&G.mv.length')==n
    T('go(9)'); pg.click('#aGo'); assert view()=='sum'; pg.go_back(); assert view()=='play'; pg.click('#back'); pg.click('#back'); assert view()=='pick'
    pg.reload(); assert T('G.pgn.includes("alice")&&pool.length===0')          # ván cũ mở lại không phải chấm lại
    # hiệu ứng: đi tới, đi lùi, ăn quân, nhập thành, bắt Tốt qua đường
    T("load('1. e4 Nf6 2. e5 d5 3. exd6 e5 4. Nf3 Nc6 5. Bc4 Bxd6 6. O-O O-O');show('play')"); ready()
    moving="[...document.querySelectorAll('#men use')].filter(e=>e.getAnimations().length).length"; seen=[]
    for i in range(12): seen.append(pg.evaluate(f"(()=>{{document.getElementById('next').click();return {moving}}})()")); pg.wait_for_timeout(260)
    assert seen==[1,1,1,1,2,1,1,1,1,2,2,2],seen
    assert pg.evaluate("document.querySelectorAll('#men use').length")==30
    assert pg.evaluate(f"(()=>{{document.getElementById('prev').click();return {moving}}})()")==2
    # chạm đúp trên điện thoại: cú thứ hai bị chặn (không phóng to) nhưng nút vẫn ăn đủ số lần bấm
    pg.evaluate("window.N=[];document.addEventListener('touchend',e=>N.push(e.defaultPrevented))")
    T('go(0)'); r=pg.locator('#next').bounding_box()
    for i in range(5): pg.touchscreen.tap(r['x']+20,r['y']+20)
    pg.wait_for_timeout(400); assert T('ply')==5 and pg.evaluate('N')==[False,True,True,True,True],(T('ply'),pg.evaluate('N'))
    pg.wait_for_timeout(600); pg.evaluate('N.length=0'); T('go(2)'); r=pg.locator('#board').bounding_box(); z=r['width']/8
    for i in range(2): pg.touchscreen.tap(r['x']+z*4.5,r['y']+z*4.5)   # chạm đúp vào quân: chọn rồi bỏ chọn
    pg.wait_for_timeout(200); assert pg.evaluate('N')==[False,True] and T('sel===null&&main===null&&ply===2')
    pg.touchscreen.tap(r['x']+z*1.5,r['y']+z*7.5); pg.touchscreen.tap(r['x']+z*2.5,r['y']+z*5.5); pg.wait_for_timeout(300); assert T('!!main&&ply===3')   # chọn quân rồi chạm nhanh ô đến
    T('leave()'); pg.wait_for_timeout(600)
    # chạm và kéo quân để thử nước khác
    def pt(q):
        r=pg.evaluate("(()=>{const r=document.getElementById('board').getBoundingClientRect();return [r.left,r.top,r.width/8]})()"); x,y=ord(q[0])-97,8-int(q[1]); return r[0]+(x+.5)*r[2],r[1]+(y+.5)*r[2]
    tap=lambda q: pg.mouse.click(*pt(q))
    def dragp(a,b): pg.mouse.move(*pt(a)); pg.mouse.down(); pg.mouse.move(*pt(b),steps=6); pg.mouse.up()
    T('go(2)'); pg.wait_for_timeout(300); keep=T("[G.mv.length,ply,JSON.stringify(G.ev)]")
    tap('e4'); assert pg.locator('#dots circle').count()==1; tap('e4'); assert pg.locator('#dots circle').count()==0
    tap('b1'); tap('b5'); assert T('main===null')
    tap('b1'); tap('c3'); ok(3); assert 'Đang thử' in pg.inner_text('#tell'); dragp('d7','d5'); ok(4); assert pg.locator('#moves .mine').count()==2
    pg.click('#prev'); pg.wait_for_timeout(250); tap('e7'); tap('e5'); ok(4); assert T("G.mv.map(m=>m.san).join(' ')")=='e4 Nf6 Nc3 e5'
    pg.click('#aGo'); assert T("[G.mv.length,ply,JSON.stringify(G.ev)]")==keep
    tap('e4'); tap('e5'); assert T('main===null&&ply===3')
    T("load('[SetUp \"1\"]\\n[FEN \"8/P6k/8/8/8/8/8/K7 w - - 0 1\"]\\n\\n1. Kb2 Kg6 *')"); ready(); tap('a7'); tap('a8'); pg.click('#promo [data-p=r]'); ok(1); assert T("G.mv[0].san")=='a8=R'
    # tỉ lệ: bàn cờ vuông, không tràn ngang, nút bấm nằm trọn trong màn hình đầu
    T("load(SAMPLE)"); ready(); T('go(20)')
    for w,h in [(320,568),(360,640),(375,553),(375,667),(390,664),(390,844),(412,915),(768,1024),(740,360),(844,390),(1280,800)]:
        for v in ('pick','sum','play'):
            pg.set_viewport_size({'width':w,'height':h}); T(f"show('{v}')"); pg.wait_for_timeout(120); assert pg.evaluate('document.documentElement.scrollWidth')<=w,(w,h,v)
        r=pg.evaluate("(()=>{scrollTo(0,0);const b=document.getElementById('board').getBoundingClientRect(),a=document.getElementById('acts').getBoundingClientRect(),q=document.querySelector('#coach .bub').getBoundingClientRect();return [b.width,b.height,b.bottom,a.bottom,q.top,q.bottom].map(Math.round)})()")
        print(w,h,r); assert abs(r[0]-r[1])<=1 and r[2]<=h+1 and r[3]<=h+1 and r[4]>=0 and (w>=600 or r[0]==w); pg.screenshot(path=f'/tmp/w{w}x{h}.png')
    print('errs',errs); assert not errs; b.close()
