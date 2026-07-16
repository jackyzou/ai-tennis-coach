<div align="center">

<img src="docs/screenshots/diagrams.png" alt="AI Tennis Coach diagrams" width="640" />

# 🎾 AI Tennis Coach

### Turn one phone video of your practice into a personal AI tennis coach.
#### 用一段手机练习视频，得到你的专属 AI 网球教练。

<p>
<a href="https://jackyzou.github.io/ai-tennis-coach/"><img alt="Live Demo" src="https://img.shields.io/badge/%F0%9F%8E%BE_Live_Demo-GitHub_Pages-1f8a63?style=for-the-badge"></a>
<a href="skills/tennis-video-coach-report/SKILL.md"><img alt="Skill" src="https://img.shields.io/badge/Agent-Skill-d9825b?style=for-the-badge"></a>
</p>

<p>
<img alt="Python" src="https://img.shields.io/badge/Python-3.9+-3776ab?logo=python&logoColor=white">
<img alt="MediaPipe" src="https://img.shields.io/badge/Pose-MediaPipe-0097a7">
<img alt="OpenCV" src="https://img.shields.io/badge/Vision-OpenCV-5C3EE8?logo=opencv&logoColor=white">
<img alt="FFmpeg" src="https://img.shields.io/badge/Video-FFmpeg-007808?logo=ffmpeg&logoColor=white">
<img alt="PRs welcome" src="https://img.shields.io/badge/PRs-welcome-brightgreen">
</p>

**Beginner‑friendly technique review · pose estimation · racket sweet‑spot heatmap · spin analysis · rally review · slow‑motion swing breakdowns · NTRP rating · a gamified skill tree · progression over time**

> 🎾 **Happy learning tennis with AI — 祝大家用 AI 快乐学网球！**

</div>

---

## 🎾 Everything it coaches

Point it at a practice clip and it becomes a full coaching studio — reviewing your **technique**, tracking your **body**, mapping where the ball hits your **strings**, breaking down your **swing**, rating your **level**, and turning it all into a game you level up over time.

---

### 🦴 Pose estimation — see your body, joint by joint

MediaPipe skeleton overlays mark shoulders, elbows, wrists, hips, knees and ankles on your key frames, so preparation, contact distance, cramping, knee bend and balance become *visible evidence* — not guesswork. Every claim in the report points at a real frame.

<div align="center">
<img src="docs/screenshots/pose_estimation.jpg" alt="Pose estimation skeleton overlay" width="760" />
</div>

---

### 🎯 Racket hit heatmap — where the ball meets your strings

The engine detects **every ball‑strike** in the video and maps its location on the racket face, then renders a heatmap plus a **sweet‑spot hit rate**. Instantly see if your contact is centered, low, high, or scattered — and how consistent you really are.

<div align="center">
<img src="docs/screenshots/racket_heatmap.png" alt="Racket sweet-spot heatmap" width="360" />
</div>

- 🌀 **Spin analysis** — topspin / flat / slice tendency inferred from your pre‑contact swing path (low‑to‑high vs high‑to‑low).
- 📸 Annotated **contact frames** show the estimated racket head and the ball at the moment of impact.

---

### 🌳 Gamified skill tree — level up as you play

A branching tennis **tech‑tree**: **28 milestones** across 9 skill families (fundamentals, forehand, backhand, serve, net, movement, spin, consistency, match play). Skills **unlock automatically** from your ratings and ball‑contact signals, and each earns **EXP counted from real swing reps** — every detected strike is a rep. Each node comes with an **illustrative diagram** so you understand *why* the skill matters and how to master it.

<div align="center">
<img src="docs/screenshots/skilltree_zh.png" alt="Gamified skill tree with EXP and diagrams" width="880" />
</div>

---

### 📈 Progression timeline — watch yourself get better

Every session's **NTRP‑style rating** is charted over time, with per‑category breakdowns. Newly‑unlocked skills are **celebrated on the session that earned them**, so momentum is visible and motivating.

<div align="center">
<img src="docs/screenshots/progression_zh.png" alt="Progression timeline" width="880" />
</div>

---

### 🎬 Rally review & date‑grouped library

Long footage is auto‑split into **candidate rallies** (shot / practice / rally modes). Browse them with **slow‑mo (0.5×–2×), favorites, and per‑clip download**, compile your favorites into a highlight reel, and revisit everything in a **library grouped by date**.

### 🐢 Slow‑motion swing breakdowns

Early / middle / late representative swings are turned into **annotated slow‑motion clips** with freeze frames, so you can compare how your technique holds up as a session goes on.

### ⭐ Holistic NTRP rating

A friendly **1.0–7.0 NTRP‑style level** with per‑skill scores (forehand, backhand, serve, footwork, consistency, spin, contact quality) and a plain‑language summary of your next milestone.

### 🖼️ Diagrams that teach

Self‑contained **2D & 3D court** trajectories, **spin** side‑views, and concept sketches (contact point, low‑to‑high swing, split‑step footwork, unit turn, volley) — so you *see* what each skill means.

### 📤 Export & share in one click

Every report has a floating toolbar to **Save PNG**, **Save PDF**, and **Share** (native share sheet on mobile, copy‑link fallback on desktop) — so a session goes from analysis to a social post in seconds. And a single **Highlight Reel** button downloads all your best clips stitched into one shareable montage video.

### 🏠 One hub, one report

A single **landing hub** links every report, the timeline, the skill tree, and the rally library. Each **coaching report** ships as HTML plus dated **PDF & PNG**, with a cover, coach summary, capture‑quality check, problem tracker, phase review, highlights, fixes, and a practice prescription. *(Reports also read in English and Chinese.)*

### 🤖 Agent‑drivable

Packaged as an agent **skill** ([`SKILL.md`](skills/tennis-video-coach-report/SKILL.md)) — an AI can run the entire pipeline from a prompt like *“analyze this tennis video.”*

---

## 🚀 How it works

```
🎞️ frames + contact sheets ─▶ 🎬 rally split ─▶ 🦴 pose overlays ─▶ 🎯 racket heatmap + spin
   ─▶ 🐢 slow‑mo swing clips ─▶ ⭐ NTRP rating + report ─▶ 🌳 unlock skills + progression ─▶ 🏠 hub
```

<details>
<summary><b>🛠️ Quick start</b> (Python 3.9+, <code>ffmpeg</code> &amp; <code>ffprobe</code> on PATH)</summary>

```bash
# 1) Isolated environment
python3 -m venv .venv
.venv/bin/python -m pip install -r skills/tennis-video-coach-report/references/requirements.txt
.venv/bin/python -m playwright install chromium

# 2) Run the pipeline (see SKILL.md for the full, guided flow)
SK=skills/tennis-video-coach-report/scripts
RUN=tennis-video-analysis/$(date +%F)-practice
python3 $SK/extract_tennis_frames.py   my-practice.mp4 --outdir "$RUN"
python3 $SK/split_rallies.py           my-practice.mp4 --outdir "$RUN/rally_review" --mode auto
python3 $SK/pose_overlay.py            "$RUN/candidate_frames/<key-frame>.jpg" --outdir "$RUN/generated_assets"
python3 $SK/ball_contact_analysis.py   my-practice.mp4 --outdir "$RUN/ball_contact"
python3 $SK/make_swing_clips.py        my-practice.mp4 --outdir "$RUN/swing_clips" --event "middle|140.5|Middle|note|cue"
# ...author analysis.json (rating + pose_analysis + ball_contact) — see references/report-schema.md...
python3 $SK/render_tennis_report.py "$RUN/analysis.json" --outdir "$RUN/report" \
    --pdf --png --history-dir tennis-video-analysis
python3 $SK/build_rally_library.py tennis-video-analysis
python3 $SK/build_site.py .                 # (optional) rebuild the GitHub Pages site
```

Then open **`tennis-video-analysis/index.html`** — the hub.

</details>

<details>
<summary><b>📦 Pipeline scripts</b></summary>

| Script | What it does |
|---|---|
| `extract_tennis_frames.py` | Frames, contact sheets, candidate key‑frames. |
| `split_rallies.py` | Motion‑based rally segmentation + review viewer. |
| `pose_overlay.py` | **MediaPipe pose estimation** — skeleton overlays on key frames. |
| `ball_contact_analysis.py` | **Ball‑strike detection, racket sweet‑spot heatmap, spin tendency.** |
| `make_swing_clips.py` | Early/middle/late annotated slow‑motion clips. |
| `render_tennis_report.py` | Coaching report (HTML + dated PDF/PNG) + NTRP rating + export/share toolbar. |
| `compile_highlights.py` | **One‑click highlight reel** — stitch all report clips into one video. |
| `update_history.py` | Rating history, **progression timeline**, **skill‑tree unlocks + EXP**. |
| `compile_rallies.py` | Stitch favorite rallies into one highlight video. |
| `build_rally_library.py` | Date‑grouped rally library across all sessions. |
| `build_hub.py` | The single landing hub. |
| `build_site.py` | The public GitHub Pages landing/demo site. |
| `_skilltree.py` · `_skilltree_render.py` | Milestone curriculum, unlock logic, EXP, SVG tree. |
| `_diagrams.py` · `_ui.py` · `_i18n.py` | SVG diagrams · shared design system · language helpers. |

</details>

---

## 🗺️ Tennis Skill Map

Loosely aligned with the **USTA / NTRP** progression. Milestones are **sticky** (once unlocked, they stay) and accrue **EXP from reps auto‑counted in your videos**. Unlocks are derived from your session's rating + ball‑contact signals — you never hand‑award them.

```
🏁 Tier 1 · Starter        🎯 First Session · Racket Control     🔁 Rally Rhythm       🖐️ Forehand Started
🌱 Tier 2 · Novice         🖐️ Forehand Grooved  🤚 Backhand Start  🎯 Sweet‑Spot Feel   🔁 Ten‑Ball
                           🌀 First Spin        👟 Footwork Basics  🔁 Three Sessions
🎯 Tier 3 · Intermediate   🖐️ Contact Out Front 🌀 Topspin Control  🤚 Backhand Reliable  🚀 Serve Developing
                           🥅 Net Volleys       🔁 Directional Ctrl 👟 Split‑Step        🎯 Reached Intermediate
🔥 Tier 4 · Advanced       🖐️ Forehand Weapon   🌀 Topspin & Slice  🚀 Serve Weapon       🥅 All‑Court Game
🏆 Tier 5 · Competitive    🏆 Point Construction 🏆 Competitive Level
```

<details>
<summary><b>🔎 Full skill lookup table (28 milestones)</b></summary>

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

> Extend the curriculum by adding to `MILESTONES` in [`_skilltree.py`](skills/tennis-video-coach-report/scripts/_skilltree.py) — each has bilingual copy and a data‑driven rule.

</details>

---

## ⚖️ Honest limitations

This is coaching *evidence from a single consumer camera*, not lab measurement:

- The racket head is **estimated** from the forearm, so impact locations and the sweet‑spot rate are approximate tendencies.
- Spin is inferred from the swing path, not measured from the ball.
- Pose can be uncertain when the player is small, blurred, or partly out of frame.

The reports state these caveats inline so you can trust them appropriately.

---

## 📂 Repository layout

```
ai-tennis-coach/
├─ README.md
├─ docs/                        # 🌐 GitHub Pages site (index.html) + screenshots
├─ skills/tennis-video-coach-report/
│  ├─ SKILL.md                  # how an agent runs the whole pipeline
│  ├─ scripts/                  # pipeline + skill tree + diagrams + UI
│  ├─ references/               # report schema, analysis checklist, requirements
│  └─ agents/
```

---

<div align="center">

Made with 🎾 and a lot of low‑to‑high swings.

### **Happy learning tennis with AI!  🎾  祝大家用 AI 快乐学网球！**

</div>
