#!/usr/bin/env python3
"""建置 image 時修改 Calibre-Web 本體：掛上 cwfm 的伺服器端 API，登入頁暫存定位網址。

用法：python3 patch_calibre_web.py <calibre-web 的 cps 資料夾>

1. 複製 cwfm_api.py 到 cps/，並在 cps/main.py 的 app.register_blueprint(editbook) 後面註冊。
2. 每個主題的 login.html（cps/themes/<主題>/templates/，0.6.28 起）結尾加一小段腳本：網址帶 #cfi=…（定位網址）而且登入後要回到閱讀頁時，
   把定位暫存在 sessionStorage——登入表單送出時 # 片段會遺失，閱讀器開書時會取回
   （見 calibre-web-foliate-mod 的 docs/spec-v1.79.md §2）。

每個插入點都必須剛好 1 處、已知的主題一份都不能少；上游改版對不上就讓建置失敗，不要悄悄產出壞掉的 image。
全部檢查通過才寫入，中途失敗不會留下改到一半的檔案。
"""
import pathlib
import shutil
import sys

HERE = pathlib.Path(__file__).resolve().parent
MARK = "# cwfm: blueprint"
REG_ANCHOR = "    app.register_blueprint(editbook)\n"
REG_ADD = ("    " + MARK + "\n"
           "    from .cwfm_api import cwfm_api\n"
           "    app.register_blueprint(cwfm_api)\n")

# 上游目前有自己 login.html 的主題；少一份代表上游又搬家了，要重新確認
LOGIN_THEMES = ("standard", "caliblur")
LOGIN_MARK = "<!-- cwfm: login stash -->"
LOGIN_ANCHOR = "{% endblock %}"
LOGIN_ADD = LOGIN_MARK + """
<script>
(function () {
  try {
    var m = /^#cfi=(.+)$/.exec(location.hash || '');
    var next = document.querySelector('input[name="next"]');
    var b = next && /\\/read\\/(\\d+)\\/epub/.exec(next.value || '');
    if (!m || !b) return;
    var cfi = decodeURIComponent(m[1]);
    if (!/^epubcfi\\(.+\\)$/.test(cfi)) return;
    sessionStorage.setItem('cwfm-login-cfi', JSON.stringify({ book: b[1], cfi: cfi }));
  } catch (e) { /* 暫存失敗就只是登入後不會自動跳到定位 */ }
})();
</script>
"""


def patch_login(login):
    """回傳加好暫存腳本的 login.html 內容（不寫入）。"""
    name = f"{login.parent.parent.name} 主題的 login.html"
    text = login.read_text(encoding="utf-8")
    if LOGIN_MARK in text:
        sys.exit(f"[patch_calibre_web] 錯誤：{name} 已經修改過")
    # 最後一個 {% endblock %} 是 body 區塊的結尾，腳本放在它前面
    idx = text.rfind(LOGIN_ANCHOR)
    if idx < 0 or "{% block body %}" not in text:
        sys.exit(f"[patch_calibre_web] 錯誤：{name} 找不到 body 區塊")
    return text[:idx] + LOGIN_ADD + text[idx:]


def main(argv):
    if len(argv) != 1:
        sys.exit(__doc__)
    cps = pathlib.Path(argv[0])

    main_py = cps / "main.py"
    text = main_py.read_text(encoding="utf-8")
    if MARK in text:
        sys.exit("[patch_calibre_web] 錯誤：main.py 已經修改過")
    if text.count(REG_ANCHOR) != 1:
        sys.exit(f"[patch_calibre_web] 錯誤：main.py 的插入點應該剛好 1 處，實際 {text.count(REG_ANCHOR)} 處")
    main_new = text.replace(REG_ANCHOR, REG_ANCHOR + REG_ADD)

    logins = sorted(cps.glob("themes/*/templates/login.html"))
    found = {p.parent.parent.name for p in logins}
    missing = [t for t in LOGIN_THEMES if t not in found]
    if missing:
        sys.exit(f"[patch_calibre_web] 錯誤：找不到主題 {'、'.join(missing)} 的 login.html（上游範本搬家了？）")
    login_new = {p: patch_login(p) for p in logins}

    main_py.write_text(main_new, encoding="utf-8")
    shutil.copyfile(HERE / "cwfm_api.py", cps / "cwfm_api.py")
    for path, new in login_new.items():
        path.write_text(new, encoding="utf-8")
    print(f"[patch_calibre_web] OK（註冊 cwfm_api、login.html 暫存定位：{'、'.join(sorted(found))}）")


if __name__ == "__main__":
    main(sys.argv[1:])
