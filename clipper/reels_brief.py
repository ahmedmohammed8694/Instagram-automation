"""Step 3: Local sample video analyser & brief generator for the Reels tab.

Supports uploaded sample videos (`data/reels/samples/`) and saved videos (`data/clips/`,
`data/reels/downloads/`). Handles videos with NO speech and NO caption cleanly without failing.
Never uses scrapers or modifies original saved clip files.
"""
from __future__ import annotations

import json
import logging
import os
import re
import shutil
import subprocess
import tempfile
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import ai

log = logging.getLogger("clipper.reels_brief")
_LOCK = threading.RLock()
ALLOWED_EXTS = {".mp4", ".mov", ".webm", ".mkv"}
MAX_UPLOAD_BYTES = 120 * 1024 * 1024  # 120 MB safety cap


def _now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _data_dir(cfg) -> Path:
    base = getattr(cfg, "data_dir", None)
    if base is None:
        base = cfg.paths.data_dir
    d = Path(base)
    d.mkdir(parents=True, exist_ok=True)
    return d


def samples_dir(cfg) -> Path:
    d = _data_dir(cfg) / "reels" / "samples"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _briefs_path(cfg) -> Path:
    return _data_dir(cfg) / "reels" / "briefs.json"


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


def list_briefs(cfg) -> list[dict[str, Any]]:
    with _LOCK:
        data = _read_json(_briefs_path(cfg), {"briefs": []})
    rows = data.get("briefs") if isinstance(data, dict) else []
    return sorted(rows if isinstance(rows, list) else [], key=lambda x: x.get("created_at") or "", reverse=True)


def delete_brief(cfg, brief_id: str) -> bool:
    bid = str(brief_id or "").strip()
    with _LOCK:
        data = _read_json(_briefs_path(cfg), {"briefs": []})
        rows = data.get("briefs") if isinstance(data, dict) else []
        kept = [b for b in rows if b.get("id") != bid]
        if len(kept) == len(rows):
            return False
        _write_json_atomic(_briefs_path(cfg), {"version": 1, "updated_at": _now_iso(), "briefs": kept})
    return True


def list_saved_videos(cfg, limit: int = 40) -> list[dict[str, Any]]:
    """List saved MP4/MOV/WEBM files from samples, downloads, and clips (read-only)."""
    d = _data_dir(cfg)
    found: list[tuple[float, dict[str, Any]]] = []
    sources = [
        ("sample_upload", d / "reels" / "samples"),
        ("reels_download", d / "reels" / "downloads"),
        ("saved_clip", d / "clips"),
    ]
    for kind, root in sources:
        if not root.exists():
            continue
        for p in root.rglob("*"):
            if not p.is_file() or p.suffix.lower() not in ALLOWED_EXTS:
                continue
            try:
                st = p.stat()
            except OSError:
                continue
            rel = str(p.relative_to(d)).replace("\\", "/")
            found.append((st.st_mtime, {
                "rel_path": rel,
                "name": p.parent.name if p.name in ("clip.mp4", "prepared.mp4", "source.mp4") else p.name,
                "source_type": kind,
                "size_mb": round(st.st_size / 1e6, 2),
                "mtime": st.st_mtime,
            }))
    found.sort(key=lambda x: -x[0])
    return [row for _, row in found[:limit]]


def resolve_saved_path(cfg, rel_path: str) -> Path | None:
    """Safely resolve a relative path inside data_dir (blocks directory traversal)."""
    raw = str(rel_path or "").strip().replace("\\", "/").lstrip("/")
    if not raw or ".." in raw.split("/"):
        return None
    root = _data_dir(cfg).resolve()
    cand = (root / raw).resolve()
    try:
        cand.relative_to(root)
    except ValueError:
        return None
    if not cand.is_file() or cand.suffix.lower() not in ALLOWED_EXTS:
        return None
    return cand


def save_uploaded_sample(cfg, filename: str, raw_bytes: bytes) -> dict[str, Any]:
    """Save an uploaded sample video file into data/reels/samples/."""
    if not raw_bytes:
        raise ValueError("Uploaded file is empty.")
    if len(raw_bytes) > MAX_UPLOAD_BYTES:
        raise ValueError(f"File too large (max {MAX_UPLOAD_BYTES // (1024 * 1024)} MB).")
    safe_base = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(filename or "sample.mp4").name).strip("._") or "sample.mp4"
    ext = Path(safe_base).suffix.lower()
    if ext not in ALLOWED_EXTS:
        raise ValueError(f"Unsupported video format ({ext or 'none'}). Use MP4, MOV, WEBM, or MKV.")
    sid = f"smp-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:4]}"
    out = samples_dir(cfg) / f"{sid}_{safe_base}"
    out.write_bytes(raw_bytes)
    rel = str(out.relative_to(_data_dir(cfg))).replace("\\", "/")
    return {"id": sid, "rel_path": rel, "name": safe_base, "size_mb": round(len(raw_bytes) / 1e6, 2)}


def probe_video(path: Path) -> dict[str, Any]:
    """Read basic video metadata via ffprobe (returns defaults if unavailable)."""
    info: dict[str, Any] = {
        "duration_s": 0.0,
        "width": 0,
        "height": 0,
        "aspect_ratio": "Not available",
        "fps": 0.0,
        "has_audio": False,
    }
    fp = shutil.which("ffprobe")
    if not fp or not path.is_file():
        return info
    cmd = [
        fp, "-v", "error", "-print_format", "json",
        "-show_format", "-show_streams", str(path),
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        if proc.returncode != 0:
            return info
        data = json.loads(proc.stdout or "{}")
        fmt = data.get("format") or {}
        if fmt.get("duration") is not None:
            info["duration_s"] = round(float(fmt["duration"]), 1)
        for st in data.get("streams") or []:
            ctype = st.get("codec_type")
            if ctype == "video" and not info["width"]:
                w = int(st.get("width") or 0)
                h = int(st.get("height") or 0)
                info["width"] = w
                info["height"] = h
                if w and h:
                    r = w / h
                    if 0.50 <= r <= 0.62:
                        info["aspect_ratio"] = "9:16"
                    elif 0.75 <= r <= 0.85:
                        info["aspect_ratio"] = "4:5"
                    elif 0.95 <= r <= 1.05:
                        info["aspect_ratio"] = "1:1"
                    elif 1.70 <= r <= 1.85:
                        info["aspect_ratio"] = "16:9"
                    else:
                        info["aspect_ratio"] = f"{w}x{h}"
                rf = str(st.get("r_frame_rate") or "0/1")
                if "/" in rf:
                    num, den = rf.split("/", 1)
                    if float(den or 0) > 0:
                        info["fps"] = round(float(num or 0) / float(den), 1)
            elif ctype == "audio":
                info["has_audio"] = True
    except Exception as e:  # noqa: BLE001
        log.warning("ffprobe failed for %s: %s", path.name, e)
    return info


def transcribe_video(cfg, path: Path) -> str:
    """Attempt local Whisper transcription; returns '' cleanly on silence or missing binary/model."""
    try:
        cap_cfg = getattr(cfg, "captions", None)
        wbin = str(getattr(cap_cfg, "whisper_bin", "whisper-cli") or "whisper-cli")
        model = str(getattr(cap_cfg, "model", "") or "")
        exe = shutil.which(wbin) or (wbin if Path(wbin).is_file() else None)
        model_path = Path(os.path.expanduser(model)) if model else None
        if not exe or not model_path or not model_path.is_file():
            return ""
        ff = shutil.which("ffmpeg")
        if not ff:
            return ""
        with tempfile.TemporaryDirectory() as td:
            wav = Path(td) / "a.wav"
            r1 = subprocess.run(
                [ff, "-hide_banner", "-loglevel", "error", "-y", "-i", str(path), "-vn", "-ar", "16000", "-ac", "1", "-t", "90", str(wav)],
                capture_output=True, text=True, timeout=45,
            )
            if r1.returncode != 0 or not wav.is_file() or wav.stat().st_size < 1000:
                return ""
            r2 = subprocess.run(
                [exe, "-m", str(model_path), "-f", str(wav), "-nt", "-np"],
                capture_output=True, text=True, timeout=120,
            )
            txt = " ".join((r2.stdout or "").split()).strip()
            # Filter common Whisper blank markers
            if txt.lower() in ("[blank_audio]", "(silence)", "[silence]", ""):
                return ""
            return txt[:3000]
    except Exception as e:  # noqa: BLE001
        log.info("Whisper transcript skipped for %s: %s", path.name, e)
        return ""


def _build_scene_buckets(dur_s: float) -> list[dict[str, Any]]:
    if dur_s <= 0:
        return [{"start_s": 0.0, "end_s": 3.0, "summary": "Opening hook"}, {"start_s": 3.0, "end_s": 15.0, "summary": "Main moment / body"}]
    d = round(dur_s, 1)
    hook_end = min(3.0, d)
    scenes = [{"start_s": 0.0, "end_s": hook_end, "summary": "Opening hook (first 3 seconds)"}]
    if d > 3.0:
        mid_end = round(min(d, max(hook_end + 1.0, d * 0.72)), 1)
        scenes.append({"start_s": hook_end, "end_s": mid_end, "summary": "Main action / story progression"})
        if d > mid_end:
            scenes.append({"start_s": mid_end, "end_s": d, "summary": "Payoff / ending / CTA"})
    return scenes


def _extract_json_obj(text: str) -> dict[str, Any] | None:
    if not text:
        return None
    t = re.sub(r"^```[a-zA-Z]*\s*|\s*```$", "", text.strip())
    dec = json.JSONDecoder()
    for m in re.finditer(r"\{", t):
        try:
            obj, _ = dec.raw_decode(t[m.start():])
            if isinstance(obj, dict):
                return obj
        except ValueError:
            continue
    return None


def _ensure_opinion_label(text: str) -> str:
    s = str(text or "").strip()
    if not s:
        return "Opinion: Strong opening visual pacing and concise length may help hold viewer attention."
    if not s.lower().startswith("opinion:"):
        return "Opinion: " + s
    return s


def _fallback_brief(meta: dict[str, Any], probe: dict[str, Any], transcript: str) -> dict[str, Any]:
    dur = float(probe.get("duration_s") or 0)
    caption = str(meta.get("caption") or "").strip()
    title = str(meta.get("title") or meta.get("name") or "Sample video").strip()
    niche = str(meta.get("niche") or "general").strip() or "general"
    tags = [("#" + t) for t in re.findall(r"#([A-Za-z0-9_]{2,35})", caption)][:12]
    if not tags:
        clean_n = re.sub(r"[^a-z0-9]", "", niche.lower()) or "reels"
        tags = [f"#{clean_n}", "#reels", "#shorts", "#viral"]
    words = [w for w in re.findall(r"[A-Za-z]{4,20}", f"{title} {caption} {transcript}".lower())
             if w not in {"this", "that", "with", "from", "your", "have", "what", "when", "just", "will"}]
    kws = list(dict.fromkeys(words))[:8] or [niche, "highlights", "reels"]
    has_speech = bool(transcript)
    audio_type = "No audio track detected" if not probe.get("has_audio") else ("Speech / voiceover" if has_speech else "Music / game / ambient audio (no speech detected)")
    hook_spoken = transcript[:120] if has_speech else "None detected (silent or non-speech opening)"
    hook_text = caption.splitlines()[0][:100] if caption else "Not available (no caption provided)"
    return {
        "topic": title[:100],
        "niche": niche,
        "target_viewer": f"Viewers interested in {niche} short-form Reels",
        "hook": {
            "spoken_words": hook_spoken,
            "on_screen_text": hook_text,
            "visual": f"{probe.get('aspect_ratio', 'Not available')} opening frame; inspect visually in player.",
        },
        "scenes": _build_scene_buckets(dur),
        "transcript": transcript if has_speech else "Not available (no speech detected)",
        "editing_style": "Fast vertical short-form edit" if dur and dur <= 35 else "Standard short-form edit",
        "pacing": "Fast / punchy" if dur and dur <= 30 else ("Medium" if dur and dur <= 55 else "Extended"),
        "audio_type": audio_type,
        "caption": caption if caption else "Not available (no caption provided)",
        "hashtags": tags,
        "call_to_action": "Follow for more / ask viewers a quick question in the comments.",
        "why_it_may_work": _ensure_opinion_label(
            f"Concise length ({dur:.0f}s) and vertical framing ({probe.get('aspect_ratio')}) fit Reels retention habits."
            if dur else "Vertical short-form framing fits Reels discovery habits."
        ),
        "original_idea": f"Create your own original {niche} take on '{title[:60]}' with a 2-second visual hook and your own commentary.",
        "script_outline": [
            "0-3s: Start directly with the peak moment or bold question.",
            "3-18s: Show the core sequence with tight cuts and on-screen captions.",
            "18s-end: Deliver the payoff and end with a question CTA.",
        ],
        "search_keywords": kws,
        "search_hashtags": tags[:8],
        "ai_used": False,
    }


def generate_brief(
    cfg,
    video_path: Path,
    *,
    caption: str = "",
    title: str = "",
    creator: str = "",
    niche: str = "",
    source_url: str = "",
    source_type: str = "saved",
    rel_path: str = "",
    run_whisper: bool = True,
) -> dict[str, Any]:
    """Generate and persist a structured creative brief for one sample video."""
    if not video_path.is_file():
        raise FileNotFoundError(f"Video file not found: {video_path}")
    probe = probe_video(video_path)
    transcript = transcribe_video(cfg, video_path) if (run_whisper and probe.get("has_audio")) else ""
    meta = {
        "name": video_path.name,
        "title": title or video_path.stem,
        "caption": caption,
        "creator": creator,
        "niche": niche,
        "source_url": source_url,
    }
    brief_body = _fallback_brief(meta, probe, transcript)
    try:
        prompt = (
            "Create a concise creative brief for a sample short-form video (Instagram Reel).\n"
            f"Title: {meta['title']} | Niche: {niche or 'unspecified'} | Duration: {probe['duration_s']}s | "
            f"Aspect: {probe['aspect_ratio']} | Has audio: {probe['has_audio']}\n"
            f"Caption: {caption[:600] or '(none)'}\n"
            f"Transcript: {transcript[:1200] or '(no speech detected)'}\n\n"
            "Return ONLY valid JSON with these exact keys:\n"
            '{"topic":"","niche":"","target_viewer":"","hook":{"spoken_words":"","on_screen_text":"","visual":""},'
            '"scenes":[{"start_s":0,"end_s":3,"summary":""}],"editing_style":"","pacing":"","audio_type":"",'
            '"call_to_action":"","why_it_may_work":"Opinion: ...","original_idea":"","script_outline":["",""],'
            '"search_keywords":[""],"search_hashtags":["#tag"]}\n'
            "Do NOT invent metrics. Prefix why_it_may_work with 'Opinion: '."
        )
        raw = ai.run_claude_raw(cfg, prompt)
        obj = _extract_json_obj(raw or "")
        if obj:
            hook = obj.get("hook") if isinstance(obj.get("hook"), dict) else brief_body["hook"]
            tags = [str(t).strip() for t in (obj.get("search_hashtags") or brief_body["search_hashtags"]) if str(t).strip()]
            tags = [t if t.startswith("#") else "#" + t for t in tags][:12]
            brief_body.update({
                "topic": str(obj.get("topic") or brief_body["topic"]).strip()[:160],
                "niche": str(obj.get("niche") or brief_body["niche"]).strip()[:60],
                "target_viewer": str(obj.get("target_viewer") or brief_body["target_viewer"]).strip()[:200],
                "hook": {
                    "spoken_words": str(hook.get("spoken_words") or brief_body["hook"]["spoken_words"]).strip()[:240],
                    "on_screen_text": str(hook.get("on_screen_text") or brief_body["hook"]["on_screen_text"]).strip()[:240],
                    "visual": str(hook.get("visual") or brief_body["hook"]["visual"]).strip()[:240],
                },
                "scenes": obj.get("scenes") if isinstance(obj.get("scenes"), list) and obj["scenes"] else brief_body["scenes"],
                "editing_style": str(obj.get("editing_style") or brief_body["editing_style"]).strip()[:160],
                "pacing": str(obj.get("pacing") or brief_body["pacing"]).strip()[:100],
                "audio_type": str(obj.get("audio_type") or brief_body["audio_type"]).strip()[:140],
                "call_to_action": str(obj.get("call_to_action") or brief_body["call_to_action"]).strip()[:200],
                "why_it_may_work": _ensure_opinion_label(obj.get("why_it_may_work") or brief_body["why_it_may_work"]),
                "original_idea": str(obj.get("original_idea") or brief_body["original_idea"]).strip()[:300],
                "script_outline": [str(x).strip() for x in (obj.get("script_outline") or brief_body["script_outline"]) if str(x).strip()][:8],
                "search_keywords": [str(x).strip() for x in (obj.get("search_keywords") or brief_body["search_keywords"]) if str(x).strip()][:12],
                "search_hashtags": tags or brief_body["search_hashtags"],
                "ai_used": True,
            })
    except Exception as e:  # noqa: BLE001
        log.info("Brief AI fallback for %s: %s", video_path.name, e)

    rec = {
        "id": f"brf-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:4]}",
        "file_name": video_path.name,
        "rel_path": rel_path,
        "source_type": source_type,
        "source_url": source_url,
        "creator": creator,
        "probe": probe,
        "created_at": _now_iso(),
        **brief_body,
    }
    with _LOCK:
        data = _read_json(_briefs_path(cfg), {"briefs": []})
        rows = data.get("briefs") if isinstance(data, dict) else []
        rows.append(rec)
        _write_json_atomic(_briefs_path(cfg), {"version": 1, "updated_at": _now_iso(), "briefs": rows[-50:]})
    return rec
