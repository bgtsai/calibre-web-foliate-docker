# v1.91.0：書檔快取（IndexedDB）——第一次下載存快取；之後帶 If-None-Match，304 用快取開書；書改了（ETag 變）重抓並更新；
# 快取被清掉但 meta 還在 → 304 後不帶條件重抓
# 用法：python3 ft191.py <dp.html> <dr.js> <瀏覽器>
import sys, os, json
exec(open('ft180.py').read().split("with sync_playwright() as p:")[0])
V = "document.querySelector('foliate-view')"
DOC = V + ".renderer.getContents()[0].doc"
EP = {'etag': '"v1"', 'data': EPUB}
LOG = []  # (狀態碼, If-None-Match)
_orig_get = H.do_GET


def _get(self):
    if self.path.split('?')[0] == f'/show/{BOOK_ID}/epub/file.epub':
        inm = self.headers.get('If-None-Match')
        if inm == EP['etag']:
            LOG.append((304, inm)); self.send_response(304); self.send_header('ETag', EP['etag']); self.end_headers(); return
        LOG.append((200, inm))
        self.send_response(200); self.send_header('Content-Type', 'application/epub+zip'); self.send_header('ETag', EP['etag'])
        self.send_header('Last-Modified', 'Mon, 30 Nov 2026 00:00:00 GMT'); self.send_header('Content-Length', str(len(EP['data']))); self.end_headers()
        self.wfile.write(EP['data']); return
    _orig_get(self)


H.do_GET = _get


def make_v2():  # 改過的書：第一段開頭加「新版內容」
    buf = io.BytesIO(); z = zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED); src = zipfile.ZipFile(io.BytesIO(EPUB))
    for n in src.namelist():
        d = src.read(n)
        if n == 'OEBPS/c1.xhtml': d = d.decode('utf-8').replace('第1章第1段：', '第1章第1段：新版內容', 1).encode('utf-8')
        z.writestr(zipfile.ZipInfo(n), d, compress_type=zipfile.ZIP_STORED if n == 'mimetype' else zipfile.ZIP_DEFLATED)
    z.close(); return buf.getvalue()


fails = []


def check(name, ok, info=''):
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  ' + str(info)))
    if not ok: fails.append(name)


def para(pg):
    return pg.evaluate(f"{DOC}.querySelector('p').textContent")


IDB_COUNT = """new Promise(r=>{const q=indexedDB.open('cwfm-bookcache',1);q.onupgradeneeded=()=>q.result.createObjectStore('books',{keyPath:'id'});
  q.onsuccess=()=>{const db=q.result;const g=db.transaction('books').objectStore('books').getAll();g.onsuccess=()=>{r(g.result.map(x=>[x.id,x.size,x.etag]));db.close()}};q.onerror=()=>r('err')})"""

with sync_playwright() as p:
    BR = sys.argv[3]; b = getattr(p, BR).launch()
    errs = []
    ctx = b.new_context(viewport={'width': 1280, 'height': 800}, locale='zh-TW'); pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.goto(URL); pg.wait_for_timeout(4500)
    check('第一次：下載 200、沒有條件標頭', LOG[-1:] == [(200, None)], LOG)
    pg.wait_for_timeout(800)
    recs = pg.evaluate(IDB_COUNT)
    check('第一次：存進快取（ETag v1）', isinstance(recs, list) and len(recs) == 1 and recs[0][2] == '"v1"' and recs[0][1] == len(EPUB), recs)
    meta = pg.evaluate("Object.keys(localStorage).filter(k=>k.startsWith('cwfm-bookcache')).map(k=>k+'='+localStorage.getItem(k)).join(';')")
    check('第一次：meta 存在 localStorage', 'v1' in meta, meta)
    n0 = len(LOG); pg.reload(); pg.wait_for_timeout(4500)
    check('重新整理：帶 If-None-Match，伺服器回 304、只請求一次', LOG[n0:] == [(304, '"v1"')], LOG[n0:])
    check('重新整理：用快取開書（有內文）', '第1章第1段' in para(pg), para(pg))
    EP.update(etag='"v2"', data=make_v2())
    n0 = len(LOG); pg.reload(); pg.wait_for_timeout(4500)
    check('書改過：200 重抓', LOG[n0:] == [(200, '"v1"')], LOG[n0:])
    check('書改過：顯示新版內容', '新版內容' in para(pg), para(pg))
    pg.wait_for_timeout(800)
    recs = pg.evaluate(IDB_COUNT)
    check('書改過：快取更新成 v2', recs and recs[0][2] == '"v2"', recs)
    pg.evaluate("new Promise(r=>{const q=indexedDB.deleteDatabase('cwfm-bookcache');q.onsuccess=q.onerror=q.onblocked=()=>r()})")
    n0 = len(LOG); pg.reload(); pg.wait_for_timeout(5000)
    check('快取被清：304 後不帶條件重抓 200', LOG[n0:] == [(304, '"v2"'), (200, None)], LOG[n0:])
    check('快取被清：照常開書', '新版內容' in para(pg), para(pg))
    errs = [e for e in errs if 'cfi' not in e and "'style' of 't2'" not in e]  # t2.style：引擎在 reload 中途的已知偶發錯誤（CLAUDE.md）
    check('沒有頁面錯誤', not errs, errs)
    b.close()
print('RESULT', BR, 'FAIL' if fails else 'ALL PASS', fails)
