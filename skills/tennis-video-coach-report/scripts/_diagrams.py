#!/usr/bin/env python3
"""Inline SVG diagrams for the tennis skill tree and reports.

Everything is self-contained SVG (no external assets, no JS) so it renders
identically in the bilingual HTML, in Playwright PDF/PNG exports, and on GitHub.

Palette is shared with the app design system:
  court green  #2f8f6b / #3fa579
  clay accent  #d98a5b
  lines        #f4f7f2
  ball         #d7f24a
  net / ink    #16241d
"""

from __future__ import annotations

# Design tokens (kept in sync with the app CSS).
COURT = "#2f8f6b"
COURT_DARK = "#227a59"
LINE = "#f4f7f2"
BALL = "#d7f24a"
BALL_EDGE = "#9fb800"
INK = "#16241d"
CLAY = "#d98a5b"
NET = "#e9efe8"
SHADOW = "rgba(12,28,20,.18)"


def _wrap(view_w: int, view_h: int, body: str, extra_class: str = "") -> str:
    cls = f" class=\"{extra_class}\"" if extra_class else ""
    return (
        f'<svg viewBox="0 0 {view_w} {view_h}" xmlns="http://www.w3.org/2000/svg"'
        f' role="img" preserveAspectRatio="xMidYMid meet"{cls}>{body}</svg>'
    )


# ---------------------------------------------------------------------------
# 2D top-down court with a shot trajectory
# ---------------------------------------------------------------------------

def court_2d(shot: str = "crosscourt", spin: str = "topspin") -> str:
    """Top-down doubles court with singles lines, net, and a shot path.

    shot: crosscourt | downline | serve | rally
    spin: topspin | slice | flat (affects the marker style / label)
    """
    W, H = 240, 430
    ox, oy = 30, 24
    cw, ch = W - 2 * ox, H - 2 * oy       # doubles court box
    alley = cw * (4.5 / 36)                # doubles alley width proportion
    net_y = oy + ch / 2
    service = ch * (21 / 78)               # service line distance from net

    lines = []
    # court surface
    lines.append(f'<rect x="{ox-8}" y="{oy-8}" width="{cw+16}" height="{ch+16}" rx="10" fill="{COURT}"/>')
    lines.append(f'<rect x="{ox}" y="{oy}" width="{cw}" height="{ch}" fill="none" stroke="{LINE}" stroke-width="2.4"/>')
    # singles sidelines
    lines.append(f'<line x1="{ox+alley}" y1="{oy}" x2="{ox+alley}" y2="{oy+ch}" stroke="{LINE}" stroke-width="2"/>')
    lines.append(f'<line x1="{ox+cw-alley}" y1="{oy}" x2="{ox+cw-alley}" y2="{oy+ch}" stroke="{LINE}" stroke-width="2"/>')
    # service lines + center service line
    lines.append(f'<line x1="{ox+alley}" y1="{net_y-service}" x2="{ox+cw-alley}" y2="{net_y-service}" stroke="{LINE}" stroke-width="1.8"/>')
    lines.append(f'<line x1="{ox+alley}" y1="{net_y+service}" x2="{ox+cw-alley}" y2="{net_y+service}" stroke="{LINE}" stroke-width="1.8"/>')
    lines.append(f'<line x1="{ox+cw/2}" y1="{net_y-service}" x2="{ox+cw/2}" y2="{net_y+service}" stroke="{LINE}" stroke-width="1.8"/>')
    # center marks
    lines.append(f'<line x1="{ox+cw/2}" y1="{oy}" x2="{ox+cw/2}" y2="{oy+8}" stroke="{LINE}" stroke-width="2"/>')
    lines.append(f'<line x1="{ox+cw/2}" y1="{oy+ch-8}" x2="{ox+cw/2}" y2="{oy+ch}" stroke="{LINE}" stroke-width="2"/>')
    # net
    lines.append(f'<line x1="{ox-8}" y1="{net_y}" x2="{ox+cw+8}" y2="{net_y}" stroke="{INK}" stroke-width="3"/>')
    lines.append(f'<line x1="{ox-8}" y1="{net_y}" x2="{ox+cw+8}" y2="{net_y}" stroke="{NET}" stroke-width="1" stroke-dasharray="2 3"/>')

    # start (bottom baseline) and end depend on shot type
    start = (ox + cw * 0.30, oy + ch - 6)
    if shot == "downline":
        end = (ox + cw * 0.30, oy + 22)
    elif shot == "serve":
        start = (ox + cw * 0.36, oy + ch - 6)
        end = (ox + cw * 0.66, net_y + service * 0.55)
    elif shot == "rally":
        end = (ox + cw * 0.70, oy + 26)
    else:  # crosscourt
        end = (ox + cw * 0.72, oy + 24)

    # curved path (quadratic) bowing toward the outside for crosscourt
    cx = (start[0] + end[0]) / 2 + (24 if shot in ("crosscourt", "rally") else 0)
    cy = (start[1] + end[1]) / 2
    dash = "" if spin != "slice" else ' stroke-dasharray="7 5"'
    path = (
        f'<path d="M {start[0]:.1f} {start[1]:.1f} Q {cx:.1f} {cy:.1f} {end[0]:.1f} {end[1]:.1f}" '
        f'fill="none" stroke="{BALL}" stroke-width="3.4" stroke-linecap="round"{dash}/>'
    )
    bounce = f'<circle cx="{end[0]:.1f}" cy="{end[1]:.1f}" r="4.5" fill="none" stroke="{LINE}" stroke-width="2"/>'
    ball = (
        f'<circle cx="{start[0]:.1f}" cy="{start[1]:.1f}" r="6" fill="{BALL}" stroke="{BALL_EDGE}" stroke-width="1.6"/>'
        f'<path d="M {start[0]-6:.1f} {start[1]:.1f} q 6 -5 12 0" fill="none" stroke="{BALL_EDGE}" stroke-width="1"/>'
    )
    return _wrap(W, H, "".join(lines) + path + bounce + ball, "diagram-court2d")


# ---------------------------------------------------------------------------
# 3D perspective court with a spin-aware trajectory arc
# ---------------------------------------------------------------------------

def court_3d(spin: str = "topspin") -> str:
    """Perspective (3D-ish) court with a trajectory arc that behaves per spin."""
    W, H = 320, 220
    # trapezoid court receding upward
    near_l, near_r, near_y = 26, W - 26, H - 22
    far_l, far_r, far_y = W * 0.34, W * 0.66, 44
    body = []
    body.append(f'<rect x="0" y="0" width="{W}" height="{H}" fill="none"/>')
    body.append(
        f'<polygon points="{near_l},{near_y} {near_r},{near_y} {far_r},{far_y} {far_l},{far_y}" '
        f'fill="{COURT}" stroke="{LINE}" stroke-width="2"/>'
    )
    # net across the middle of the court depth
    net_t = 0.5
    nl = (near_l + (far_l - near_l) * net_t, near_y + (far_y - near_y) * net_t)
    nr = (near_r + (far_r - near_r) * net_t, near_y + (far_y - near_y) * net_t)
    net_h = 26 * (1 - net_t) + 8
    body.append(f'<polygon points="{nl[0]:.0f},{nl[1]:.0f} {nr[0]:.0f},{nr[1]:.0f} {nr[0]:.0f},{nr[1]-net_h:.0f} {nl[0]:.0f},{nl[1]-net_h:.0f}" fill="{NET}" opacity="0.92" stroke="{INK}" stroke-width="1.4"/>')
    for i in range(1, 10):
        t = i / 10
        x1 = nl[0] + (nr[0]-nl[0]) * t
        body.append(f'<line x1="{x1:.0f}" y1="{nl[1]:.0f}" x2="{x1:.0f}" y2="{nl[1]-net_h:.0f}" stroke="{INK}" stroke-width="0.5" opacity="0.5"/>')
    # service + center lines (perspective)
    def lerp(t, side):
        if side == "l":
            return (near_l + (far_l-near_l)*t, near_y + (far_y-near_y)*t)
        return (near_r + (far_r-near_r)*t, near_y + (far_y-near_y)*t)
    for t in (0.25, 0.75):
        l, r = lerp(t, "l"), lerp(t, "r")
        body.append(f'<line x1="{l[0]:.0f}" y1="{l[1]:.0f}" x2="{r[0]:.0f}" y2="{r[1]:.0f}" stroke="{LINE}" stroke-width="1.2" opacity="0.85"/>')
    cl, cr = lerp(0.0, "l"), lerp(1.0, "l")
    body.append(f'<line x1="{(near_l+near_r)/2:.0f}" y1="{near_y}" x2="{(far_l+far_r)/2:.0f}" y2="{far_y}" stroke="{LINE}" stroke-width="1" opacity="0.6"/>')

    # trajectory: start near bottom-left, clear net, bounce in far court
    start = (near_l + 26, near_y - 6)
    apex_x = (nl[0] + nr[0]) / 2
    if spin == "topspin":
        apex_y = nl[1] - net_h - 42
        bounce = (far_r - 40, far_y + 26)
    elif spin == "slice":
        apex_y = nl[1] - net_h - 12
        bounce = (far_l + 60, far_y + 40)
    else:  # flat
        apex_y = nl[1] - net_h - 22
        bounce = (apex_x + 20, far_y + 30)
    dash = ' stroke-dasharray="7 5"' if spin == "slice" else ""
    body.append(
        f'<path d="M {start[0]:.0f} {start[1]:.0f} Q {apex_x:.0f} {apex_y:.0f} {bounce[0]:.0f} {bounce[1]:.0f}" '
        f'fill="none" stroke="{BALL}" stroke-width="3.2" stroke-linecap="round"{dash}/>'
    )
    # after-bounce kick (topspin kicks up, slice stays low)
    if spin == "topspin":
        body.append(f'<path d="M {bounce[0]:.0f} {bounce[1]:.0f} q 14 -22 30 -14" fill="none" stroke="{BALL}" stroke-width="2.4" stroke-linecap="round" opacity="0.85"/>')
    elif spin == "slice":
        body.append(f'<path d="M {bounce[0]:.0f} {bounce[1]:.0f} q 20 -4 40 2" fill="none" stroke="{BALL}" stroke-width="2.4" stroke-linecap="round" opacity="0.85"/>')
    else:
        body.append(f'<path d="M {bounce[0]:.0f} {bounce[1]:.0f} q 16 -10 34 -4" fill="none" stroke="{BALL}" stroke-width="2.4" stroke-linecap="round" opacity="0.85"/>')
    body.append(f'<ellipse cx="{bounce[0]:.0f}" cy="{bounce[1]:.0f}" rx="7" ry="3" fill="none" stroke="{LINE}" stroke-width="1.6"/>')
    body.append(f'<circle cx="{start[0]:.0f}" cy="{start[1]:.0f}" r="6" fill="{BALL}" stroke="{BALL_EDGE}" stroke-width="1.6"/>')
    return _wrap(W, H, "".join(body), "diagram-court3d")


# ---------------------------------------------------------------------------
# Side-view spin trajectory (how the ball flies + bounces)
# ---------------------------------------------------------------------------

def spin_side(spin: str = "topspin") -> str:
    W, H = 320, 170
    ground = H - 26
    body = [f'<line x1="12" y1="{ground}" x2="{W-12}" y2="{ground}" stroke="{INK}" stroke-width="2"/>']
    # net in the middle
    net_x = W * 0.5
    body.append(f'<line x1="{net_x}" y1="{ground}" x2="{net_x}" y2="{ground-34}" stroke="{INK}" stroke-width="2"/>')
    body.append(f'<line x1="{net_x-6}" y1="{ground-34}" x2="{net_x+6}" y2="{ground-34}" stroke="{INK}" stroke-width="2"/>')
    start = (26, ground - 30)
    if spin == "topspin":
        apex = (net_x, ground - 118)
        land = (W - 60, ground)
        kick = f'<path d="M {land[0]} {land[1]} q 12 -40 26 -22" fill="none" stroke="{BALL}" stroke-width="2.6" stroke-linecap="round" opacity=".85"/>'
        label = "Topspin · heavy arc, dips & kicks up"
        spinmark = f'<path d="M {start[0]+30} {start[1]-8} a 9 9 0 1 1 -2 -6" fill="none" stroke="{CLAY}" stroke-width="2"/><polygon points="{start[0]+30},{start[1]-16} {start[0]+35},{start[1]-9} {start[0]+26},{start[1]-9}" fill="{CLAY}"/>'
    elif spin == "slice":
        apex = (net_x, ground - 66)
        land = (W - 74, ground)
        kick = f'<path d="M {land[0]} {land[1]} q 26 -6 46 2" fill="none" stroke="{BALL}" stroke-width="2.6" stroke-linecap="round" opacity=".85" stroke-dasharray="6 4"/>'
        label = "Slice · floats low, skids through"
        spinmark = f'<path d="M {start[0]+30} {start[1]-6} a 9 9 0 1 0 -2 6" fill="none" stroke="{CLAY}" stroke-width="2"/><polygon points="{start[0]+30},{start[1]+2} {start[0]+35},{start[1]-5} {start[0]+26},{start[1]-5}" fill="{CLAY}"/>'
    else:
        apex = (net_x, ground - 84)
        land = (W - 66, ground)
        kick = f'<path d="M {land[0]} {land[1]} q 18 -18 36 -8" fill="none" stroke="{BALL}" stroke-width="2.6" stroke-linecap="round" opacity=".85"/>'
        label = "Flat · fast and direct"
        spinmark = ""
    dash = ' stroke-dasharray="6 4"' if spin == "slice" else ""
    body.append(f'<path d="M {start[0]} {start[1]} Q {apex[0]} {apex[1]} {land[0]} {land[1]}" fill="none" stroke="{BALL}" stroke-width="3.2" stroke-linecap="round"{dash}/>')
    body.append(kick)
    body.append(f'<ellipse cx="{land[0]}" cy="{ground}" rx="7" ry="3" fill="none" stroke="{INK}" stroke-width="1.4" opacity=".6"/>')
    body.append(f'<circle cx="{start[0]}" cy="{start[1]}" r="6.5" fill="{BALL}" stroke="{BALL_EDGE}" stroke-width="1.6"/>')
    body.append(spinmark)
    body.append(f'<text x="{W/2:.0f}" y="{H-6}" text-anchor="middle" font-size="11" fill="{INK}" opacity=".7" font-family="system-ui,Segoe UI,Arial">{label}</text>')
    return _wrap(W, H, "".join(body), "diagram-spin")


# ---------------------------------------------------------------------------
# Concept mini-diagrams per skill (contact point, swing path, footwork, ...)
# ---------------------------------------------------------------------------

def _figure(pose: str) -> str:
    """A tiny stick player used inside concept diagrams."""
    return pose  # placeholder hook; poses are drawn inline below


def concept(kind: str) -> str:
    W, H = 320, 200
    b = []
    if kind == "contact_point":
        # body line + contact out front at waist height
        b.append(f'<line x1="120" y1="40" x2="120" y2="150" stroke="{INK}" stroke-width="4"/>')
        b.append(f'<circle cx="120" cy="34" r="12" fill="{INK}"/>')
        b.append(f'<line x1="120" y1="80" x2="188" y2="96" stroke="{INK}" stroke-width="4"/>')  # arm out front
        b.append(f'<ellipse cx="200" cy="98" rx="16" ry="22" fill="none" stroke="{CLAY}" stroke-width="4"/>')  # racket
        b.append(f'<circle cx="212" cy="92" r="7" fill="{BALL}" stroke="{BALL_EDGE}" stroke-width="1.6"/>')
        b.append(f'<line x1="120" y1="150" x2="150" y2="150" stroke="{INK}" stroke-width="3"/>')
        b.append(f'<line x1="120" y1="150" x2="96" y2="150" stroke="{INK}" stroke-width="3"/>')
        b.append(f'<path d="M188 130 q 12 -30 12 -34" fill="none" stroke="{COURT}" stroke-width="2" stroke-dasharray="4 4"/>')
        b.append(f'<text x="230" y="130" font-size="12" fill="{COURT}" font-family="system-ui,Arial">out front</text>')
    elif kind == "swing_path":
        # low-to-high arrow
        b.append(f'<path d="M60 160 Q 150 150 250 50" fill="none" stroke="{BALL}" stroke-width="6" stroke-linecap="round"/>')
        b.append(f'<polygon points="250,50 236,58 246,66" fill="{BALL}"/>')
        b.append(f'<circle cx="60" cy="160" r="8" fill="{CLAY}"/>')
        b.append(f'<text x="60" y="184" font-size="12" fill="{INK}" font-family="system-ui,Arial">low</text>')
        b.append(f'<text x="228" y="40" font-size="12" fill="{INK}" font-family="system-ui,Arial">high</text>')
    elif kind == "footwork":
        # split step + adjustment footprints
        for i, (x, y) in enumerate([(80, 150), (120, 150), (170, 130), (215, 140), (250, 118)]):
            col = COURT if i % 2 == 0 else CLAY
            b.append(f'<ellipse cx="{x}" cy="{y}" rx="12" ry="7" fill="{col}" opacity="0.85"/>')
        b.append(f'<path d="M92 150 L160 132" stroke="{INK}" stroke-width="2" stroke-dasharray="4 4"/>')
        b.append(f'<path d="M182 130 L242 120" stroke="{INK}" stroke-width="2" stroke-dasharray="4 4"/>')
        b.append(f'<text x="60" y="184" font-size="12" fill="{INK}" font-family="system-ui,Arial">split-step → adjust → recover</text>')
    elif kind == "unit_turn":
        # shoulders turning together
        b.append(f'<circle cx="160" cy="46" r="13" fill="{INK}"/>')
        b.append(f'<line x1="160" y1="60" x2="160" y2="150" stroke="{INK}" stroke-width="4"/>')
        b.append(f'<line x1="120" y1="86" x2="200" y2="86" stroke="{CLAY}" stroke-width="5" stroke-linecap="round"/>')
        b.append(f'<path d="M120 86 A 60 60 0 0 1 160 66" fill="none" stroke="{COURT}" stroke-width="2" stroke-dasharray="4 4"/>')
        b.append(f'<text x="90" y="176" font-size="12" fill="{INK}" font-family="system-ui,Arial">shoulders + hips turn as one</text>')
    elif kind == "serve":
        return court_3d("flat").replace("diagram-court3d", "diagram-court3d concept-serve")
    elif kind == "volley":
        # short punch block at net
        b.append(f'<line x1="150" y1="150" x2="150" y2="60" stroke="{INK}" stroke-width="2"/>')  # net post
        b.append(f'<line x1="70" y1="90" x2="230" y2="90" stroke="{INK}" stroke-width="2"/>')
        b.append(f'<ellipse cx="118" cy="78" rx="14" ry="20" fill="none" stroke="{CLAY}" stroke-width="4"/>')
        b.append(f'<circle cx="150" cy="70" r="7" fill="{BALL}" stroke="{BALL_EDGE}" stroke-width="1.6"/>')
        b.append(f'<path d="M150 70 L206 58" stroke="{BALL}" stroke-width="3" stroke-linecap="round"/>')
        b.append(f'<polygon points="206,58 194,58 200,66" fill="{BALL}"/>')
        b.append(f'<text x="88" y="176" font-size="12" fill="{INK}" font-family="system-ui,Arial">short, firm block</text>')
    elif kind == "consistency":
        # repeating rally arcs
        for i, col in enumerate([COURT, CLAY, COURT, CLAY]):
            op = 0.4 + i * 0.15
            b.append(f'<path d="M40 150 Q 160 {60+i*4} 280 150" fill="none" stroke="{col}" stroke-width="3" opacity="{op:.2f}"/>')
        b.append(f'<circle cx="40" cy="150" r="7" fill="{BALL}" stroke="{BALL_EDGE}" stroke-width="1.4"/>')
        b.append(f'<circle cx="280" cy="150" r="7" fill="{BALL}" stroke="{BALL_EDGE}" stroke-width="1.4"/>')
        b.append(f'<text x="112" y="182" font-size="12" fill="{INK}" font-family="system-ui,Arial">repeat, repeat, repeat</text>')
    elif kind == "match":
        b.append(f'<path d="M120 40 h80 v22 a40 40 0 0 1 -80 0 z" fill="{CLAY}"/>')
        b.append(f'<rect x="150" y="104" width="20" height="26" fill="{CLAY}"/>')
        b.append(f'<rect x="132" y="130" width="56" height="12" rx="4" fill="{INK}"/>')
        b.append(f'<circle cx="160" cy="54" r="8" fill="{BALL}"/>')
        b.append(f'<text x="118" y="176" font-size="12" fill="{INK}" font-family="system-ui,Arial">construct &amp; win points</text>')
    else:  # fundamentals / racket control default
        b.append(f'<ellipse cx="160" cy="96" rx="34" ry="46" fill="none" stroke="{CLAY}" stroke-width="6"/>')
        for gx in range(-2, 3):
            b.append(f'<line x1="{160+gx*13}" y1="54" x2="{160+gx*13}" y2="138" stroke="{CLAY}" stroke-width="1" opacity=".5"/>')
        for gy in range(-2, 3):
            b.append(f'<line x1="128" y1="{96+gy*15}" x2="192" y2="{96+gy*15}" stroke="{CLAY}" stroke-width="1" opacity=".5"/>')
        b.append(f'<line x1="160" y1="142" x2="160" y2="176" stroke="{CLAY}" stroke-width="6"/>')
        b.append(f'<circle cx="160" cy="96" r="8" fill="{BALL}" stroke="{BALL_EDGE}" stroke-width="1.6"/>')
        b.append(f'<text x="120" y="196" font-size="12" fill="{INK}" font-family="system-ui,Arial">find the sweet spot</text>')
    return _wrap(W, H, "".join(b), "diagram-concept")


# Which diagram(s) a skill category should showcase.
CATEGORY_DIAGRAM = {
    "fundamentals": ("concept", "fundamentals"),
    "forehand": ("concept", "contact_point"),
    "backhand": ("concept", "unit_turn"),
    "serve": ("court3d", "flat"),
    "net": ("concept", "volley"),
    "movement": ("concept", "footwork"),
    "spin": ("spin", "topspin"),
    "consistency": ("concept", "consistency"),
    "match": ("concept", "match"),
}


def for_milestone(milestone: dict) -> str:
    """Return the best diagram SVG for a milestone based on its id/category."""
    mid = milestone.get("id", "")
    cat = milestone.get("category", "")
    if "topspin" in mid:
        return spin_side("topspin")
    if "slice" in mid or "two_way_spin" in mid:
        return spin_side("slice")
    if "spin" in mid or cat == "spin":
        return spin_side("topspin")
    if "serve" in mid:
        return court_3d("flat")
    if "contact_out_front" in mid or mid in ("first_forehand", "forehand_groove", "weapon_forehand"):
        return concept("contact_point")
    if cat == "movement":
        return concept("footwork")
    if cat == "net":
        return concept("volley")
    if cat == "consistency":
        return concept("consistency")
    if cat == "match":
        return concept("match")
    if cat == "backhand":
        return concept("unit_turn")
    kind = CATEGORY_DIAGRAM.get(cat, ("concept", "fundamentals"))
    if kind[0] == "spin":
        return spin_side(kind[1])
    if kind[0] == "court3d":
        return court_3d(kind[1])
    return concept(kind[1])


def gallery() -> dict[str, str]:
    """Named diagrams for the README / skill-map documentation."""
    return {
        "court_2d_crosscourt": court_2d("crosscourt", "topspin"),
        "court_3d_topspin": court_3d("topspin"),
        "spin_topspin": spin_side("topspin"),
        "spin_slice": spin_side("slice"),
        "spin_flat": spin_side("flat"),
        "concept_contact": concept("contact_point"),
        "concept_swing": concept("swing_path"),
        "concept_footwork": concept("footwork"),
    }
