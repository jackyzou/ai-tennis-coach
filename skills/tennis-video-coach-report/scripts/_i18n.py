#!/usr/bin/env python3
"""Shared bilingual (Chinese / English) helpers for tennis report scripts.

A "translatable value" is either:
- a plain string (used for both languages), or
- a dict with keys ``zh`` and/or ``en`` (picked by language, with fallback).

Keep this module dependency-free so every script can import it.
"""

from __future__ import annotations

LANGS = ("zh", "en")
DEFAULT_LANG = "zh"


def tr(value: object, lang: str) -> str:
    """Resolve a translatable value for ``lang`` with fallback to the other language."""
    if value is None:
        return ""
    if isinstance(value, dict):
        order = [lang] + [other for other in LANGS if other != lang]
        for candidate in order:
            text = value.get(candidate)
            if text not in (None, ""):
                return str(text)
        # Some callers may pass a dict that is not a language map; ignore it.
        return ""
    if isinstance(value, (list, tuple)):
        return ", ".join(tr(item, lang) for item in value)
    return str(value)


def tr_list(values: object, lang: str) -> list[str]:
    """Resolve a list of translatable values."""
    if not values:
        return []
    return [tr(item, lang) for item in values]


# UI/section labels used across report, progression, and rally library pages.
LABELS: dict[str, dict[str, str]] = {
    "brand": {"zh": "AI 网球教练", "en": "AI TENNIS COACH"},
    "coach_summary": {"zh": "教练小结", "en": "Coach Summary"},
    "capture_quality": {"zh": "拍摄质量 & 人像放大", "en": "Capture Quality & Zoom"},
    "pose_analysis": {"zh": "骨架识别分析", "en": "Pose / Skeleton Analysis"},
    "problem_tracker": {"zh": "问题追踪卡", "en": "Problem Tracker"},
    "phase_review": {"zh": "前中后变化", "en": "Early / Middle / Late"},
    "highlights": {"zh": "值得夸的地方", "en": "What Looked Good"},
    "issues": {"zh": "今天先改这里", "en": "Fix This First"},
    "training_prescription": {"zh": "瑕疵修正训练", "en": "Correction Drills"},
    "next_practice": {"zh": "下一次怎么练", "en": "Next Practice"},
    "ball_contact": {"zh": "击球点 & 拍面落点", "en": "Ball Contact & Racket Heatmap"},
    "spin_analysis": {"zh": "旋转分析", "en": "Spin Analysis"},
    "rating": {"zh": "综合评级", "en": "Overall Rating"},
    "rating_overall": {"zh": "综合水平", "en": "Overall Level"},
    "rating_categories": {"zh": "单项评分", "en": "Category Scores"},
    "progression": {"zh": "进步时间线", "en": "Progression Timeline"},
    "progression_desc": {
        "zh": "把每次报告的评级按时间连起来，方便看长期趋势。",
        "en": "Ratings from each report over time, so long-term trends are easy to see.",
    },
    "focus": {"zh": "本次重点", "en": "Main Focus"},
    "scene": {"zh": "场景", "en": "Scene"},
    "confidence": {"zh": "置信度", "en": "Confidence"},
    "level": {"zh": "水平", "en": "Level"},
    "see": {"zh": "看到什么", "en": "What we see"},
    "impact": {"zh": "影响", "en": "Impact"},
    "cue": {"zh": "口令", "en": "Cue"},
    "drill": {"zh": "练习", "en": "Drill"},
    "change": {"zh": "变化", "en": "Change"},
    "problem": {"zh": "问题", "en": "Problem"},
    "observe": {"zh": "观察", "en": "Observation"},
    "can_analyze": {"zh": "能用来分析", "en": "Good for"},
    "cannot_replace": {"zh": "暂时不能替代", "en": "Not enough for"},
    "original": {"zh": "原画面", "en": "Original"},
    "zoomed": {"zh": "人物放大", "en": "Zoomed"},
    "toggle_lang": {"zh": "EN", "en": "中文"},
    "report_title_default": {"zh": "网球训练报告", "en": "Tennis Practice Report"},
    "contacts_detected": {"zh": "识别击球次数", "en": "Contacts detected"},
    "sweet_spot_rate": {"zh": "甜区命中率", "en": "Sweet-spot rate"},
    "spin_tendency": {"zh": "旋转倾向", "en": "Spin tendency"},
    "date": {"zh": "日期", "en": "Date"},
    "all_dates": {"zh": "全部日期", "en": "All dates"},
    "clips": {"zh": "片段", "en": "clips"},
    "rally_library": {"zh": "网球片段库", "en": "Rally Library"},
    "rally_library_desc": {
        "zh": "按日期分组的所有练习片段，支持慢放、加速、收藏、下载。",
        "en": "All practice clips grouped by date. Slow-mo, speed, favorites, and download supported.",
    },
    "footer": {"zh": "由 Tennis Video Coach Report 生成", "en": "Made with Tennis Video Coach Report"},
    "no_data": {"zh": "暂时没有数据。", "en": "No data yet."},
    "latest": {"zh": "最新", "en": "Latest"},
    "trend_up": {"zh": "较上次提升", "en": "vs previous"},
    "reports_count": {"zh": "报告数", "en": "Reports"},
    "skill_tree": {"zh": "技能树", "en": "Skill Tree"},
    "skill_tree_desc": {
        "zh": "解锁网球技能里程碑，边练边升级。",
        "en": "Unlock tennis milestones and level up as you train.",
    },
    "unlocked_badges": {"zh": "已解锁技能", "en": "Skills Unlocked"},
    "newly_unlocked": {"zh": "本次新解锁", "en": "Newly Unlocked"},
    "locked": {"zh": "未解锁", "en": "Locked"},
    "unlocked": {"zh": "已解锁", "en": "Unlocked"},
    "unlocked_on": {"zh": "解锁于", "en": "Unlocked on"},
    "next_up": {"zh": "下一个目标", "en": "Next Up"},
    "hub_title": {"zh": "网球训练中心", "en": "Tennis Training Hub"},
    "hub_desc": {
        "zh": "所有报告、进步时间线、技能树和片段库,一个入口全部到达。",
        "en": "Every report, progression timeline, skill tree, and rally library — one place.",
    },
    "open": {"zh": "打开", "en": "Open"},
    "view_report": {"zh": "查看报告", "en": "View report"},
    "all_reports": {"zh": "全部报告", "en": "All Reports"},
    "quick_links": {"zh": "快速入口", "en": "Quick Links"},
    "progression_page": {"zh": "进步时间线", "en": "Progression Timeline"},
    "tier": {"zh": "阶段", "en": "Tier"},
    "export_png": {"zh": "存图片", "en": "Save PNG"},
    "export_pdf": {"zh": "存 PDF", "en": "Save PDF"},
    "share": {"zh": "分享", "en": "Share"},
    "highlight_reel": {"zh": "精选视频", "en": "Highlight reel"},
    "share_actions": {"zh": "导出 & 分享", "en": "Export & share"},
    "link_copied": {"zh": "链接已复制", "en": "Link copied"},
    "share_text": {"zh": "我的 AI 网球训练报告", "en": "My AI tennis practice report"},
}


def label(key: str, lang: str) -> str:
    entry = LABELS.get(key)
    if not entry:
        return key
    return entry.get(lang) or entry.get(DEFAULT_LANG) or key


# NTRP level names (1.0 - 7.0). Used for rating labels when not supplied.
NTRP_LEVELS: dict[str, dict[str, str]] = {
    "1.0": {"zh": "初学入门", "en": "Brand new to tennis"},
    "1.5": {"zh": "初学者", "en": "Beginner"},
    "2.0": {"zh": "初级", "en": "Novice"},
    "2.5": {"zh": "初中级", "en": "Advanced beginner"},
    "3.0": {"zh": "中级", "en": "Intermediate"},
    "3.5": {"zh": "中高级", "en": "Strong intermediate"},
    "4.0": {"zh": "高级", "en": "Advanced"},
    "4.5": {"zh": "竞技级", "en": "Competitive"},
    "5.0": {"zh": "准专业", "en": "Sectional / open"},
    "5.5": {"zh": "半职业", "en": "National"},
    "6.0": {"zh": "职业级", "en": "Pro / collegiate"},
}


def ntrp_level_label(score: float, lang: str) -> str:
    """Nearest half-step NTRP name for a numeric score."""
    step = round(score * 2) / 2
    step = min(6.0, max(1.0, step))
    key = f"{step:.1f}"
    entry = NTRP_LEVELS.get(key, {})
    return entry.get(lang) or entry.get(DEFAULT_LANG) or key
