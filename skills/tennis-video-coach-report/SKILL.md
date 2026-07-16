---
name: tennis-video-coach-report
description: Create shareable tennis practice video analysis reports. Use when a user provides tennis video files or key frames and asks for AI tennis coaching, beginner-friendly technique review, automatic rally segmentation, rally review/download, compiling favorite rallies into one video, one-click highlight reel export, skeleton/pose overlays, slow-motion swing clips, contact sheets, ball-strike / racket sweet-spot heatmaps, spin tendency analysis, tennis level (NTRP) ratings, progression timelines, in-report export/share buttons (PNG/PDF/social share), bilingual (Chinese + English) HTML reports, mobile PNG reports, or PDF reports. This public skill generates standalone local artifacts only; it does not update private diaries, cloud documents, remote docs, or training ledgers.
---

# Tennis Video Coach Report

## Overview

Turn a tennis practice video into a portable coaching package: rally clips, a date-grouped rally review viewer, extracted frames, contact sheets, selected key moments, optional MediaPipe skeleton overlays, early/middle/late slow-motion clips, a ball-strike racket heatmap with spin tendency, a holistic NTRP-style rating, a gamified **skill tree** of unlockable tennis milestones, a progression timeline across sessions, a single **landing hub** linking everything, and a mobile-friendly **bilingual (Chinese + English)** HTML/PNG/PDF report.

Every report is bilingual: the HTML has a language toggle (zh / en), and PDF/PNG are exported per language with dated filenames. Ratings feed a shared `history.json` that renders a progression timeline page and drives a gamified skill tree — milestones unlock automatically from the ratings and ball-contact signals, and newly-unlocked skills are remarked on the session that earned them. A landing hub page links to every report and page. Do not skip English — always author both languages.

This is the public/shareable version. Keep all outputs in the requested output folder or a new local run folder. Do not write to private diary systems, cloud documents, or user-specific paths unless the user explicitly asks.

## Dependencies

Required command-line tools: `ffmpeg`, `ffprobe`.

Python packages used by scripts: see `references/requirements.txt`.

When dependencies are missing, prefer an isolated environment:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r <skill-root>/references/requirements.txt
.venv/bin/python -m playwright install chromium
```

Use the active Python if the packages already exist. Do not install globally unless the user asks.

## Workflow

1. Resolve the video file.
   - Prefer a path the user provided.
   - If the user says the video was uploaded but gives no path, search recent `.mov`, `.mp4`, `.m4v` files in `~/Downloads`, `~/Desktop`, and the current workspace.
   - Keep the original video untouched.

2. Create a run folder.
   - Default: `<cwd>/tennis-video-analysis/<YYYY-MM-DD>-<video-stem>-<YYYYMMDD-HHMMSS>/`.
   - Store all derived files inside that folder: frames, contact sheets, pose overlays, clips, `analysis.json`, and report exports.

3. Extract frames and contact sheets.
   - Run:
     ```bash
     python3 <skill-root>/scripts/extract_tennis_frames.py <video> --outdir <run-folder>
     ```
   - Review `contact_sheets/` and `candidate_frames/`.
   - Pick 4-8 evidence moments: cover, ready/preparation, contact or near-contact, follow-through, main issue, and one positive frame.
   - Do not write a strong diagnosis before choosing the exact frame or clip that supports it.

4. Split long videos into candidate rallies when requested.
   - Use this when the user has long continuous footage and wants to review rallies, save clips, or build a highlight video.
   - Choose a review mode:
     - `--mode auto`: default. Detects whether the footage looks like dense shots, practice chunks, or real rallies.
     - `--mode shot`: short 2-6 second clips for checking individual swings.
     - `--mode practice`: grouped practice chunks for coach feeding, ball-machine sessions, and repeated drills.
     - `--mode rally`: longer active-play intervals for true point/rally review.
   - Run:
     ```bash
     python3 <skill-root>/scripts/split_rallies.py <video> --outdir <run-folder>/rally_review --mode auto
     ```
   - If the user wants two browsing styles, generate both:
     ```bash
     python3 <skill-root>/scripts/split_rallies.py <video> --outdir <run-folder>/rally_review_shots --mode shot
     python3 <skill-root>/scripts/split_rallies.py <video> --outdir <run-folder>/rally_review_practice --mode practice
     ```
   - If the camera includes irrelevant motion outside the court, use a normalized crop:
     ```bash
     python3 <skill-root>/scripts/split_rallies.py <video> --outdir <run-folder>/rally_review --crop 0.05,0.20,0.95,0.95
     ```
   - Open `rally_review/rally_viewer.html`. The viewer is Chinese-first and supports favorites, playback speed buttons, and individual clip downloads.
   - If segmentation is too strict or too loose, rerun with `--sensitivity` or `--threshold`.
   - Treat automatic rally splits as candidates. Ask the user to confirm or name favorite IDs before compiling.

5. Compile favorite rallies when the user chooses clips.
   - Run:
     ```bash
     python3 <skill-root>/scripts/compile_rallies.py <run-folder>/rally_review/rally_index.json --ids 1,3,5 --out selected-rallies.mp4
     ```
   - Preserve the user's chosen order when provided.
   - If stream-copy concat fails, the script falls back to re-encoding.

6. Add skeleton overlays when useful.
   - Use skeletons for visible full-body or half-body frames. Prefer a frame where the player is not heavily occluded.
   - If multiple people are visible, crop around the player:
     ```bash
     python3 <skill-root>/scripts/pose_overlay.py <key-frame.jpg> --outdir <run-folder>/generated_assets --crop x1,y1,x2,y2 --timestamp "38.50s" --title "Pose skeleton demo"
     ```
   - The script writes full-frame overlay, crop overlay, comparison image, and JSON metadata.
   - Put the resulting paths in `analysis.json` under `pose_analysis`.

7. Create slow-motion phase clips when requested or useful.
   - Use early/middle/late representative swings, preferably selected from contact sheets rather than raw thirds.
   - Run:
     ```bash
     python3 <skill-root>/scripts/make_swing_clips.py <video> --outdir <run-folder>/swing_clips \
       --event "early|31.75|Early|issue note|next cue" \
       --event "middle|147.25|Middle|issue note|next cue" \
       --event "late|280.75|Late|issue note|next cue"
     ```
   - Merge `swing_clips/swing_clips.json` phase paths into `analysis.json`.

8. Analyze ball contact on the racket (heatmap + spin) when the ball is visible.
   - Run:
     ```bash
     python3 <skill-root>/scripts/ball_contact_analysis.py <video> --outdir <run-folder>/ball_contact
     ```
   - The script detects contact moments (ball closest approach to the estimated
     racket head), writes `ball_contact.json`, a `racket_heatmap.png` of impact
     locations on the racket face, and a few annotated `contact_frames/*.jpg`.
   - It also estimates a spin tendency (topspin / flat / slice) from the
     pre-contact swing path, and a sweet-spot hit rate.
   - Treat this as a best-effort evidence layer, not a precise measurement. The
     racket head is estimated from the forearm direction, so state confidence
     honestly (usually low/medium). Put the paths and your interpretation in
     `analysis.json` under `ball_contact` (see schema).

9. Write `analysis.json` (bilingual).
   - Follow `references/report-schema.md`.
   - Read `references/analysis-checklist.md` before writing coaching claims.
   - Author **both Chinese and English** for every text field. Any text field may
     be a plain string (same in both languages) or an object `{"zh": "...", "en": "..."}`.
     Prefer the object form for real coaching copy so the English report is not empty.
   - Use plain coaching language. For beginners, choose one primary bottleneck and at most two secondary issues.
   - Include:
     - title, date, player, video metadata, confidence
     - one-liner and main focus
     - coach summary
     - capture quality
     - optional `pose_analysis`
     - optional `ball_contact` (heatmap + spin, from step 8)
     - phase review
     - highlights
     - issues
     - next practice
     - training prescription
     - `rating` (holistic NTRP-style level + per-category scores)

10. Render the bilingual report, rating, and progression.
   - Run:
     ```bash
     python3 <skill-root>/scripts/render_tennis_report.py <run-folder>/analysis.json \
       --outdir <run-folder>/report --pdf --png \
       --history-dir <cwd>/tennis-video-analysis
     ```
   - Outputs: `report/index.html` (bilingual, language toggle),
     `report/tennis-report-<YYYY-MM-DD>.html`, and dated per-language exports
     `report/tennis-report-{zh,en}-<YYYY-MM-DD>.pdf/.png`.
   - The interactive report shows a floating **export/share toolbar** in the
     top-left: Save PNG, Save PDF (falls back to print-to-PDF), Share (Web Share
     API, with copy-link fallback), and — when clips exist — a Highlight reel
     download. The toolbar is hidden from the exported PNG/PDF so shared images
     stay clean.
   - A **one-click highlight reel** (`report/highlight-reel.mp4`) is compiled
     automatically from the report's clips (phase-review swing clips, any
     per-highlight clips, and an explicit `highlight_clips` list). Pass
     `--no-reel` to skip it. To build/refresh it on its own, or to also fold in
     chosen rallies, run:
     ```bash
     python3 <skill-root>/scripts/compile_highlights.py <run-folder>/analysis.json \
       --out <run-folder>/report/highlight-reel.mp4 \
       --rally-index <run-folder>/rally_review/rally_index.json --rally-ids 1,3,5
     ```
   - `--history-dir` appends this report's rating to `tennis-video-analysis/history.json`
     and regenerates `tennis-video-analysis/progression.html` (bilingual timeline).
   - If Playwright is unavailable, still deliver HTML and explain that PDF/PNG export was skipped.

11. Rebuild the date-grouped rally library (when rallies were split).
   - Run:
     ```bash
     python3 <skill-root>/scripts/build_rally_library.py <cwd>/tennis-video-analysis
     ```
   - This scans every `rally_index.json` across runs and writes
     `tennis-video-analysis/rally_library.html`, grouping all clips by date with
     date filters, favorites, speed controls, and per-clip download.

12. Refresh the landing hub (single entry point).
   - Step 10 already rebuilds `tennis-video-analysis/index.html` when `--history-dir`
     is passed. To rebuild it on demand (e.g. after adding rally viewers), run:
     ```bash
     python3 <skill-root>/scripts/build_hub.py <cwd>/tennis-video-analysis
     ```
   - The hub is the one page to share/open: it links every dated report, the
     progression timeline, the skill tree, and the rally library, and shows the
     latest level and how many skills are unlocked.

## Pose Analysis Guidance

Skeleton overlays are good evidence for:

- shoulder/hip orientation during preparation
- elbow/wrist distance from the body
- whether the player is cramped at contact
- knee bend and lower-body support
- whether the player stands up too early
- finish position and follow-through completeness
- long-term comparison of the same movement pattern

Skeleton overlays are not enough for:

- exact racket face angle
- exact contact moment
- ball speed, spin, or trajectory
- precise 3D hip/shoulder rotation
- injury or medical diagnosis

State uncertainty when the player is small, blurred, occluded, or partly outside the frame. Treat pose output as an evidence layer, not the whole analysis.

## Rally Segmentation Guidance

The rally splitter uses motion changes to find candidate active-play intervals. It is useful for quickly reviewing long videos, but it is not a perfect tennis rules engine.

Good uses:

- isolate likely rally clips from long continuous footage
- review each clip at 0.5x, 0.75x, 1x, 1.25x, 1.5x, or 2x speed
- download individual rallies
- favorite clips and compile a highlight reel
- hand off chosen rally IDs into deeper technical analysis

Mode guidance:

- `shot` mode is best when the user wants one swing or one ball at a time.
- `practice` mode is best for lessons, coach feeding, and ball-machine sessions where several shots belong together.
- `rally` mode is best for match play or true point construction.
- `auto` mode should be the default, but keep a manual override available because camera movement, ball pickup, or coach movement can confuse motion-only detection.

Limitations:

- false positives can happen during camera movement, ball pickup, or coach movement
- false negatives can happen when the player is small or motion is subtle
- one real rally can be split into two if there is a long pause in the middle
- two nearby rallies can merge if the between-rally pause is short

Prefer a manual review step before final compilation. For important videos, do not delete the original long video or the unselected candidate clips.

## Ball Contact & Racket Heatmap Guidance

`ball_contact_analysis.py` finds probable ball-strike moments and estimates where
the ball met the racket face, then renders a heatmap and a spin tendency.

How it works:

- The ball is detected by tennis-ball colour combined with frame-to-frame motion.
- A contact is the ball's closest approach to the *estimated racket head*
  (projected from the forearm: wrist + elbow direction, scaled by torso size).
  Using the head (not the wrist) rejects the near-constant grip/dampener blob and
  puts the impact point on the string bed.
- Impact coordinates are normalized to the racket face: `(0,0)` is the sweet-spot
  centre, `+longitudinal` toward the tip, `side` left/right. Regions: `sweet`,
  `edge`, `toe`, `throat`, `frame`.
- Spin tendency is inferred from vertical wrist motion just before contact
  (low-to-high = topspin, high-to-low = slice, flat otherwise).

Good uses:

- show the overall spread of contact on the strings (centered vs scattered)
- a sweet-spot hit-rate as a rough consistency signal
- a dominant spin tendency for the session

Limitations (state these honestly in the report `ball_contact.limits`):

- the racket head is estimated, not detected; single rear-camera footage cannot
  measure exact string-level impact, racket-face angle, ball speed, or true spin
- fast or occluded balls are missed; some detections are noise
- treat everything as a tendency, keep confidence low/medium unless many clean
  contacts were measured

## Rating & Progression Guidance

Give every report a holistic rating in `analysis.json` under `rating` using an
NTRP-style 1.0–7.0 scale (`scale_max` defaults to 7.0):

- `overall`: a single number for the session.
- `level_label`: optional bilingual name; if omitted the renderer derives an
  NTRP name from the number.
- `categories`: per-skill scores (forehand, backhand, serve, footwork,
  consistency, spin, contact quality, etc.). Only include what the video shows.
- `summary`: one or two friendly sentences on the level and the next milestone.

Be consistent across sessions so the progression timeline is meaningful. Base
scores on the checklist evidence, not vibes, and do not inflate. When `--history-dir`
is passed, the rating is appended to `history.json` and `progression.html` (a
bilingual NTRP-over-time chart) is regenerated automatically.

## Gamified Skill Tree Guidance

The skill tree (`scripts/_skilltree.py`) turns progress into unlockable milestones
across categories (fundamentals, forehand, backhand, serve, net, movement, spin,
consistency, match) and tiers (roughly NTRP bands). You do **not** author unlocks
by hand — they are derived automatically from each session's `rating` and
`ball_contact` signals when the report renders with `--history-dir`.

- Milestones are sticky: once unlocked they stay unlocked; the session that first
  earns one is remarked as a "new unlock" and celebrated on `progression.html`.
- To make unlocks fire correctly, use consistent `rating.categories[].key` values
  and include the optional `ball_contact` signal fields (`sweet_spot_rate`,
  `contacts_detected`, `spin_dominant`, `spin_counts`).
- **EXP is automatic**: each detected ball‑strike counts as one practice rep, and
  reps accumulate across sessions into per‑skill EXP bars (no manual input).
- The progression page renders a **branching SVG skill‑tree map** (one lane per
  category, nodes show ✓ / progress % / 🔒), a "next up" list, and **detail cards
  with illustrative SVG diagrams** (2D/3D court trajectories, spin side‑views,
  concept sketches) via `_diagrams.py`. The landing hub shows the unlocked count,
  total EXP, and a progress bar.
- If you want to extend the curriculum, add entries to `MILESTONES` in
  `_skilltree.py`; each has bilingual copy and a data-driven `rule`.
- The shared look (`_ui.py` design system) keeps the hub, progression, and skill
  tree feeling like one polished bilingual web app rather than separate reports.

## Landing Hub Guidance

`scripts/build_hub.py` writes `tennis-video-analysis/index.html`, a single
bilingual landing page that links every dated report, the progression timeline,
the skill tree, and the rally library, and surfaces the latest level and unlocked
skill count. It is the one page to open or share. It is rebuilt automatically by
step 10 (via `--history-dir`) and can be rebuilt on demand with `build_hub.py`.

For public hosting, `scripts/build_site.py` writes `docs/index.html` — a
self-contained bilingual landing/demo site (hero, features, live SVG diagrams,
the interactive skill tree, and screenshot comparisons) with **no private video
frames**, suitable for GitHub Pages (served from the `docs/` folder).

## Bilingual Guidance

Every user-facing string in `analysis.json` may be either a plain string or an
object `{"zh": "...", "en": "..."}`. Author real Chinese and English for all
coaching copy — titles, summaries, issues, cues, drills, ratings, notes. The
HTML report renders both and offers a toggle; PDF/PNG are exported per language.
Keep both languages equivalent in meaning; the English must not be a placeholder.

## Output Standard

Deliver these files when feasible:

- `rally_review/rally_index.json` when rally splitting is requested
- `rally_review/rally_viewer.html`
- `rally_review/rallies/*.mp4`
- `selected-rallies.mp4` when favorite rallies are compiled
- `metadata.json`
- `frame_index.json`
- `contact_sheets/*.jpg`
- `candidate_frames/*.jpg`
- `generated_assets/*pose*.jpg` when pose is enabled
- `swing_clips/*/swing_slow_annotated.mp4` when slow motion is enabled
- `swing_clips/*/freeze_annotated.jpg`
- `ball_contact/ball_contact.json` when ball-contact analysis runs
- `ball_contact/racket_heatmap.png`
- `ball_contact/contact_frames/*.jpg`
- `analysis.json`
- `report/index.html` (bilingual, with language toggle + export/share toolbar)
- `report/tennis-report-<YYYY-MM-DD>.html`
- `report/tennis-report-{zh,en}-<YYYY-MM-DD>.png`
- `report/tennis-report-{zh,en}-<YYYY-MM-DD>.pdf`
- `report/highlight-reel.mp4` (one-click compiled highlight montage)
- `tennis-video-analysis/history.json` (rating history)
- `tennis-video-analysis/progression.html` (bilingual progression timeline + skill tree)
- `tennis-video-analysis/rally_library.html` (date-grouped rally library)
- `tennis-video-analysis/index.html` (single bilingual landing hub linking everything)

In the final response, link the landing hub first, then the bilingual HTML report,
the progression page, the rally library, the racket heatmap, and 2-4 representative
visual assets using absolute paths.

## Boundaries

- Do not update user-specific training ledgers, private cloud folders, docs, Notion, Google Drive, or any remote destination.
- Do not include private user names, paths, API tokens, or document IDs in this public skill.
- Do not overdiagnose. One actionable correction beats a long fault list.
- Do not shame the player. Use concrete, friendly coaching language.
