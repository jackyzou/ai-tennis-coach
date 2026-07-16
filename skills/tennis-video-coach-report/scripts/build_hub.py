#!/usr/bin/env python3
"""Build a single bilingual landing hub linking every report and page.

Scans a `tennis-video-analysis` directory for runs (each with a `report/` and/or
`rally_review/`) plus the shared `progression.html`, `rally_library.html`, and
`history.json`, then writes `index.html` (the hub) at the directory root.

Usable standalone: ``python3 build_hub.py <tennis-video-analysis-dir>``.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _i18n import LANGS, tr, label, ntrp_level_label  # noqa: E402
import _skilltree as skilltree  # noqa: E402
import _ui  # noqa: E402


def esc(v: object) -> str:
    return html.escape("" if v is None else str(v))


def _rel(target: Path, start: Path) -> str:
    try:
        return os.path.relpath(target, start).replace("\\", "/")
    except Exception:
        return str(target)


def load_history(history_dir: Path) -> dict:
    p = history_dir / "history.json"
    if p.exists():
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except json.JSONDecodeError:
            pass
    return {"entries": []}


def discover_runs(history_dir: Path) -> list[dict]:
    """Find run folders that have a rendered report, most recent first."""
    runs = []
    for child in sorted(history_dir.iterdir()):
        if not child.is_dir():
            continue
        report_dir = child / "report"
        if not report_dir.exists():
            continue
        dated = sorted(report_dir.glob("tennis-report-2*.html"))
        index = report_dir / "index.html"
        report = index if index.exists() else (dated[0] if dated else None)
        if report is None:
            continue
        runs.append({
            "folder": child.name,
            "report": _rel(report, history_dir),
            "rally": _rel(child / "rally_review" / "rally_viewer.html", history_dir)
            if (child / "rally_review" / "rally_viewer.html").exists() else None,
        })
    runs.sort(key=lambda r: r["folder"], reverse=True)
    return runs


def build_body(history: dict, runs: list[dict], history_dir: Path, lang: str) -> str:
    entries = {e.get("run_folder"): e for e in history.get("entries", [])}
    scale_max = float(history.get("scale_max") or 7.0)
    skill = history.get("skilltree") or {}
    unlocked = len(skill.get("unlocked") or [])
    total = skill.get("total") or len(skilltree.MILESTONES)

    ordered_entries = sorted(history.get("entries", []),
                             key=lambda e: (str(e.get("date") or ""), str(e.get("run_folder") or "")))
    latest = ordered_entries[-1] if ordered_entries else None
    latest_overall = latest.get("overall") if latest else None
    latest_level = ""
    if latest is not None:
        latest_level = tr(latest.get("level_label"), lang) or (
            ntrp_level_label(float(latest_overall), lang) if latest_overall is not None else "")

    prog_exists = (history_dir / "progression.html").exists()
    lib_exists = (history_dir / "rally_library.html").exists()

    quick = []
    if prog_exists:
        quick.append(("progression.html", "📈", label("progression_page", lang)))
    if lib_exists:
        quick.append(("rally_library.html", "🎬", label("rally_library", lang)))
    quick_html = "".join(
        f'<a class="quick-card" href="{esc(href)}"><span class="q-ic">{ic}</span>'
        f'<span class="q-label">{esc(text)}</span><span class="q-go">{esc(label("open", lang))} →</span></a>'
        for href, ic, text in quick
    )

    # Skill-tree summary card links into progression.
    tree_card = ""
    if prog_exists:
        newly = latest.get("new_unlocks") if latest else []
        newly_txt = ""
        if newly:
            chips = "".join(
                f'<span class="mini-badge">{skilltree.CATEGORIES[skilltree.milestone_by_id(m)["category"]]["icon"]} '
                f'{esc(tr(skilltree.milestone_by_id(m)["label"], lang))}</span>'
                for m in newly if skilltree.milestone_by_id(m)
            )
            newly_txt = f'<div class="mini-newly"><b>🎉 {esc(label("newly_unlocked", lang))}</b>{chips}</div>'
        pct = (unlocked / total * 100.0) if total else 0
        tree_card = f"""
        <a class="tree-summary" href="progression.html">
          <div class="ts-top">
            <span class="ts-ic">🌳</span>
            <div>
              <div class="ts-title">{esc(label("skill_tree", lang))}</div>
              <div class="ts-sub">{unlocked} / {total} {esc(label("unlocked_badges", lang))}</div>
            </div>
            <span class="q-go">{esc(label("open", lang))} →</span>
          </div>
          <div class="ts-bar"><i style="width:{pct:.0f}%"></i></div>
          {newly_txt}
        </a>
        """

    report_cards = []
    for run in runs:
        entry = entries.get(run["folder"], {})
        ov = entry.get("overall")
        ov_txt = f"{float(ov):.1f}" if ov is not None else "--"
        title = tr(entry.get("title"), lang) or run["folder"]
        one = tr(entry.get("one_liner"), lang)
        date_txt = entry.get("date", run["folder"][:10])
        new_ids = entry.get("new_unlocks") or []
        badge_row = ""
        if new_ids:
            chips = "".join(
                f'<span class="mini-badge">{skilltree.CATEGORIES[skilltree.milestone_by_id(m)["category"]]["icon"]} '
                f'{esc(tr(skilltree.milestone_by_id(m)["label"], lang))}</span>'
                for m in new_ids if skilltree.milestone_by_id(m)
            )
            badge_row = f'<div class="rc-badges">{chips}</div>'
        rally_link = f'<a class="rc-rally" href="{esc(run["rally"])}">🎬 {esc(label("rally_library", lang))}</a>' if run["rally"] else ""
        report_cards.append(f"""
          <article class="report-card">
            <div class="rc-head">
              <span class="rc-date">{esc(date_txt)}</span>
              <span class="rc-score">{ov_txt}<small>/ {scale_max:.0f}</small></span>
            </div>
            <h3>{esc(title)}</h3>
            <p>{esc(one)}</p>
            {badge_row}
            <div class="rc-actions">
              <a class="rc-open" href="{esc(run["report"])}">{esc(label("view_report", lang))} →</a>
              {rally_link}
            </div>
          </article>
        """)
    reports_html = "".join(report_cards) or f'<p class="empty">{esc(label("no_data", lang))}</p>'

    hero = ""
    if latest is not None:
        total_exp = (history.get("skilltree") or {}).get("total_exp", 0)
        hero = f"""
        <div class="hub-hero">
          <div class="hh-score">
            <span class="big">{(f"{float(latest_overall):.1f}" if latest_overall is not None else "--")}</span>
            <span class="scale">/ {scale_max:.0f} {esc(history.get("scale") or "NTRP")}</span>
          </div>
          <div class="hh-meta">
            <div class="hh-eyebrow">{esc(label("latest", lang))} · {esc(latest_level)}</div>
            <div class="hh-stats">
              <span>🎾 {len(runs)} {esc(label("reports_count", lang))}</span>
              <span>🏅 {unlocked}/{total} {esc(label("unlocked_badges", lang))}</span>
              <span>⚡ {total_exp:,} {"次练习" if lang=="zh" else "reps"}</span>
            </div>
          </div>
          <div class="hh-court" aria-hidden="true">{_ui_court_badge()}</div>
        </div>
        """

    nav = {
        "zh": [("index.html", "主页"), ("progression.html", "进步"), ("progression.html#tree", "技能树"), ("rally_library.html", "片段库")],
        "en": [("index.html", "Home"), ("progression.html", "Progression"), ("progression.html#tree", "Skill Tree"), ("rally_library.html", "Rally Library")],
    }
    active = {"zh": "主页", "en": "Home"}
    happy = "祝大家用 AI 快乐学网球" if lang == "zh" else "Happy learning tennis with AI"
    return f"""
    {_ui.topbar(active[lang], lang, nav[lang])}
    <main class="app">
      <header class="hub-header">
        <div class="logo">🎾</div>
        <div>
          <div class="eyebrow">{esc(label("brand", lang))}</div>
          <h1>{esc(label("hub_title", lang))}</h1>
          <p class="lead">{esc(label("hub_desc", lang))}</p>
        </div>
      </header>
      {hero}
      <h2 class="sub">{esc(label("quick_links", lang))}</h2>
      <div class="quick-grid">{quick_html}</div>
      {tree_card}
      <h2 class="sub">{esc(label("all_reports", lang))}</h2>
      <div class="report-grid">{reports_html}</div>
      <footer class="app-footer">{esc(happy)} <span class="heart">🎾</span></footer>
    </main>
    """


def _ui_court_badge() -> str:
    """A small decorative court crest for the hero."""
    return (
        '<svg viewBox="0 0 120 120" xmlns="http://www.w3.org/2000/svg">'
        '<rect x="10" y="14" width="100" height="92" rx="10" fill="rgba(255,255,255,.12)" stroke="rgba(255,255,255,.6)" stroke-width="2"/>'
        '<line x1="10" y1="60" x2="110" y2="60" stroke="#16241d" stroke-width="2.4"/>'
        '<line x1="26" y1="14" x2="26" y2="106" stroke="rgba(255,255,255,.6)" stroke-width="1.6"/>'
        '<line x1="94" y1="14" x2="94" y2="106" stroke="rgba(255,255,255,.6)" stroke-width="1.6"/>'
        '<line x1="26" y1="38" x2="94" y2="38" stroke="rgba(255,255,255,.6)" stroke-width="1.6"/>'
        '<line x1="26" y1="82" x2="94" y2="82" stroke="rgba(255,255,255,.6)" stroke-width="1.6"/>'
        '<line x1="60" y1="38" x2="60" y2="82" stroke="rgba(255,255,255,.6)" stroke-width="1.6"/>'
        '<circle cx="86" cy="30" r="9" fill="#cde84a" stroke="#9fb800" stroke-width="1.6"/>'
        '</svg>'
    )



HUB_CSS = _ui.DESIGN_CSS + """
    .hub-header { display: flex; gap: 16px; align-items: center; margin: 10px 0 4px; }
    .logo { width: 62px; height: 62px; border-radius: 20px; display: grid; place-items: center; font-size: 32px;
      background: var(--surface); box-shadow: var(--shadow-sm); flex: 0 0 auto; }
    .hub-header h1 { font-size: clamp(28px, 5vw, 46px); margin: 2px 0 0; }
    .hub-hero { position: relative; overflow: hidden; display: flex; gap: 20px; align-items: center; flex-wrap: wrap;
      background: linear-gradient(135deg, var(--green-deep), var(--green)); color: #fff;
      border-radius: var(--radius); padding: 24px; margin-top: 16px; box-shadow: 0 22px 60px rgba(8,120,79,.28); }
    .hh-score { display: flex; align-items: baseline; gap: 8px; }
    .hh-score .big { font-family: var(--display); font-size: 60px; font-weight: 800; line-height: 1; }
    .hh-score .scale { font-size: 17px; opacity: .85; font-weight: 700; }
    .hh-eyebrow { color: #bff0d7; font-weight: 800; font-size: 13px; letter-spacing: .04em; text-transform: uppercase; }
    .hh-stats { display: flex; gap: 16px; margin-top: 8px; font-size: 15px; font-weight: 700; flex-wrap: wrap; }
    .hh-court { margin-left: auto; width: 96px; height: 96px; opacity: .95; }
    .hh-court svg { width: 100%; height: 100%; }
    h2.sub { font-size: 22px; margin: 30px 0 12px; }
    .quick-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 12px; }
    .quick-card { display: flex; align-items: center; gap: 12px; text-decoration: none; color: var(--ink);
      background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius-sm);
      padding: 16px 18px; box-shadow: var(--shadow-sm); transition: transform .15s ease, border-color .15s ease; }
    .quick-card:hover { border-color: var(--green); transform: translateY(-2px); }
    .q-ic { font-size: 26px; } .q-label { font-weight: 700; font-size: 16px; flex: 1; }
    .q-go { color: var(--green); font-weight: 800; font-size: 13px; }
    .tree-summary { display: block; text-decoration: none; color: var(--ink); background: var(--surface);
      border: 1px solid var(--line); border-radius: var(--radius); padding: 18px; margin-top: 12px; box-shadow: var(--shadow-sm); }
    .tree-summary:hover { border-color: var(--green); }
    .ts-top { display: flex; align-items: center; gap: 12px; }
    .ts-ic { font-size: 28px; } .ts-title { font-family: var(--display); font-weight: 800; font-size: 18px; }
    .ts-sub { color: var(--green); font-weight: 800; font-size: 14px; }
    .ts-top .q-go { margin-left: auto; }
    .ts-bar { height: 10px; border-radius: 999px; background: var(--green-soft); overflow: hidden; margin-top: 12px; }
    .ts-bar i { display: block; height: 100%; background: linear-gradient(90deg, #57b487, var(--green)); }
    .mini-newly { margin-top: 10px; display: flex; flex-wrap: wrap; gap: 6px; align-items: center; font-size: 13px; color: #8b5a00; }
    .mini-badge { font-size: 12px; font-weight: 700; background: #fff7dd; color: #8b5a00; border: 1px solid #f2d894; border-radius: 999px; padding: 3px 9px; }
    .report-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(290px, 1fr)); gap: 14px; }
    .report-card { background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius);
      padding: 18px; box-shadow: var(--shadow-sm); display: flex; flex-direction: column; gap: 8px;
      transition: transform .15s ease, box-shadow .15s ease; }
    .report-card:hover { transform: translateY(-2px); box-shadow: var(--shadow); }
    .rc-head { display: flex; justify-content: space-between; align-items: baseline; }
    .rc-date { color: var(--green); font-weight: 800; font-size: 14px; }
    .rc-score { font-family: var(--display); font-weight: 800; font-size: 26px; color: var(--green-deep); }
    .rc-score small { font-size: 13px; opacity: .7; font-weight: 700; }
    .report-card h3 { margin: 2px 0; font-size: 19px; line-height: 1.2; }
    .report-card p { margin: 0; color: var(--muted); font-size: 15px; line-height: 1.42; }
    .rc-badges { display: flex; flex-wrap: wrap; gap: 6px; }
    .rc-actions { margin-top: auto; display: flex; gap: 12px; flex-wrap: wrap; align-items: center; padding-top: 6px; }
    .rc-open { color: #fff; background: var(--green); text-decoration: none; font-weight: 700; font-size: 14px;
      border-radius: 999px; padding: 8px 15px; }
    .rc-open:hover { background: var(--green-deep); }
    .rc-rally { color: var(--green); text-decoration: none; font-weight: 700; font-size: 14px; }
    .empty { color: var(--muted); padding: 20px; }
    @media (max-width: 560px) { .report-grid { grid-template-columns: 1fr; } .hh-court { display: none; } }
"""


def render_hub(history: dict, runs: list[dict], history_dir: Path) -> str:
    bodies = {lang: build_body(history, runs, history_dir, lang) for lang in LANGS}
    return _ui.document("网球训练中心", bodies, default_lang="zh", extra_css=HUB_CSS)



def build(history_dir: Path, history: dict | None = None) -> Path:
    history_dir = history_dir.expanduser().resolve()
    if history is None:
        history = load_history(history_dir)
    runs = discover_runs(history_dir)
    hub_path = history_dir / "index.html"
    hub_path.write_text(render_hub(history, runs, history_dir), encoding="utf-8")
    return hub_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the tennis training hub landing page.")
    parser.add_argument("history_dir", type=Path, help="The tennis-video-analysis directory.")
    args = parser.parse_args()
    hub_path = build(args.history_dir)
    runs = discover_runs(args.history_dir.expanduser().resolve())
    print(json.dumps({"hub": str(hub_path), "reports": len(runs)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
