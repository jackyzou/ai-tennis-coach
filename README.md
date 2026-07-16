# 🎾 AI Tennis Coach

**Turn a phone video of your tennis practice into a shareable, bilingual coaching web‑app — with rally review, pose analysis, a racket sweet‑spot heatmap, spin detection, an NTRP‑style rating, a gamified skill tree, and a progression timeline.**

*把一段手机拍摄的网球练习视频，变成可分享的中英双语教练网页 —— 回合回放、骨架分析、拍面甜区热力图、旋转识别、NTRP 评级、游戏化技能树和进步时间线。*

> Happy learning tennis with AI — 祝大家用 AI 快乐学网球！ 🎾

---

## ✨ Highlights

| | |
|---|---|
| 🌐 **Bilingual, always** | One HTML with a 中文 / EN toggle; every PDF/PNG exported per language. |
| 🗺️ **Gamified skill tree** | 28 milestones across 9 skill families, unlocked automatically from your videos, with **EXP counted from real swing reps**. |
| 🎯 **Ball‑on‑racket heatmap** | Detects each strike and maps where the ball met the strings, plus a sweet‑spot rate. |
| 🌀 **Spin detection** | Topspin / flat / slice tendency from the pre‑contact swing path. |
| 📈 **Progression timeline** | NTRP rating over time; new skills are celebrated on the session that earned them. |
| 🎬 **Rally library** | Auto‑split rallies grouped by date, with slow‑mo, favorites, and download. |
| 🖼️ **Illustrative diagrams** | 2D & 3D court trajectories and concept sketches so you *see* what each skill means. |
| 🏠 **One hub** | A single landing page links every report, the timeline, the skill tree, and the rally library. |

---

## 📸 Screenshots

### Training Hub — one entry point for everything
![Training hub](docs/screenshots/hub_zh.png)

### Gamified Skill Tree — a real branching tree, with EXP and diagrams
![Skill tree](docs/screenshots/skilltree_zh.png)

### Progression timeline (中文 / English toggle)
![Progression](docs/screenshots/progression_zh.png)

### Illustrative diagrams — 2D & 3D court trajectories, spin, and concepts
![Diagrams](docs/screenshots/diagrams.png)

### Coaching report (mobile, bilingual)
| 中文 | English |
|---|---|
| ![Report ZH](docs/screenshots/report_zh.png) | ![Report EN](docs/screenshots/report_en.png) |

---

## 🚀 How it works

Give the app a tennis practice video and it produces a full coaching package:

```
video ─▶ frames + contact sheets
      ─▶ rally split (date‑grouped viewer)
      ─▶ pose / skeleton overlays
      ─▶ ball‑contact heatmap + spin
      ─▶ early / middle / late slow‑mo clips
      ─▶ analysis.json  (bilingual, with rating)
      ─▶ report (HTML + PDF + PNG, zh & en)
      ─▶ history ▸ progression timeline + skill‑tree unlocks
      ─▶ hub (index.html) linking everything
```

### Pipeline scripts

All scripts live in [`skills/tennis-video-coach-report/scripts`](skills/tennis-video-coach-report/scripts):

| Script | What it does |
|---|---|
| `extract_tennis_frames.py` | Frames, contact sheets, candidate key‑frames. |
| `split_rallies.py` | Motion‑based rally segmentation + review viewer. |
| `pose_overlay.py` | MediaPipe skeleton overlays on key frames. |
| `ball_contact_analysis.py` | Ball‑strike detection, **racket sweet‑spot heatmap**, spin tendency. |
| `make_swing_clips.py` | Early/middle/late annotated slow‑motion clips. |
| `render_tennis_report.py` | Bilingual report (HTML + dated PDF/PNG) + NTRP rating. |
| `update_history.py` | Rating history, **progression timeline**, **skill‑tree unlocks + EXP**. |
| `build_rally_library.py` | Date‑grouped rally library across all sessions. |
| `build_hub.py` | The single landing hub. |
| `_skilltree.py` / `_skilltree_render.py` | Milestone curriculum, unlock logic, EXP, SVG tree. |
| `_diagrams.py` | Self‑contained SVG court/trajectory/concept diagrams. |
| `_ui.py` / `_i18n.py` | Shared design system + bilingual helpers. |

---

## 🛠️ Quick start

**Requirements:** Python 3.9+, `ffmpeg` + `ffprobe` on PATH.

```bash
# 1) Create an isolated environment
python3 -m venv .venv
.venv/bin/python -m pip install -r skills/tennis-video-coach-report/references/requirements.txt
.venv/bin/python -m playwright install chromium

# 2) Point the pipeline at your video (see SKILL.md for the full flow)
SK=skills/tennis-video-coach-report/scripts
RUN=tennis-video-analysis/$(date +%F)-practice
python3 $SK/extract_tennis_frames.py my-practice.mp4 --outdir "$RUN"
python3 $SK/split_rallies.py       my-practice.mp4 --outdir "$RUN/rally_review" --mode auto
python3 $SK/ball_contact_analysis.py my-practice.mp4 --outdir "$RUN/ball_contact"
# ...author analysis.json (bilingual, with rating + ball_contact) — see references/report-schema.md...
python3 $SK/render_tennis_report.py "$RUN/analysis.json" --outdir "$RUN/report" \
    --pdf --png --history-dir tennis-video-analysis
python3 $SK/build_rally_library.py tennis-video-analysis
```

Then open **`tennis-video-analysis/index.html`** — the hub.

> This project is packaged as an agent **skill** (`SKILL.md`), so an AI coding agent can drive the whole pipeline for you from a single prompt like *“analyze this tennis video.”*

---

## 🗺️ Tennis Skill Map

The curriculum is loosely aligned with the **USTA / NTRP** progression. Milestones are **sticky** (once unlocked, they stay), and each accrues **EXP from reps automatically counted in your videos** (each detected ball‑strike = one rep). Unlocks are derived from your session's rating + ball‑contact signals — you never hand‑award them.

```
Tier 1  Starter        🎯 First Session · Racket Control      🔁 Rally Rhythm      🖐️ Forehand Started
Tier 2  Novice         🖐️ Forehand Grooved  🤚 Backhand Started  🎯 Sweet‑Spot Feel  🔁 Ten‑Ball
                        🌀 First Spin        👟 Footwork Basics   🔁 Three Sessions
Tier 3  Intermediate   🖐️ Contact Out Front 🌀 Topspin Control   🤚 Backhand Reliable 🚀 Serve Developing
                        🥅 Net Volleys       🔁 Directional Ctrl  👟 Split‑Step Recovery
                        🎯 Reached Intermediate                   🔁 Five Sessions
Tier 4  Advanced       🖐️ Forehand Weapon   🌀 Topspin & Slice   🚀 Serve Weapon      🥅 All‑Court Game
                        🎯 Reached Advanced                       🔁 Ten Sessions
Tier 5  Competitive    🏆 Point Construction 🏆 Competitive Level
```

### Skill lookup table

| Tier | Skill (EN) | 中文 | Unlocks when… |
|---:|---|---|---|
| 1 | First Session Logged | 第一次记录 | You analyze your first video |
| 1 | Racket Control | 球拍控制 | 20+ ball‑strikes detected |
| 1 | Rally Rhythm | 连续节奏 | Consistency ≥ 2.0 |
| 1 | Forehand Started | 正手起步 | Forehand ≥ 2.0 |
| 2 | Forehand Grooved | 正手成型 | Forehand ≥ 2.5 |
| 2 | Backhand Started | 反手起步 | Backhand ≥ 2.0 |
| 2 | Sweet‑Spot Feel | 甜区手感 | Sweet‑spot rate ≥ 50% |
| 2 | Ten‑Ball Consistency | 稳定十拍 | Consistency ≥ 2.5 |
| 2 | First Spin | 旋转初现 | Topspin appears in the swing path |
| 2 | Footwork Basics | 步伐基础 | Footwork ≥ 2.0 |
| 2 | Three Sessions | 坚持三练 | 3 sessions logged |
| 3 | Contact Out Front | 身前击球 | Forehand ≥ 3.0 **and** sweet‑spot ≥ 60% |
| 3 | Topspin Control | 上旋控制 | Topspin dominant **and** Spin ≥ 3.0 |
| 3 | Reliable Backhand | 反手可靠 | Backhand ≥ 3.0 |
| 3 | Serve Developing | 发球成形 | Serve ≥ 3.0 |
| 3 | Net Volleys | 网前截击 | Volley ≥ 3.0 |
| 3 | Directional Control | 落点控制 | Consistency ≥ 3.5 |
| 3 | Split‑Step Recovery | 分腿回位 | Footwork ≥ 3.0 |
| 3 | Reached Intermediate | 迈入中级 | Overall ≥ 3.0 |
| 3 | Five Sessions | 坚持五练 | 5 sessions logged |
| 4 | Forehand Weapon | 正手武器 | Forehand ≥ 4.0 **and** topspin dominant |
| 4 | Topspin & Slice | 上旋切削兼备 | Both topspin and slice present |
| 4 | Serve Weapon | 发球得分 | Serve ≥ 4.0 |
| 4 | All‑Court Game | 全场进攻 | Volley ≥ 4.0 **and** a ≥ 4.0 groundstroke |
| 4 | Reached Advanced | 迈入进阶 | Overall ≥ 4.0 |
| 4 | Ten Sessions | 坚持十练 | 10 sessions logged |
| 5 | Point Construction | 组织进攻 | Overall ≥ 4.5 **and** Consistency ≥ 4.5 |
| 5 | Competitive Level | 竞技水平 | Overall ≥ 5.0 |

> Want to extend the curriculum? Add an entry to `MILESTONES` in [`_skilltree.py`](skills/tennis-video-coach-report/scripts/_skilltree.py) — each has bilingual copy and a data‑driven rule.

---

## 🎾 Diagram library

Every diagram is **self‑contained SVG** (no external assets), so it renders identically in the web app, in PDF/PNG exports, and here on GitHub:

- **2D top‑down court** with a shot trajectory (cross‑court / down‑the‑line / serve).
- **3D perspective court** where the arc behaves by spin (topspin dips & kicks, slice floats & skids).
- **Side‑view spin trajectories** for topspin, flat, and slice.
- **Concept sketches**: contact point out front, low‑to‑high swing path, split‑step footwork, unit turn, volley, and more.

---

## ⚖️ Honest limitations

This is coaching *evidence from a single consumer camera*, not lab measurement:

- The racket head is **estimated** from the forearm direction, so impact locations and the sweet‑spot rate are approximate tendencies.
- Spin is inferred from the swing path, not measured from the ball.
- Pose can be uncertain when the player is small, blurred, or partly out of frame.

The reports state these caveats inline so you can trust them appropriately.

---

## 📂 Repository layout

```
ai-tennis-coach/
├─ README.md
├─ skills/tennis-video-coach-report/
│  ├─ SKILL.md                 # how an agent runs the whole pipeline
│  ├─ scripts/                 # the pipeline + skill tree + UI modules
│  ├─ references/              # report schema, analysis checklist, requirements
│  └─ agents/
└─ docs/screenshots/           # images used in this README
```

---

Made with 🎾 and a lot of low‑to‑high swings. **Happy learning tennis with AI!**
