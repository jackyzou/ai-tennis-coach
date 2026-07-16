#!/usr/bin/env python3
"""Shared UI design system for the Tennis Video Coach webapp.

One place for the visual language used across the hub, progression, skill tree,
and report pages: fonts, color tokens, base components, a subtle tennis-court
motif, the language toggle, and a bilingual document builder. Keeping it here
makes every page feel like a single, polished app instead of separate reports.

Dependency-free (pure strings) so it works in Playwright PDF/PNG and on GitHub.
"""

from __future__ import annotations

import html

from _i18n import LANGS  # noqa: E402

FONT_LINK = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
    '<link href="https://fonts.googleapis.com/css2?family=Sora:wght@500;700;800&'
    'family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">'
)

# Core design tokens + base components shared by every page.
DESIGN_CSS = """
:root {
  --bg: #f5f3ec;
  --bg-2: #efece1;
  --surface: #fffdf8;
  --ink: #16241d;
  --muted: #5f6b62;
  --line: rgba(22,36,29,.10);
  --green: #1f8a63;
  --green-deep: #0d5f43;
  --green-soft: #e6f4ec;
  --clay: #d9825b;
  --clay-soft: #fbeade;
  --ball: #cde84a;
  --gold: #e7b54a;
  --radius: 22px;
  --radius-sm: 14px;
  --shadow: 0 18px 48px rgba(16,36,27,.10);
  --shadow-sm: 0 8px 22px rgba(16,36,27,.08);
  --sans: "Inter", -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
  --display: "Sora", var(--sans);
}
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  color: var(--ink);
  font-family: var(--sans);
  background:
    radial-gradient(1200px 600px at 100% -10%, rgba(31,138,99,.10), transparent 60%),
    radial-gradient(900px 500px at -10% 10%, rgba(217,130,91,.08), transparent 55%),
    var(--bg);
  -webkit-font-smoothing: antialiased;
}
.lang-view { display: none; }
body[data-lang="zh"] .lang-view[data-lang="zh"] { display: block; }
body[data-lang="en"] .lang-view[data-lang="en"] { display: block; }
:lang(zh), body[data-lang="zh"] { --display: "Sora", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", var(--sans); }

h1, h2, h3, h4 { font-family: var(--display); letter-spacing: -.01em; }

.app { width: min(100%, 1080px); margin: 0 auto; padding: 26px 20px 72px; }

/* Sticky top nav shared across pages */
.topbar {
  position: sticky; top: 0; z-index: 40;
  display: flex; align-items: center; gap: 12px;
  padding: 12px 20px;
  background: rgba(245,243,236,.82);
  backdrop-filter: saturate(1.4) blur(14px);
  border-bottom: 1px solid var(--line);
}
.topbar .mark { display: flex; align-items: center; gap: 10px; font-family: var(--display); font-weight: 800; font-size: 17px; color: var(--ink); text-decoration: none; }
.topbar .ball {
  width: 26px; height: 26px; border-radius: 50%;
  background: radial-gradient(circle at 32% 30%, #e7fb63, var(--ball) 60%, #a9c62f);
  position: relative; box-shadow: inset 0 0 0 1px rgba(0,0,0,.06);
}
.topbar .ball::after { content:""; position:absolute; inset:0; border-radius:50%;
  background: radial-gradient(circle at 70% 78%, transparent 44%, rgba(255,255,255,.85) 45%, transparent 47%); transform: rotate(18deg); }
.topbar nav { display: flex; gap: 4px; margin-left: auto; flex-wrap: wrap; }
.topbar nav a { text-decoration: none; color: var(--muted); font-weight: 600; font-size: 14px; padding: 7px 12px; border-radius: 999px; }
.topbar nav a:hover, .topbar nav a.active { color: var(--green-deep); background: var(--green-soft); }

.lang-toggle {
  border: 1px solid var(--line); background: var(--surface); color: var(--green-deep);
  border-radius: 999px; padding: 7px 14px; font-weight: 700; font-size: 14px; cursor: pointer;
  font-family: var(--sans);
}
.lang-toggle:hover { border-color: var(--green); }

/* Reusable pieces */
.eyebrow { font-family: var(--display); font-weight: 700; font-size: 13px; letter-spacing: .06em; text-transform: uppercase; color: var(--green); }
.lead { color: var(--muted); font-size: 17px; line-height: 1.55; margin: 6px 0 0; }
.card { background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius); box-shadow: var(--shadow-sm); }
.section { margin-top: 30px; }
.section > h2 { font-size: clamp(22px, 3.4vw, 30px); margin: 0 0 4px; display: flex; align-items: center; gap: 10px; }
.pill { display: inline-flex; align-items: center; gap: 6px; padding: 5px 11px; border-radius: 999px; font-size: 13px; font-weight: 700; background: var(--green-soft); color: var(--green-deep); }
.pill.clay { background: var(--clay-soft); color: #b5502a; }
.pill.gold { background: #fbf0d4; color: #97701a; }
footer.app-footer { text-align: center; color: var(--muted); font-size: 14px; padding: 40px 0 6px; }
footer.app-footer .heart { color: var(--clay); }

@media (max-width: 620px) {
  .app { padding: 18px 14px 60px; }
  .topbar { padding: 10px 14px; }
  .topbar nav { gap: 0; }
}
"""

LANG_TOGGLE_JS = """
(function () {
  var body = document.body;
  var btns = document.querySelectorAll('[data-langtoggle]');
  function setLang(l) {
    body.setAttribute('data-lang', l);
    btns.forEach(function (b) { b.textContent = (l === 'zh') ? 'EN' : '中文'; });
    try { localStorage.setItem('tennis-report-lang', l); } catch (e) {}
  }
  btns.forEach(function (b) {
    b.addEventListener('click', function () {
      setLang(body.getAttribute('data-lang') === 'zh' ? 'en' : 'zh');
    });
  });
  var saved = 'zh';
  try { saved = localStorage.getItem('tennis-report-lang') || 'zh'; } catch (e) {}
  setLang(saved);
})();
"""


def esc(v: object) -> str:
    return html.escape("" if v is None else str(v))


def topbar(active: str, lang: str, links: list[tuple[str, str]], home: str = "index.html") -> str:
    """Sticky top nav. `links` = list of (href, label) already localized.

    Rendered once per language view.
    """
    nav = "".join(
        f'<a href="{esc(href)}"{" class=\"active\"" if lbl == active else ""}>{esc(lbl)}</a>'
        for href, lbl in links
    )
    brand = "AI 网球教练" if lang == "zh" else "AI Tennis Coach"
    return (
        f'<div class="topbar">'
        f'<a class="mark" href="{esc(home)}"><span class="ball"></span>{esc(brand)}</a>'
        f'<nav>{nav}</nav>'
        f'<button class="lang-toggle" data-langtoggle>EN</button>'
        f'</div>'
    )


def document(title_zh: str, lang_bodies: dict[str, str], default_lang: str = "zh",
             extra_css: str = "", body_class: str = "") -> str:
    """Assemble a full bilingual HTML document from per-language body strings."""
    views = "".join(
        f'<div class="lang-view" data-lang="{lang}">{lang_bodies.get(lang, "")}</div>'
        for lang in LANGS
    )
    cls = f' class="{body_class}"' if body_class else ""
    return f"""<!doctype html>
<html lang="{default_lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title_zh)}</title>
{FONT_LINK}
<style>{DESIGN_CSS}{extra_css}</style>
</head>
<body data-lang="{default_lang}"{cls}>
{views}
<script>{LANG_TOGGLE_JS}</script>
</body>
</html>"""
