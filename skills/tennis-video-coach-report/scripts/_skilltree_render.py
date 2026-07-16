#!/usr/bin/env python3
"""Render the gamified tennis skill tree: an SVG tech-tree map + detail cards.

Consumes the `skilltree` summary produced by ``_skilltree.compute_timeline`` and
per-session ``new_unlocks``. Produces bilingual HTML with:
- a branching SVG skill-tree map (one lane per category, nodes by progression),
- a celebration banner for the latest session's new unlocks,
- a "next up" list,
- detail cards for every milestone with an illustrative diagram, an EXP bar
  (reps auto-counted from the videos), and how-it-helps copy.
"""

from __future__ import annotations

import math

from _i18n import tr, label
import _skilltree as st
import _diagrams as dg


def esc(v: object) -> str:
    import html
    return html.escape("" if v is None else str(v))


# Why each skill family matters — the "how it helps you learn/master" copy.
CATEGORY_WHY: dict[str, dict] = {
    "fundamentals": {"zh": "打好地基:握拍、甜区手感和稳定触球,是一切进阶的前提。",
                     "en": "The base layer: grip, sweet-spot feel and clean contact make every advanced skill possible."},
    "forehand": {"zh": "正手是最常用的进攻武器,身前击球点决定了力量与稳定。",
                 "en": "The forehand is your most-used weapon; a contact point out front unlocks power and control."},
    "backhand": {"zh": "可靠的反手让你不再被压制,能攻能守。",
                 "en": "A reliable backhand means you're no longer exposed — you can attack and defend."},
    "serve": {"zh": "发球是唯一完全由你掌控的一拍,是免费的得分机会。",
              "en": "The serve is the one shot fully in your control — free points when you own it."},
    "net": {"zh": "网前截击缩短回合,给对手施压,快速终结分数。",
            "en": "Net volleys shorten rallies, apply pressure, and finish points fast."},
    "movement": {"zh": "步伐决定你能否准时到位——好脚步让每一拍都更轻松。",
                 "en": "Footwork decides whether you arrive on time; good movement makes every shot easier."},
    "spin": {"zh": "上旋带来安全的弧线和下坠,切削制造节奏变化——旋转让球更听话。",
             "en": "Topspin gives a safe, dipping arc; slice changes rhythm — spin makes the ball obey you."},
    "consistency": {"zh": "稳定性是比赛的货币:少失误、多来回,自然赢下更多分。",
                    "en": "Consistency is the currency of matches: fewer errors, longer rallies, more points won."},
    "match": {"zh": "把单项技术串成战术,主动组织并赢下关键分。",
              "en": "Weave individual shots into tactics — construct points and win the big ones."},
}

STATE_LABEL = {
    "unlocked": {"zh": "已解锁", "en": "Unlocked"},
    "progress": {"zh": "练习中", "en": "In progress"},
    "locked": {"zh": "未解锁", "en": "Locked"},
}

REPS_WORD = {"zh": "次练习", "en": "reps"}


def _node_state(mid: str, unlocked: set[str], exp: dict) -> str:
    if mid in unlocked:
        return "unlocked"
    if (exp.get(mid, {}).get("current") or 0) > 0:
        return "progress"
    return "locked"


def _arc_path(cx: float, cy: float, r: float, pct: float) -> str:
    """A progress arc from the top, clockwise, covering pct% of the circle."""
    pct = max(0.0, min(100.0, pct))
    if pct <= 0:
        return ""
    ang = math.radians(360 * pct / 100.0)
    x = cx + r * math.sin(ang)
    y = cy - r * math.cos(ang)
    large = 1 if pct > 50 else 0
    return f'M {cx:.1f} {cy - r:.1f} A {r:.1f} {r:.1f} 0 {large} 1 {x:.1f} {y:.1f}'


def render_tree_svg(history: dict, lang: str) -> str:
    summary = history.get("skilltree") or {}
    unlocked = set(summary.get("unlocked") or [])
    ms_exp = summary.get("milestone_exp") or {}

    groups = st.grouped_by_category()
    lane_h = 92
    top = 26
    left = 150
    step = 122
    node_r = 22
    max_nodes = max((len(g["items"]) for g in groups), default=1)
    width = left + max_nodes * step + 24
    height = top + len(groups) * lane_h + 16

    parts = [f'<svg viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg" class="tree-svg" role="img">']
    # faint tier gridlines + labels
    for t in range(1, max_nodes + 1):
        x = left + (t - 0.5) * step
        parts.append(f'<line x1="{x:.0f}" y1="{top-8}" x2="{x:.0f}" y2="{height-8}" stroke="rgba(22,36,29,.06)" stroke-width="1"/>')

    for row, group in enumerate(groups):
        cy = top + row * lane_h + lane_h / 2
        meta = group["meta"]
        cat_label = esc(tr(meta["label"], lang))
        parts.append(f'<text x="14" y="{cy-4:.0f}" font-size="20">{meta["icon"]}</text>')
        parts.append(f'<text x="42" y="{cy-2:.0f}" font-size="14" font-weight="700" fill="#16241d" font-family="Sora,system-ui,Arial">{cat_label}</text>')
        parts.append(f'<text x="42" y="{cy+15:.0f}" font-size="11" fill="#5f6b62" font-family="Inter,system-ui,Arial">{esc(st.CATEGORIES[group["category"]]["label"]["en"] if lang=="zh" else "")}</text>')

        prev = None
        for i, m in enumerate(group["items"]):
            nx = left + (i + 0.5) * step
            state = _node_state(m["id"], unlocked, ms_exp)
            # connector
            if prev is not None:
                col = "#1f8a63" if (prev[1] == "unlocked" and state == "unlocked") else "rgba(22,36,29,.18)"
                dash = "" if col.startswith("#") else ' stroke-dasharray="5 5"'
                parts.append(f'<line x1="{prev[0]+node_r:.0f}" y1="{cy:.0f}" x2="{nx-node_r:.0f}" y2="{cy:.0f}" stroke="{col}" stroke-width="3"{dash}/>')
            # node
            if state == "unlocked":
                parts.append(f'<a href="#ms-{m["id"]}"><circle cx="{nx:.0f}" cy="{cy:.0f}" r="{node_r}" fill="#1f8a63" stroke="#0d5f43" stroke-width="2"/>'
                             f'<text x="{nx:.0f}" y="{cy+6:.0f}" text-anchor="middle" font-size="18" fill="#fff">✓</text></a>')
            elif state == "progress":
                pct = ms_exp.get(m["id"], {}).get("pct", 0)
                arc = _arc_path(nx, cy, node_r, pct)
                parts.append(f'<a href="#ms-{m["id"]}"><circle cx="{nx:.0f}" cy="{cy:.0f}" r="{node_r}" fill="#fffdf8" stroke="rgba(22,36,29,.18)" stroke-width="3"/>')
                if arc:
                    parts.append(f'<path d="{arc}" fill="none" stroke="#e7b54a" stroke-width="3.4" stroke-linecap="round"/>')
                parts.append(f'<text x="{nx:.0f}" y="{cy+5:.0f}" text-anchor="middle" font-size="12" font-weight="700" fill="#97701a" font-family="Inter,system-ui,Arial">{pct:.0f}%</text></a>')
            else:
                parts.append(f'<a href="#ms-{m["id"]}"><circle cx="{nx:.0f}" cy="{cy:.0f}" r="{node_r}" fill="#ece4d6" stroke="rgba(22,36,29,.14)" stroke-width="2"/>'
                             f'<text x="{nx:.0f}" y="{cy+6:.0f}" text-anchor="middle" font-size="15" fill="#9aa199">🔒</text></a>')
            # short label under node
            short = esc(tr(m["label"], lang))
            parts.append(f'<text x="{nx:.0f}" y="{cy+node_r+16:.0f}" text-anchor="middle" font-size="10.5" fill="#3a463e" font-family="Inter,system-ui,Arial">{short}</text>')
            prev = (nx, state)

    parts.append('</svg>')
    return "".join(parts)


def _milestone_card(m: dict, unlocked: set[str], ms_exp: dict, unlock_date: dict, lang: str) -> str:
    state = _node_state(m["id"], unlocked, ms_exp)
    exp = ms_exp.get(m["id"], {})
    cur, target, pct = exp.get("current", 0), exp.get("target", 0), exp.get("pct", 0)
    diagram = dg.for_milestone(m)
    icon = st.CATEGORIES[m["category"]]["icon"]
    tier_txt = f'{esc(label("tier", lang))} {m["tier"]}'
    reps = f'{cur:,} / {target:,} {esc(tr(REPS_WORD, lang))}'
    if state == "unlocked":
        badge = f'<span class="ms-state on">✓ {esc(tr(STATE_LABEL["unlocked"], lang))}</span>'
        date_txt = unlock_date.get(m["id"], "")
        if date_txt:
            badge += f'<span class="ms-date">{esc(label("unlocked_on", lang))} {esc(date_txt)}</span>'
    elif state == "progress":
        badge = f'<span class="ms-state prog">◐ {esc(tr(STATE_LABEL["progress"], lang))} · {pct:.0f}%</span>'
    else:
        badge = f'<span class="ms-state off">🔒 {esc(tr(STATE_LABEL["locked"], lang))}</span>'
    return f"""
      <article class="ms-card {state}" id="ms-{esc(m['id'])}">
        <div class="ms-diagram">{diagram}</div>
        <div class="ms-body">
          <div class="ms-top"><span class="ms-ic">{icon}</span><span class="ms-tier">{tier_txt}</span></div>
          <h4>{esc(tr(m["label"], lang))}</h4>
          <p>{esc(tr(m["desc"], lang))}</p>
          <div class="ms-badges">{badge}</div>
          <div class="exp"><div class="exp-bar"><i style="width:{min(100.0, pct):.1f}%"></i></div>
            <span class="exp-txt">⚡ {reps}</span></div>
        </div>
      </article>
    """


def render_section(history: dict, lang: str) -> str:
    summary = history.get("skilltree") or {}
    unlocked = set(summary.get("unlocked") or [])
    ms_exp = summary.get("milestone_exp") or {}
    unlock_date = summary.get("unlock_date") or {}
    total = summary.get("total") or len(st.MILESTONES)
    total_exp = summary.get("total_exp") or 0
    entries = sorted(history.get("entries", []),
                     key=lambda e: (str(e.get("date") or ""), str(e.get("run_folder") or "")))

    # celebration banner for latest session
    banner = ""
    if entries:
        newly = entries[-1].get("new_unlocks") or []
        if newly:
            chips = "".join(
                f'<span class="pop-badge">{st.CATEGORIES[st.milestone_by_id(x)["category"]]["icon"]} '
                f'{esc(tr(st.milestone_by_id(x)["label"], lang))}</span>'
                for x in newly if st.milestone_by_id(x)
            )
            banner = f'<div class="unlock-banner"><div class="ub-title">🎉 {esc(label("newly_unlocked", lang))}</div><div class="pop-row">{chips}</div></div>'

    # next up: nearest locked milestones by EXP progress then tier
    locked = [m for m in st.MILESTONES if m["id"] not in unlocked]
    locked.sort(key=lambda m: (-(ms_exp.get(m["id"], {}).get("pct", 0)), m["tier"]))
    next_items = "".join(
        f'<li><span class="tier-dot t{m["tier"]}"></span>{st.CATEGORIES[m["category"]]["icon"]} '
        f'<b>{esc(tr(m["label"], lang))}</b> — {esc(tr(m["desc"], lang))} '
        f'<span class="nx-exp">⚡ {ms_exp.get(m["id"], {}).get("pct", 0):.0f}%</span></li>'
        for m in locked[:3]
    )
    next_block = f'<div class="next-up"><div class="nu-h">🎯 {esc(label("next_up", lang))}</div><ul>{next_items}</ul></div>' if next_items else ""

    # detail cards grouped by category
    cat_blocks = []
    for group in st.grouped_by_category():
        cat_id = group["category"]
        meta = group["meta"]
        cat_exp = (summary.get("category_exp") or {}).get(cat_id, 0)
        cards = "".join(_milestone_card(m, unlocked, ms_exp, unlock_date, lang) for m in group["items"])
        cat_blocks.append(f"""
          <div class="cat-block">
            <div class="cat-head">
              <span class="cat-ic">{meta["icon"]}</span>
              <div>
                <h3>{esc(tr(meta["label"], lang))}</h3>
                <p class="cat-why">{esc(tr(CATEGORY_WHY.get(cat_id, {}), lang))}</p>
              </div>
              <span class="cat-exp">⚡ {cat_exp:,}</span>
            </div>
            <div class="ms-grid">{cards}</div>
          </div>
        """)

    pct_all = (len(unlocked) / total * 100.0) if total else 0
    return f"""
    <section class="section" id="tree">
      <div class="eyebrow">{esc(label("skill_tree", lang))}</div>
      <h2>🌳 {esc(label("skill_tree", lang))}</h2>
      <p class="lead">{esc(label("skill_tree_desc", lang))}</p>
      <div class="tree-stats">
        <div class="ts-chip"><b>{len(unlocked)}</b><span>/ {total} {esc(label("unlocked_badges", lang))}</span></div>
        <div class="ts-chip"><b>⚡ {total_exp:,}</b><span>{esc(tr(REPS_WORD, lang))}</span></div>
        <div class="ts-progress"><div class="ts-progress-bar"><i style="width:{pct_all:.0f}%"></i></div></div>
      </div>
      {banner}
      {next_block}
      <div class="tree-wrap card">{render_tree_svg(history, lang)}</div>
      <div class="tree-legend">
        <span><i class="lg on"></i>{esc(tr(STATE_LABEL["unlocked"], lang))}</span>
        <span><i class="lg prog"></i>{esc(tr(STATE_LABEL["progress"], lang))}</span>
        <span><i class="lg off"></i>{esc(tr(STATE_LABEL["locked"], lang))}</span>
      </div>
      <div class="cat-blocks">{''.join(cat_blocks)}</div>
    </section>
    """


SKILLTREE_CSS = """
.tree-stats { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; margin: 14px 0 4px; }
.ts-chip { display: flex; align-items: baseline; gap: 6px; background: var(--surface); border: 1px solid var(--line);
  border-radius: 999px; padding: 8px 14px; box-shadow: var(--shadow-sm); }
.ts-chip b { font-family: var(--display); font-size: 20px; color: var(--green-deep); }
.ts-chip span { color: var(--muted); font-size: 13px; font-weight: 600; }
.ts-progress { flex: 1; min-width: 140px; }
.ts-progress-bar { height: 10px; border-radius: 999px; background: var(--green-soft); overflow: hidden; }
.ts-progress-bar i { display: block; height: 100%; background: linear-gradient(90deg, #57b487, var(--green)); }

.unlock-banner { margin: 14px 0; padding: 16px 18px; border-radius: var(--radius);
  background: linear-gradient(135deg, #fff4cf, #ffe0a6); border: 1px solid #f0c96a; }
.ub-title { font-family: var(--display); font-weight: 800; font-size: 18px; color: #8a5a11; margin-bottom: 10px; }
.pop-row { display: flex; flex-wrap: wrap; gap: 8px; }
.pop-badge { background: #fff; border: 1px solid #f0c96a; color: #8a5a11; font-weight: 700; font-size: 13px;
  border-radius: 999px; padding: 5px 11px; animation: pop .5s ease; }
@keyframes pop { from { transform: scale(.82); opacity: 0; } to { transform: scale(1); opacity: 1; } }

.next-up { margin: 12px 0; padding: 16px 18px; border-radius: var(--radius); background: var(--surface);
  border: 1px solid var(--line); box-shadow: var(--shadow-sm); }
.nu-h { font-family: var(--display); font-weight: 700; color: var(--green-deep); margin-bottom: 8px; }
.next-up ul { list-style: none; margin: 0; padding: 0; display: grid; gap: 8px; }
.next-up li { font-size: 15px; line-height: 1.45; color: #37433b; }
.nx-exp { color: #97701a; font-weight: 700; font-size: 13px; }
.tier-dot { display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 4px; vertical-align: middle; }
.tier-dot.t1 { background: #9bd0b0; } .tier-dot.t2 { background: #57b487; } .tier-dot.t3 { background: #1f8a63; }
.tier-dot.t4 { background: #2f74c0; } .tier-dot.t5 { background: #8a53c4; }

.tree-wrap { margin-top: 14px; padding: 14px; overflow-x: auto; }
.tree-svg { width: 100%; min-width: 680px; height: auto; display: block; }
.tree-svg a { cursor: pointer; }
.tree-legend { display: flex; gap: 18px; margin: 10px 2px 0; color: var(--muted); font-size: 13px; font-weight: 600; }
.tree-legend i.lg { display: inline-block; width: 12px; height: 12px; border-radius: 50%; margin-right: 6px; vertical-align: middle; }
.tree-legend i.on { background: var(--green); } .tree-legend i.prog { background: #fff; border: 2px solid var(--gold); }
.tree-legend i.off { background: #ece4d6; }

.cat-blocks { display: grid; gap: 26px; margin-top: 24px; }
.cat-head { display: flex; align-items: center; gap: 14px; margin-bottom: 12px; }
.cat-ic { font-size: 30px; }
.cat-head h3 { margin: 0; font-size: 21px; }
.cat-why { margin: 3px 0 0; color: var(--muted); font-size: 14.5px; line-height: 1.45; max-width: 640px; }
.cat-exp { margin-left: auto; font-family: var(--display); font-weight: 800; color: var(--green-deep);
  background: var(--green-soft); border-radius: 999px; padding: 8px 14px; white-space: nowrap; }
.ms-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 14px; }
.ms-card { background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius-sm);
  overflow: hidden; box-shadow: var(--shadow-sm); display: flex; flex-direction: column; scroll-margin-top: 76px;
  transition: transform .15s ease, box-shadow .15s ease; }
.ms-card:target { outline: 2px solid var(--green); box-shadow: 0 14px 34px rgba(31,138,99,.22); transform: translateY(-2px); }
.ms-card.locked { opacity: .82; }
.ms-diagram { background: linear-gradient(160deg, #f3f7f1, #e9f2ea); border-bottom: 1px solid var(--line); }
.ms-diagram svg { width: 100%; height: auto; display: block; }
.ms-card.locked .ms-diagram svg { filter: grayscale(.55) opacity(.85); }
.ms-body { padding: 13px 15px 15px; display: flex; flex-direction: column; gap: 7px; flex: 1; }
.ms-top { display: flex; align-items: center; justify-content: space-between; }
.ms-ic { font-size: 18px; }
.ms-tier { font-size: 11px; font-weight: 700; color: var(--muted); background: var(--bg-2); border-radius: 999px; padding: 3px 9px; }
.ms-body h4 { margin: 0; font-size: 16px; line-height: 1.2; }
.ms-body p { margin: 0; color: var(--muted); font-size: 13.5px; line-height: 1.42; flex: 1; }
.ms-badges { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
.ms-state { font-size: 12px; font-weight: 700; border-radius: 999px; padding: 3px 9px; }
.ms-state.on { background: var(--green-soft); color: var(--green-deep); }
.ms-state.prog { background: #fbf0d4; color: #97701a; }
.ms-state.off { background: #efece2; color: #7a827a; }
.ms-date { font-size: 11px; color: var(--muted); }
.exp { display: flex; align-items: center; gap: 8px; margin-top: 2px; }
.exp-bar { flex: 1; height: 8px; border-radius: 999px; background: var(--bg-2); overflow: hidden; }
.exp-bar i { display: block; height: 100%; border-radius: 999px; background: linear-gradient(90deg, var(--gold), #f0c96a); }
.ms-card.on .exp-bar i, .ms-card.unlocked .exp-bar i { background: linear-gradient(90deg, #57b487, var(--green)); }
.exp-txt { font-size: 11.5px; font-weight: 700; color: var(--muted); white-space: nowrap; }
@media (max-width: 620px) { .ms-grid { grid-template-columns: 1fr 1fr; } }
"""
