<div align="center">

<img src="docs/screenshots/diagrams.png" alt="AI Tennis Coach diagrams" width="640" />

# 🎾 AI Tennis Coach

### Turn one phone video of your practice into a talking, **bilingual** tennis coach — on the web.
#### 把一段手机练习视频，变成会讲话的**中英双语**网球教练网页。

<p>
<a href="https://jackyzou.github.io/ai-tennis-coach/"><img alt="Live Demo" src="https://img.shields.io/badge/%F0%9F%8E%BE_Live_Demo-GitHub_Pages-1f8a63?style=for-the-badge"></a>
<a href="skills/tennis-video-coach-report/SKILL.md"><img alt="Skill" src="https://img.shields.io/badge/Agent-Skill-d9825b?style=for-the-badge"></a>
</p>

<p>
<img alt="Python" src="https://img.shields.io/badge/Python-3.9+-3776ab?logo=python&logoColor=white">
<img alt="Bilingual" src="https://img.shields.io/badge/%F0%9F%8C%90-%E4%B8%AD%E6%96%87_%C2%B7_English-1f8a63">
<img alt="MediaPipe" src="https://img.shields.io/badge/Pose-MediaPipe-0097a7">
<img alt="FFmpeg" src="https://img.shields.io/badge/Video-FFmpeg-007808?logo=ffmpeg&logoColor=white">
<img alt="PRs welcome" src="https://img.shields.io/badge/PRs-welcome-brightgreen">
</p>

**Rally review · pose analysis · racket sweet‑spot heatmap · spin detection · NTRP rating · a gamified skill tree with EXP · progression timeline**

> 🎾 **Happy learning tennis with AI — 祝大家用 AI 快乐学网球！**

</div>

---

## 🌐 Bilingual by design — 中文 & English side by side

The **same report**, one tap to switch languages. HTML has a live toggle; PDF & PNG export per language.

<div align="center">

**📋 Coaching report — 中文 · English**

<img src="docs/screenshots/compare_report.png" alt="Report in Chinese and English" width="820" />

**🏠 Training hub — 中文 · English**

<img src="docs/screenshots/compare_hub.png" alt="Hub in Chinese and English" width="880" />

**📈 Progression & skill tree — 中文 · English**

<img src="docs/screenshots/compare_progression.png" alt="Progression in Chinese and English" width="880" />

</div>

---

## ✨ What it does

<table>
<tr>
<td width="50%" valign="top">

### 🗺️ Gamified skill tree
28 milestones across 9 skill families, unlocked **automatically from your videos**, with **EXP counted from real swing reps** (every detected ball‑strike = 1 rep).

### 🎯 Ball‑on‑racket heatmap
Detects each strike and maps **where the ball met the strings**, plus a sweet‑spot hit rate.

### 🌀 Spin detection
Topspin / flat / slice tendency from the pre‑contact swing path.

### 📈 Progression timeline
NTRP rating over time — new skills are **celebrated on the session that earned them**.

</td>
<td width="50%" valign="top">

### 🎬 Date‑grouped rally library
Auto‑split rallies with slow‑mo, favorites, and download — grouped by date.

### 🖼️ Diagrams that teach
Self‑contained **2D & 3D court** trajectories, **spin** side‑views, and concept sketches — so you *see* what each skill means.

### 🏠 One hub
A single landing page links every report, the timeline, the skill tree, and the rally library.

### 🤖 Agent‑drivable
Packaged as an agent **skill** — an AI can run the whole pipeline from *“analyze this tennis video.”*

</td>
</tr>
</table>

---

## 🚀 How it works

```
🎞️ frames + contact sheets ─▶ 🎬 rally split ─▶ 🦴 pose overlays ─▶ 🎯 contact heatmap + spin
   ─▶ 🐢 slow‑mo clips ─▶ ⭐ rating + bilingual report ─▶ 🌳 unlock skills + timeline ─▶ 🏠 hub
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
python3 $SK/ball_contact_analysis.py   my-practice.mp4 --outdir "$RUN/ball_contact"
# ...author analysis.json (bilingual, with rating + ball_contact) — see references/report-schema.md...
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
| `pose_overlay.py` | MediaPipe skeleton overlays on key frames. |
| `ball_contact_analysis.py` | Ball‑strike detection, **racket sweet‑spot heatmap**, spin tendency. |
| `make_swing_clips.py` | Early/middle/late annotated slow‑motion clips. |
| `render_tennis_report.py` | Bilingual report (HTML + dated PDF/PNG) + NTRP rating. |
| `update_history.py` | Rating history, **progression timeline**, **skill‑tree unlocks + EXP**. |
| `build_rally_library.py` | Date‑grouped rally library across all sessions. |
| `build_hub.py` | The single landing hub. |
| `build_site.py` | The public GitHub Pages landing/demo site. |
| `_skilltree.py` · `_skilltree_render.py` | Milestone curriculum, unlock logic, EXP, SVG tree. |
| `_diagrams.py` · `_ui.py` · `_i18n.py` | SVG diagrams · shared design system · bilingual helpers. |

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

## 🎾 Diagrams that teach

Every diagram is **self‑contained SVG** (no external assets) — it renders identically in the web app, in PDF/PNG exports, and here on GitHub:

- **2D top‑down court** with a shot trajectory (cross‑court / down‑the‑line / serve)
- **3D perspective court** where the arc behaves by spin (topspin dips & kicks, slice floats & skids)
- **Side‑view spin trajectories** for topspin, flat, and slice
- **Concept sketches**: contact point out front, low‑to‑high swing, split‑step footwork, unit turn, volley…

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
