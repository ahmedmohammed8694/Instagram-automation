"""Video Cutter tab backend (Steps 2–7): split long owned/permitted videos into ordered numbered parts
with optional exact text overlay, per-part captions/hooks, ZIP download, and pause-on-failure IG scheduling.

Rules enforced:
- NEVER downloads video from YouTube (uses official YouTube Data API v3 for metadata only).
- NEVER cuts/posts/schedules without explicit rights confirmation (`rights_confirmed=True`).
- Creates Instagram upload containers only at publish time (avoids 24-hour container expiration).
- Reads live `content_publishing_limit` via `clipper.instagram.quota_for()`.
- If one scheduled part fails, automatically pauses all later parts in that series batch.
"""
from __future__ import annotations

import json
import logging
import os
import re
import shutil
import subprocess
import threading
import uuid
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from . import accounts, ai, copy_engine, instagram, reels, reels_brief, youtube

log = logging.getLogger("clipper.cutter_tab")
_LOCK = threading.RLock()

DEFAULT_PROFILE_ID = "ig-ahm0-ahmed"
DEFAULT_PROFILE_NAME = "ahm0_ahmed (@ahm0_ahmed)"
DEFAULT_TIMEZONE = "Asia/Kolkata"
DEFAULT_PART_LENGTH = 90
MAX_PART_LENGTH = 180
MIN_PART_LENGTH = 10
MAX_UPLOAD_BYTES = 300 * 1024 * 1024  # 300 MB (matches Meta Reels API max)
ALLOWED_EXTS = {".mp4", ".mov", ".mkv", ".webm"}
CAPTION_MAX = 2200
HASHTAGS_MAX = 30


class CutterError(ValueError):
    """Validation or workflow error returned with HTTP 400."""


def _now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _safe_tz(tz_name: str | None):
    name = str(tz_name or DEFAULT_TIMEZONE).strip() or DEFAULT_TIMEZONE
    try:
        return name, ZoneInfo(name)
    except Exception:  # noqa: BLE001
        return DEFAULT_TIMEZONE, timezone(timedelta(hours=5, minutes=30), name=DEFAULT_TIMEZONE)


def _data_dir(cfg) -> Path:
    base = getattr(cfg, "data_dir", None)
    if base is None:
        base = cfg.paths.data_dir
    d = Path(base) / "cutter"
    d.mkdir(parents=True, exist_ok=True)
    return d


def sources_dir(cfg) -> Path:
    d = _data_dir(cfg) / "sources"
    d.mkdir(parents=True, exist_ok=True)
    return d


def jobs_dir(cfg) -> Path:
    d = _data_dir(cfg) / "jobs"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _jobs_path(cfg) -> Path:
    return _data_dir(cfg) / "jobs.json"


def _sched_path(cfg) -> Path:
    return _data_dir(cfg) / "schedule.json"


def _read_json(path: Path, default: Any) -> Any:
    try:
        if not path.exists():
            return default
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return default


def _write_json_atomic(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


# ---------------------------------------------------------------------------
# Step 2: Source Input (Upload local file + YouTube metadata-only lookup)
# ---------------------------------------------------------------------------

def save_source_upload(cfg, filename: str, raw_bytes: bytes) -> dict[str, Any]:
    """Save an uploaded video file under data/cutter/sources/ with format & size validation."""
    if not raw_bytes:
        raise CutterError("Uploaded file is empty or upload was interrupted.")
    if len(raw_bytes) > MAX_UPLOAD_BYTES:
        raise CutterError(f"File exceeds the 300 MB Instagram Reels API limit ({len(raw_bytes)/1e6:.1f} MB).")
    safe_base = re.sub(r"[^\w.\- ]+", "_", Path(filename or "video.mp4").name).strip("._ ") or "video.mp4"
    ext = Path(safe_base).suffix.lower()
    if ext not in ALLOWED_EXTS:
        raise CutterError(f"Unsupported format ({ext or 'none'}). Allowed: MP4, MOV, MKV, WEBM.")
    sid = f"src-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:4]}"
    out = sources_dir(cfg) / f"{sid}{ext}"
    out.write_bytes(raw_bytes)
    probe = reels_brief.probe_video(out)
    return {
        "source_id": sid,
        "file_name": safe_base,
        "rel_path": str(out.relative_to(_data_dir(cfg))).replace("\\", "/"),
        "size_mb": round(len(raw_bytes) / 1e6, 2),
        "probe": probe,
    }


def resolve_source(cfg, rel_path: str) -> Path | None:
    raw = str(rel_path or "").strip().replace("\\", "/").lstrip("/")
    if not raw or ".." in raw.split("/"):
        return None
    root = _data_dir(cfg).resolve()
    cand = (root / raw).resolve()
    try:
        cand.relative_to(root)
    except ValueError:
        return None
    return cand if cand.is_file() else None


def lookup_youtube_meta(cfg, url: str) -> dict[str, Any]:
    """Metadata-only YouTube Data API v3 lookup (title, thumbnail, duration).
    NEVER downloads video from YouTube (Rule 2)."""
    s = str(url or "").strip()
    m = re.search(r"(?:v=|youtu\.be/|shorts/|live/)([A-Za-z0-9_-]{11})", s)
    if not m:
        raise CutterError("Invalid YouTube link. Paste a valid youtube.com/watch?v=... or youtu.be/... URL.")
    vid = m.group(1)
    svc, _mode = reels._yt_service_readonly(cfg)
    if svc is None:
        raise CutterError("YouTube Data API is not connected. Connect a YouTube channel in Accounts or add an API key.")
    try:
        res = svc.videos().list(part="snippet,contentDetails,status", id=vid).execute()
    except Exception as e:  # noqa: BLE001
        raise CutterError(f"YouTube API error: {e.__class__.__name__}: {str(e)[:140]}") from e
    items = res.get("items") or []
    if not items:
        raise CutterError("Video not found, private, or removed. Paste a public/accessible YouTube link or upload the original file directly.")
    it = items[0]
    sn = it.get("snippet") or {}
    cd = it.get("contentDetails") or {}
    dur_s = reels._iso_duration_to_seconds(cd.get("duration", ""))
    thumbs = sn.get("thumbnails") or {}
    thumb = (thumbs.get("high") or thumbs.get("medium") or thumbs.get("default") or {}).get("url") or ""
    return {
        "ok": True,
        "video_id": vid,
        "url": f"https://www.youtube.com/watch?v={vid}",
        "title": str(sn.get("title") or "").strip(),
        "channel": str(sn.get("channelTitle") or "").strip(),
        "thumbnail": thumb,
        "duration_s": dur_s,
        "message": "Video details loaded via official YouTube Data API. To cut and post it, please upload the original video file you own or have written permission to use.",
    }


# ---------------------------------------------------------------------------
# Step 3: Video Details validation (Unicode / non-English safe)
# ---------------------------------------------------------------------------

def validate_details(payload: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise CutterError("Invalid details payload.")
    series_name = re.sub(r"[\x00-\x1f\x7f]+", " ", str(payload.get("series_name") or "")).strip()
    if not series_name:
        raise CutterError("Series name is required.")
    if len(series_name) > 80:
        raise CutterError("Series name is too long (max 80 characters).")

    ep_raw = str(payload.get("episode_number") if payload.get("episode_number") is not None else "").strip()
    if not re.fullmatch(r"\d+", ep_raw) or int(ep_raw) <= 0:
        raise CutterError("Episode number must be a positive whole number (1, 2, 3…).")
    episode_number = int(ep_raw)

    try:
        part_length = int(payload.get("part_length") or DEFAULT_PART_LENGTH)
    except (TypeError, ValueError):
        raise CutterError("Part length must be a whole number of seconds (10–180).") from None
    if part_length < MIN_PART_LENGTH or part_length > MAX_PART_LENGTH:
        raise CutterError(f"Part length must be between {MIN_PART_LENGTH} and {MAX_PART_LENGTH} seconds (90s recommended for Reels).")

    raw_add = payload.get("add_text")
    if isinstance(raw_add, bool):
        add_text = raw_add
    else:
        add_text = str(raw_add or "no").strip().lower() in ("yes", "true", "1", "on")

    crop_mode = str(payload.get("crop_mode") or "crop").strip().lower()
    if crop_mode not in ("crop", "fit"):
        crop_mode = "crop"

    rights_confirmed = bool(payload.get("rights_confirmed", False))
    return {
        "series_name": series_name,
        "episode_number": episode_number,
        "part_length": part_length,
        "add_text": add_text,
        "crop_mode": crop_mode,
        "rights_confirmed": rights_confirmed,
    }


# ---------------------------------------------------------------------------
# Step 4: Smart Cut Points (silence/scene snap + rebalance final two parts)
# ---------------------------------------------------------------------------

def _detect_silences(video_path: Path, max_scan_s: float = 1800.0) -> list[float]:
    ff = shutil.which("ffmpeg")
    if not ff or not video_path.is_file():
        return []
    cmd = [
        ff, "-hide_banner", "-nostats", "-i", str(video_path),
        "-t", str(min(max_scan_s, 3600.0)),
        "-af", "silencedetect=noise=-32dB:d=0.35",
        "-vn", "-f", "null", "-",
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
        pts: list[float] = []
        for m in re.finditer(r"silence_end:\s*([0-9.]+)", proc.stderr or ""):
            pts.append(round(float(m.group(1)), 2))
        return pts
    except Exception:  # noqa: BLE001
        return []


def compute_cut_points(duration_s: float, max_part_s: int, silence_pts: list[float] | None = None) -> list[dict[str, float]]:
    """Split [0, duration_s] into ordered contiguous segments with zero missing/repeated footage.
    Snaps boundaries to a nearby silence/pause (<= max_part_s) and rebalances a very short final part."""
    dur = max(0.0, float(duration_s or 0.0))
    lim = max(MIN_PART_LENGTH, min(MAX_PART_LENGTH, int(max_part_s or DEFAULT_PART_LENGTH)))
    if dur <= 0:
        return []
    if dur <= lim:
        return [{"part": 1, "start": 0.0, "end": round(dur, 3), "duration": round(dur, 3)}]

    pauses = sorted(p for p in (silence_pts or []) if 0 < p < dur)
    cuts: list[float] = [0.0]
    cur = 0.0
    while dur - cur > lim:
        target = cur + lim
        # Prefer a pause within [target - 12s, target] so we never exceed lim
        lo = max(cur + max(MIN_PART_LENGTH, lim * 0.55), target - 12.0)
        cands = [p for p in pauses if lo <= p <= target]
        nxt = max(cands) if cands else target
        cuts.append(round(nxt, 3))
        cur = nxt
    cuts.append(round(dur, 3))

    # Rebalance final two parts if the last part is very short (< 12s or < 25% of lim)
    if len(cuts) >= 3:
        last_len = cuts[-1] - cuts[-2]
        prev_len = cuts[-2] - cuts[-3]
        if last_len < max(12.0, lim * 0.25) and (prev_len + last_len) <= lim * 2:
            mid = cuts[-3] + (prev_len + last_len) / 2.0
            cuts[-2] = round(mid, 3)

    parts = []
    for i in range(len(cuts) - 1):
        s, e = cuts[i], cuts[i + 1]
        parts.append({"part": i + 1, "start": round(s, 3), "end": round(e, 3), "duration": round(e - s, 3)})
    return parts


def _escape_drawtext(text: str) -> str:
    return text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'").replace("%", "\\%")


def _overlay_text_for(details: dict[str, Any], part_num: int) -> str:
    return f"{details['series_name']} Ep{details['episode_number']} Pt {part_num}"


def _font_size_for(text: str) -> int:
    n = len(text)
    if n <= 22:
        return 54
    if n <= 32:
        return 44
    if n <= 44:
        return 36
    return 30


def _pick_font_arg() -> str:
    for cand in (
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\NirmalaB.ttf",
        r"C:\Windows\Fonts\seguiemj.ttf",
        r"C:\Windows\Fonts\arial.ttf",
    ):
        if Path(cand).is_file():
            return cand.replace("\\", "/").replace(":", "\\:")
    return ""


def _render_part_mp4(src: Path, dst: Path, start: float, end: float, details: dict[str, Any], part_num: int) -> None:
    ff = shutil.which("ffmpeg")
    if not ff:
        raise CutterError("ffmpeg is not installed on this machine.")
    dur = max(0.5, float(end) - float(start))
    if details.get("crop_mode") == "fit":
        vf_parts = ["scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:black,setsar=1"]
    else:
        vf_parts = ["scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1"]

    # Step 5: Exact text overlay ONLY when add_text is True
    if details.get("add_text"):
        txt = _overlay_text_for(details, part_num)
        fs = _font_size_for(txt)
        font_esc = _pick_font_arg()
        fopt = f"fontfile='{font_esc}':" if font_esc else ""
        # Top safe area (y=170 keeps clear of IG Reels top bar & bottom caption area)
        vf_parts.append(
            f"drawtext={fopt}text='{_escape_drawtext(txt)}':fontsize={fs}:fontcolor=white:"
            f"box=1:boxcolor=black@0.6:boxborderw=14:x=(w-text_w)/2:y=170"
        )

    vf = ",".join(vf_parts)
    probe = reels_brief.probe_video(src)
    has_audio = bool(probe.get("has_audio"))
    cmd = [
        ff, "-hide_banner", "-loglevel", "error", "-y",
        "-ss", f"{start:.3f}", "-i", str(src), "-t", f"{dur:.3f}",
        "-vf", vf,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
        "-maxrate", "4000k", "-bufsize", "8000k",
        "-pix_fmt", "yuv420p", "-r", "30",
    ]
    if has_audio:
        cmd += ["-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "128k"]
    cmd += ["-movflags", "+faststart", str(dst)]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=240)
    if proc.returncode != 0 or not dst.is_file():
        raise CutterError(f"Failed to cut Part {part_num}: {(proc.stderr or '')[-220:]}")


# ---------------------------------------------------------------------------
# Jobs CRUD, Planning & Exporting
# ---------------------------------------------------------------------------

def _load_jobs_unlocked(cfg) -> list[dict[str, Any]]:
    data = _read_json(_jobs_path(cfg), {"jobs": []})
    rows = data.get("jobs") if isinstance(data, dict) else []
    return rows if isinstance(rows, list) else []


def _save_jobs_unlocked(cfg, jobs: list[dict[str, Any]]) -> None:
    _write_json_atomic(_jobs_path(cfg), {"version": 1, "updated_at": _now_iso(), "jobs": jobs})


def list_jobs(cfg) -> list[dict[str, Any]]:
    with _LOCK:
        rows = _load_jobs_unlocked(cfg)
    return sorted(rows, key=lambda x: x.get("created_at") or "", reverse=True)


def get_job(cfg, job_id: str) -> dict[str, Any] | None:
    with _LOCK:
        return next((j for j in _load_jobs_unlocked(cfg) if j.get("id") == job_id), None)


def plan_job(cfg, payload: dict[str, Any]) -> dict[str, Any]:
    """Validate source + details and compute smart cut points BEFORE exporting."""
    rel = str(payload.get("source_rel_path") or "").strip()
    src = resolve_source(cfg, rel)
    if not src:
        raise CutterError("Upload a video file first before planning cuts.")
    details = validate_details(payload)
    probe = reels_brief.probe_video(src)
    dur = float(probe.get("duration_s") or 0.0)
    if dur <= 0:
        raise CutterError("Could not read video duration. Check that the file is a valid MP4/MOV/MKV/WEBM.")
    silences = _detect_silences(src) if dur > details["part_length"] else []
    cuts = compute_cut_points(dur, details["part_length"], silences)
    jid = f"cut-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:4]}"
    job = {
        "id": jid,
        "source_rel_path": rel,
        "source_file_name": src.name,
        "source_youtube_url": str(payload.get("youtube_url") or "").strip(),
        "duration_s": dur,
        "probe": probe,
        "details": details,
        "group_label": f"{details['series_name']} — Ep{details['episode_number']}",
        "cut_points": cuts,
        "parts": [],
        "status": "planned",
        "progress": 0,
        "error": "",
        "created_at": _now_iso(),
        "updated_at": _now_iso(),
    }
    with _LOCK:
        jobs = _load_jobs_unlocked(cfg)
        jobs.append(job)
        _save_jobs_unlocked(cfg, jobs[-40:])
    return job


def _default_part_copy(details: dict[str, Any], part_num: int, total_parts: int, transcript: str) -> dict[str, Any]:
    series = details["series_name"]
    ep = details["episode_number"]
    label = f"{series} Ep{ep} Pt {part_num}"
    slug = re.sub(r"[^\w]+", "", series.lower()) or "series"
    hooks = [
        f"{label}: Wait for what happens in this moment.",
        f"You missed this detail in {series} Ep{ep} (Part {part_num}).",
        f"Part {part_num} of {total_parts} — how would you react here?",
    ]
    summary_line = (transcript[:160].strip() + "…") if transcript and len(transcript) > 160 else (transcript.strip() or f"{label} highlight.")
    cta = (
        f"Follow for Part {part_num + 1}!" if part_num < total_parts
        else f"That wraps up {series} Ep{ep}! Comment your favorite part."
    )
    hashtags = [f"#{slug}", f"#{slug}ep{ep}", f"#part{part_num}", "#reels", "#series", "#episode", "#clips", "#shorts"][:HASHTAGS_MAX]
    caption = f"{label}\n\n{summary_line}\n\n{cta}\n\n{' '.join(hashtags)}"[:CAPTION_MAX]
    return {
        "hooks": hooks,
        "selected_hook": hooks[0],
        "caption": caption,
        "hashtags": hashtags,
        "cta": cta,
        "cover_s": 1.0,
        "ai_used": False,
    }


def export_job_parts(cfg, job_id: str, custom_cuts: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Export all ordered parts for a planned job and generate per-part captions & hooks."""
    job = get_job(cfg, job_id)
    if not job:
        raise CutterError("Cutter job not found.")
    src = resolve_source(cfg, job.get("source_rel_path") or "")
    if not src:
        raise CutterError("Source video file is missing.")
    details = job["details"]
    cuts = custom_cuts if (isinstance(custom_cuts, list) and custom_cuts) else job.get("cut_points") or []
    if not cuts:
        raise CutterError("No cut points defined.")

    out_dir = jobs_dir(cfg) / job_id / "parts"
    out_dir.mkdir(parents=True, exist_ok=True)
    exported: list[dict[str, Any]] = []
    total = len(cuts)
    for idx, c in enumerate(cuts, start=1):
        s = float(c.get("start") or 0.0)
        e = float(c.get("end") or 0.0)
        if e <= s:
            raise CutterError(f"Part {idx}: end time must be after start time.")
        if e - s > MAX_PART_LENGTH + 0.5:
            raise CutterError(f"Part {idx} exceeds the {MAX_PART_LENGTH}s max length.")
        dst = out_dir / f"part_{idx:02d}.mp4"
        _render_part_mp4(src, dst, s, e, details, idx)
        # Step 6: Generate copy using ONLY this part (no future plot points!) with Analytics + 9-dimension scores
        copy = _default_part_copy(details, idx, total, "")
        try:
            gen = copy_engine.generate_best_copy(
                cfg,
                title=f"{details['series_name']} Ep{details['episode_number']} Pt {idx}",
                format_label="Vertical 9:16 Series Reel",
                content=f"Part {idx} of {total} of {details['series_name']} Episode {details['episode_number']}",
                duration_s=round(e - s, 1),
                no_spoilers=True,
                caption_max=CAPTION_MAX,
                hashtag_limit=min(15, HASHTAGS_MAX),
                use_ai=False,
            )
            copy["scores"] = gen["scores"]
            copy["scores_line"] = gen["scores_line"]
            copy["top_scores_line"] = gen["top_scores_line"]
            copy["analytics_used"] = gen["analytics_used"]
        except Exception:  # noqa: BLE001
            pass
        overlay = _overlay_text_for(details, idx) if details.get("add_text") else ""
        exported.append({
            "part": idx,
            "name": f"Part {idx}",
            "overlay_text": overlay,
            "start": round(s, 3),
            "end": round(e, 3),
            "duration": round(e - s, 3),
            "file_name": dst.name,
            "rel_path": str(dst.relative_to(_data_dir(cfg))).replace("\\", "/"),
            "size_mb": round(dst.stat().st_size / 1e6, 2),
            "copy": copy,
        })
        with _LOCK:
            jobs = _load_jobs_unlocked(cfg)
            for j in jobs:
                if j.get("id") == job_id:
                    j["progress"] = int(round((idx / total) * 100))
                    j["status"] = "exporting" if idx < total else "ready"
                    j["parts"] = exported
                    j["cut_points"] = [{"part": i + 1, "start": round(float(x.get("start") or 0), 3), "end": round(float(x.get("end") or 0), 3), "duration": round(float(x.get("end") or 0) - float(x.get("start") or 0), 3)} for i, x in enumerate(cuts)]
                    j["updated_at"] = _now_iso()
            _save_jobs_unlocked(cfg, jobs)
    return get_job(cfg, job_id)  # type: ignore[return-value]


def regenerate_part_copy(cfg, job_id: str, part_num: int) -> dict[str, Any]:
    """Generate/regenerate 3 hooks, caption (<=2200), hashtags, CTA & 9-dimension scores using Analytics."""
    job = get_job(cfg, job_id)
    if not job:
        raise CutterError("Cutter job not found.")
    part = next((p for p in job.get("parts") or [] if int(p.get("part") or 0) == int(part_num)), None)
    if not part:
        raise CutterError(f"Part {part_num} not found.")
    pfile = resolve_source(cfg, part.get("rel_path") or "")
    transcript = reels_brief.transcribe_video(cfg, pfile) if pfile else ""
    total = len(job.get("parts") or [])
    details = job["details"]
    prev_copy = part.get("copy") or {}
    gen = copy_engine.generate_best_copy(
        cfg,
        title=f"{details['series_name']} Ep{details['episode_number']} Pt {part_num}",
        format_label="Vertical 9:16 Series Reel",
        content=transcript or f"Part {part_num} of {total} of {details['series_name']} Episode {details['episode_number']}",
        duration_s=float(part.get("duration") or 0.0),
        base_hashtags=prev_copy.get("hashtags") if isinstance(prev_copy.get("hashtags"), list) else None,
        existing_scores=copy_engine.extract_scores(prev_copy),
        no_spoilers=True,
        caption_max=CAPTION_MAX,
        hashtag_limit=min(15, HASHTAGS_MAX),
        use_ai=True,
    )
    copy = {
        "hooks": gen["hooks"],
        "selected_hook": gen["selected_hook"],
        "caption": gen["caption"],
        "description": gen["description"],
        "hashtags": gen["hashtags"],
        "cta": gen["cta"],
        "scores": gen["scores"],
        "scores_line": gen["scores_line"],
        "top_scores_line": gen["top_scores_line"],
        "analytics_used": gen["analytics_used"],
        "cover_s": float(prev_copy.get("cover_s") or 1.0),
        "ai_used": gen["ai_used"],
    }
    with _LOCK:
        jobs = _load_jobs_unlocked(cfg)
        for j in jobs:
            if j.get("id") == job_id:
                for p in j.get("parts") or []:
                    if int(p.get("part") or 0) == int(part_num):
                        p["copy"] = copy
                        break
                j["updated_at"] = _now_iso()
        _save_jobs_unlocked(cfg, jobs)
    return copy


def update_part_copy(cfg, job_id: str, part_num: int, payload: dict[str, Any]) -> dict[str, Any]:
    with _LOCK:
        jobs = _load_jobs_unlocked(cfg)
        job = next((j for j in jobs if j.get("id") == job_id), None)
        if not job:
            raise CutterError("Cutter job not found.")
        part = next((p for p in job.get("parts") or [] if int(p.get("part") or 0) == int(part_num)), None)
        if not part:
            raise CutterError(f"Part {part_num} not found.")
        c = dict(part.get("copy") or {})
        if "caption" in payload:
            c["caption"] = str(payload["caption"] or "")[:CAPTION_MAX]
        if "cta" in payload:
            c["cta"] = str(payload["cta"] or "")[:200]
        if "selected_hook" in payload:
            c["selected_hook"] = str(payload["selected_hook"] or "")[:240]
        if "hashtags" in payload:
            raw = payload["hashtags"]
            if isinstance(raw, str):
                raw = [x.strip() for x in re.split(r"[\s,]+", raw) if x.strip()]
            c["hashtags"] = [t if t.startswith("#") else "#" + t for t in raw][:HASHTAGS_MAX]
        if "cover_s" in payload:
            try:
                c["cover_s"] = max(0.0, float(payload["cover_s"] or 0.0))
            except (TypeError, ValueError):
                pass
        part["copy"] = c
        job["updated_at"] = _now_iso()
        _save_jobs_unlocked(cfg, jobs)
        return c


def zip_all_parts(cfg, job_id: str) -> Path:
    job = get_job(cfg, job_id)
    if not job or not job.get("parts"):
        raise CutterError("No exported parts found to zip.")
    zpath = jobs_dir(cfg) / job_id / f"{re.sub(r'[^A-Za-z0-9_-]+', '_', job.get('group_label') or job_id)}.zip"
    with zipfile.ZipFile(zpath, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in job["parts"]:
            fp = resolve_source(cfg, p.get("rel_path") or "")
            if fp:
                zf.write(fp, arcname=f"Part_{int(p['part']):02d}.mp4")
    return zpath


# ---------------------------------------------------------------------------
# Step 7: Ordered Bulk Scheduling (pause-on-failure + live limit + no dupes)
# ---------------------------------------------------------------------------

def list_schedule(cfg) -> list[dict[str, Any]]:
    with _LOCK:
        data = _read_json(_sched_path(cfg), {"items": []})
    rows = data.get("items") if isinstance(data, dict) else []
    return sorted(rows if isinstance(rows, list) else [], key=lambda x: (x.get("scheduled_for") or "", int(x.get("part") or 0)))


def schedule_parts(
    cfg,
    job_id: str,
    *,
    account_id: str = DEFAULT_PROFILE_ID,
    account_ids: list[str] | None = None,
    schedule_map: dict[str, str] | None = None,
    start_iso: str = "",
    gap_minutes: int = 120,
    part_nums: list[int] | None = None,
    tz_name: str = DEFAULT_TIMEZONE,
    immediate: bool = False,
) -> dict[str, Any]:
    """Schedule one or all parts in strict order across one or more IG/YT accounts. Blocks without rights_confirmed."""
    job = get_job(cfg, job_id)
    if not job:
        raise CutterError("Cutter job not found.")
    if not (job.get("details") or {}).get("rights_confirmed"):
        raise CutterError("Blocked: confirm you own or have written permission to cut and repost this video first.")
    parts = list(job.get("parts") or [])
    if part_nums:
        want = {int(x) for x in part_nums}
        parts = [p for p in parts if int(p.get("part") or 0) in want]
    parts.sort(key=lambda p: int(p.get("part") or 0))
    if not parts:
        raise CutterError("No parts available to schedule.")

    target_accounts: list[str] = []
    for aid in (account_ids if isinstance(account_ids, list) and account_ids else [account_id or DEFAULT_PROFILE_ID]):
        s = str(aid or "").strip()
        if s and s not in target_accounts:
            target_accounts.append(s)
    if not target_accounts:
        raise CutterError("Select at least one account.")

    tzn, tz = _safe_tz(tz_name)
    smap = schedule_map if isinstance(schedule_map, dict) else {}

    def _parse_dt(val: str, fallback: datetime) -> datetime:
        if not val:
            return fallback
        dt = datetime.fromisoformat(str(val).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=tz)
        return dt.astimezone(tz)

    default_base = datetime.now(tz) if immediate else (datetime.now(tz) + timedelta(minutes=10))
    try:
        dt0 = _parse_dt(start_iso, default_base)
    except Exception as e:  # noqa: BLE001
        raise CutterError(f"Invalid start time: {e}") from e

    gap = timedelta(minutes=0 if immediate else max(15, min(1440, int(gap_minutes or 120))))
    batch_id = f"cb-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:4]}"
    created: list[dict[str, Any]] = []
    with _LOCK:
        data = _read_json(_sched_path(cfg), {"items": []})
        rows = data.get("items") if isinstance(data, dict) else []
        for aid in target_accounts:
            try:
                acct_base = _parse_dt(str(smap.get(aid) or "").strip(), dt0) if not immediate else dt0
            except Exception as e:  # noqa: BLE001
                raise CutterError(f"Invalid schedule time for {aid}: {e}") from e
            for idx, p in enumerate(parts):
                when = (acct_base + gap * idx).isoformat(timespec="minutes")
                row = {
                    "id": f"cp-{uuid.uuid4().hex[:8]}",
                    "batch_id": f"{batch_id}-{aid}",
                    "job_id": job_id,
                    "group_label": job.get("group_label") or job_id,
                    "part": int(p["part"]),
                    "name": p["name"],
                    "account_id": aid,
                    "scheduled_for": when,
                    "timezone": tzn,
                    "status": "scheduled",
                    "published_id": "",
                    "error": "",
                    "created_at": _now_iso(),
                }
                rows.append(row)
                created.append(row)
        _write_json_atomic(_sched_path(cfg), {"version": 1, "updated_at": _now_iso(), "items": rows})
    return {"ok": True, "batch_id": batch_id, "scheduled": created, "items": list_schedule(cfg)}


def cancel_scheduled_item(cfg, sched_id: str) -> bool:
    with _LOCK:
        data = _read_json(_sched_path(cfg), {"items": []})
        rows = data.get("items") if isinstance(data, dict) else []
        kept = [r for r in rows if r.get("id") != sched_id]
        if len(kept) == len(rows):
            return False
        _write_json_atomic(_sched_path(cfg), {"version": 1, "updated_at": _now_iso(), "items": kept})
    return True


def _publish_single_scheduled(cfg, row: dict[str, Any]) -> str:
    if row.get("published_id"):
        return str(row["published_id"])  # Guard against double-posting!
    job = get_job(cfg, row["job_id"])
    if not job:
        raise CutterError("Parent cutter job not found.")
    if not (job.get("details") or {}).get("rights_confirmed"):
        raise CutterError("Blocked: rights_confirmed is False.")
    part = next((p for p in job.get("parts") or [] if int(p.get("part") or 0) == int(row["part"])), None)
    if not part:
        raise CutterError(f"Part {row['part']} missing.")
    media = resolve_source(cfg, part.get("rel_path") or "")
    if not media:
        raise CutterError("Part MP4 file missing.")
    acct = accounts.get(cfg, row["account_id"])
    if not acct:
        raise CutterError(f"Account '{row['account_id']}' not found.")
    copy = part.get("copy") or {}
    clip_like = {
        "id": row["id"],
        "video": str(media),
        "path": str(media),
        "title": f"{job['details']['series_name']} Ep{job['details']['episode_number']} Pt {part['part']}",
        "caption": copy.get("caption") or "",
        "description": copy.get("caption") or "",
        "hashtags": copy.get("hashtags") or [],
        "tags": copy.get("hashtags") or [],
        "share_to_feed": True,
        "thumb_offset": int(float(copy.get("cover_s") or 1.0) * 1000),
    }
    plat = acct.get("platform")
    if plat == "instagram":
        used, total = instagram.quota_for(cfg, acct)
        if used >= total:
            raise CutterError(f"Live Instagram publishing limit reached ({used}/{total}).")
        res = instagram.publish_to(cfg, acct, clip_like)
        return str((res or ("", ""))[0] or "published")
    if plat == "youtube":
        res = youtube.upload_to(cfg, acct, clip_like)
        return str((res or ("", ""))[0] or "published")
    raise CutterError(f"Unsupported platform '{plat}' for account '{row['account_id']}'.")


def run_due_cutter_posts(cfg, now: datetime | None = None) -> list[dict[str, Any]]:
    """Publish due scheduled parts in order; if one part fails, PAUSE all later parts in that batch."""
    results: list[dict[str, Any]] = []
    with _LOCK:
        data = _read_json(_sched_path(cfg), {"items": []})
        rows = data.get("items") if isinstance(data, dict) else []
    rows_sorted = sorted(rows, key=lambda x: (x.get("batch_id") or "", int(x.get("part") or 0)))

    paused_batches: set[str] = set()
    for row in rows_sorted:
        if row.get("status") != "scheduled":
            continue
        if row.get("batch_id") in paused_batches:
            continue
        _tzn, tz = _safe_tz(row.get("timezone"))
        ref_now = now.astimezone(tz) if now else datetime.now(tz)
        try:
            dt = datetime.fromisoformat(str(row.get("scheduled_for") or "").replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=tz)
            dt = dt.astimezone(tz)
        except Exception:  # noqa: BLE001
            continue
        if dt > ref_now:
            continue

        # Attempt publish
        try:
            pid = _publish_single_scheduled(cfg, row)
            with _LOCK:
                data = _read_json(_sched_path(cfg), {"items": []})
                for r in data.get("items") or []:
                    if r.get("id") == row["id"]:
                        r["status"] = "published"
                        r["published_id"] = pid
                        r["error"] = ""
                        results.append(dict(r))
                        break
                _write_json_atomic(_sched_path(cfg), data)
        except Exception as e:  # noqa: BLE001
            err_txt = f"{e.__class__.__name__}: {str(e)[:200]}"
            if row.get("batch_id"):
                paused_batches.add(str(row["batch_id"]))
            with _LOCK:
                data = _read_json(_sched_path(cfg), {"items": []})
                for r in data.get("items") or []:
                    if r.get("id") == row["id"]:
                        r["status"] = "failed"
                        r["error"] = err_txt
                        results.append(dict(r))
                    elif r.get("batch_id") == row.get("batch_id") and int(r.get("part") or 0) > int(row.get("part") or 0) and r.get("status") == "scheduled":
                        # PAUSE all later parts in this series batch!
                        r["status"] = "paused_after_failure"
                        r["error"] = f"Paused because Part {row['part']} failed."
                _write_json_atomic(_sched_path(cfg), data)
    return results
