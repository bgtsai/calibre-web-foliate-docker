# v1.90.0：閱讀器端簡轉繁（opencc cn→twp，含詞彙）——預設不轉、開關打開後重新載入並轉換、搜尋用轉換後的文字、關掉恢復原文
# 用法：python3 ft190.py <dp.html> <dr.js> <瀏覽器>
import sys, os, json
exec(open('ft180.py').read().split("with sync_playwright() as p:")[0])
V = "document.querySelector('foliate-view')"
DOC = V + ".renderer.getContents()[0].doc"


def make_sc_epub():  # 第一章每段加簡體詞彙（软件、U盘、内存）
    buf = io.BytesIO()
    z = zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED)
    src = zipfile.ZipFile(io.BytesIO(EPUB))
    for n in src.namelist():
        d = src.read(n)
        if n == 'OEBPS/c1.xhtml':
            d = re.sub(r'(第1章第\d+段：)', r'\1我把软件存进U盘的内存里。', d.decode('utf-8')).encode('utf-8')
        z.writestr(zipfile.ZipInfo(n), d, compress_type=zipfile.ZIP_STORED if n == 'mimetype' else zipfile.ZIP_DEFLATED)
    z.close()
    return buf.getvalue()


EPUB = make_sc_epub()
SETBTN = "document.querySelector('[data-cwfm-tut=\"gear\"]')"
CB = "[...document.querySelectorAll('.cwfm-settings-panel .cwfm-field')].find(f=>/簡體轉繁體/.test(f.textContent))?.querySelector('input[type=checkbox]')"
fails = []


def check(name, ok, info=''):
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  ' + str(info)))
    if not ok: fails.append(name)


def para(pg):
    return pg.evaluate(f"{DOC}.querySelector('p').textContent")


with sync_playwright() as p:
    BR = sys.argv[3]; b = getattr(p, BR).launch()
    errs = []
    ctx = b.new_context(viewport={'width': 1280, 'height': 800}, locale='zh-TW'); pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.goto(URL); pg.wait_for_timeout(4500)
    check('預設不轉換（原文簡體）', '软件' in para(pg), para(pg))
    pg.evaluate(SETBTN + ".click()"); pg.wait_for_timeout(700)
    check('設定面板有「簡體轉繁體」且預設關', pg.evaluate(f"(()=>{{const c={CB};return !!c&&!c.checked}})()"))
    pg.evaluate(f"(()=>{{const c={CB};c.scrollIntoView({{block:'center'}});c.click()}})()")
    pg.wait_for_load_state('load'); pg.wait_for_timeout(5500)
    t = para(pg)
    check('打開後重新載入並轉換（軟體、隨身碟、記憶體）', '軟體' in t and '隨身碟' in t and '記憶體' in t, t)
    check('非簡體部分不變（天地玄黃）', '天地玄黃' in t, t)
    pg.click('button[aria-label="搜尋"], button[aria-label="Search"]', force=True); pg.wait_for_timeout(300)
    pg.fill('.cwfm-search-panel input[type="text"]', '隨身碟'); pg.keyboard.press('Enter'); pg.wait_for_timeout(3000)
    n = pg.evaluate("document.querySelectorAll('.cwfm-search-hit.cwfm-sr-text').length")
    check('搜尋用轉換後的文字（隨身碟 找得到）', n >= 100, n)
    pg.keyboard.press('Escape'); pg.wait_for_timeout(300)
    pg.evaluate(SETBTN + ".click()"); pg.wait_for_timeout(700)
    pg.evaluate(f"(()=>{{const c={CB};c.scrollIntoView({{block:'center'}});c.click()}})()")
    pg.wait_for_load_state('load'); pg.wait_for_timeout(5500)
    check('關掉後重新載入、恢復原文', '软件' in para(pg), para(pg))
    errs = [e for e in errs if 'cfi' not in e]
    check('沒有頁面錯誤', not errs, errs)
    b.close()
print('RESULT', BR, 'FAIL' if fails else 'ALL PASS', fails)
