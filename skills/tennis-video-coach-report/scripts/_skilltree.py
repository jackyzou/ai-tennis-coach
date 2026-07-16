#!/usr/bin/env python3
"""Gamified tennis skill-tree: milestones, unlock rules, and progression logic.

This encodes a tennis learning curriculum (loosely aligned with the USTA/NTRP
progression and standard coaching pathways) as a set of unlockable milestones.
Each milestone has bilingual copy, a tier, a category, and a data-driven unlock
rule evaluated against per-session "signals" derived from the report's rating and
ball-contact analysis.

Milestones are *sticky*: once unlocked in any session, they stay unlocked. When a
milestone is unlocked for the first time, the session that did it is remarked as a
"new unlock" so the progression page can celebrate it.

Dependency-free so any script can import it.
"""

from __future__ import annotations

from typing import Iterable

# Category metadata (id -> bilingual label + emoji).
CATEGORIES: dict[str, dict] = {
    "fundamentals": {"label": {"zh": "基本功", "en": "Fundamentals"}, "icon": "🎯"},
    "forehand": {"label": {"zh": "正手", "en": "Forehand"}, "icon": "🖐️"},
    "backhand": {"label": {"zh": "反手", "en": "Backhand"}, "icon": "🤚"},
    "serve": {"label": {"zh": "发球", "en": "Serve"}, "icon": "🚀"},
    "net": {"label": {"zh": "网前", "en": "Net Play"}, "icon": "🥅"},
    "movement": {"label": {"zh": "步伐", "en": "Movement"}, "icon": "👟"},
    "spin": {"label": {"zh": "旋转", "en": "Spin"}, "icon": "🌀"},
    "consistency": {"label": {"zh": "稳定性", "en": "Consistency"}, "icon": "🔁"},
    "match": {"label": {"zh": "实战", "en": "Match Play"}, "icon": "🏆"},
}

# Tier metadata (rough NTRP band -> bilingual name).
TIERS: dict[int, dict] = {
    1: {"label": {"zh": "入门 (NTRP 1.0-1.5)", "en": "Starter (NTRP 1.0-1.5)"}},
    2: {"label": {"zh": "初级 (NTRP 2.0-2.5)", "en": "Novice (NTRP 2.0-2.5)"}},
    3: {"label": {"zh": "中级 (NTRP 3.0-3.5)", "en": "Intermediate (NTRP 3.0-3.5)"}},
    4: {"label": {"zh": "进阶 (NTRP 4.0-4.5)", "en": "Advanced (NTRP 4.0-4.5)"}},
    5: {"label": {"zh": "竞技 (NTRP 5.0+)", "en": "Competitive (NTRP 5.0+)"}},
}


def _m(id, category, tier, zh, en, dzh, den, rule) -> dict:
    return {
        "id": id,
        "category": category,
        "tier": tier,
        "label": {"zh": zh, "en": en},
        "desc": {"zh": dzh, "en": den},
        "rule": rule,
    }


# ---------------------------------------------------------------------------
# The curriculum. `rule` is a dict of conditions; ALL must pass to unlock.
# Supported condition keys:
#   overall_min:  float          -> session overall >= value
#   cat:          {key: min}     -> rating category `key` score >= min
#   cat_any:      {key: min}     -> ANY listed category >= its min
#   sweet_min:    float (0-1)     -> ball-contact sweet_spot_rate >= value
#   contacts_min: int             -> contacts_detected >= value
#   spin_present: [types]         -> each listed spin type has count > 0
#   spin_dominant:[types]         -> dominant spin is one of these
#   sessions_min: int             -> at least N sessions recorded so far
# A condition referencing missing data fails (milestone stays locked) so that
# unlocks always reflect real evidence.
# ---------------------------------------------------------------------------
MILESTONES: list[dict] = [
    # Tier 1 — fundamentals / first contact
    _m("first_session", "fundamentals", 1, "第一次记录", "First Session Logged",
       "上传并分析了第一段网球练习视频。", "Uploaded and analyzed your first tennis practice video.",
       {"sessions_min": 1}),
    _m("racket_control", "fundamentals", 1, "球拍控制", "Racket Control",
       "能连续触球，检测到多次击球。", "Made steady contact — many strikes detected.",
       {"contacts_min": 20}),
    _m("rally_rhythm", "consistency", 1, "连续节奏", "Rally Rhythm",
       "能连续喂球、连续挥拍，形成稳定节奏。", "Kept a continuous feed-and-swing rhythm.",
       {"cat": {"consistency": 2.0}}),
    _m("first_forehand", "forehand", 1, "正手起步", "Forehand Started",
       "正手动作成形，能把球打过去。", "A repeatable forehand that gets the ball across.",
       {"cat": {"forehand": 2.0}}),

    # Tier 2 — novice grooving
    _m("forehand_groove", "forehand", 2, "正手成型", "Forehand Grooved",
       "正手挥拍完整、可重复。", "A full, repeatable forehand swing.",
       {"cat": {"forehand": 2.5}}),
    _m("backhand_started", "backhand", 2, "反手起步", "Backhand Started",
       "反手能稳定过网。", "A backhand that reliably clears the net.",
       {"cat": {"backhand": 2.0}}),
    _m("sweet_spot_finder", "fundamentals", 2, "甜区手感", "Sweet-Spot Feel",
       "过半击球落在拍面甜区附近。", "Over half of contacts land near the racket sweet spot.",
       {"sweet_min": 0.5}),
    _m("consistency_10", "consistency", 2, "稳定十拍", "Ten-Ball Consistency",
       "稳定性达到初级水平，能连续稳定回球。", "Consistency reached a novice level for steady rallies.",
       {"cat": {"consistency": 2.5}}),
    _m("first_spin", "spin", 2, "旋转初现", "First Spin",
       "挥拍路径出现上旋或切削的旋转倾向。", "Swing path shows an emerging topspin or slice tendency.",
       {"spin_present": ["topspin"]}),
    _m("footwork_basics", "movement", 2, "步伐基础", "Footwork Basics",
       "有基本的调整步和回位意识。", "Basic adjustment steps and recovery awareness.",
       {"cat": {"footwork": 2.0}}),

    # Tier 3 — intermediate
    _m("contact_out_front", "forehand", 3, "身前击球", "Contact Out Front",
       "击球点稳定顶到身前，甜区命中率提升。", "Contact consistently out front with a higher sweet-spot rate.",
       {"cat": {"forehand": 3.0}, "sweet_min": 0.6}),
    _m("topspin_control", "spin", 3, "上旋控制", "Topspin Control",
       "以上旋为主要旋转，弧线更稳。", "Topspin becomes a primary spin for a safer arc.",
       {"spin_dominant": ["topspin"], "cat": {"spin": 3.0}}),
    _m("backhand_reliable", "backhand", 3, "反手可靠", "Reliable Backhand",
       "反手达到中级，能稳定进攻或防守。", "Backhand reached an intermediate, dependable level.",
       {"cat": {"backhand": 3.0}}),
    _m("serve_developing", "serve", 3, "发球成形", "Serve Developing",
       "发球动作连贯，能稳定发进。", "A connected serve motion that lands in reliably.",
       {"cat": {"serve": 3.0}}),
    _m("net_game", "net", 3, "网前截击", "Net Volleys",
       "网前截击能稳定挡回。", "Volleys at the net block back reliably.",
       {"cat": {"volley": 3.0}}),
    _m("directional_control", "consistency", 3, "落点控制", "Directional Control",
       "稳定性达到中级，能控制落点方向。", "Consistency at an intermediate level with directional control.",
       {"cat": {"consistency": 3.5}}),
    _m("footwork_recovery", "movement", 3, "分腿回位", "Split-Step Recovery",
       "有分腿垫步和稳定回位。", "Split-steps and steady recovery between shots.",
       {"cat": {"footwork": 3.0}}),
    _m("intermediate_level", "fundamentals", 3, "迈入中级", "Reached Intermediate",
       "综合水平迈入中级 (NTRP 3.0)。", "Overall level reached intermediate (NTRP 3.0).",
       {"overall_min": 3.0}),

    # Tier 4 — advanced
    _m("weapon_forehand", "forehand", 4, "正手武器", "Forehand Weapon",
       "正手成为进攻武器，能主动加力加旋。", "The forehand becomes an attacking weapon with pace and spin.",
       {"cat": {"forehand": 4.0}, "spin_dominant": ["topspin"]}),
    _m("two_way_spin", "spin", 4, "上旋切削兼备", "Topspin & Slice",
       "同时具备上旋和切削，能切换旋转。", "Both topspin and slice available and interchangeable.",
       {"spin_present": ["topspin", "slice"]}),
    _m("serve_weapon", "serve", 4, "发球得分", "Serve Weapon",
       "发球具备速度或旋转，能直接得分。", "Serve has pace or spin and can win points outright.",
       {"cat": {"serve": 4.0}}),
    _m("all_court", "net", 4, "全场进攻", "All-Court Game",
       "底线与网前衔接，能上网终结。", "Links baseline and net to finish at the net.",
       {"cat": {"volley": 4.0}, "cat_any": {"forehand": 4.0, "backhand": 4.0}}),
    _m("advanced_level", "fundamentals", 4, "迈入进阶", "Reached Advanced",
       "综合水平迈入进阶 (NTRP 4.0)。", "Overall level reached advanced (NTRP 4.0).",
       {"overall_min": 4.0}),

    # Tier 5 — competitive
    _m("point_construction", "match", 5, "组织进攻", "Point Construction",
       "能主动组织球路、构建得分。", "Constructs points and dictates patterns.",
       {"overall_min": 4.5, "cat": {"consistency": 4.5}}),
    _m("competitive_level", "match", 5, "竞技水平", "Competitive Level",
       "综合水平进入竞技级 (NTRP 5.0)。", "Overall level reached competitive (NTRP 5.0).",
       {"overall_min": 5.0}),

    # Consistency / dedication streaks (cross-cutting)
    _m("three_sessions", "consistency", 2, "坚持三练", "Three Sessions",
       "累计记录了三次练习，养成复盘习惯。", "Logged three sessions — a real review habit.",
       {"sessions_min": 3}),
    _m("five_sessions", "consistency", 3, "坚持五练", "Five Sessions",
       "累计记录了五次练习。", "Logged five sessions of tracked practice.",
       {"sessions_min": 5}),
    _m("ten_sessions", "consistency", 4, "坚持十练", "Ten Sessions",
       "累计记录了十次练习，进步有迹可循。", "Logged ten sessions — trackable, visible progress.",
       {"sessions_min": 10}),
]


# ---------------------------------------------------------------------------
# EXP model — "how many reps have you practised this skill?"
# EXP is accumulated automatically from the video signals across all sessions:
#   swings      = ball contacts detected (each strike = 1 rep)
#   sweet_hits  = contacts landing near the sweet spot
#   topspin/slice/flat = swing-path spin reps
#   sessions    = number of tracked practice sessions
# Each milestone draws EXP from one counter and has a target to feel "mastered".
# ---------------------------------------------------------------------------
EXP_COUNTERS = ("swings", "sweet_hits", "topspin", "slice", "flat", "sessions")

# Which counter feeds each category's EXP.
CATEGORY_EXP_COUNTER = {
    "fundamentals": "swings",
    "forehand": "swings",
    "backhand": "swings",
    "consistency": "swings",
    "movement": "swings",
    "spin": "topspin",     # topspin + slice combined at read time
    "serve": "sessions",
    "net": "sessions",
    "match": "sessions",
}

# EXP target (reps) to consider a milestone fully "mastered", scaled by tier.
EXP_TARGET_BY_TIER = {1: 60, 2: 200, 3: 500, 4: 1100, 5: 2200}


def milestone_exp_meta(m: dict) -> tuple[str, int]:
    """Return (counter_key, target_reps) for a milestone's EXP bar."""
    rule = m.get("rule", {})
    if "sessions_min" in rule:
        return "sessions", int(rule["sessions_min"])
    counter = CATEGORY_EXP_COUNTER.get(m["category"], "swings")
    target = EXP_TARGET_BY_TIER.get(m["tier"], 200)
    return counter, target


def prerequisites() -> dict[str, str | None]:
    """Prerequisite edges for the tree: within a category, each milestone (by
    tier order) depends on the previous one. Returns id -> parent id | None."""
    prereq: dict[str, str | None] = {}
    for cat_id in CATEGORIES:
        items = sorted((m for m in MILESTONES if m["category"] == cat_id), key=lambda m: m["tier"])
        prev = None
        for m in items:
            prereq[m["id"]] = prev
            prev = m["id"]
    return prereq


def _cat_scores(signals: dict) -> dict[str, float]:
    return {k: float(v) for k, v in (signals.get("categories") or {}).items() if v is not None}


def _passes(rule: dict, signals: dict) -> bool:
    cats = _cat_scores(signals)

    if "overall_min" in rule:
        ov = signals.get("overall")
        if ov is None or float(ov) < rule["overall_min"]:
            return False
    if "cat" in rule:
        for key, minv in rule["cat"].items():
            if cats.get(key, -1) < minv:
                return False
    if "cat_any" in rule:
        if not any(cats.get(key, -1) >= minv for key, minv in rule["cat_any"].items()):
            return False
    if "sweet_min" in rule:
        sweet = signals.get("sweet_spot_rate")
        if sweet is None or float(sweet) < rule["sweet_min"]:
            return False
    if "contacts_min" in rule:
        c = signals.get("contacts_detected")
        if c is None or int(c) < rule["contacts_min"]:
            return False
    if "spin_present" in rule:
        counts = signals.get("spin_counts") or {}
        for t in rule["spin_present"]:
            if int(counts.get(t, 0)) <= 0:
                return False
    if "spin_dominant" in rule:
        if signals.get("spin_dominant") not in rule["spin_dominant"]:
            return False
    if "sessions_min" in rule:
        if int(signals.get("session_number", 0)) < rule["sessions_min"]:
            return False
    return True


def extract_signals(data: dict) -> dict:
    """Pull unlock signals out of an analysis.json-style dict (or history entry).

    Accepts either the full report data (with `rating`/`ball_contact`) or a
    stored history entry (with `categories` + optional `signals`).
    """
    if isinstance(data.get("signals"), dict) and data.get("categories") is not None and "rating" not in data:
        # Already a processed history entry with cached signals.
        sig = dict(data["signals"])
    else:
        sig = {}
        rating = data.get("rating") or {}
        overall = rating.get("overall")
        if overall is None:
            overall = data.get("overall")
        sig["overall"] = overall
        cats = {}
        for c in (rating.get("categories") or data.get("categories") or []):
            if c.get("key") is not None and c.get("score") is not None:
                cats[c["key"]] = c["score"]
        sig["categories"] = cats
        bc = data.get("ball_contact") or {}
        # Prefer explicit numeric signals if provided, else parse metrics.
        sig["sweet_spot_rate"] = bc.get("sweet_spot_rate")
        sig["contacts_detected"] = bc.get("contacts_detected")
        sig["spin_counts"] = bc.get("spin_counts")
        sig["spin_dominant"] = bc.get("spin_dominant")
        _augment_from_metrics(bc, sig)
    # Derive per-session practice reps for the EXP model.
    contacts = int(sig.get("contacts_detected") or 0)
    sweet = sig.get("sweet_spot_rate")
    counts = sig.get("spin_counts") or {}
    sig["reps"] = {
        "swings": contacts,
        "sweet_hits": int(round(contacts * float(sweet))) if (contacts and sweet is not None) else 0,
        "topspin": int(counts.get("topspin", 0) or 0),
        "slice": int(counts.get("slice", 0) or 0),
        "flat": int(counts.get("flat", 0) or 0),
        "sessions": 1,
    }
    return sig


def _augment_from_metrics(ball_contact: dict, sig: dict) -> None:
    """Best-effort parse of numeric signals from human-facing metric strings."""
    for m in ball_contact.get("metrics", []) or []:
        label = m.get("label")
        label_txt = ""
        if isinstance(label, dict):
            label_txt = (label.get("en") or label.get("zh") or "").lower()
        else:
            label_txt = str(label or "").lower()
        value = m.get("value")
        value_txt = value.get("en") if isinstance(value, dict) else value
        value_txt = str(value_txt or "")
        if sig.get("sweet_spot_rate") is None and "sweet" in label_txt and "%" in value_txt:
            try:
                sig["sweet_spot_rate"] = float(value_txt.replace("%", "").strip()) / 100.0
            except ValueError:
                pass
        if sig.get("contacts_detected") is None and ("contact" in label_txt and "detect" in label_txt):
            digits = "".join(ch for ch in value_txt if ch.isdigit())
            if digits:
                sig["contacts_detected"] = int(digits)
        if sig.get("spin_dominant") is None and "spin" in label_txt:
            low = value_txt.lower()
            if "topspin" in low or "上旋" in value_txt:
                sig["spin_dominant"] = "topspin"
            elif "slice" in low or "切" in value_txt:
                sig["spin_dominant"] = "slice"
            elif "flat" in low or "平" in value_txt:
                sig["spin_dominant"] = "flat"
    # If we know a dominant spin but no counts, synthesize a presence marker.
    if not sig.get("spin_counts") and sig.get("spin_dominant"):
        sig["spin_counts"] = {sig["spin_dominant"]: 1}


def evaluate(signals: dict) -> set[str]:
    """Return the set of milestone ids met by these signals (this session)."""
    return {m["id"] for m in MILESTONES if _passes(m["rule"], signals)}


def compute_timeline(entries: list[dict]) -> dict:
    """Annotate entries in place with `unlocked` and `new_unlocks`.

    Returns a summary dict with cumulative unlocked ids and unlock dates.
    Milestones are sticky across sessions. `session_number` is injected into the
    signals so streak milestones (sessions_min) evaluate correctly.
    """
    cumulative: set[str] = set()
    unlock_date: dict[str, str] = {}
    counters = {k: 0 for k in EXP_COUNTERS}
    ordered = sorted(entries, key=lambda e: (str(e.get("date") or ""), str(e.get("run_folder") or "")))
    for i, entry in enumerate(ordered, start=1):
        signals = extract_signals(entry)
        signals["session_number"] = i
        entry["signals"] = signals
        for k in EXP_COUNTERS:
            counters[k] += int((signals.get("reps") or {}).get(k, 0))
        met = evaluate(signals)
        newly = sorted(met - cumulative)
        entry["new_unlocks"] = newly
        cumulative |= met
        for mid in newly:
            unlock_date[mid] = str(entry.get("date") or "")
        entry["unlocked"] = sorted(cumulative)

    # Per-milestone EXP snapshot (cumulative reps toward each target).
    milestone_exp: dict[str, dict] = {}
    for m in MILESTONES:
        key, target = milestone_exp_meta(m)
        if m["category"] == "spin" and key == "topspin":
            current = counters["topspin"] + counters["slice"]
        else:
            current = counters.get(key, 0)
        milestone_exp[m["id"]] = {
            "counter": key,
            "current": int(current),
            "target": int(target),
            "pct": round(min(100.0, (current / target * 100.0) if target else 0.0), 1),
        }
    category_exp = {}
    for cat_id in CATEGORIES:
        key = CATEGORY_EXP_COUNTER.get(cat_id, "swings")
        if cat_id == "spin":
            category_exp[cat_id] = counters["topspin"] + counters["slice"]
        else:
            category_exp[cat_id] = counters.get(key, 0)

    return {
        "unlocked": sorted(cumulative),
        "unlock_date": unlock_date,
        "total": len(MILESTONES),
        "exp_counters": counters,
        "milestone_exp": milestone_exp,
        "category_exp": category_exp,
        "total_exp": counters["swings"] + counters["topspin"] + counters["slice"] + counters["sweet_hits"],
    }


def milestone_by_id(mid: str) -> dict | None:
    for m in MILESTONES:
        if m["id"] == mid:
            return m
    return None


def grouped_by_category(ids: Iterable[str] | None = None) -> list[dict]:
    """Return milestones grouped by category, in curriculum order."""
    id_filter = set(ids) if ids is not None else None
    groups = []
    for cat_id, meta in CATEGORIES.items():
        items = [m for m in MILESTONES if m["category"] == cat_id and (id_filter is None or m["id"] in id_filter)]
        if items:
            items.sort(key=lambda m: m["tier"])
            groups.append({"category": cat_id, "meta": meta, "items": items})
    return groups
