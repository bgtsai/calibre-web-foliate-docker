# v1.93.0：二級設定面板（分組清單＋內容、手機單欄、記住上次分組、柵格、浮起來、對比度、教學切換分組）、滑鼠也用刻度尺
# 用法：python3 ft193.py <dp.html> <dr.js> <瀏覽器>（截圖寫到 OUT_DIR，預設 /tmp；觸控用 coarse 模擬只有 Chromium 能跑）
import sys, os, json
exec(open('ft180.py').read().split("with sync_playwright() as p:")[0])
OUT_DIR = os.environ.get('OUT_DIR', '/tmp')
BR = sys.argv[3]
INIT = "try{sessionStorage.setItem('cwfm-v188-test','1')}catch(e){}"
P = "document.querySelector('.cwfm-settings-panel')"
FONT = "[...document.querySelectorAll('.cwfm-settings-panel input[type=range]')].find(x=>/^字級/.test(x.closest('.cwfm-field').querySelector('label').textContent))"
NAMES = ['設定檔', '套用顏色', '字體', '文字排版', '簡繁轉換', '版面配置', '插頁設定', '翻頁設定', '介面隱藏', '閱讀紀錄', '快速鍵', '語言 / Language', '錯誤紀錄', '教學', '關於']


def start(b, w, h, scheme='dark', tut=False, **kw):
    ctx = b.new_context(viewport={'width': w, 'height': h}, locale='zh-TW', color_scheme=scheme, **kw)
    ctx.add_init_script(INIT + ("try{sessionStorage.setItem('cwfm-tut-test','1')}catch(e){}" if tut else ''))
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: 't2' in str(e) or errs.append(str(e)[:300]))  # 't2' is null：引擎既有的偶發錯誤（mod CLAUDE.md v1.89.0），與本測試無關
    pg.goto(URL); pg.wait_for_timeout(4000 if not tut else 5500)
    return ctx, pg, errs


def open_panel(pg):
    pg.evaluate("document.querySelector('[data-cwfm-tut=\"gear\"]').click()"); pg.wait_for_timeout(600)


def go(pg, key):
    pg.evaluate(f"document.querySelector('.cwfm-sec-item[data-cwfm-sec=\"{key}\"]').click()"); pg.wait_for_timeout(250)


SHOWN = "[...document.querySelectorAll('.cwfm-fields-wrap>.cwfm-group')].filter(g=>g.getBoundingClientRect().height>0).map(g=>g.dataset.cwfmSec)"
# 每一組：內容不超出卡片、沒有左右捲動
OVER = """(()=>{const g=document.querySelector('.cwfm-group.cwfm-sec-on');const r=g.getBoundingClientRect();const w=document.querySelector('.cwfm-fields-wrap');
  const bad=[...g.querySelectorAll('*')].filter(e=>{const q=e.getBoundingClientRect();return q.width&&q.height&&(q.right>r.right+0.6||q.left<r.left-0.6)}).map(e=>e.className||e.tagName).slice(0,4);
  return {bad,h:w.scrollWidth-w.clientWidth,body:g.querySelector('.cwfm-group-body').children.length}})()"""
CONTRAST = """(()=>{const c=document.createElement('canvas').getContext('2d',{willReadFrequently:true});
  const px=(...cs)=>{c.clearRect(0,0,1,1);cs.forEach(x=>{c.fillStyle=x;c.fillRect(0,0,1,1)});return [...c.getImageData(0,0,1,1).data].slice(0,3)};
  const L=a=>{const f=a.map(v=>{v/=255;return v<=.03928?v/12.92:((v+.055)/1.055)**2.4});return .2126*f[0]+.7152*f[1]+.0722*f[2]};
  const st=getComputedStyle(document.documentElement),v=n=>st.getPropertyValue(n).trim();
  const cr=(a,b)=>{const x=L(a),y=L(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)};
  const base=px(v('--cwfm-nav-bg')),card=px(v('--cwfm-detail-bg')),lift=px(v('--cwfm-detail-bg'),v('--cwfm-raise'));
  const T=px(v('--cwfm-text')),S=px(v('--cwfm-text-secondary'));
  return {navText:cr(T,base),cardText:cr(T,card),liftText:cr(T,lift),sub:cr(S,card)}})()"""

with sync_playwright() as p:
    b = getattr(p, BR).launch()
    for scheme in ('dark', 'light'):
        ctx, pg, errs = start(b, 1280, 900, scheme)
        open_panel(pg)
        r = pg.evaluate(f"(()=>{{const n=[...document.querySelectorAll('.cwfm-sec-item')];const pr={P}.getBoundingClientRect();return {{names:n.map(x=>x.textContent.trim()),w:pr.width,right:pr.right,narrow:{P}.classList.contains('cwfm-sec-narrow')}}}})()")
        check(f'[{scheme}] 分組清單＝15 組、順序不變、兩欄、面板寬 556', r['names'] == NAMES and r['w'] == 556 and not r['narrow'], r)
        check(f'[{scheme}] 右邊只顯示一組，預設是設定檔', pg.evaluate(SHOWN) == ['group_theme'], pg.evaluate(SHOWN))
        bad = []
        for k in pg.evaluate("[...document.querySelectorAll('.cwfm-sec-item')].map(x=>x.dataset.cwfmSec)"):
            go(pg, k); o = pg.evaluate(OVER)
            if pg.evaluate(SHOWN) != [k] or o['bad'] or o['h'] > 0 or not o['body']: bad.append([k, o])
            if k in ('group_theme', 'group_color', 'group_typography', 'group_layout', 'group_page_turn', 'group_keybindings', 'group_errlog'): pg.screenshot(path=f'{OUT_DIR}/v193_{BR}_{scheme}_{k}.png', clip={'x': 680, 'y': 0, 'width': 600, 'height': 900})
        check(f'[{scheme}] 每一組點了就切過去、有內容、不超出卡片、沒有左右捲動', not bad, bad)
        # v1.93.1：沒有卡片；右邊整欄一個底色（標題列下緣到面板底、靠到右緣），左邊清單深一階
        fl = pg.evaluate(f"""(()=>{{const R=e=>e.getBoundingClientRect(),C=e=>getComputedStyle(e);const p=R({P}),h=R(document.querySelector('.cwfm-settings-panel .cwfm-panel-header')),n=document.querySelector('.cwfm-sec-nav'),w=document.querySelector('.cwfm-fields-wrap'),g=document.querySelector('.cwfm-group.cwfm-sec-on');
            const a=R(n),b=R(w),sum=c=>c.match(/\\d+/g).slice(0,3).reduce((x,y)=>x+ +y,0);
            return {{top:b.top-h.bottom,bottom:p.bottom-b.bottom,right:p.right-b.right,join:b.left-a.right,left:a.left-p.left,navBottom:p.bottom-a.bottom,card:[C(g).backgroundColor,C(g).boxShadow,C(g).borderTopWidth],nav:sum(C(n).backgroundColor),det:sum(C(w).backgroundColor)}}}})()""")
        check(f'[{scheme}] 右邊整欄一個底色、兩欄相接填滿、左邊深一階、沒有卡片', all(abs(fl[k]) < .6 for k in ('top', 'bottom', 'right', 'join', 'left', 'navBottom')) and fl['card'] == ['rgba(0, 0, 0, 0)', 'none', '0px'] and fl['det'] - fl['nav'] >= 24, fl)
        c = pg.evaluate(CONTRAST)
        check(f'[{scheme}] 對比度：主要字 ≥7、次要字 ≥4.5', min(c['navText'], c['cardText'], c['liftText']) >= 7 and c['sub'] >= 4.5, c)
        sh = pg.evaluate("""(()=>{const s=(e)=>{const c=getComputedStyle(e);return c.backgroundColor+'|'+c.boxShadow};const on=document.querySelector('.cwfm-sec-item.cwfm-sec-on');
            return {on:s(on), btns:[...document.querySelectorAll('.cwfm-settings-panel .cwfm-confirm-cancel')].map(s)}})()""")
        check(f'[{scheme}] 浮起來：清單選中格與面板按鈕同一套樣式', sh['btns'] and all(x == sh['on'] for x in sh['btns']) and '0px' in sh['on'], sh)
        go(pg, 'group_color')
        sw = pg.evaluate("[...document.querySelectorAll('.cwfm-group.cwfm-sec-on .cwfm-color-swatch-btn')].map(e=>[e.offsetWidth,e.offsetHeight])")
        check(f'[{scheme}] 切到顏色才量色塊：都是正方形', sw and all(a == h and a > 0 for a, h in sw), sw)
        check(f'[{scheme}] 沒有頁面錯誤', not errs, errs); ctx.close()

    # 柵格、記住上次分組、鍵盤
    ctx, pg, errs = start(b, 1280, 700)
    open_panel(pg); go(pg, 'group_typography')
    g = pg.evaluate(f"""(()=>{{const R=e=>e.getBoundingClientRect();const pr=R({P});const n=R(document.querySelector('.cwfm-sec-item'));const c=R(document.querySelector('.cwfm-group.cwfm-sec-on'));
        const rows=[...document.querySelectorAll('.cwfm-sec-item')].map(e=>[R(e).height,R(e).top]);return {{navL:n.left-pr.left,navW:n.width,cardL:c.left-pr.left,cardW:c.width,rows}}}})()""")
    check('柵格：清單 2 格（156）、設定內容 4 格（320）、左緣 16／204、列高 32、列距是 4 的倍數', [g['navL'], g['navW'], g['cardL'], g['cardW']] == [16, 156, 204, 320] and all(h == 32 for h, _ in g['rows']) and all(round(g['rows'][i+1][1]-g['rows'][i][1], 2) % 4 == 0 for i in range(14)), g)
    cl = pg.evaluate("(()=>{const n=document.querySelector('.cwfm-sec-nav').getBoundingClientRect(),i=document.querySelector('.cwfm-sec-item').getBoundingClientRect(),h=document.querySelector('.cwfm-settings-panel h3').getBoundingClientRect();return [n.right-i.right,i.left-n.left,h.left-i.left]})()")
    check('選中格左右都留 ≥4px 不被捲動區切掉、標題左緣跟清單切齊', cl[0] >= 4 and cl[1] >= 4 and abs(cl[2]) < .6, cl)
    sv = pg.evaluate("window.__cwfm.settings.settingsSection")
    pg.reload(); pg.wait_for_timeout(4000); open_panel(pg)
    check('重新開書：停在上次那一組（文字排版）', sv == 'group_typography' and pg.evaluate(SHOWN) == ['group_typography'], [sv, pg.evaluate(SHOWN)])
    pg.evaluate("document.querySelector('.cwfm-sec-item[data-cwfm-sec=\"group_layout\"]').focus()"); pg.keyboard.press('Enter'); pg.wait_for_timeout(300)
    check('鍵盤：清單項目按 Enter 切換', pg.evaluate(SHOWN) == ['group_layout'], pg.evaluate(SHOWN))

    # 滑鼠刻度尺（真的滑鼠事件）
    go(pg, 'group_typography')
    pg.evaluate(f"{FONT}.value='150';{FONT}.dispatchEvent(new Event('change',{{bubbles:true}}));{FONT}.scrollIntoView({{block:'center'}})"); pg.wait_for_timeout(500)
    S = pg.evaluate(f"(()=>{{const s={FONT},r=s.getBoundingClientRect(),a=+s.min,z=+s.max;return {{x:r.left+7.5+(r.width-15)*(s.value-a)/(z-a),y:r.top+r.height/2,l:r.left,w:r.width,min:a,max:z}}}})()")
    ST = f"(()=>{{const m=document.querySelector('.cwfm-mag'),bb=document.querySelector('.cwfm-mag-bubble');return {{mag:!!m&&getComputedStyle(m).opacity,val:bb&&bb.querySelector('b').textContent,name:bb&&bb.querySelector('small').textContent,needle:m&&m.querySelector('.cwfm-mag-needle').getBoundingClientRect().x,op:getComputedStyle({P}).opacity,font:window.__cwfm.settings.fontSize,raw:{FONT}.value}}}})()"
    pg.mouse.move(S['x'], S['y']); pg.mouse.down(); pg.wait_for_timeout(450)
    m = pg.evaluate(ST)
    check('滑鼠按住把手：刻度尺出現、名稱＋數值、值不變、面板 5%', float(m['mag']) > .98 and m['val'] == '150' and m['name'].startswith('字級') and m['font'] == 150 and abs(float(m['op']) - .05) < .01 and abs(m['needle'] + 1.5 - S['x']) <= 2, m)
    pg.screenshot(path=f'{OUT_DIR}/v193_{BR}_ruler.png')
    pg.mouse.move(S['x'] - 24, S['y'], steps=4); pg.wait_for_timeout(80); m = pg.evaluate(ST)
    check('滑鼠左移 24px＝2 格（140；右側靠近螢幕邊會自動縮格距，不拿來驗），原生拖動沒有插手', m['val'] == '140' and float(m['raw']) == 140, m)
    pg.mouse.up(); pg.wait_for_timeout(500); m = pg.evaluate(ST)
    check('放開：刻度尺收起、面板恢復、值留著', not m['mag'] and m['op'] == '1' and m['font'] == 140, m)
    tx = S['l'] + S['w'] * .25; want = S['min'] + (S['max'] - S['min']) * (tx - S['l'] - 7.5) / (S['w'] - 15)
    pg.mouse.move(tx, S['y']); pg.mouse.down(); pg.wait_for_timeout(300); m = pg.evaluate(ST); pg.mouse.up(); pg.wait_for_timeout(500); m2 = pg.evaluate(ST)
    check('滑鼠點軌道其他位置：先跳過去、刻度尺從那裡開始、沒拖也會存', m['mag'] == '1' and abs(float(m['val']) - want) <= 5 and m2['font'] == float(m['val']), [want, m, m2])
    pg.keyboard.press('ArrowRight'); pg.wait_for_timeout(500); m3 = pg.evaluate(ST)
    check('拖完焦點在滑桿：方向鍵可微調', m3['font'] > m2['font'], [m2['font'], m3['font']])
    pg.mouse.move(tx, S['y']); pg.mouse.down(button='right'); pg.wait_for_timeout(200); m = pg.evaluate(ST); pg.mouse.up(button='right')
    check('滑鼠右鍵不出現刻度尺', not m['mag'], m); check('沒有頁面錯誤', not errs, errs); ctx.close()

    # 手機寬：單欄
    tk = dict(is_mobile=True, has_touch=True) if BR == 'chromium' else {}
    ctx, pg, errs = start(b, 390, 844, 'light', **tk)
    open_panel(pg)
    VIS = f"(()=>{{const v=s=>{{const e=document.querySelector(s);return !!e&&e.getBoundingClientRect().width>0}};return {{nav:v('.cwfm-sec-nav'),detail:v('.cwfm-fields-wrap'),back:v('.cwfm-sec-back'),w:{P}.getBoundingClientRect().width}}}})()"
    v0 = pg.evaluate(VIS); pg.screenshot(path=f'{OUT_DIR}/v193_{BR}_phone_list.png')
    bad = []
    for k in pg.evaluate("[...document.querySelectorAll('.cwfm-sec-item')].map(x=>x.dataset.cwfmSec)"):
        go(pg, k); v = pg.evaluate(VIS); o = pg.evaluate(OVER)
        if v['nav'] or not v['detail'] or not v['back'] or o['bad'] or o['h'] > 0: bad.append([k, v, o])
        if k == 'group_layout': pg.screenshot(path=f'{OUT_DIR}/v193_{BR}_phone_detail.png')
        pg.evaluate("document.querySelector('.cwfm-sec-back').click()")
    v1 = pg.evaluate(VIS)
    check('手機：先看清單（滿版）→ 點進去只看內容 → 〔返回〕', v0['nav'] and not v0['detail'] and not v0['back'] and v0['w'] == 390 and v1['nav'] and not v1['detail'], [v0, v1])
    check('手機：15 組內容都不超出、沒有左右捲動', not bad, bad); check('手機：沒有頁面錯誤', not errs, errs); ctx.close()

    # iPad（觸控）
    if BR == 'chromium':
        for scheme, w, h in (('dark', 1024, 1366), ('light', 1366, 1024), ('dark', 768, 1024)):
            ctx, pg, errs = start(b, w, h, scheme, is_mobile=True, has_touch=True)
            open_panel(pg); bad = []
            for k in pg.evaluate("[...document.querySelectorAll('.cwfm-sec-item')].map(x=>x.dataset.cwfmSec)"):
                go(pg, k); o = pg.evaluate(OVER)
                if o['bad'] or o['h'] > 0: bad.append([k, o])
                if k in ('group_theme', 'group_color', 'group_typography'): pg.screenshot(path=f'{OUT_DIR}/v193_ipad{w}_{k}.png')
            q = pg.evaluate(f"({{w:{P}.getBoundingClientRect().width,rows:[...document.querySelectorAll('.cwfm-sec-item')].map(e=>e.getBoundingClientRect().height),cut:[...document.querySelectorAll('.cwfm-sec-item')].filter(e=>e.scrollWidth>e.clientWidth).map(e=>e.textContent)}})")
            check(f'iPad {w}×{h}：兩欄 588、每列 44、清單文字沒被切、內容不超出', q['w'] == 588 and all(x == 44 for x in q['rows']) and not q['cut'] and not bad, [q, bad]); ctx.close()
        ctx = b.new_context(viewport={'width': 1024, 'height': 1366}, locale='en-US', is_mobile=True, has_touch=True); ctx.add_init_script(INIT); pg = ctx.new_page(); pg.goto(URL); pg.wait_for_timeout(4000); open_panel(pg)
        cut = pg.evaluate("[...document.querySelectorAll('.cwfm-sec-item')].filter(e=>e.scrollWidth>e.clientWidth).map(e=>[e.textContent,e.scrollWidth,e.clientWidth])")
        check('iPad 英文：清單文字沒被切', not cut, cut); pg.screenshot(path=f'{OUT_DIR}/v193_ipad_en.png'); ctx.close()

    # 教學：每一步切到對應分組，結束回到原本那組
    for w, h in ((1280, 900), (390, 844)):
        ctx, pg, errs = start(b, w, h, 'dark', tut=True)
        seen = []
        Q = "(()=>{const c=document.querySelector('.cwfm-tut-card');if(!c)return null;const r=c.getBoundingClientRect();return {t:c.querySelector('.cwfm-tut-title').textContent,sec:document.querySelector('.cwfm-settings-panel').dataset.section,rings:document.querySelectorAll('.cwfm-tut-ring').length,inside:r.left>=0&&r.top>=0&&r.right<=innerWidth&&r.bottom<=innerHeight}})()"
        for i in range(4):
            pg.wait_for_timeout(500); seen.append(pg.evaluate(Q)); pg.screenshot(path=f'{OUT_DIR}/v193_{BR}_tut{w}_{i+1}.png'); pg.click('.cwfm-tut-next')
        pg.wait_for_timeout(400)
        after = pg.evaluate(f"[!!document.querySelector('.cwfm-tut'),{P}.dataset.section]")
        check(f'教學 {w}：四步各切到對應分組、都有框到東西、卡片在畫面內，結束回到設定檔', [x and x['sec'] for x in seen[1:]] == ['group_theme', 'group_page_turn', 'group_tutorial'] and all(x and x['rings'] >= 1 and x['inside'] for x in seen) and after == [False, 'group_theme'] and not errs, [seen, after, errs]); ctx.close()
        ctx, pg, errs = start(b, w, h, 'dark', tut=True); pg.click('.cwfm-tut-skip'); pg.wait_for_timeout(600); x = pg.evaluate(Q)
        check(f'教學 {w}：第 1 步按〔跳過〕→ 最後一步，面板打開並指到教學分組', x and x['sec'] == 'group_tutorial' and x['rings'] >= 1, x); ctx.close()
    b.close()
