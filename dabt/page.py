import tempfile
from html import escape

from .result import BAD, GOOD
from .system import has, run

STYLE = """
:root{color-scheme:light dark;--paper:#f8f9f8;--ink:#1d2b2f;--soft:#56666a;--hair:#d5dcd9;--gold:#a8742a}
@media(prefers-color-scheme:dark){:root{--paper:#10181a;--ink:#ebe5d9;--soft:#a3adab;--hair:#2b393b;--gold:#d3a55c}}
body{margin:0;background:var(--paper);color:var(--ink);font:1.2rem/2 "Noto Naskh Arabic","Amiri",serif}
main{width:min(100% - 2.5rem,40rem);margin:4rem auto}
h1{font:400 4.5rem/1.5 "Aref Ruqaa","Noto Naskh Arabic",serif;text-align:center;margin:0}
hr{border:0;border-top:1px solid var(--gold);width:16rem;margin:1rem auto 2.5rem}
ul{list-style:none;padding:0}li{border-top:1px solid var(--hair);padding:.6rem 0;display:flex;gap:1rem}
li b{color:var(--gold);min-width:1.2rem}li.good b{color:var(--soft)}p{color:var(--soft);text-align:center}
code{direction:ltr;unicode-bidi:isolate}
"""


def line(result):
    return f"<br><code>{escape(result.command)}</code>" if result.command else ""


def build(results, mark):
    rows = "".join(f'<li class="{r.state}"><b>{mark[r.state]}</b><div><bdi>{escape(r.arabic)}</bdi>{line(r)}</div></li>' for r in results)
    if any(r.state == BAD for r in results):
        end = "شغل <code>dabt fix</code> للإصلاح، وسيسألك قبل كل تغيير."
    else:
        end = "لا شيء يحتاج إلى إصلاح." if all(r.state == GOOD for r in results) else ""
    return (
        '<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width"><title>ضبط</title>'
        f"<style>{STYLE}</style><main><h1>ضبط</h1><hr><ul>{rows}</ul><p>{end}</p></main></html>"
    )


def show(results, mark):
    with tempfile.NamedTemporaryFile("w", prefix="dabt-", suffix=".html", delete=False, encoding="utf-8") as file:
        file.write(build(results, mark))
    if has("xdg-open"):
        run("xdg-open", file.name)
    return file.name
