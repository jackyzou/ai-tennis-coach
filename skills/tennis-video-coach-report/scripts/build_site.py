#!/usr/bin/env python3
"""Build a public, self-contained demo/landing site for GitHub Pages.

Writes ``docs/index.html`` — a polished bilingual (zh/en) landing page that
introduces the app, embeds live SVG diagrams and the interactive skill tree, and
shows screenshot comparisons. It deliberately contains NO private video frames,
so it is safe to host publicly.

Run: ``python3 build_site.py <repo-root>``  (defaults to the workspace root).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import _ui  # noqa: E402
import _i18n  # noqa: E402
import _diagrams as dg  # noqa: E402
import _skilltree as st  # noqa: E402
import _skilltree_render as tree_render  # noqa: E402


def esc(v: object) -> str:
    import html
    return html.escape("" if v is None else str(v))


# ---- copy so the landing page reads well in both languages -----------------
COPY = {
    "tagline": {
        "zh": "把一段手机练习视频，变成会讲话的中英双语网球教练网页。",
        "en": "Turn one phone video of your practice into a talking, bilingual tennis coach — on the web.",
    },
    "sub": {
        "zh": "回合回放 · 骨架分析 · 拍面甜区热力图 · 旋转识别 · NTRP 评级 · 游戏化技能树 · 进步时间线",
        "en": "Rally review · pose analysis · racket sweet-spot heatmap · spin detection · NTRP rating · gamified skill tree · progression timeline",
    },
    "cta_code": {"zh": "查看源码", "en": "View the code"},
    "cta_demo": {"zh": "体验技能树", "en": "Explore the skill tree"},
    "features_h": {"zh": "主要功能", "en": "What it does"},
    "how_h": {"zh": "工作流程", "en": "How it works"},
    "diagrams_h": {"zh": "会说话的图示", "en": "Diagrams that teach"},
    "diagrams_sub": {
        "zh": "自带 2D / 3D 球场与旋转轨迹图，帮助你真正看懂每个技能。",
        "en": "Built-in 2D / 3D court and spin-trajectory art so you truly see what each skill means.",
    },
    "shots_h": {"zh": "中英双语，一键切换", "en": "Bilingual, one tap to switch"},
    "shots_sub": {
        "zh": "同一份报告，中文与英文并排对照。",
        "en": "The same report, Chinese and English side by side.",
    },
    "happy": {"zh": "祝大家用 AI 快乐学网球！", "en": "Happy learning tennis with AI!"},
    "made": {"zh": "用 🎾 与无数次由低到高的挥拍制作", "en": "Made with 🎾 and a lot of low-to-high swings"},
}

FEATURES = [
    ("🗺️", {"zh": "游戏化技能树", "en": "Gamified skill tree"},
     {"zh": "28 个里程碑、9 大技能族，看视频自动解锁，经验值由挥拍次数累计。",
      "en": "28 milestones across 9 families, unlocked automatically from your videos, with EXP counted from real swing reps."}),
    ("🎯", {"zh": "拍面甜区热力图", "en": "Racket sweet-spot heatmap"},
     {"zh": "识别每一次击球，画出球落在拍面的位置与甜区命中率。",
      "en": "Detects every strike and maps where the ball met the strings, plus a sweet-spot rate."}),
    ("🌀", {"zh": "旋转识别", "en": "Spin detection"},
     {"zh": "从击球前的挥拍轨迹判断上旋 / 平击 / 切削倾向。",
      "en": "Topspin / flat / slice tendency from the pre-contact swing path."}),
    ("📈", {"zh": "进步时间线", "en": "Progression timeline"},
     {"zh": "NTRP 评级随时间成长，新技能在解锁当天被记录并庆祝。",
      "en": "NTRP rating over time; new skills are celebrated on the session that earned them."}),
    ("🎬", {"zh": "按日期分组的片段库", "en": "Date-grouped rally library"},
     {"zh": "自动切分回合，慢放、收藏、下载，一目了然。",
      "en": "Auto-split rallies with slow-mo, favorites, and download — grouped by date."}),
    ("🌐", {"zh": "始终双语", "en": "Always bilingual"},
     {"zh": "一份 HTML 中英切换，PDF / PNG 按语言分别导出。",
      "en": "One HTML with a 中文 / EN toggle; PDF & PNG exported per language."}),
]

PIPELINE = [
    ("🎞️", {"zh": "抽帧 + 接触表", "en": "Frames + contact sheets"}),
    ("🎬", {"zh": "回合切分", "en": "Rally split"}),
    ("🦴", {"zh": "骨架叠加", "en": "Pose overlays"}),
    ("🎯", {"zh": "击球热力图 + 旋转", "en": "Contact heatmap + spin"}),
    ("🐢", {"zh": "慢动作片段", "en": "Slow-mo clips"}),
    ("⭐", {"zh": "评级 + 报告", "en": "Rating + report"}),
    ("🌳", {"zh": "解锁技能 + 时间线", "en": "Unlock skills + timeline"}),
    ("🏠", {"zh": "汇总主页", "en": "One hub"}),
]


def load_history(root: Path) -> dict:
    p = root / "tennis-video-analysis" / "history.json"
    if p.exists():
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("entries"):
                # Ensure skill tree is computed for the demo.
                if "skilltree" not in data:
                    data["skilltree"] = st.compute_timeline(data["entries"])
                return data
        except json.JSONDecodeError:
            pass
    return _demo_history()


def _demo_history() -> dict:
    """A synthetic session so the skill tree renders on a fresh clone."""
    entry = {
        "date": "2026-07-16", "run_folder": "demo", "overall": 2.5,
        "title": {"zh": "示例报告", "en": "Sample report"},
        "categories": [
            {"key": "forehand", "label": {"zh": "正手", "en": "Forehand"}, "score": 2.5},
            {"key": "consistency", "label": {"zh": "稳定性", "en": "Consistency"}, "score": 3.0},
            {"key": "contact_quality", "label": {"zh": "击球质量", "en": "Contact quality"}, "score": 2.5},
            {"key": "spin", "label": {"zh": "旋转", "en": "Spin"}, "score": 2.0},
            {"key": "footwork", "label": {"zh": "步伐", "en": "Footwork"}, "score": 2.0},
        ],
        "ball_contact": {"sweet_spot_rate": 0.43, "contacts_detected": 98,
                          "spin_dominant": "slice", "spin_counts": {"topspin": 22, "flat": 28, "slice": 48}},
    }
    hist = {"player": "Demo", "scale": "NTRP", "scale_max": 7.0, "entries": [entry]}
    hist["skilltree"] = st.compute_timeline(hist["entries"])
    return hist


def _screenshot(name: str, docs: Path) -> str | None:
    return name if (docs / "screenshots" / name).exists() else None


def build_body(history: dict, lang: str, repo_url: str, docs: Path) -> str:
    L = _i18n.label
    features = "".join(
        f'<article class="feat"><span class="feat-ic">{ic}</span>'
        f'<h3>{esc(_i18n.tr(t, lang))}</h3><p>{esc(_i18n.tr(d, lang))}</p></article>'
        for ic, t, d in FEATURES
    )
    pipeline = "".join(
        f'<div class="step"><span class="step-ic">{ic}</span><span>{esc(_i18n.tr(t, lang))}</span></div>'
        + ("" if i == len(PIPELINE) - 1 else '<span class="step-arrow">→</span>')
        for i, (ic, t) in enumerate(PIPELINE)
    )
    gallery = "".join(
        f'<figure class="dia">{svg}<figcaption>{cap}</figcaption></figure>'
        for svg, cap in [
            (dg.court_2d("crosscourt", "topspin"), "2D court · cross-court"),
            (dg.court_3d("topspin"), "3D court · topspin"),
            (dg.spin_side("topspin"), "Topspin"),
            (dg.spin_side("slice"), "Slice"),
            (dg.concept("contact_point"), "Contact point"),
            (dg.concept("footwork"), "Footwork"),
        ]
    )

    # Screenshot comparisons (side-by-side images if present).
    shots = []
    for fn, cap in [
        ("compare_report.png", {"zh": "教练报告：中文 · English", "en": "Coaching report: 中文 · English"}),
        ("compare_hub.png", {"zh": "训练主页：中文 · English", "en": "Training hub: 中文 · English"}),
    ]:
        if _screenshot(fn, docs):
            shots.append(f'<figure class="shot"><img src="screenshots/{fn}" alt="{esc(_i18n.tr(cap, lang))}" loading="lazy"><figcaption>{esc(_i18n.tr(cap, lang))}</figcaption></figure>')
    shots_html = "".join(shots)

    nav = {
        "zh": [("#features", "功能"), ("#tree", "技能树"), ("#diagrams", "图示"), (repo_url, "GitHub")],
        "en": [("#features", "Features"), ("#tree", "Skill Tree"), ("#diagrams", "Diagrams"), (repo_url, "GitHub")],
    }
    active = {"zh": "功能", "en": "Features"}

    return f"""
    {_ui.topbar(active[lang], lang, nav[lang], home="#top")}
    <main class="app" id="top">
      <section class="hero">
        <div class="hero-copy">
          <div class="badge-row">
            <span class="pill">🎾 AI Tennis Coach</span>
            <span class="pill clay">{esc(_i18n.tr({"zh":"开源","en":"Open source"}, lang))}</span>
            <span class="pill gold">{esc(_i18n.tr({"zh":"中英双语","en":"Bilingual"}, lang))}</span>
          </div>
          <h1>{esc(_i18n.tr({"zh":"AI 网球教练","en":"AI Tennis Coach"}, lang))}</h1>
          <p class="tagline">{esc(_i18n.tr(COPY["tagline"], lang))}</p>
          <p class="hero-sub">{esc(_i18n.tr(COPY["sub"], lang))}</p>
          <div class="cta">
            <a class="btn primary" href="{esc(repo_url)}">⭐ {esc(_i18n.tr(COPY["cta_code"], lang))}</a>
            <a class="btn ghost" href="#tree">🌳 {esc(_i18n.tr(COPY["cta_demo"], lang))}</a>
          </div>
        </div>
        <div class="hero-art">{dg.court_3d("topspin")}</div>
      </section>

      <section class="section" id="features">
        <div class="eyebrow">{esc(_i18n.tr(COPY["features_h"], lang))}</div>
        <h2>✨ {esc(_i18n.tr(COPY["features_h"], lang))}</h2>
        <div class="feat-grid">{features}</div>
      </section>

      <section class="section">
        <div class="eyebrow">{esc(_i18n.tr(COPY["how_h"], lang))}</div>
        <h2>🚀 {esc(_i18n.tr(COPY["how_h"], lang))}</h2>
        <div class="pipeline card">{pipeline}</div>
      </section>

      {f'''<section class="section" id="shots">
        <div class="eyebrow">{esc(_i18n.tr(COPY["shots_h"], lang))}</div>
        <h2>🌐 {esc(_i18n.tr(COPY["shots_h"], lang))}</h2>
        <p class="lead">{esc(_i18n.tr(COPY["shots_sub"], lang))}</p>
        <div class="shot-grid">{shots_html}</div>
      </section>''' if shots_html else ''}

      <section class="section" id="diagrams">
        <div class="eyebrow">{esc(_i18n.tr(COPY["diagrams_h"], lang))}</div>
        <h2>🎾 {esc(_i18n.tr(COPY["diagrams_h"], lang))}</h2>
        <p class="lead">{esc(_i18n.tr(COPY["diagrams_sub"], lang))}</p>
        <div class="dia-grid">{gallery}</div>
      </section>

      {tree_render.render_section(history, lang)}

      <footer class="app-footer">
        <div class="happy">{esc(_i18n.tr(COPY["happy"], lang))} <span class="heart">🎾</span></div>
        <div class="made">{esc(_i18n.tr(COPY["made"], lang))}</div>
        <a class="btn primary" href="{esc(repo_url)}">⭐ {esc(_i18n.tr(COPY["cta_code"], lang))}</a>
      </footer>
    </main>
    """


SITE_CSS = _ui.DESIGN_CSS + tree_render.SKILLTREE_CSS + """
    .app { max-width: 1120px; }
    .hero { display: grid; grid-template-columns: 1.15fr .85fr; gap: 30px; align-items: center;
      margin-top: 18px; padding: 8px 0 8px; }
    .badge-row { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 14px; }
    .hero h1 { font-size: clamp(38px, 6.5vw, 68px); line-height: .98; margin: 0; }
    .tagline { font-size: clamp(18px, 2.6vw, 24px); font-weight: 600; color: var(--ink); margin: 14px 0 6px; line-height: 1.35; }
    .hero-sub { color: var(--muted); font-size: 16px; line-height: 1.55; margin: 0 0 20px; }
    .cta { display: flex; gap: 12px; flex-wrap: wrap; }
    .btn { text-decoration: none; font-weight: 700; font-size: 15px; border-radius: 999px; padding: 12px 20px;
      display: inline-flex; align-items: center; gap: 6px; transition: transform .15s ease, box-shadow .15s ease; }
    .btn.primary { background: var(--green); color: #fff; box-shadow: 0 12px 28px rgba(31,138,99,.28); }
    .btn.primary:hover { transform: translateY(-2px); background: var(--green-deep); }
    .btn.ghost { background: var(--surface); color: var(--green-deep); border: 1px solid var(--line); }
    .btn.ghost:hover { border-color: var(--green); transform: translateY(-2px); }
    .hero-art { background: linear-gradient(160deg, #e9f2ea, #d7ecdf); border: 1px solid var(--line);
      border-radius: var(--radius); padding: 22px; box-shadow: var(--shadow); }
    .hero-art svg { width: 100%; height: auto; display: block; }
    .feat-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(250px, 1fr)); gap: 14px; }
    .feat { background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius);
      padding: 20px; box-shadow: var(--shadow-sm); transition: transform .15s ease; }
    .feat:hover { transform: translateY(-3px); }
    .feat-ic { font-size: 30px; }
    .feat h3 { margin: 10px 0 6px; font-size: 19px; }
    .feat p { margin: 0; color: var(--muted); font-size: 15px; line-height: 1.5; }
    .pipeline { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 4px; padding: 20px; }
    .step { display: inline-flex; align-items: center; gap: 8px; background: var(--green-soft);
      color: var(--green-deep); font-weight: 700; font-size: 14px; border-radius: 999px; padding: 8px 14px; }
    .step-ic { font-size: 17px; }
    .step-arrow { color: var(--clay); font-weight: 800; padding: 0 2px; }
    .dia-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 16px; }
    .dia { margin: 0; background: linear-gradient(160deg, #f3f7f1, #e9f2ea); border: 1px solid var(--line);
      border-radius: var(--radius); padding: 14px; box-shadow: var(--shadow-sm); }
    .dia svg { width: 100%; height: auto; display: block; }
    .dia figcaption { margin-top: 8px; text-align: center; font-size: 12px; color: var(--muted); font-weight: 600; }
    .shot-grid { display: grid; gap: 18px; }
    .shot { margin: 0; }
    .shot img { width: 100%; height: auto; border-radius: var(--radius); border: 1px solid var(--line); box-shadow: var(--shadow); display: block; }
    .shot figcaption { margin-top: 8px; text-align: center; color: var(--muted); font-size: 14px; font-weight: 600; }
    .app-footer { display: grid; gap: 12px; justify-items: center; margin-top: 44px; }
    .app-footer .happy { font-family: var(--display); font-weight: 800; font-size: 22px; color: var(--ink); }
    .app-footer .made { color: var(--muted); font-size: 14px; }
    @media (max-width: 720px) { .hero { grid-template-columns: 1fr; } .hero-art { order: -1; } }
"""


def build(root: Path, repo_url: str) -> Path:
    root = root.expanduser().resolve()
    docs = root / "docs"
    docs.mkdir(parents=True, exist_ok=True)
    history = load_history(root)
    bodies = {lang: build_body(history, lang, repo_url, docs) for lang in _i18n.LANGS}
    html = _ui.document("AI 网球教练 · AI Tennis Coach", bodies, default_lang="zh", extra_css=SITE_CSS)
    out = docs / "index.html"
    out.write_text(html, encoding="utf-8")
    # A .nojekyll file so GitHub Pages serves the folder as-is.
    (docs / ".nojekyll").write_text("", encoding="utf-8")
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the GitHub Pages demo site.")
    parser.add_argument("root", type=Path, nargs="?", default=Path.cwd())
    parser.add_argument("--repo-url", default="https://github.com/jackyzou/ai-tennis-coach")
    args = parser.parse_args()
    out = build(args.root, args.repo_url)
    print(json.dumps({"site": str(out)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
