#!/usr/bin/env python3
"""Detect ball-contact moments in a tennis practice video, estimate where the
ball lands on the racket face, render a heatmap, and infer a spin tendency.

This is a best-effort evidence layer built from a single consumer camera:
- Ball detection uses tennis-ball colour + motion.
- Contact moments are local minima of ball-to-wrist distance (pose based),
  falling back to ball velocity reversals near the player when pose is absent.
- The racket head is *estimated* from the forearm direction (wrist + elbow),
  so impact coordinates are approximate. Treat results as a tendency, not a
  precise string-level measurement.

Outputs (in ``--outdir``):
- ``ball_contact.json`` : structured results.
- ``racket_heatmap.png`` : racket-face heatmap of impact points.
- ``contact_frames/*.jpg`` : annotated frames for a few detected contacts.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from pathlib import Path

try:
    import cv2
    import numpy as np
except ImportError as exc:  # pragma: no cover
    raise SystemExit(
        "OpenCV and NumPy are required: python3 -m pip install opencv-python numpy"
    ) from exc

try:
    import mediapipe as mp
    from mediapipe.tasks import python as mp_python
    from mediapipe.tasks.python import vision as mp_vision
    _HAS_POSE = True
except ImportError:  # pragma: no cover
    _HAS_POSE = False


POSE_MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/pose_landmarker/"
    "pose_landmarker_full/float16/latest/pose_landmarker_full.task"
)

# MediaPipe pose landmark indices.
L_SHOULDER, R_SHOULDER = 11, 12
L_ELBOW, R_ELBOW = 13, 14
L_WRIST, R_WRIST = 15, 16
L_HIP, R_HIP = 23, 24


def ensure_pose_model(path: Path) -> Path:
    if path.exists() and path.stat().st_size > 1024:
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading MediaPipe pose model to {path}", file=sys.stderr)
    urllib.request.urlretrieve(POSE_MODEL_URL, path)
    return path


def make_pose_detector(model_path: Path, confidence: float):
    options = mp_vision.PoseLandmarkerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=str(model_path)),
        running_mode=mp_vision.RunningMode.IMAGE,
        num_poses=1,
        min_pose_detection_confidence=confidence,
        min_pose_presence_confidence=confidence,
        min_tracking_confidence=confidence,
    )
    return mp_vision.PoseLandmarker.create_from_options(options)


def detect_ball(frame_bgr: np.ndarray, prev_gray: np.ndarray | None,
                min_radius: int, max_radius: int) -> tuple[tuple[float, float, float] | None, np.ndarray]:
    """Return ((x, y, radius) or None, gray) for a tennis ball in the frame."""
    gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
    gray_blur = cv2.GaussianBlur(gray, (5, 5), 0)
    if prev_gray is None:
        return None, gray_blur

    motion = cv2.absdiff(gray_blur, prev_gray)
    _, motion_mask = cv2.threshold(motion, 18, 255, cv2.THRESH_BINARY)
    motion_mask = cv2.dilate(motion_mask, np.ones((5, 5), np.uint8), iterations=2)

    hsv = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2HSV)
    # Tennis-ball yellow-green; wide range to survive indoor lighting.
    color_mask = cv2.inRange(hsv, (20, 45, 60), (48, 255, 255))
    color_mask = cv2.dilate(color_mask, np.ones((5, 5), np.uint8), iterations=1)

    combined = cv2.bitwise_and(motion_mask, color_mask)
    if int(np.count_nonzero(combined)) < 6:
        # Fall back to colour-only moving blobs if the AND is too strict.
        combined = cv2.bitwise_and(motion_mask, cv2.dilate(color_mask, np.ones((9, 9), np.uint8)))

    contours, _ = cv2.findContours(combined, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    best = None
    best_score = 0.0
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < 4:
            continue
        (x, y), radius = cv2.minEnclosingCircle(cnt)
        if radius < min_radius or radius > max_radius:
            continue
        circle_area = np.pi * radius * radius
        circularity = area / circle_area if circle_area else 0.0
        if circularity < 0.35:
            continue
        score = circularity * min(area, 400)
        if score > best_score:
            best_score = score
            best = (float(x), float(y), float(radius))
    return best, gray_blur


def pose_joints(detector, frame_bgr: np.ndarray) -> dict | None:
    rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
    image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    result = detector.detect(image)
    if not result.pose_landmarks:
        return None
    lms = result.pose_landmarks[0]
    h, w = frame_bgr.shape[:2]

    def pt(idx: int) -> tuple[float, float, float]:
        lm = lms[idx]
        vis = float(getattr(lm, "visibility", 1.0) or 0.0)
        return (lm.x * w, lm.y * h, vis)

    return {
        "l_shoulder": pt(L_SHOULDER), "r_shoulder": pt(R_SHOULDER),
        "l_elbow": pt(L_ELBOW), "r_elbow": pt(R_ELBOW),
        "l_wrist": pt(L_WRIST), "r_wrist": pt(R_WRIST),
        "l_hip": pt(L_HIP), "r_hip": pt(R_HIP),
    }


def interp_track(samples: list[tuple[int, tuple[float, float]]], n_frames: int) -> list[tuple[float, float] | None]:
    """Linear-interpolate sparse (frame_idx, (x, y)) samples across all frames."""
    track: list[tuple[float, float] | None] = [None] * n_frames
    if not samples:
        return track
    for i in range(len(samples) - 1):
        f0, (x0, y0) = samples[i]
        f1, (x1, y1) = samples[i + 1]
        if f1 <= f0:
            continue
        for f in range(f0, min(f1, n_frames)):
            a = (f - f0) / (f1 - f0)
            track[f] = (x0 + (x1 - x0) * a, y0 + (y1 - y0) * a)
    last_f, last_p = samples[-1]
    if last_f < n_frames:
        track[last_f] = last_p
    return track


def analyze(video: Path, outdir: Path, pose_step_seconds: float, model_path: Path,
            confidence: float, max_contact_frames: int) -> dict:
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise SystemExit(f"Could not open video: {video}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    n_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    duration = n_frames / fps if fps else 0.0

    min_r = max(2, int(round(min(width, height) * 0.006)))
    max_r = max(min_r + 4, int(round(min(width, height) * 0.06)))
    pose_step = max(1, int(round(pose_step_seconds * fps)))

    detector = None
    if _HAS_POSE:
        detector = make_pose_detector(ensure_pose_model(model_path), confidence)

    ball_positions: list[tuple[float, float] | None] = [None] * n_frames
    ball_radius: list[float] = [0.0] * n_frames
    pose_samples: dict[str, list[tuple[int, tuple[float, float]]]] = {
        "l_wrist": [], "r_wrist": [], "l_elbow": [], "r_elbow": [],
        "l_shoulder": [], "r_shoulder": [], "l_hip": [], "r_hip": [],
    }
    pose_by_frame: dict[int, dict] = {}

    prev_gray = None
    idx = 0
    while True:
        ok, frame = cap.read()
        if not ok or idx >= n_frames:
            break
        ball, prev_gray = detect_ball(frame, prev_gray, min_r, max_r)
        if ball is not None:
            ball_positions[idx] = (ball[0], ball[1])
            ball_radius[idx] = ball[2]
        if detector is not None and idx % pose_step == 0:
            joints = pose_joints(detector, frame)
            if joints:
                pose_by_frame[idx] = joints
                for key, lst in pose_samples.items():
                    x, y, vis = joints[key]
                    if vis >= 0.3:
                        lst.append((idx, (x, y)))
        idx += 1
    cap.release()
    if detector is not None:
        detector.close()

    processed = idx
    tracks = {key: interp_track(pose_samples[key], processed) for key in pose_samples}

    # Per-frame estimated racket-head geometry (both sides) and the ball's
    # distance to the nearer racket head, normalized by the face radius.
    norm_dist: list[float | None] = [None] * processed
    side_at: list[str | None] = [None] * processed
    geom_at: list[dict | None] = [None] * processed
    for f in range(processed):
        b = ball_positions[f]
        if b is None:
            continue
        best = None
        for side in ("left", "right"):
            g = frame_geom(tracks, f, side)
            if g is None:
                continue
            d = ((b[0] - g["head"][0]) ** 2 + (b[1] - g["head"][1]) ** 2) ** 0.5 / g["face_r"]
            if best is None or d < best[0]:
                best = (d, side, g)
        if best is not None:
            norm_dist[f], side_at[f], geom_at[f] = best

    contacts = detect_contacts(norm_dist, ball_positions, side_at, geom_at, fps, processed)

    impact_points, spin_counts, annotated = compute_impacts_and_spin(
        video, contacts, tracks, ball_positions, ball_radius,
        fps, outdir, max_contact_frames,
    )

    sweet = sum(1 for p in impact_points if p["region"] == "sweet")
    sweet_rate = round(sweet / len(impact_points), 3) if impact_points else 0.0
    spin_total = sum(spin_counts.values())
    dominant_spin = max(spin_counts, key=spin_counts.get) if spin_total else "unknown"

    heatmap_path = render_heatmap(impact_points, outdir)

    if not _HAS_POSE:
        conf = "low"
    elif len(impact_points) >= 8:
        conf = "medium"
    else:
        conf = "low"

    result = {
        "video": str(video),
        "duration_seconds": round(duration, 3),
        "fps": round(fps, 3),
        "width": width,
        "height": height,
        "pose_available": _HAS_POSE,
        "confidence": conf,
        "contacts_detected": len(contacts),
        "impacts_measured": len(impact_points),
        "sweet_spot_rate": sweet_rate,
        "impact_points": impact_points,
        "spin": {
            "topspin": spin_counts.get("topspin", 0),
            "flat": spin_counts.get("flat", 0),
            "slice": spin_counts.get("slice", 0),
            "dominant": dominant_spin,
            "confidence": conf,
        },
        "heatmap": rel(heatmap_path, outdir),
        "contact_frames": [rel(p, outdir) for p in annotated],
    }
    (outdir / "ball_contact.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return result


def racket_geometry_pts(wrist, elbow, shoulder, hip):
    """Estimate racket-head geometry from four joint points (each (x, y))."""
    wx, wy = wrist
    ex, ey = elbow
    fx, fy = wx - ex, wy - ey
    flen = (fx * fx + fy * fy) ** 0.5
    if flen < 1e-3:
        return None
    ux, uy = fx / flen, fy / flen           # forearm -> racket-tip direction
    vx, vy = -uy, ux                          # perpendicular (racket-face side)
    torso = ((shoulder[0] - hip[0]) ** 2 + (shoulder[1] - hip[1]) ** 2) ** 0.5
    racket_len = max(flen * 1.5, torso * 0.9)
    head_cx = wx + ux * racket_len
    head_cy = wy + uy * racket_len
    face_r = max(18.0, racket_len * 0.42)
    return {
        "wrist": (wx, wy), "elbow": (ex, ey),
        "u": (ux, uy), "v": (vx, vy),
        "head": (head_cx, head_cy), "face_r": face_r,
        "racket_len": racket_len,
    }


def frame_geom(tracks: dict, f: int, side: str):
    """Racket geometry at frame ``f`` for a side, from interpolated joint tracks."""
    pre = "l_" if side == "left" else "r_"
    wrist = tracks[pre + "wrist"][f] if f < len(tracks[pre + "wrist"]) else None
    elbow = tracks[pre + "elbow"][f] if f < len(tracks[pre + "elbow"]) else None
    shoulder = tracks[pre + "shoulder"][f] if f < len(tracks[pre + "shoulder"]) else None
    hip = tracks[pre + "hip"][f] if f < len(tracks[pre + "hip"]) else None
    if not (wrist and elbow):
        return None
    shoulder = shoulder or wrist
    hip = hip or elbow
    return racket_geometry_pts(wrist, elbow, shoulder, hip)


def detect_contacts(norm_dist, ball_positions, side_at, geom_at, fps, n_frames) -> list[dict]:
    """Contacts = local minima of ball-to-racket-head distance (face-normalized).

    Using the racket head (not the wrist) means the closest-approach event is the
    real strike location, and it naturally rejects the near-constant grip blob
    that sits by the wrist (~2.4 face-radii from the head).
    """
    near_thresh = 1.15      # ball within ~1 face radius of the head centre
    travel_thresh = 2.4     # ball must be far (toward/after the wall) around contact
    win = max(2, int(round(0.55 * fps)))
    contacts: list[dict] = []
    have_pose = any(d is not None for d in norm_dist)

    if have_pose:
        f = 1
        while f < n_frames - 1:
            d = norm_dist[f]
            if d is None or d > near_thresh:
                f += 1
                continue
            local = [norm_dist[g] for g in range(max(0, f - 3), min(n_frames, f + 4)) if norm_dist[g] is not None]
            if not (local and d <= min(local) + 1e-6):
                f += 1
                continue
            around = [norm_dist[g] for g in range(max(0, f - win), min(n_frames, f + win + 1)) if norm_dist[g] is not None]
            detected_near = sum(
                1 for g in range(max(0, f - win), min(n_frames, f + win + 1)) if ball_positions[g] is not None
            )
            if not around or max(around) < travel_thresh or detected_near < 3:
                f += 1
                continue
            if not contacts or (f - contacts[-1]["frame"]) > int(0.5 * fps):
                contacts.append({
                    "frame": f,
                    "time": round(f / fps, 3),
                    "norm_distance": round(d, 3),
                    "side": side_at[f] or "right",
                    "ball": ball_positions[f],
                    "geom": geom_at[f],
                })
            f += int(0.4 * fps)
    return contacts


def classify_region(side: float, longitudinal: float) -> str:
    r = (side * side + longitudinal * longitudinal) ** 0.5
    if r <= 0.5:
        return "sweet"
    if r > 1.05:
        return "frame"
    if longitudinal > 0.5:
        return "toe"
    if longitudinal < -0.5:
        return "throat"
    return "edge"


def compute_impacts_and_spin(video, contacts, tracks, ball_positions, ball_radius,
                             fps, outdir, max_contact_frames):
    impact_points: list[dict] = []
    spin_counts = {"topspin": 0, "flat": 0, "slice": 0}
    annotated: list[Path] = []
    frame_dir = outdir / "contact_frames"
    frame_dir.mkdir(parents=True, exist_ok=True)
    for old in frame_dir.glob("contact_*.jpg"):
        old.unlink()

    cap = cv2.VideoCapture(str(video))
    saved = 0
    for ci, contact in enumerate(contacts, start=1):
        frame_idx = contact["frame"]
        ball = contact.get("ball")
        geom = contact.get("geom") or frame_geom(tracks, frame_idx, contact["side"])

        side_coord = long_coord = None
        region = None
        if geom and ball is not None:
            dx = ball[0] - geom["head"][0]
            dy = ball[1] - geom["head"][1]
            side_coord = float(max(-1.3, min(1.3, (dx * geom["v"][0] + dy * geom["v"][1]) / geom["face_r"])))
            long_coord = float(max(-1.3, min(1.3, (dx * geom["u"][0] + dy * geom["u"][1]) / geom["face_r"])))
            region = classify_region(side_coord, long_coord)
            impact_points.append({
                "t": contact["time"],
                "side": round(side_coord, 3),
                "longitudinal": round(long_coord, 3),
                "region": region,
            })

        spin = estimate_spin(tracks, frame_idx, contact["side"], fps)
        if spin:
            spin_counts[spin] += 1

        if saved < max_contact_frames:
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
            ok, frame = cap.read()
            if ok:
                annotate_contact(frame, ball, ball_radius[frame_idx] if frame_idx < len(ball_radius) else 0,
                                 geom, side_coord, long_coord, region, contact["time"], spin)
                path = frame_dir / f"contact_{ci:02d}_t{contact['time']:07.2f}.jpg"
                cv2.imwrite(str(path), frame, [cv2.IMWRITE_JPEG_QUALITY, 92])
                annotated.append(path)
                saved += 1
    cap.release()
    return impact_points, spin_counts, annotated


def estimate_spin(tracks, frame_idx, side, fps) -> str | None:
    """Topspin/flat/slice from dominant-wrist vertical motion just before contact."""
    key = ("l_wrist" if side == "left" else "r_wrist")
    track = tracks.get(key)
    if not track:
        return None
    start = max(0, frame_idx - int(0.4 * fps))
    pts = [track[g] for g in range(start, min(frame_idx + 1, len(track))) if track[g] is not None]
    if len(pts) < 2:
        return None
    dy = pts[-1][1] - pts[0][1]      # + means wrist moved down
    dx = abs(pts[-1][0] - pts[0][0])
    vertical = -dy                    # + means wrist rose (low-to-high)
    if vertical > max(8.0, dx * 0.5):
        return "topspin"
    if vertical < -max(8.0, dx * 0.5):
        return "slice"
    return "flat"


def annotate_contact(frame, ball, radius, geom, side_coord, long_coord, region, t, spin) -> None:
    if geom is not None:
        hx, hy = int(geom["head"][0]), int(geom["head"][1])
        wx, wy = int(geom["wrist"][0]), int(geom["wrist"][1])
        fr = int(geom["face_r"])
        cv2.line(frame, (wx, wy), (hx, hy), (0, 220, 255), 3, cv2.LINE_AA)
        cv2.circle(frame, (hx, hy), fr, (0, 220, 255), 2, cv2.LINE_AA)
        cv2.circle(frame, (hx, hy), int(fr * 0.5), (0, 255, 190), 1, cv2.LINE_AA)
    if ball is not None:
        bx, by = int(ball[0]), int(ball[1])
        cv2.circle(frame, (bx, by), max(6, int(radius) + 3), (60, 80, 255), 3, cv2.LINE_AA)
    lines = [f"t={t:.2f}s"]
    if region:
        lines.append(f"impact: {region}")
    if spin:
        lines.append(f"swing: {spin}")
    y = 40
    for line in lines:
        cv2.putText(frame, line, (18, y), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (16, 24, 28), 4, cv2.LINE_AA)
        cv2.putText(frame, line, (18, y), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (245, 250, 250), 1, cv2.LINE_AA)
        y += 34


def render_heatmap(impact_points: list[dict], outdir: Path) -> Path:
    W, H = 720, 960
    canvas = np.full((H, W, 3), 248, dtype=np.uint8)

    cx, cy = W // 2, int(H * 0.40)
    face_rx, face_ry = int(W * 0.30), int(H * 0.24)

    # Handle + throat.
    cv2.rectangle(canvas, (cx - 22, cy + face_ry), (cx + 22, cy + face_ry + 300), (46, 58, 50), -1, cv2.LINE_AA)
    cv2.line(canvas, (cx - 26, cy + face_ry + 20), (cx - face_rx // 2, cy + face_ry - 8), (46, 58, 50), 14, cv2.LINE_AA)
    cv2.line(canvas, (cx + 26, cy + face_ry + 20), (cx + face_rx // 2, cy + face_ry - 8), (46, 58, 50), 14, cv2.LINE_AA)

    # Frame + strings.
    cv2.ellipse(canvas, (cx, cy), (face_rx, face_ry), 0, 0, 360, (34, 46, 40), 10, cv2.LINE_AA)
    string_mask = np.zeros((H, W), np.uint8)
    cv2.ellipse(string_mask, (cx, cy), (face_rx - 6, face_ry - 6), 0, 0, 360, 255, -1)
    for gx in range(-4, 5):
        x = cx + int(gx * face_rx / 5)
        cv2.line(canvas, (x, cy - face_ry), (x, cy + face_ry), (210, 216, 208), 1, cv2.LINE_AA)
    for gy in range(-4, 5):
        y = cy + int(gy * face_ry / 5)
        cv2.line(canvas, (cx - face_rx, y), (cx + face_rx, y), (210, 216, 208), 1, cv2.LINE_AA)

    # Heat field from impact points (side -> x, longitudinal -> up).
    if impact_points:
        heat = np.zeros((H, W), np.float32)
        for p in impact_points:
            px = int(cx + p["side"] * face_rx)
            py = int(cy - p["longitudinal"] * face_ry)
            if 0 <= px < W and 0 <= py < H:
                heat[py, px] += 1.0
        heat = cv2.GaussianBlur(heat, (0, 0), sigmaX=face_rx * 0.16, sigmaY=face_ry * 0.16)
        if heat.max() > 0:
            heat_norm = np.clip(heat / heat.max(), 0, 1)
            colored = cv2.applyColorMap((heat_norm * 255).astype(np.uint8), cv2.COLORMAP_JET)
            alpha = (heat_norm * 0.72)[..., None]
            blended = (canvas.astype(np.float32) * (1 - alpha) + colored.astype(np.float32) * alpha)
            canvas = np.where(string_mask[..., None] > 0, blended, canvas).astype(np.uint8)
        for p in impact_points:
            px = int(cx + p["side"] * face_rx)
            py = int(cy - p["longitudinal"] * face_ry)
            cv2.circle(canvas, (px, py), 5, (20, 24, 28), -1, cv2.LINE_AA)
            cv2.circle(canvas, (px, py), 5, (255, 255, 255), 1, cv2.LINE_AA)

    # Sweet-spot marker.
    cv2.circle(canvas, (cx, cy), int(face_rx * 0.5), (0, 150, 90), 2, cv2.LINE_AA)
    cv2.putText(canvas, "SWEET SPOT", (cx - 88, cy + 6), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 120, 74), 2, cv2.LINE_AA)
    cv2.putText(canvas, f"impacts: {len(impact_points)}", (24, H - 28),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (40, 52, 46), 2, cv2.LINE_AA)

    path = outdir / "racket_heatmap.png"
    cv2.imwrite(str(path), canvas)
    return path


def rel(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def main() -> int:
    parser = argparse.ArgumentParser(description="Detect ball contacts, racket heatmap, and spin tendency.")
    parser.add_argument("video", type=Path)
    parser.add_argument("--outdir", type=Path, required=True)
    parser.add_argument("--pose-step-seconds", type=float, default=0.12,
                        help="How often to run pose (smaller = more accurate, slower).")
    parser.add_argument("--model", type=Path,
                        default=Path.home() / ".cache/tennis-video-coach-report/pose_landmarker_full.task")
    parser.add_argument("--confidence", type=float, default=0.25)
    parser.add_argument("--max-contact-frames", type=int, default=8)
    args = parser.parse_args()

    video = args.video.expanduser().resolve()
    if not video.exists():
        raise SystemExit(f"Video not found: {video}")
    outdir = args.outdir.expanduser().resolve()
    outdir.mkdir(parents=True, exist_ok=True)

    result = analyze(
        video, outdir, args.pose_step_seconds,
        args.model.expanduser().resolve(), args.confidence, args.max_contact_frames,
    )
    print(json.dumps({
        "outdir": str(outdir),
        "ball_contact_json": str(outdir / "ball_contact.json"),
        "contacts_detected": result["contacts_detected"],
        "impacts_measured": result["impacts_measured"],
        "sweet_spot_rate": result["sweet_spot_rate"],
        "dominant_spin": result["spin"]["dominant"],
        "confidence": result["confidence"],
        "heatmap": result["heatmap"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
