#!/usr/bin/env python3
"""Compile all highlight clips from a report into ONE shareable montage video.

Gathers the video clips referenced by ``analysis.json`` — the early/middle/late
phase-review swing clips, any per-highlight clips, an explicit ``highlight_clips``
list, and (optionally) chosen rally clips — normalizes them to a single canvas
size, and concatenates them into ``highlight-reel.mp4``.

Because clips can differ in resolution/fps (a slow-mo swing clip vs a rally clip),
each is re-encoded to a common portrait canvas first, then stream-concatenated.

Run standalone:
    python3 compile_highlights.py <analysis.json> --out <run>/report/highlight-reel.mp4
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path


def require_bin(name: str) -> None:
    if shutil.which(name) is None:
        raise SystemExit(f"Missing required command: {name}")


def run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True)


def _resolve(path_value: str | None, base: Path) -> Path | None:
    if not path_value:
        return None
    p = Path(path_value)
    if not p.is_absolute():
        p = base / p
    p = p.resolve()
    return p if p.exists() else None


def collect_clips(data: dict, base: Path, rally_index: Path | None, rally_ids: list[int]) -> list[Path]:
    """Collect highlight clip paths in a sensible viewing order, de-duplicated."""
    ordered: list[Path] = []
    seen: set[str] = set()

    def add(p: Path | None) -> None:
        if p is None:
            return
        key = str(p)
        if key not in seen:
            seen.add(key)
            ordered.append(p)

    # 1) Explicit top-level highlight_clips list wins first.
    for item in data.get("highlight_clips") or []:
        add(_resolve(item if isinstance(item, str) else item.get("clip"), base))

    # 2) Per-highlight clips (optional "clip" on a highlight card).
    for h in data.get("highlights") or []:
        if isinstance(h, dict):
            add(_resolve(h.get("clip") or h.get("annotated_slow_clip"), base))

    # 3) Phase-review swing clips (early / middle / late) — great for a montage.
    for ph in data.get("phase_review") or data.get("phase_reviews") or []:
        if isinstance(ph, dict):
            add(_resolve(ph.get("annotated_slow_clip") or ph.get("slow_clip")
                         or ph.get("clip") or ph.get("normal_clip"), base))

    # 4) Optional chosen rallies.
    if rally_index is not None and rally_index.exists() and rally_ids:
        idx = json.loads(rally_index.read_text(encoding="utf-8"))
        by_id = {int(r["id"]): r for r in idx.get("rallies", [])}
        for rid in rally_ids:
            row = by_id.get(rid)
            if row:
                add(_resolve(row.get("clip"), rally_index.parent))

    return ordered


def normalize(clip: Path, tmp: Path, width: int, height: int) -> Path:
    """Re-encode a clip onto a fixed WxH canvas (scale to fit + pad, 30fps)."""
    vf = (
        f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=0x101c14,"
        f"setsar=1,fps=30,format=yuv420p"
    )
    run([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(clip),
        "-vf", vf, "-an",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-movflags", "+faststart",
        str(tmp),
    ])
    return tmp


def concat(parts: list[Path], outpath: Path) -> None:
    concat_file = outpath.with_suffix(".concat.txt")
    concat_file.write_text("".join(f"file '{p.as_posix()}'\n" for p in parts), encoding="utf-8")
    try:
        run([
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-f", "concat", "-safe", "0", "-i", str(concat_file),
            "-c", "copy", "-movflags", "+faststart", str(outpath),
        ])
    finally:
        concat_file.unlink(missing_ok=True)


def build_reel(analysis_path: Path, outpath: Path, width: int, height: int,
               rally_index: Path | None, rally_ids: list[int]) -> dict:
    data = json.loads(analysis_path.read_text(encoding="utf-8"))
    base = analysis_path.parent
    clips = collect_clips(data, base, rally_index, rally_ids)
    if not clips:
        return {"reel": None, "clips": 0, "reason": "no highlight clips found"}

    outpath.parent.mkdir(parents=True, exist_ok=True)
    work = outpath.parent / ".reel_tmp"
    work.mkdir(exist_ok=True)
    normalized: list[Path] = []
    try:
        for i, clip in enumerate(clips):
            normalized.append(normalize(clip, work / f"part_{i:03d}.mp4", width, height))
        concat(normalized, outpath)
    finally:
        for p in normalized:
            p.unlink(missing_ok=True)
        try:
            work.rmdir()
        except OSError:
            pass
    return {"reel": str(outpath), "clips": len(clips)}


def main() -> int:
    parser = argparse.ArgumentParser(description="Compile all highlight clips into one shareable video.")
    parser.add_argument("analysis_json", type=Path)
    parser.add_argument("--out", type=Path, default=None,
                        help="Output mp4 (default: <analysis-dir>/report/highlight-reel.mp4).")
    parser.add_argument("--width", type=int, default=720)
    parser.add_argument("--height", type=int, default=1280)
    parser.add_argument("--rally-index", type=Path, default=None)
    parser.add_argument("--rally-ids", default=None, help="Comma-separated rally IDs to append.")
    args = parser.parse_args()

    require_bin("ffmpeg")
    analysis_path = args.analysis_json.expanduser().resolve()
    if not analysis_path.exists():
        raise SystemExit(f"analysis.json not found: {analysis_path}")
    outpath = (args.out or (analysis_path.parent / "report" / "highlight-reel.mp4")).expanduser().resolve()
    rally_ids = [int(x) for x in (args.rally_ids or "").replace(" ", "").split(",") if x]
    rally_index = args.rally_index.expanduser().resolve() if args.rally_index else None

    result = build_reel(analysis_path, outpath, args.width, args.height, rally_index, rally_ids)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
