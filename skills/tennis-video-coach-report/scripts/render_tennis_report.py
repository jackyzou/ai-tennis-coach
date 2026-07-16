#!/usr/bin/env python3
"""Render a bilingual (Chinese + English) tennis analysis report from analysis.json.

Highlights:
- One HTML file with a language toggle (zh / en).
- Per-language, date-stamped PDF/PNG exports.
- Holistic NTRP-style rating section at the end.
- Ball-contact / racket-heatmap and spin section.
- Optionally appends the rating to a shared history store and regenerates the
  progression timeline page (see ``update_history.py``).
"""

from __future__ import annotations

import argparse
import html
import json
import shutil
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _i18n import LANGS, DEFAULT_LANG, tr, tr_list, label, ntrp_level_label  # noqa: E402


def esc(value: object) -> str:
    return html.escape("" if value is None else str(value))


def rel_asset(frame: str | None, analysis_dir: Path, asset_dir: Path) -> str:
    if not frame:
        return ""
    src = Path(frame)
    if not src.is_absolute():
        src = analysis_dir / src
    src = src.resolve()
    if not src.exists():
        return ""
    asset_dir.mkdir(parents=True, exist_ok=True)
    dst = asset_dir / src.name
    counter = 2
    while dst.exists() and dst.resolve() != src:
        dst = asset_dir / f"{src.stem}-{counter}{src.suffix}"
        counter += 1
    if dst.resolve() != src:
        shutil.copy2(src, dst)
    return f"assets/{dst.name}"


def image_tag(src: str, alt: str = "") -> str:
    if not src:
        return '<div class="placeholder">frame missing</div>'
    return f'<img src="{esc(src)}" alt="{esc(alt)}">'


def confidence_label(value: object, lang: str) -> str:
    mapping = {
        "high": {"zh": "高", "en": "High"},
        "medium": {"zh": "中", "en": "Medium"},
        "low": {"zh": "低", "en": "Low"},
    }
    key = str(value or "").lower()
    if key in mapping:
        return tr(mapping[key], lang)
    return tr(value, lang)


# ---------------------------------------------------------------------------
# Section renderers (each takes a language)
# ---------------------------------------------------------------------------

def render_cards(items: list[dict], kind: str, lang: str, analysis_dir: Path, asset_dir: Path) -> str:
    cards = []
    for item in items:
        img = rel_asset(item.get("frame"), analysis_dir, asset_dir)
        if kind == "issue":
            body = (
                f'<p><b>{esc(label("see", lang))}</b>{esc(tr(item.get("evidence"), lang))}</p>'
                f'<p><b>{esc(label("impact", lang))}</b>{esc(tr(item.get("impact"), lang))}</p>'
                f'<p><b>{esc(label("cue", lang))}</b>{esc(tr(item.get("cue"), lang))}</p>'
                f'<p><b>{esc(label("drill", lang))}</b>{esc(tr(item.get("drill"), lang))}</p>'
            )
        else:
            body = f"<p>{esc(tr(item.get('note'), lang))}</p>"
        cards.append(f"""
          <article class="moment {kind}">
            <div class="moment-img">{image_tag(img, tr(item.get("title"), lang))}</div>
            <div class="moment-body">
              <div class="time">{esc(tr(item.get("timestamp"), lang))}</div>
              <h3>{esc(tr(item.get("title"), lang))}</h3>
              {body}
            </div>
          </article>
        """)
    return "\n".join(cards)


def render_phase_review(items: list[dict], lang: str, analysis_dir: Path, asset_dir: Path) -> str:
    if not items:
        return ""
    cards = []
    for item in items:
        video = rel_asset(
            item.get("annotated_slow_clip") or item.get("slow_clip") or item.get("clip") or item.get("normal_clip"),
            analysis_dir, asset_dir,
        )
        poster = rel_asset(item.get("freeze_frame") or item.get("frame"), analysis_dir, asset_dir)
        if video:
            poster_attr = f' poster="{esc(poster)}"' if poster else ""
            media = f'<video controls playsinline preload="metadata"{poster_attr}><source src="{esc(video)}" type="video/mp4"></video>'
        elif poster:
            media = image_tag(poster, tr(item.get("label"), lang))
        else:
            media = '<div class="placeholder">clip missing</div>'
        detail_rows = []
        for key, lkey in [("change", "change"), ("issue", "problem"), ("note", "observe"), ("cue", "cue")]:
            if item.get(key):
                detail_rows.append(f"<p><b>{esc(label(lkey, lang))}</b>{esc(tr(item.get(key), lang))}</p>")
        cards.append(f"""
          <article class="phase-card">
            <div class="phase-media">{media}</div>
            <div class="phase-body">
              <div class="time">{esc(tr(item.get("timestamp"), lang))}</div>
              <h3>{esc(tr(item.get("label") or item.get("phase") or "", lang))}</h3>
              {''.join(detail_rows)}
            </div>
          </article>
        """)
    return f"""
    <section class="section">
      <h2>{esc(label("phase_review", lang))}</h2>
      <div class="phase-grid">{''.join(cards)}</div>
    </section>
    """


def render_capture_quality(items: list[dict], lang: str, analysis_dir: Path, asset_dir: Path) -> str:
    if not items:
        return ""
    cards = []
    for item in items:
        raw = rel_asset(item.get("frame"), analysis_dir, asset_dir)
        zoom = rel_asset(item.get("zoom_frame"), analysis_dir, asset_dir)
        media = ""
        if raw or zoom:
            media = f"""
              <div class="quality-media">
                <div>{image_tag(raw, label("original", lang))}<span>{esc(label("original", lang))}</span></div>
                <div>{image_tag(zoom, label("zoomed", lang))}<span>{esc(label("zoomed", lang))}</span></div>
              </div>
            """
        metrics = "".join(
            f'<li><b>{esc(tr(m.get("label"), lang))}</b><span class="score {esc(m.get("level", ""))}">{esc(tr(m.get("value"), lang))}</span></li>'
            for m in item.get("metrics", [])
        )
        cards.append(f"""
          <article class="quality-card">
            {media}
            <div class="quality-body">
              <div class="time">{esc(tr(item.get("timestamp"), lang))}</div>
              <h3>{esc(tr(item.get("title"), lang))}</h3>
              <p>{esc(tr(item.get("note"), lang))}</p>
              <ul class="metrics">{metrics}</ul>
            </div>
          </article>
        """)
    return f"""
    <section class="section">
      <h2>{esc(label("capture_quality", lang))}</h2>
      <div class="quality-grid">{''.join(cards)}</div>
    </section>
    """


def render_pose_analysis(items: list[dict], lang: str, analysis_dir: Path, asset_dir: Path) -> str:
    if not items:
        return ""
    cards = []
    for item in items:
        overlay = rel_asset(item.get("overlay_frame"), analysis_dir, asset_dir)
        comparison = rel_asset(item.get("comparison_frame"), analysis_dir, asset_dir)
        media = ""
        if comparison:
            media = f'<div class="pose-media wide">{image_tag(comparison, tr(item.get("title"), lang))}</div>'
        elif overlay:
            media = f'<div class="pose-media">{image_tag(overlay, tr(item.get("title"), lang))}</div>'
        metrics = "".join(
            f'<li><b>{esc(tr(m.get("label"), lang))}</b><span class="score {esc(m.get("level", ""))}">{esc(tr(m.get("value"), lang))}</span></li>'
            for m in item.get("metrics", [])
        )
        uses = "".join(f"<li>{esc(u)}</li>" for u in tr_list(item.get("uses"), lang))
        limits = "".join(f"<li>{esc(x)}</li>" for x in tr_list(item.get("limits"), lang))
        blocks = ""
        if uses:
            blocks += f"<h4>{esc(label('can_analyze', lang))}</h4><ul>{uses}</ul>"
        if limits:
            blocks += f"<h4>{esc(label('cannot_replace', lang))}</h4><ul>{limits}</ul>"
        cards.append(f"""
          <article class="pose-card">
            {media}
            <div class="pose-body">
              <div class="time">{esc(tr(item.get("timestamp"), lang))}</div>
              <h3>{esc(tr(item.get("title"), lang))}</h3>
              <p>{esc(tr(item.get("note"), lang))}</p>
              <ul class="metrics">{metrics}</ul>
              <div class="pose-lists">{blocks}</div>
            </div>
          </article>
        """)
    return f"""
    <section class="section">
      <h2>{esc(label("pose_analysis", lang))}</h2>
      <div class="pose-grid">{''.join(cards)}</div>
    </section>
    """


def render_ball_contact(item: dict, lang: str, analysis_dir: Path, asset_dir: Path) -> str:
    if not item:
        return ""
    heatmap = rel_asset(item.get("heatmap"), analysis_dir, asset_dir)
    frames = [rel_asset(f, analysis_dir, asset_dir) for f in (item.get("frames") or [])]
    frames = [f for f in frames if f][:4]
    metrics = "".join(
        f'<li><b>{esc(tr(m.get("label"), lang))}</b><span class="score {esc(m.get("level", ""))}">{esc(tr(m.get("value"), lang))}</span></li>'
        for m in item.get("metrics", [])
    )
    notes = "".join(f"<li>{esc(x)}</li>" for x in tr_list(item.get("notes"), lang))
    limits = "".join(f"<li>{esc(x)}</li>" for x in tr_list(item.get("limits"), lang))
    frame_imgs = "".join(f'<div class="contact-frame">{image_tag(f)}</div>' for f in frames)
    spin_summary = tr(item.get("spin_summary"), lang)
    summary = tr(item.get("summary"), lang)
    lists = ""
    if notes:
        lists += f"<h4>{esc(label('can_analyze', lang))}</h4><ul>{notes}</ul>"
    if limits:
        lists += f"<h4>{esc(label('cannot_replace', lang))}</h4><ul>{limits}</ul>"
    return f"""
    <section class="section">
      <h2>{esc(label("ball_contact", lang))}</h2>
      <article class="contact-card">
        <div class="contact-heat">{image_tag(heatmap, label("ball_contact", lang))}</div>
        <div class="contact-body">
          <p>{esc(summary)}</p>
          <ul class="metrics">{metrics}</ul>
          <div class="spin-box"><b>{esc(label("spin_analysis", lang))}</b><span>{esc(spin_summary)}</span></div>
          <div class="pose-lists">{lists}</div>
        </div>
      </article>
      <div class="contact-frames">{frame_imgs}</div>
    </section>
    """


def render_problem_tracker(items: list[dict], lang: str) -> str:
    if not items:
        return ""
    cards = []
    for item in items:
        evidence = "".join(f"<li>{esc(e)}</li>" for e in tr_list(item.get("evidence"), lang))
        cards.append(f"""
          <article class="tracker-card {esc(item.get("status_level", ""))}">
            <div class="tracker-top">
              <span>{esc(tr(item.get("status"), lang))}</span>
              <strong>{esc(tr(item.get("title"), lang))}</strong>
            </div>
            <p>{esc(tr(item.get("meaning"), lang))}</p>
            <ul>{evidence}</ul>
            <div class="tracker-cue">{esc(tr(item.get("cue"), lang))}</div>
          </article>
        """)
    return f"""
    <section class="section">
      <h2>{esc(label("problem_tracker", lang))}</h2>
      <div class="tracker-grid">{''.join(cards)}</div>
    </section>
    """


def render_training_prescription(items: list[dict], lang: str) -> str:
    if not items:
        return ""
    cards = []
    for item in items:
        steps = "".join(f"<li>{esc(s)}</li>" for s in tr_list(item.get("steps"), lang))
        cards.append(f"""
          <article class="drill-card">
            <div class="time">{esc(tr(item.get("duration"), lang))}</div>
            <h3>{esc(tr(item.get("title"), lang))}</h3>
            <p>{esc(tr(item.get("why"), lang))}</p>
            <ol>{steps}</ol>
            <div class="tracker-cue">{esc(tr(item.get("success_check"), lang))}</div>
          </article>
        """)
    return f"""
    <section class="section">
      <h2>{esc(label("training_prescription", lang))}</h2>
      <div class="drill-grid">{''.join(cards)}</div>
    </section>
    """


def render_rating(rating: dict, lang: str) -> str:
    if not rating:
        return ""
    scale_max = float(rating.get("scale_max") or 7.0)
    overall = rating.get("overall")
    scale = rating.get("scale") or "NTRP"
    level = tr(rating.get("level_label"), lang) or (ntrp_level_label(float(overall), lang) if overall is not None else "")
    summary = tr(rating.get("summary"), lang)
    cats = []
    for c in rating.get("categories", []):
        score = float(c.get("score") or 0)
        pct = max(0.0, min(100.0, score / scale_max * 100.0))
        note = tr(c.get("note"), lang)
        cats.append(f"""
          <div class="rating-row">
            <div class="rating-row-top"><span>{esc(tr(c.get("label"), lang))}</span><b>{score:.1f}</b></div>
            <div class="rating-bar"><i style="width:{pct:.1f}%"></i></div>
            {f'<p class="rating-note">{esc(note)}</p>' if note else ''}
          </div>
        """)
    overall_txt = f"{float(overall):.1f}" if overall is not None else "--"
    return f"""
    <section class="section rating-section">
      <h2>{esc(label("rating", lang))}</h2>
      <div class="rating-card">
        <div class="rating-hero">
          <div class="rating-score">
            <span class="big">{overall_txt}</span>
            <span class="scale">/ {scale_max:.1f} {esc(scale)}</span>
          </div>
          <div class="rating-level">
            <div class="time">{esc(label("rating_overall", lang))}</div>
            <strong>{esc(level)}</strong>
            <p>{esc(summary)}</p>
          </div>
        </div>
        <div class="rating-cats">
          <div class="time">{esc(label("rating_categories", lang))}</div>
          {''.join(cats)}
        </div>
      </div>
    </section>
    """


def render_body(data: dict, lang: str, analysis_dir: Path, asset_dir: Path, today: str) -> str:
    cover = rel_asset(data.get("cover_frame"), analysis_dir, asset_dir)
    video = data.get("video") or {}
    summaries = tr_list(data.get("coach_summary"), lang)
    next_practice = tr_list(data.get("next_practice"), lang)
    summary_html = "".join(f"<li>{esc(s)}</li>" for s in summaries)
    practice_html = "".join(f"<li>{esc(s)}</li>" for s in next_practice)
    title = tr(data.get("title"), lang) or label("report_title_default", lang)

    return f"""
    <section class="hero">
      {image_tag(cover, title)}
      <div class="hero-text">
        <div class="kicker">{esc(label("brand", lang))} · {esc(today)}</div>
        <h1>{esc(title)}</h1>
        <p class="one">{esc(tr(data.get("one_liner"), lang))}</p>
      </div>
    </section>

    <section class="meta">
      <div><b>{esc(label("focus", lang))}</b>{esc(tr(data.get("main_focus"), lang))}</div>
      <div><b>{esc(label("scene", lang))}</b>{esc(tr(video.get("scene"), lang))}</div>
      <div><b>{esc(label("confidence", lang))}</b>{esc(confidence_label(data.get("confidence"), lang))}</div>
    </section>

    <section class="section">
      <h2>{esc(label("coach_summary", lang))}</h2>
      <div class="card"><ul>{summary_html}</ul></div>
    </section>

    {render_capture_quality(data.get("capture_quality") or [], lang, analysis_dir, asset_dir)}
    {render_pose_analysis(data.get("pose_analysis") or [], lang, analysis_dir, asset_dir)}
    {render_ball_contact(data.get("ball_contact") or {}, lang, analysis_dir, asset_dir)}
    {render_problem_tracker(data.get("problem_tracker") or [], lang)}
    {render_phase_review(data.get("phase_review") or data.get("phase_reviews") or [], lang, analysis_dir, asset_dir)}

    <section class="section">
      <h2>{esc(label("highlights", lang))}</h2>
      {render_cards(data.get("highlights") or [], "highlight", lang, analysis_dir, asset_dir)}
    </section>

    <section class="section">
      <h2>{esc(label("issues", lang))}</h2>
      {render_cards(data.get("issues") or [], "issue", lang, analysis_dir, asset_dir)}
    </section>

    {render_training_prescription(data.get("training_prescription") or [], lang)}

    <section class="section">
      <h2>{esc(label("next_practice", lang))}</h2>
      <div class="practice"><ol>{practice_html}</ol></div>
      <p class="caption">{esc(tr(data.get("social_caption"), lang))}</p>
    </section>

    {render_rating(data.get("rating") or {}, lang)}
    """


CSS = """
    * { box-sizing: border-box; }
    body {
      margin: 0;
      background: #f4f1e8;
      color: #14211b;
      font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", Arial, sans-serif;
    }
    .lang-view { display: none; }
    body[data-lang="zh"] .lang-view[data-lang="zh"] { display: block; }
    body[data-lang="en"] .lang-view[data-lang="en"] { display: block; }
    .lang-toggle {
      position: fixed; top: 14px; right: 14px; z-index: 50;
      border: 0; border-radius: 999px; padding: 10px 16px;
      background: #08784f; color: #fff; font-weight: 800; font-size: 15px;
      cursor: pointer; box-shadow: 0 8px 22px rgba(8,120,79,.35);
    }
    .page { width: min(100%, 860px); margin: 0 auto; padding: 28px 18px 42px; }
    .hero {
      position: relative; overflow: hidden; border-radius: 28px; min-height: 540px;
      background: #dfe6dc; box-shadow: 0 24px 70px rgba(20, 33, 27, .13);
    }
    .hero img { width: 100%; height: 620px; object-fit: cover; display: block; filter: brightness(1.05) contrast(.96) saturate(1.04); }
    .hero::after { content: ""; position: absolute; inset: 0; background: linear-gradient(180deg, rgba(10,20,15,0) 42%, rgba(10,20,15,.72) 100%); }
    .hero-text { position: absolute; left: 28px; right: 28px; bottom: 28px; z-index: 2; color: white; }
    .kicker { display: inline-flex; align-items: center; gap: 8px; padding: 8px 13px; border-radius: 999px; background: rgba(255,255,255,.9); color: #08784f; font-size: 14px; font-weight: 800; margin-bottom: 14px; }
    h1 { margin: 0; font-size: clamp(34px, 8vw, 66px); line-height: .98; }
    .one { margin: 14px 0 0; font-size: clamp(20px, 4vw, 30px); line-height: 1.25; font-weight: 700; }
    .meta { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin: 16px 0 24px; }
    .meta div, .card, .moment, .practice { background: rgba(255,255,255,.88); border: 1px solid rgba(20,33,27,.08); box-shadow: 0 16px 42px rgba(20,33,27,.08); }
    .meta div { border-radius: 18px; padding: 15px 16px; font-size: 15px; line-height: 1.25; }
    .meta b { display: block; color: #08784f; margin-bottom: 5px; font-size: 13px; }
    .section { margin-top: 22px; }
    h2 { margin: 0 0 12px; font-size: 28px; line-height: 1.1; }
    .card { border-radius: 24px; padding: 22px; }
    .card li, .practice li { margin: 0 0 10px; font-size: 19px; line-height: 1.45; }
    .moment { overflow: hidden; border-radius: 24px; margin-bottom: 14px; display: grid; grid-template-columns: 44% 1fr; }
    .phase-grid { display: grid; gap: 14px; }
    .phase-card { overflow: hidden; border-radius: 24px; background: rgba(255,255,255,.88); border: 1px solid rgba(20,33,27,.08); box-shadow: 0 16px 42px rgba(20,33,27,.08); }
    .phase-media { background: #dfe6dc; }
    .phase-media video, .phase-media img { display: block; width: 100%; max-height: 520px; object-fit: cover; }
    .phase-body { padding: 18px 20px 20px; }
    .phase-body p { margin: 0 0 9px; font-size: 17px; line-height: 1.36; }
    .phase-body p b { display: inline-block; min-width: 46px; color: #08784f; margin-right: 6px; }
    .moment-img { min-height: 250px; background: #dfe6dc; }
    .moment-img img { width: 100%; height: 100%; min-height: 250px; object-fit: cover; display: block; }
    .placeholder { height: 100%; min-height: 250px; display: grid; place-items: center; color: #7a867d; font-size: 14px; }
    .moment-body { padding: 20px; }
    .time { color: #08784f; font-size: 13px; font-weight: 800; margin-bottom: 6px; }
    h3 { margin: 0 0 10px; font-size: 24px; line-height: 1.1; }
    .moment p { margin: 0 0 10px; font-size: 17px; line-height: 1.36; }
    .moment p b { display: inline-block; min-width: 72px; color: #08784f; margin-right: 6px; }
    .practice { border-radius: 24px; padding: 20px 22px; }
    .caption { margin: 18px 0 0; color: #66736b; font-size: 16px; line-height: 1.4; }
    .quality-grid, .tracker-grid, .drill-grid { display: grid; gap: 14px; }
    .quality-card, .pose-card, .tracker-card, .drill-card, .contact-card { background: rgba(255,255,255,.88); border: 1px solid rgba(20,33,27,.08); box-shadow: 0 16px 42px rgba(20,33,27,.08); border-radius: 24px; overflow: hidden; }
    .quality-media { display: grid; grid-template-columns: 1fr 1fr; gap: 1px; background: rgba(20,33,27,.1); }
    .quality-media div { position: relative; background: #dfe6dc; min-height: 260px; }
    .quality-media img { width: 100%; height: 100%; min-height: 260px; object-fit: cover; display: block; }
    .quality-media span { position: absolute; left: 10px; bottom: 10px; padding: 5px 9px; border-radius: 999px; background: rgba(255,255,255,.9); color: #08784f; font-size: 12px; font-weight: 800; }
    .quality-body, .tracker-card, .drill-card { padding: 18px 20px 20px; }
    .pose-grid { display: grid; gap: 14px; }
    .pose-media { background: #dfe6dc; }
    .pose-media img { width: 100%; display: block; object-fit: cover; max-height: 680px; }
    .pose-media.wide img { max-height: none; }
    .pose-body { padding: 18px 20px 20px; }
    .pose-body p { margin: 0 0 12px; font-size: 17px; line-height: 1.42; }
    .pose-lists { display: grid; gap: 12px; margin-top: 14px; }
    .pose-lists h4 { margin: 0 0 7px; font-size: 17px; color: #08784f; }
    .pose-lists ul { margin: 0; padding-left: 20px; color: #415046; font-size: 16px; line-height: 1.4; }
    .pose-lists li { margin-bottom: 6px; }
    .quality-body p, .tracker-card p, .drill-card p, .contact-body p { margin: 0 0 12px; font-size: 17px; line-height: 1.42; }
    .metrics { list-style: none; padding: 0; margin: 0; display: grid; gap: 8px; }
    .metrics li { display: flex; justify-content: space-between; gap: 10px; align-items: center; padding: 10px 12px; border-radius: 14px; background: #f4f1e8; font-size: 15px; }
    .score { flex: 0 0 auto; border-radius: 999px; padding: 4px 9px; background: #e4eee5; color: #08784f; font-weight: 800; font-size: 13px; }
    .score.warn { background: #fff0c7; color: #8b5a00; }
    .score.bad { background: #ffe1df; color: #a33125; }
    .contact-card { display: grid; grid-template-columns: 42% 1fr; }
    .contact-heat { background: #f7f6f1; display: grid; place-items: center; padding: 10px; }
    .contact-heat img { width: 100%; max-width: 320px; display: block; }
    .contact-body { padding: 18px 20px 20px; }
    .spin-box { display: grid; gap: 4px; background: #edf5ee; border-left: 4px solid #08784f; border-radius: 12px; padding: 11px 12px; margin: 4px 0 6px; }
    .spin-box b { color: #08784f; font-size: 14px; }
    .contact-frames { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin-top: 12px; }
    .contact-frame { background: #dfe6dc; border-radius: 14px; overflow: hidden; aspect-ratio: 9/16; }
    .contact-frame img { width: 100%; height: 100%; object-fit: cover; display: block; }
    .tracker-top { display: grid; gap: 6px; margin-bottom: 10px; }
    .tracker-top span { width: fit-content; border-radius: 999px; padding: 5px 10px; background: #e4eee5; color: #08784f; font-size: 13px; font-weight: 800; }
    .tracker-top strong { font-size: 23px; line-height: 1.1; }
    .tracker-card ul { margin: 0 0 12px; padding-left: 20px; color: #415046; font-size: 16px; line-height: 1.38; }
    .tracker-card li { margin-bottom: 6px; }
    .tracker-cue { border-left: 4px solid #08784f; background: #edf5ee; color: #14211b; padding: 11px 12px; border-radius: 12px; font-weight: 800; line-height: 1.35; }
    .tracker-card.watch .tracker-top span { background: #fff0c7; color: #8b5a00; }
    .tracker-card.fix .tracker-top span { background: #ffe1df; color: #a33125; }
    .tracker-card.good .tracker-top span { background: #e4eee5; color: #08784f; }
    .drill-card ol { margin: 0 0 12px; padding-left: 22px; font-size: 17px; line-height: 1.42; }
    .drill-card li { margin-bottom: 8px; }
    .rating-section .rating-card { background: linear-gradient(135deg, #0c3b2a, #08784f); color: #fff; border-radius: 28px; padding: 24px; box-shadow: 0 22px 60px rgba(8,120,79,.28); }
    .rating-hero { display: flex; gap: 20px; align-items: center; flex-wrap: wrap; }
    .rating-score { display: flex; align-items: baseline; gap: 8px; }
    .rating-score .big { font-size: 68px; font-weight: 900; line-height: 1; }
    .rating-score .scale { font-size: 18px; opacity: .85; font-weight: 700; }
    .rating-level .time { color: #b8f0d5; }
    .rating-level strong { font-size: 26px; display: block; margin: 2px 0 6px; }
    .rating-level p { margin: 0; font-size: 16px; line-height: 1.4; opacity: .92; max-width: 520px; }
    .rating-cats { margin-top: 20px; display: grid; gap: 12px; }
    .rating-cats .time { color: #b8f0d5; }
    .rating-row-top { display: flex; justify-content: space-between; font-size: 16px; font-weight: 700; margin-bottom: 5px; }
    .rating-bar { height: 10px; border-radius: 999px; background: rgba(255,255,255,.22); overflow: hidden; }
    .rating-bar i { display: block; height: 100%; border-radius: 999px; background: #f7c948; }
    .rating-note { margin: 5px 0 0; font-size: 14px; opacity: .85; line-height: 1.35; }
    @media (max-width: 620px) {
      .page { padding: 14px 12px 32px; }
      .hero { border-radius: 22px; min-height: 430px; }
      .hero img { height: 500px; }
      .meta { grid-template-columns: 1fr; }
      .moment { grid-template-columns: 1fr; }
      .moment-img, .moment-img img { min-height: 280px; }
      .contact-card { grid-template-columns: 1fr; }
      .contact-frames { grid-template-columns: repeat(2, 1fr); }
    }
"""


TOGGLE_JS = """
    (function () {
      var body = document.body;
      var btn = document.getElementById('langToggle');
      function setLang(l) {
        body.setAttribute('data-lang', l);
        if (btn) btn.textContent = (l === 'zh') ? 'EN' : '中文';
        try { localStorage.setItem('tennis-report-lang', l); } catch (e) {}
      }
      if (btn) {
        btn.addEventListener('click', function () {
          setLang(body.getAttribute('data-lang') === 'zh' ? 'en' : 'zh');
        });
      }
      var saved = 'zh';
      try { saved = localStorage.getItem('tennis-report-lang') || 'zh'; } catch (e) {}
      setLang(saved);
    })();
"""


def build_document(data: dict, analysis_dir: Path, asset_dir: Path, today: str,
                   langs: list[str], default_lang: str) -> str:
    title_zh = tr(data.get("title"), "zh") or label("report_title_default", "zh")
    bodies = []
    for lang in langs:
        bodies.append(
            f'<div class="lang-view" data-lang="{lang}"><main class="page">'
            f'{render_body(data, lang, analysis_dir, asset_dir, today)}'
            f'</main></div>'
        )
    toggle = ""
    script = ""
    if len(langs) > 1:
        toggle = '<button class="lang-toggle" id="langToggle">EN</button>'
        script = f"<script>{TOGGLE_JS}</script>"
    return f"""<!doctype html>
<html lang="{default_lang}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title_zh)}</title>
  <style>{CSS}</style>
</head>
<body data-lang="{default_lang}">
  {toggle}
  {''.join(bodies)}
  {script}
</body>
</html>"""


def render_actions_bar(data: dict, today: str, export_info: dict) -> str:
    """A floating export/share toolbar (PNG / PDF / Share / Highlight reel).

    Rendered once per language view so the labels + share caption follow the
    active language automatically.
    """
    bars = []
    reel = export_info.get("reel")
    for lang in LANGS:
        caption = tr(data.get("social_caption"), lang) or tr(data.get("one_liner"), lang) or label("share_text", lang)
        title = tr(data.get("title"), lang) or label("report_title_default", lang)
        reel_btn = ""
        if reel:
            reel_btn = (
                f'<a class="act reel" href="{esc(reel)}" download>'
                f'<span class="act-ic">🎬</span>{esc(label("highlight_reel", lang))}</a>'
            )
        bars.append(
            f'<div class="lang-view" data-lang="{lang}">'
            f'<div class="actions-bar" data-today="{esc(today)}" data-lang="{lang}" '
            f'data-title="{esc(title)}" data-caption="{esc(caption)}">'
            f'<a class="act png" data-kind="png" href="tennis-report-{lang}-{esc(today)}.png" download>'
            f'<span class="act-ic">🖼️</span>{esc(label("export_png", lang))}</a>'
            f'<a class="act pdf" data-kind="pdf" href="tennis-report-{lang}-{esc(today)}.pdf" download>'
            f'<span class="act-ic">📄</span>{esc(label("export_pdf", lang))}</a>'
            f'<button class="act share" data-kind="share" type="button">'
            f'<span class="act-ic">🔗</span>{esc(label("share", lang))}</button>'
            f'{reel_btn}'
            f'</div></div>'
        )
    return f'<div class="actions-wrap">{"".join(bars)}</div>'


def build_document_full(data: dict, analysis_dir: Path, asset_dir: Path, today: str,
                        default_lang: str, export_info: dict) -> str:
    """The shipped bilingual report: lang toggle + export/share toolbar + toast."""
    title_zh = tr(data.get("title"), "zh") or label("report_title_default", "zh")
    bodies = "".join(
        f'<div class="lang-view" data-lang="{lang}"><main class="page">'
        f'{render_body(data, lang, analysis_dir, asset_dir, today)}'
        f'</main></div>'
        for lang in LANGS
    )
    actions = render_actions_bar(data, today, export_info)
    copied = "".join(
        f'<span class="lang-view" data-lang="{lang}">{esc(label("link_copied", lang))}</span>'
        for lang in LANGS
    )
    return f"""<!doctype html>
<html lang="{default_lang}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title_zh)}</title>
  <style>{CSS}{ACTIONS_CSS}</style>
</head>
<body data-lang="{default_lang}">
  <button class="lang-toggle" id="langToggle">EN</button>
  {actions}
  {bodies}
  <div class="toast" id="toast">{copied}</div>
  <script>{TOGGLE_JS}</script>
  <script>{ACTIONS_JS}</script>
</body>
</html>"""


ACTIONS_CSS = """
    .actions-wrap { position: fixed; top: 14px; left: 14px; z-index: 50; }
    .actions-bar { display: flex; gap: 8px; flex-wrap: wrap; }
    .act {
      display: inline-flex; align-items: center; gap: 6px;
      border: 1px solid rgba(8,120,79,.18); background: rgba(255,255,255,.92);
      color: #08784f; font-weight: 800; font-size: 13px; text-decoration: none;
      border-radius: 999px; padding: 9px 13px; cursor: pointer;
      box-shadow: 0 6px 18px rgba(20,33,27,.12); backdrop-filter: blur(8px);
      font-family: inherit;
    }
    .act:hover { background: #08784f; color: #fff; border-color: #08784f; }
    .act .act-ic { font-size: 15px; }
    .act.share { border-color: rgba(217,130,91,.4); color: #b5502a; }
    .act.share:hover { background: #d9825b; color: #fff; border-color: #d9825b; }
    .act.reel { border-color: rgba(231,181,74,.5); color: #97701a; }
    .act.reel:hover { background: #e7b54a; color: #14211b; border-color: #e7b54a; }
    .toast {
      position: fixed; left: 50%; bottom: 28px; transform: translateX(-50%) translateY(20px);
      background: #14211b; color: #fff; padding: 11px 18px; border-radius: 999px;
      font-weight: 700; font-size: 14px; opacity: 0; pointer-events: none;
      transition: opacity .25s ease, transform .25s ease; z-index: 60;
      box-shadow: 0 12px 30px rgba(0,0,0,.25);
    }
    .toast.show { opacity: 1; transform: translateX(-50%) translateY(0); }
    @media print { .actions-wrap, .lang-toggle, .toast { display: none !important; } }
    @media (max-width: 620px) {
      .actions-wrap { top: auto; bottom: 12px; left: 12px; right: 12px; }
      .actions-bar { justify-content: center; }
      .lang-toggle { top: 12px; }
    }
"""

ACTIONS_JS = """
    (function () {
      var body = document.body;
      function activeBar() {
        var lang = body.getAttribute('data-lang') || 'zh';
        return document.querySelector('.actions-bar[data-lang="' + lang + '"]');
      }
      function toast() {
        var t = document.getElementById('toast');
        if (!t) return;
        t.classList.add('show');
        setTimeout(function () { t.classList.remove('show'); }, 1800);
      }
      document.querySelectorAll('.act.pdf').forEach(function (a) {
        a.addEventListener('click', function (e) {
          // If the pre-rendered PDF isn't reachable (e.g. opened as a bare file),
          // fall back to the browser's print-to-PDF.
          fetch(a.getAttribute('href'), { method: 'HEAD' }).then(function (r) {
            if (!r.ok) { e.preventDefault(); window.print(); }
          }).catch(function () { e.preventDefault(); window.print(); });
        });
      });
      document.querySelectorAll('.act.share').forEach(function (btn) {
        btn.addEventListener('click', function () {
          var bar = activeBar();
          var title = bar ? bar.getAttribute('data-title') : document.title;
          var caption = bar ? bar.getAttribute('data-caption') : '';
          var url = location.href;
          var text = caption + '\\n\\n' + url;
          if (navigator.share) {
            navigator.share({ title: title, text: caption, url: url }).catch(function () {});
          } else if (navigator.clipboard) {
            navigator.clipboard.writeText(text).then(toast).catch(function () {});
          } else {
            window.prompt('Copy this to share:', text);
          }
        });
      });
    })();
"""


def export_with_playwright(data: dict, analysis_dir: Path, asset_dir: Path, today: str,
                           outdir: Path, do_pdf: bool, do_png: bool) -> list[str]:
    exported: list[str] = []
    if not (do_pdf or do_png):
        return exported
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Playwright is not installed; skipped PDF/PNG export.", file=sys.stderr)
        return exported

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for lang in LANGS:
            single = build_document(data, analysis_dir, asset_dir, today, [lang], lang)
            tmp = outdir / f".render-{lang}.html"
            tmp.write_text(single, encoding="utf-8")
            if do_pdf:
                page = browser.new_page(viewport={"width": 860, "height": 1200}, device_scale_factor=1)
                page.goto(tmp.as_uri(), wait_until="networkidle")
                pdf_path = outdir / f"tennis-report-{lang}-{today}.pdf"
                page.pdf(path=str(pdf_path), format="A4", print_background=True,
                         margin={"top": "0", "right": "0", "bottom": "0", "left": "0"})
                page.close()
                exported.append(str(pdf_path))
            if do_png:
                page = browser.new_page(viewport={"width": 430, "height": 932}, device_scale_factor=2)
                page.goto(tmp.as_uri(), wait_until="networkidle")
                png_path = outdir / f"tennis-report-{lang}-{today}.png"
                page.screenshot(path=str(png_path), full_page=True)
                page.close()
                exported.append(str(png_path))
            tmp.unlink(missing_ok=True)
        browser.close()
    return exported


def main() -> int:
    parser = argparse.ArgumentParser(description="Render bilingual tennis coaching report from analysis.json.")
    parser.add_argument("analysis_json", type=Path)
    parser.add_argument("--outdir", type=Path, required=True)
    parser.add_argument("--pdf", action="store_true")
    parser.add_argument("--png", action="store_true")
    parser.add_argument("--default-lang", choices=list(LANGS), default=DEFAULT_LANG)
    parser.add_argument("--history-dir", type=Path, default=None,
                        help="If set, append this rating to history.json there and rebuild progression.html.")
    parser.add_argument("--no-reel", action="store_true",
                        help="Skip compiling the one-click highlight reel video.")
    args = parser.parse_args()

    analysis_path = args.analysis_json.expanduser().resolve()
    if not analysis_path.exists():
        raise SystemExit(f"analysis.json not found: {analysis_path}")
    outdir = args.outdir.expanduser().resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    analysis_dir = analysis_path.parent
    asset_dir = outdir / "assets"

    data = json.loads(analysis_path.read_text(encoding="utf-8"))
    today = data.get("date") or date.today().isoformat()

    # One-click highlight reel: compile all highlight/phase clips into one video
    # so the report can offer a single shareable download.
    reel_rel = None
    if not args.no_reel:
        try:
            import compile_highlights
            reel_out = outdir / "highlight-reel.mp4"
            result = compile_highlights.build_reel(
                analysis_path, reel_out, 720, 1280, None, [],
            )
            if result.get("reel"):
                reel_rel = "highlight-reel.mp4"
        except Exception as exc:  # pragma: no cover
            print(f"Highlight reel skipped: {exc}", file=sys.stderr)

    export_info = {"today": today, "reel": reel_rel,
                   "has_pdf": bool(args.pdf), "has_png": bool(args.png)}

    doc = build_document_full(data, analysis_dir, asset_dir, today, args.default_lang, export_info)
    index_path = outdir / "index.html"
    index_path.write_text(doc, encoding="utf-8")
    dated_path = outdir / f"tennis-report-{today}.html"
    dated_path.write_text(doc, encoding="utf-8")

    exported = export_with_playwright(data, analysis_dir, asset_dir, today, outdir, args.pdf, args.png)

    history_result = None
    if args.history_dir is not None:
        try:
            import update_history
            history_result = update_history.record_and_render(
                data, analysis_path, outdir, args.history_dir.expanduser().resolve(), today,
            )
        except Exception as exc:  # pragma: no cover
            print(f"History update skipped: {exc}", file=sys.stderr)

    print(json.dumps({
        "html": str(index_path),
        "dated_html": str(dated_path),
        "exported": exported,
        "highlight_reel": str(outdir / "highlight-reel.mp4") if reel_rel else None,
        "history": history_result,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
