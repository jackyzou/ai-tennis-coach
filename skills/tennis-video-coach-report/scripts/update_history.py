#!/usr/bin/env python3
"""Maintain a rating history store and render a bilingual progression timeline.

- ``history.json`` accumulates one entry per report (keyed by run folder).
- ``progression.html`` shows an NTRP-over-time line chart, the latest category
  breakdown, and links to every report, with a zh/en language toggle.

Can be used two ways:
- Imported by ``render_tennis_report.py`` via ``record_and_render(...)``.
- Run directly: ``python3 update_history.py analysis.json --history-dir DIR --report-dir DIR``.
"""

from __future__ import annotations

import argparse
import html
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _i18n import LANGS, tr, label, ntrp_level_label  # noqa: E402
import _skilltree as skilltree  # noqa: E402
import _skilltree_render as tree_render  # noqa: E402
import _ui  # noqa: E402


def esc(v: object) -> str:
    return html.escape("" if v is None else str(v))


def _rel(target: Path, start: Path) -> str:
    try:
        import os
        return os.path.relpath(target, start).replace("\\", "/")
    except Exception:
        return str(target)


def build_entry(data: dict, analysis_path: Path, report_dir: Path, history_dir: Path, today: str) -> dict:
    rating = data.get("rating") or {}
    overall = rating.get("overall")
    run_folder = analysis_path.parent
    dated_report = report_dir / f"tennis-report-{today}.html"
    report_link = dated_report if dated_report.exists() else (report_dir / "index.html")
    categories = [
        {"key": c.get("key"), "label": c.get("label"), "score": c.get("score")}
        for c in rating.get("categories", [])
    ]
    return {
        "date": data.get("date") or today,
        "run_folder": run_folder.name,
        "run_path": str(run_folder),
        "video": (data.get("video") or {}).get("path", ""),
        "title": data.get("title"),
        "one_liner": data.get("one_liner"),
        "overall": overall,
        "scale": rating.get("scale") or "NTRP",
        "scale_max": rating.get("scale_max") or 7.0,
        "level_label": rating.get("level_label"),
        "summary": rating.get("summary"),
        "categories": categories,
        # Cache unlock signals (incl. ball-contact) so the skill tree can evaluate
        # milestones from the stored history alone.
        "signals": skilltree.extract_signals(data),
        "report": _rel(report_link, history_dir),
    }


def load_history(history_path: Path) -> dict:
    if history_path.exists():
        try:
            data = json.loads(history_path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("entries"), list):
                return data
        except json.JSONDecodeError:
            pass
    return {"player": "Player", "scale": "NTRP", "scale_max": 7.0, "entries": []}


def upsert_entry(history: dict, entry: dict) -> None:
    entries = history["entries"]
    for i, existing in enumerate(entries):
        if existing.get("run_folder") == entry.get("run_folder"):
            entries[i] = entry
            break
    else:
        entries.append(entry)
    entries.sort(key=lambda e: (str(e.get("date") or ""), str(e.get("run_folder") or "")))


def svg_line_chart(points: list[tuple[str, float | None]], scale_max: float) -> str:
    """Line chart of overall rating over time. ``points`` = [(date, value)]."""
    usable = [(lbl, v) for lbl, v in points if v is not None]
    if not usable:
        return '<p class="empty">--</p>'
    W, H = 760, 320
    pad_l, pad_r, pad_t, pad_b = 46, 20, 20, 54
    plot_w = W - pad_l - pad_r
    plot_h = H - pad_t - pad_b
    y_min, y_max = 1.0, max(scale_max, max(v for _, v in usable))
    n = len(usable)

    def x(i: int) -> float:
        return pad_l + (plot_w * (i / (n - 1)) if n > 1 else plot_w / 2)

    def y(v: float) -> float:
        return pad_t + plot_h * (1 - (v - y_min) / (y_max - y_min))

    grid = []
    step = 1.0
    val = y_min
    while val <= y_max + 1e-6:
        gy = y(val)
        grid.append(f'<line x1="{pad_l}" y1="{gy:.1f}" x2="{W - pad_r}" y2="{gy:.1f}" stroke="#e2e8e2" stroke-width="1"/>')
        grid.append(f'<text x="{pad_l - 8}" y="{gy + 4:.1f}" text-anchor="end" font-size="12" fill="#6a746c">{val:.1f}</text>')
        val += step

    poly = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, (_, v) in enumerate(usable))
    dots = []
    xlabels = []
    for i, (lbl, v) in enumerate(usable):
        dots.append(f'<circle cx="{x(i):.1f}" cy="{y(v):.1f}" r="5" fill="#08784f" stroke="#fff" stroke-width="2"/>')
        dots.append(f'<text x="{x(i):.1f}" y="{y(v) - 12:.1f}" text-anchor="middle" font-size="12" font-weight="700" fill="#08784f">{v:.1f}</text>')
        short = lbl[5:] if len(lbl) >= 10 else lbl
        xlabels.append(f'<text x="{x(i):.1f}" y="{H - pad_b + 22:.1f}" text-anchor="middle" font-size="11" fill="#6a746c">{esc(short)}</text>')

    return f"""
    <svg viewBox="0 0 {W} {H}" width="100%" role="img" class="progress-chart">
      {''.join(grid)}
      <polyline points="{poly}" fill="none" stroke="#08784f" stroke-width="3" stroke-linejoin="round"/>
      {''.join(dots)}
      {''.join(xlabels)}
    </svg>
    """


def render_progression(history: dict, lang: str) -> str:
    entries = history.get("entries", [])
    scale_max = float(history.get("scale_max") or 7.0)
    if not entries:
        return f'<section class="section"><h2>{esc(label("progression", lang))}</h2><p class="empty">{esc(label("no_data", lang))}</p></section>'

    points = [(str(e.get("date") or ""), e.get("overall")) for e in entries]
    chart = svg_line_chart(points, scale_max)

    latest = entries[-1]
    latest_overall = latest.get("overall")
    latest_level = tr(latest.get("level_label"), lang) or (
        ntrp_level_label(float(latest_overall), lang) if latest_overall is not None else "")
    prev_overall = entries[-2].get("overall") if len(entries) >= 2 else None
    delta = ""
    if latest_overall is not None and prev_overall is not None:
        d = float(latest_overall) - float(prev_overall)
        arrow = "▲" if d > 0 else ("▼" if d < 0 else "—")
        delta = f'<span class="delta {"up" if d > 0 else ("down" if d < 0 else "")}">{arrow} {d:+.1f} {esc(label("trend_up", lang))}</span>'

    cat_bars = []
    for c in latest.get("categories", []):
        score = float(c.get("score") or 0)
        pct = max(0.0, min(100.0, score / scale_max * 100.0))
        cat_bars.append(f"""
          <div class="rating-row">
            <div class="rating-row-top"><span>{esc(tr(c.get("label"), lang))}</span><b>{score:.1f}</b></div>
            <div class="rating-bar"><i style="width:{pct:.1f}%"></i></div>
          </div>
        """)

    rows = []
    for e in reversed(entries):
        ov = e.get("overall")
        ov_txt = f"{float(ov):.1f}" if ov is not None else "--"
        title = tr(e.get("title"), lang) or e.get("run_folder", "")
        new_ids = e.get("new_unlocks") or []
        badges = ""
        if new_ids:
            chips = "".join(
                f'<span class="new-chip">{skilltree.CATEGORIES[skilltree.milestone_by_id(mid)["category"]]["icon"]} {esc(tr(skilltree.milestone_by_id(mid)["label"], lang))}</span>'
                for mid in new_ids if skilltree.milestone_by_id(mid)
            )
            badges = f'<div class="row-unlocks"><span class="row-unlocks-label">{esc(label("newly_unlocked", lang))}</span>{chips}</div>'
        rows.append(f"""
          <a class="report-row" href="{esc(e.get("report", "#"))}">
            <div class="report-row-main">
              <span class="r-date">{esc(e.get("date", ""))}</span>
              <span class="r-title">{esc(title)}</span>
              <span class="r-score">{ov_txt}</span>
            </div>
            {badges}
          </a>
        """)

    return f"""
    <section class="section" id="progress">
      <div class="eyebrow">{esc(label("progression_page", lang))}</div>
      <h2>📈 {esc(label("progression", lang))}</h2>
      <p class="lead">{esc(label("progression_desc", lang))}</p>
      <div class="hero-rating">
        <div class="hr-score">
          <span class="big">{(f"{float(latest_overall):.1f}" if latest_overall is not None else "--")}</span>
          <span class="scale">/ {scale_max:.1f} {esc(history.get("scale") or "NTRP")}</span>
        </div>
        <div class="hr-meta">
          <div class="hr-eyebrow">{esc(label("latest", lang))} · {esc(latest_level)}</div>
          {delta}
          <div class="count">{esc(label("reports_count", lang))}: {len(entries)}</div>
        </div>
      </div>
      <div class="chart-card card">{chart}</div>
      <h3 class="sub">{esc(label("rating_categories", lang))}</h3>
      <div class="cats card">{''.join(cat_bars)}</div>
    </section>
    {tree_render.render_section(history, lang)}
    <section class="section" id="reports">
      <h2>🗂️ {esc(label("all_reports", lang))}</h2>
      <div class="report-list">{''.join(rows)}</div>
    </section>
    """


PROG_CSS = _ui.DESIGN_CSS + tree_render.SKILLTREE_CSS + """
    .hero-rating { display: flex; gap: 20px; align-items: center; flex-wrap: wrap;
      background: linear-gradient(135deg, var(--green-deep), var(--green)); color: #fff;
      border-radius: var(--radius); padding: 24px; box-shadow: 0 22px 60px rgba(8,120,79,.28); }
    .hr-score { display: flex; align-items: baseline; gap: 8px; }
    .hr-score .big { font-family: var(--display); font-size: 62px; font-weight: 800; line-height: 1; }
    .hr-score .scale { font-size: 17px; opacity: .85; font-weight: 700; }
    .hr-eyebrow { color: #bff0d7; font-weight: 800; font-size: 13px; letter-spacing: .04em; text-transform: uppercase; }
    .hr-meta .count { margin-top: 6px; font-size: 14px; opacity: .9; }
    .delta { display: inline-block; margin-top: 6px; font-weight: 800; font-size: 15px; }
    .delta.up { color: #b6f2c9; } .delta.down { color: #ffd0cb; }
    h3.sub { font-size: 20px; margin: 26px 0 12px; }
    .chart-card { margin-top: 16px; padding: 18px; }
    .progress-chart { width: 100%; height: auto; }
    .cats { display: grid; gap: 12px; padding: 18px; margin-top: 12px; }
    .rating-row-top { display: flex; justify-content: space-between; font-size: 16px; font-weight: 700; margin-bottom: 5px; }
    .rating-bar { height: 10px; border-radius: 999px; background: var(--green-soft); overflow: hidden; }
    .rating-bar i { display: block; height: 100%; border-radius: 999px; background: linear-gradient(90deg, #57b487, var(--green)); }
    .report-list { display: grid; gap: 10px; }
    .report-row { display: grid; gap: 8px; text-decoration: none; color: var(--ink);
      background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius-sm);
      padding: 14px 18px; box-shadow: var(--shadow-sm); }
    .report-row:hover { border-color: var(--green); transform: translateY(-1px); }
    .report-row-main { display: grid; grid-template-columns: 110px 1fr auto; gap: 12px; align-items: center; }
    .r-date { color: var(--green); font-weight: 800; font-size: 14px; }
    .r-title { font-size: 16px; font-weight: 600; }
    .r-score { font-family: var(--display); font-weight: 800; font-size: 22px; color: var(--green-deep); }
    .row-unlocks { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; padding-top: 8px; border-top: 1px dashed var(--line); }
    .row-unlocks-label { font-size: 12px; font-weight: 800; color: #97701a; }
    .new-chip { font-size: 12px; font-weight: 700; background: #fff7dd; color: #8b5a00;
      border: 1px solid #f2d894; border-radius: 999px; padding: 3px 9px; }
    .empty { color: var(--muted); padding: 20px; }
"""


def render_page(history: dict) -> str:
    nav = {
        "zh": [("index.html", "主页"), ("progression.html", "进步"), ("#tree", "技能树"), ("rally_library.html", "片段库")],
        "en": [("index.html", "Home"), ("progression.html", "Progression"), ("#tree", "Skill Tree"), ("rally_library.html", "Rally Library")],
    }
    active = {"zh": "进步", "en": "Progression"}
    bodies = {}
    for lang in LANGS:
        title = "网球进步时间线" if lang == "zh" else "Tennis Progression Timeline"
        bodies[lang] = (
            f'{_ui.topbar(active[lang], lang, nav[lang])}'
            f'<main class="app">'
            f'<div class="eyebrow">{"进步与技能" if lang=="zh" else "Progress & Skills"}</div>'
            f'<h1 style="font-size:clamp(30px,6vw,46px);margin:2px 0 0">{esc(title)}</h1>'
            f'{render_progression(history, lang)}'
            f'<footer class="app-footer">{"用 AI 记录每一次进步 · 祝你打球开心" if lang=="zh" else "Track every gain with AI · Happy hitting"} <span class="heart">🎾</span></footer>'
            f'</main>'
        )
    return _ui.document("网球进步时间线", bodies, default_lang="zh", extra_css=PROG_CSS)


def record_and_render(data: dict, analysis_path: Path, report_dir: Path,
                      history_dir: Path, today: str) -> dict:
    history_dir.mkdir(parents=True, exist_ok=True)
    history_path = history_dir / "history.json"
    history = load_history(history_path)
    entry = build_entry(data, analysis_path, report_dir, history_dir, today)
    upsert_entry(history, entry)
    if data.get("player"):
        history["player"] = data["player"]
    if entry.get("scale"):
        history["scale"] = entry["scale"]
        history["scale_max"] = entry["scale_max"]
    # Recompute the gamified skill-tree unlocks across the whole timeline so that
    # newly-unlocked milestones are marked on the session that earned them.
    history["skilltree"] = skilltree.compute_timeline(history["entries"])
    history_path.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")
    page_path = history_dir / "progression.html"
    page_path.write_text(render_page(history), encoding="utf-8")

    hub_path = None
    try:
        import build_hub
        hub_path = build_hub.build(history_dir, history)
    except Exception as exc:  # pragma: no cover
        print(f"Hub build skipped: {exc}", file=sys.stderr)

    return {
        "history": str(history_path),
        "progression": str(page_path),
        "hub": str(hub_path) if hub_path else None,
        "entries": len(history["entries"]),
        "latest_overall": entry.get("overall"),
        "skills_unlocked": len(history["skilltree"]["unlocked"]),
        "new_unlocks": entry.get("new_unlocks", []),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Update rating history and render progression timeline.")
    parser.add_argument("analysis_json", type=Path)
    parser.add_argument("--history-dir", type=Path, required=True)
    parser.add_argument("--report-dir", type=Path, default=None,
                        help="Report output folder (defaults to <run>/report).")
    args = parser.parse_args()

    analysis_path = args.analysis_json.expanduser().resolve()
    if not analysis_path.exists():
        raise SystemExit(f"analysis.json not found: {analysis_path}")
    data = json.loads(analysis_path.read_text(encoding="utf-8"))
    today = data.get("date") or date.today().isoformat()
    report_dir = (args.report_dir or (analysis_path.parent / "report")).expanduser().resolve()
    result = record_and_render(data, analysis_path, report_dir, args.history_dir.expanduser().resolve(), today)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
