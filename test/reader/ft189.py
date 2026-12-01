# v1.89.1：觸控點標籤（::after 可點範圍蓋住子元素）、字型「不指定」、連字預設關閉、行內寫死 px 字級換成 em
# 用法：python3 ft189.py <dp.html> <dr.js> <瀏覽器>
import sys, os, json
exec(open('ft180.py').read().split("with sync_playwright() as p:")[0])
V = "document.querySelector('foliate-view')"
DOC = V + ".renderer.getContents()[0].doc"


def make_px_epub():  # 第一章前 30 段：段落裡整段包 <span style="font-size:16px">（《我住长江尾》那種），第 3 段 12pt
    buf = io.BytesIO()
    z = zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED)
    src = zipfile.ZipFile(io.BytesIO(EPUB))
    for n in src.namelist():
        d = src.read(n)
        if n == 'OEBPS/c1.xhtml':
            s = d.decode('utf-8')
            s = re.sub(r'<p>(第1章第(\d+)段：[^<]*)</p>', lambda m: ('<p><span style="font-size:' + ('12pt' if m.group(2) == '3' else '16px') + ";font-family:'宋体'\">" + m.group(1) + '</span></p>') if int(m.group(2)) <= 30 else m.group(0), s)
            d = s.encode('utf-8')
        z.writestr(zipfile.ZipInfo(n), d, compress_type=zipfile.ZIP_STORED if n == 'mimetype' else zipfile.ZIP_DEFLATED)
    z.close()
    return buf.getvalue()


EPUB = make_px_epub()
SETBTN = "document.querySelector('[data-cwfm-tut=\"gear\"]')"
fails = []


def check(name, ok, info=''):
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  ' + str(info)))
    if not ok: fails.append(name)


def chip_center(pg, label, part='.cwfm-keychip-text'):
    return pg.evaluate(f"""(()=>{{for(const c of document.querySelectorAll('.cwfm-settings-panel .cwfm-keychip')){{const t=c.querySelector('.cwfm-keychip-text');
        if(!t||t.textContent!=={json.dumps(label)})continue;c.scrollIntoView({{block:'center'}});const e=c.querySelector('{part}');const b=e.getBoundingClientRect();return [b.x+b.width/2,b.y+b.height/2]}}return null}})()""")


def selected(pg):
    return pg.evaluate("[...document.querySelectorAll('.cwfm-settings-panel .cwfm-keychip-selected .cwfm-keychip-text')].map(e=>e.textContent)")


with sync_playwright() as p:
    BR = sys.argv[3]; b = getattr(p, BR).launch()
    errs = []
    # 1. 觸控：點文字書／圖片書的文字、前置圖示；字型「不指定」
    if BR != 'firefox':
        kw = dict(viewport={'width': 1180, 'height': 820}, locale='zh-TW', has_touch=True)
        if BR == 'chromium': kw['is_mobile'] = True
        ctx = b.new_context(**kw); pg = ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        pg.goto(URL); pg.wait_for_timeout(4500)
        pg.evaluate(SETBTN + ".click()"); pg.wait_for_timeout(700)
        check('觸控：(pointer: coarse) 成立', pg.evaluate("matchMedia('(pointer: coarse)').matches"))
        xy = chip_center(pg, '圖片書'); pg.touchscreen.tap(*xy); pg.wait_for_timeout(900)
        check('觸控點「圖片書」文字 → 選中', '圖片書' in selected(pg), selected(pg))
        xy = chip_center(pg, '文字書', '.cwfm-keychip-bicon'); pg.touchscreen.tap(*xy); pg.wait_for_timeout(900)
        check('觸控點「文字書」前置圖示 → 選中', '文字書' in selected(pg), selected(pg))
        # 字型：先指定一個名稱，再點「不指定」
        pg.evaluate("(()=>{const s=window.__cwfm.settings;s.fontNameHistory=['TestFont'];s.fontFamily='TestFont';window.__cwfm.refreshSettingsPanel()})()"); pg.wait_for_timeout(500)
        check('字型清單有「不指定」且未選中', chip_center(pg, '不指定') is not None and '不指定' not in selected(pg), selected(pg))
        xy = chip_center(pg, '不指定'); pg.touchscreen.tap(*xy); pg.wait_for_timeout(700)
        check('觸控點「不指定」→ fontFamily 清空、不指定選中', pg.evaluate("window.__cwfm.settings.fontFamily") == '' and '不指定' in selected(pg), [pg.evaluate("window.__cwfm.settings.fontFamily"), selected(pg)])
        # 刪除鈕在可點範圍之上（點刪除不會變成選取）
        xy = chip_center(pg, 'TestFont', '.cwfm-keychip-remove')
        hit = pg.evaluate(f"(()=>{{const e=document.elementFromPoint({xy[0]},{xy[1]});return e&&!!e.closest('.cwfm-keychip-remove')}})()")
        check('觸控：刪除鈕的位置命中刪除鈕（不是標籤本身）', hit)
        pg.touchscreen.tap(*xy); pg.wait_for_timeout(700)
        check('觸控點刪除鈕 → 刪掉、沒有選取', 'TestFont' not in json.dumps(pg.evaluate("window.__cwfm.settings.fontNameHistory")) and pg.evaluate("window.__cwfm.settings.fontFamily") == '')
        ctx.close()
    # 2. 滑鼠：點文字照常選取（回歸）、連字預設、行內 px
    ctx = b.new_context(viewport={'width': 1280, 'height': 800}, locale='zh-TW'); pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.add_init_script("sessionStorage.setItem('cwfm-v188-test','1')")
    pg.goto(URL); pg.wait_for_timeout(4500)
    pg.evaluate(SETBTN + ".click()"); pg.wait_for_timeout(700)
    xy = chip_center(pg, '圖片書'); pg.mouse.click(*xy); pg.wait_for_timeout(900)
    check('滑鼠點「圖片書」→ 選中', '圖片書' in selected(pg), selected(pg))
    xy = chip_center(pg, '文字書'); pg.mouse.click(*xy); pg.wait_for_timeout(1200)
    check('連字：內建文字書預設關閉連字', pg.evaluate("window.__cwfm.settings.disableLigatures") is True)
    fv = pg.evaluate(f"getComputedStyle({DOC}.querySelector('p')).fontVariantLigatures")
    check('連字：內文 font-variant-ligatures = none', fv == 'none', fv)
    r = pg.evaluate(f"""(()=>{{const d={DOC};const ps=[...d.querySelectorAll('p')];const sp=ps[0].querySelector('span'),sp3=ps[2].querySelector('span');
        const f=e=>parseFloat(getComputedStyle(e).fontSize);return [sp&&sp.style.fontSize, sp3&&sp3.style.fontSize, f(ps[0]), sp?f(sp):0, f(ps[40])]}})()""")
    check('行內 16px → 1em、12pt → 1em', r[0] == '1em' and r[1] == '1em', r)
    check('行內 span 跟段落同大', abs(r[2] - r[3]) < 0.01, r)
    pg.evaluate("(()=>{const sl=[...document.querySelectorAll('.cwfm-settings-panel input[type=range]')].find(x=>/^字級/.test(x.closest('.cwfm-field').querySelector('label').textContent));sl.value=150;sl.dispatchEvent(new Event('input',{bubbles:true}));sl.dispatchEvent(new Event('change',{bubbles:true}))})()"); pg.wait_for_timeout(2000)
    r2 = pg.evaluate(f"(()=>{{const d={DOC};const ps=[...d.querySelectorAll('p')];const f=e=>parseFloat(getComputedStyle(e).fontSize);return [f(ps[0].querySelector('span')), f(ps[40])]}})()")
    check('字級 150%：行內 span 跟一般段落同大（調得動）', abs(r2[0] - r2[1]) < 0.01 and r2[0] > r[3], [r, r2])
    errs = [e for e in errs if 'cfi' not in e]  # 既有：文字書切到「圖片書」設定檔時引擎 sections[t2].cfi（v1.89.0 就有）
    check('沒有頁面錯誤（排除既有 cfi）', not errs, errs)
    b.close()
print('RESULT', BR, 'FAIL' if fails else 'ALL PASS', fails)
