#!/usr/bin/env python3
"""Aggregate all rally clips across runs into one date-grouped library page.

Scans a base folder (typically ``tennis-video-analysis/``) for every
``rally_index.json`` produced by ``split_rallies.py``, groups the clips by date,
and writes ``rally_library.html`` with date filters, favorites, speed controls,
and per-clip download. Bilingual (zh / en) with a language toggle.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _i18n import LANGS, label  # noqa: E402

DATE_RE = re.compile(r"(\d{4}-\d{2}-\d{2})")


def esc(v: object) -> str:
    return html.escape("" if v is None else str(v))


def _rel(target: Path, start: Path) -> str:
    try:
        return os.path.relpath(target, start).replace("\\", "/")
    except Exception:
        return str(target)


def find_indexes(base: Path) -> list[Path]:
    return sorted(base.rglob("rally_index.json"))


def entry_date(index_path: Path, meta: dict) -> str:
    # Prefer a date embedded in the run-folder name, else the file mtime.
    for part in index_path.parts[::-1]:
        m = DATE_RE.search(part)
        if m:
            return m.group(1)
    try:
        return datetime.fromtimestamp(index_path.stat().st_mtime).strftime("%Y-%m-%d")
    except Exception:
        return "unknown"


def collect(base: Path) -> dict[str, list[dict]]:
    groups: dict[str, list[dict]] = {}
    for index_path in find_indexes(base):
        try:
            payload = json.loads(index_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        rallies = payload.get("rallies") or []
        if not rallies:
            continue
        index_dir = index_path.parent
        d = entry_date(index_path, payload.get("video") or {})
        run_name = index_dir.parent.name
        for r in rallies:
            clip_abs = (index_dir / r.get("clip", "")).resolve()
            poster_abs = (index_dir / r.get("poster", "")).resolve()
            if not clip_abs.exists():
                continue
            groups.setdefault(d, []).append({
                "uid": f"{run_name}/{index_dir.name}#{r.get('id')}",
                "clip": _rel(clip_abs, base),
                "poster": _rel(poster_abs, base) if poster_abs.exists() else "",
                "label": r.get("label", f"#{r.get('id')}"),
                "time_label": r.get("time_label", ""),
                "duration": r.get("duration", 0),
                "run": run_name,
            })
    return dict(sorted(groups.items(), reverse=True))


def render_clip(clip: dict) -> str:
    poster_attr = f' poster="{esc(clip["poster"])}"' if clip["poster"] else ""
    dur = f'{float(clip.get("duration") or 0):.1f}s'
    return f"""
      <article class="card" data-uid="{esc(clip['uid'])}">
        <div class="top">
          <label class="fav"><input type="checkbox" class="favorite" data-uid="{esc(clip['uid'])}"> ⭐</label>
          <span>⏱ {esc(clip['time_label'])} · {esc(dur)}</span>
        </div>
        <video controls playsinline preload="none"{poster_attr}>
          <source src="{esc(clip['clip'])}" type="video/mp4">
        </video>
        <div class="body">
          <h3>{esc(clip['label'])}</h3>
          <div class="speeds">
            <button data-speed="0.5">0.5x</button>
            <button data-speed="1">1x</button>
            <button data-speed="1.5">1.5x</button>
            <button data-speed="2">2x</button>
          </div>
          <a class="download" href="{esc(clip['clip'])}" download>⬇</a>
        </div>
      </article>
    """


def render_body(groups: dict[str, list[dict]], lang: str) -> str:
    if not groups:
        return f'<p class="empty">{esc(label("no_data", lang))}</p>'
    total = sum(len(v) for v in groups.values())
    filters = [f'<button class="chip active" data-date="all">{esc(label("all_dates", lang))}</button>']
    sections = []
    for d, clips in groups.items():
        filters.append(f'<button class="chip" data-date="{esc(d)}">{esc(d)} · {len(clips)}</button>')
        cards = "".join(render_clip(c) for c in clips)
        sections.append(f"""
          <section class="date-block" data-date="{esc(d)}">
            <h2>{esc(d)} <span class="count">{len(clips)} {esc(label("clips", lang))}</span></h2>
            <div class="grid">{cards}</div>
          </section>
        """)
    return f"""
      <h1>{esc(label("rally_library", lang))}</h1>
      <p class="lead">{esc(label("rally_library_desc", lang))} · {total} {esc(label("clips", lang))}</p>
      <div class="filters">{''.join(filters)}</div>
      {''.join(sections)}
    """


LIB_CSS = """
    * { box-sizing: border-box; }
    body { margin: 0; background: #fff8ef; color: #18241c;
      font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif; }
    .lang-view { display: none; }
    body[data-lang="zh"] .lang-view[data-lang="zh"] { display: block; }
    body[data-lang="en"] .lang-view[data-lang="en"] { display: block; }
    .lang-toggle { position: fixed; top: 14px; right: 14px; z-index: 60; border: 0; border-radius: 999px;
      padding: 10px 16px; background: #13865a; color: #fff; font-weight: 800; font-size: 15px; cursor: pointer; }
    main { width: min(100%, 1100px); margin: 0 auto; padding: 26px 14px 60px; }
    h1 { font-size: clamp(28px, 5vw, 40px); margin: 0 0 6px; }
    .lead { color: #6a746c; margin: 0 0 16px; font-size: 16px; line-height: 1.5; }
    h2 { font-size: 24px; margin: 26px 0 12px; display: flex; align-items: baseline; gap: 10px; }
    h2 .count { font-size: 14px; color: #13865a; font-weight: 700; }
    .filters { position: sticky; top: 0; z-index: 20; display: flex; flex-wrap: wrap; gap: 8px;
      padding: 12px 0; background: rgba(255,248,239,.96); backdrop-filter: blur(8px); }
    .chip { border: 1px solid rgba(24,36,28,.15); border-radius: 999px; padding: 7px 13px; background: #fff;
      color: #18241c; font-weight: 700; font-size: 13px; cursor: pointer; }
    .chip.active { background: #13865a; color: #fff; border-color: #13865a; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 260px), 1fr)); gap: 14px; }
    .card { background: #fff; border: 1px solid rgba(24,36,28,.12); border-radius: 12px; overflow: hidden;
      box-shadow: 0 12px 28px rgba(24,36,28,.07); }
    .top { display: flex; justify-content: space-between; align-items: center; padding: 8px 12px; font-size: 13px; color: #6a746c; }
    .fav { color: #13865a; font-weight: 900; }
    input[type="checkbox"] { accent-color: #f37a9d; }
    video { display: block; width: 100%; background: #dfe6dc; aspect-ratio: 9/16; max-height: 62vh; object-fit: contain; }
    .body { padding: 10px 12px; }
    h3 { margin: 0 0 8px; font-size: 16px; }
    .speeds { display: inline-flex; gap: 6px; }
    button[data-speed], .download { border: 1px solid rgba(19,134,90,.18); border-radius: 999px; padding: 6px 9px;
      background: #e8f5eb; color: #13865a; font-weight: 800; font-size: 12px; cursor: pointer; text-decoration: none; }
    .download { float: right; }
    .empty { padding: 30px; color: #6a746c; }
    footer { text-align: center; color: #6a746c; padding: 30px 0; }
"""

LIB_JS = """
    (function () {
      var body = document.body, btn = document.getElementById('langToggle');
      function setLang(l){ body.setAttribute('data-lang', l); if(btn) btn.textContent=(l==='zh')?'EN':'中文';
        try{ localStorage.setItem('tennis-report-lang', l);}catch(e){} }
      if(btn){ btn.addEventListener('click', function(){ setLang(body.getAttribute('data-lang')==='zh'?'en':'zh'); }); }
      var saved='zh'; try{ saved=localStorage.getItem('tennis-report-lang')||'zh'; }catch(e){}
      setLang(saved);

      document.querySelectorAll('.lang-view').forEach(function (view) {
        var chips = view.querySelectorAll('.chip');
        var blocks = view.querySelectorAll('.date-block');
        chips.forEach(function (chip) {
          chip.addEventListener('click', function () {
            chips.forEach(function (c){ c.classList.remove('active'); });
            chip.classList.add('active');
            var d = chip.dataset.date;
            blocks.forEach(function (b){ b.style.display = (d === 'all' || b.dataset.date === d) ? '' : 'none'; });
          });
        });
        view.querySelectorAll('button[data-speed]').forEach(function (b) {
          b.addEventListener('click', function () {
            var v = b.closest('.card').querySelector('video');
            v.playbackRate = Number(b.dataset.speed); v.play();
          });
        });
      });

      var KEY = 'tennis-rally-library-favorites';
      function getFav(){ try{ return JSON.parse(localStorage.getItem(KEY)||'[]'); }catch(e){ return []; } }
      function setFav(a){ localStorage.setItem(KEY, JSON.stringify(a)); }
      var favs = new Set(getFav());
      document.querySelectorAll('.favorite').forEach(function (box) {
        box.checked = favs.has(box.dataset.uid);
        box.addEventListener('change', function () {
          box.checked ? favs.add(box.dataset.uid) : favs.delete(box.dataset.uid);
          setFav([...favs]);
        });
      });
    })();
"""


def render_page(groups: dict[str, list[dict]]) -> str:
    bodies = []
    for lang in LANGS:
        bodies.append(f'<div class="lang-view" data-lang="{lang}"><main>{render_body(groups, lang)}'
                      f'<footer>{esc(label("footer", lang))}</footer></main></div>')
    return f"""<!doctype html>
<html lang="zh">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Rally Library</title>
  <style>{LIB_CSS}</style>
</head>
<body data-lang="zh">
  <button class="lang-toggle" id="langToggle">EN</button>
  {''.join(bodies)}
  <script>{LIB_JS}</script>
</body>
</html>"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Build a date-grouped rally library from all runs.")
    parser.add_argument("base_dir", type=Path, help="Folder to scan, e.g. tennis-video-analysis/")
    parser.add_argument("--out", type=Path, default=None, help="Output HTML (default: <base>/rally_library.html)")
    args = parser.parse_args()

    base = args.base_dir.expanduser().resolve()
    if not base.exists():
        raise SystemExit(f"Base folder not found: {base}")
    groups = collect(base)
    out = (args.out or (base / "rally_library.html")).expanduser().resolve()
    out.write_text(render_page(groups), encoding="utf-8")
    print(json.dumps({
        "library": str(out),
        "dates": list(groups.keys()),
        "total_clips": sum(len(v) for v in groups.values()),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
