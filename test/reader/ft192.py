# v1.92.0：簡繁轉換獨立分組（排版後、版面前，預設收合）＋開關「啟用轉換」＋5 種方式選單——預設 s2twp、關掉時選單變灰、改方式重新載入並照新方式轉、方式所有書共用（不進設定檔）
# 用法：python3 ft192.py <dp.html> <dr.js> <瀏覽器>
import sys, os, json
_s = open('ft190.py', encoding='utf-8').read(); exec(_s[:_s.rindex("with sync_playwright() as p:")])  # ft190 自己也 exec ft180，要切最後一個
SEL = "[...document.querySelectorAll('.cwfm-settings-panel .cwfm-field')].find(f=>/啟用轉換/.test(f.textContent))?.querySelector('select')"


def open_panel(pg):
    pg.evaluate(SETBTN + ".click()"); pg.wait_for_timeout(700)


def set_mode(pg, v):
    pg.evaluate(f"(()=>{{const s={SEL};s.scrollIntoView({{block:'center'}});s.value='{v}';s.dispatchEvent(new Event('change',{{bubbles:true}}))}})()")
    pg.wait_for_load_state('load'); pg.wait_for_timeout(5500)


with sync_playwright() as p:
    BR = sys.argv[3]; b = getattr(p, BR).launch()
    errs = []
    ctx = b.new_context(viewport={'width': 1280, 'height': 800}, locale='zh-TW'); pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.goto(URL); pg.wait_for_timeout(4500)
    open_panel(pg)
    st = pg.evaluate(f"(()=>{{const s={SEL},c={CB};return s&&{{n:s.options.length,v:s.value,dis:s.disabled,same:s.closest('.cwfm-field')===c.closest('.cwfm-field'),op:getComputedStyle(s).opacity,labels:[...s.options].map(o=>o.textContent)}}}})()")
    check('選單有 5 項、預設 s2twp', st and st['n'] == 5 and st['v'] == 's2twp', st)
    check('選項文字', st and st['labels'] == ['簡→繁', '簡→繁（台灣用字）', '簡→繁（台灣用字＋詞彙）', '繁→簡', '繁（台灣）→簡（含詞彙）'], st)
    check('開關關掉時選單變灰、不能選', st and st['dis'] and float(st['op']) < 0.5, st)
    check('選單跟開關在同一欄', st and st['same'], st)
    g = pg.evaluate(f"(()=>{{const c={CB};const g=c.closest('.cwfm-group');const t=[...document.querySelectorAll('.cwfm-settings-panel .cwfm-group')].map(x=>x.querySelector('.cwfm-group-title,h3,summary')?.textContent.trim());return {{titles:t}}}})()")
    ti = g['titles']; i = next((k for k, x in enumerate(ti) if x and '簡繁轉換' in x), -1)
    check('獨立分組「簡繁轉換」在排版之後、版面之前', i > 0 and '排版' in (ti[i-1] or '') and i + 1 < len(ti), ti)
    pg.evaluate(f"(()=>{{const c={CB};c.scrollIntoView({{block:'center'}});c.click()}})()")
    pg.wait_for_load_state('load'); pg.wait_for_timeout(5500)
    t = para(pg)
    check('開啟（預設 s2twp）：軟體、隨身碟', '軟體' in t and '隨身碟' in t, t)
    open_panel(pg)
    check('開關打開後選單可選', pg.evaluate(f"!{SEL}.disabled"))
    set_mode(pg, 's2t')
    t = para(pg)
    check('改成 s2t 會重新載入、只轉字不轉詞（軟件、U盤）', '軟件' in t and 'U盤' in t, t)
    open_panel(pg)
    keys = pg.evaluate("(()=>{const s=JSON.parse(localStorage.getItem(Object.keys(localStorage).find(k=>/settings/i.test(k)))||'{}');return {mode:s.convertMode,inThemes:(s.savedThemes||[]).some(x=>x.values&&'convertMode' in x.values)}})()")
    check('方式存在全域設定、不進設定檔', keys.get('mode') == 's2t' and not keys.get('inThemes'), keys)
    set_mode(pg, 's2twp')
    check('改回 s2twp：隨身碟', '隨身碟' in para(pg), para(pg))
    errs = [e for e in errs if 'cfi' not in e]
    check('沒有頁面錯誤', not errs, errs)
    b.close()
print('RESULT', BR, 'FAIL' if fails else 'ALL PASS', fails)
