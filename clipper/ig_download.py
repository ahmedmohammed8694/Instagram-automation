"""Instagram video / reel downloader for the local review panel.

Uses yt-dlp (via platform_utils.find_bin) in a background thread so the
review HTTP server never blocks. Files are stored under
``<data_dir>/instagram_downloads/`` and metadata in ``<data_dir>/ig_downloads.json``.
"""
from __future__ import annotations

import json
import logging
import os
import re
import secrets
import shutil
import subprocess
import threading
import time
from pathlib import Path
from urllib.parse import urlparse

from .config import find_bin

log = logging.getLogger("clipper.ig_download")

IG_HOSTS = ("instagram.com", "instagr.am")
ID_RE = re.compile(r"^ig-[0-9]{8}-[0-9]{6}-[a-f0-9]{6}$")
PCT_RE = re.compile(r"\[download\]\s+(\d{1,3}(?:\.\d+)?)%")
SAFE_LABEL_RE = re.compile(r"[^A-Za-z0-9._-]+")
MAX_JOBS = 100
MAX_URL_LEN = 500
MAX_LABEL_LEN = 60

_lock = threading.Lock()


def downloads_dir(cfg) -> Path:
    return Path(cfg.data_dir) / "instagram_downloads"


def _jobs_path(cfg) -> Path:
    return Path(cfg.data_dir) / "ig_downloads.json"


def ytdlp_bin() -> str | None:
    return find_bin("yt-dlp")


def is_valid_ig_url(url: str) -> bool:
    if not isinstance(url, str):
        return False
    u_str = url.strip()
    if not u_str or len(u_str) > MAX_URL_LEN:
        return False
    u = urlparse(u_str)
    if u.scheme not in ("http", "https"):
        return False
    host = (u.hostname or "").lower()
    if not any(host == h or host.endswith("." + h) for h in IG_HOSTS):
        return False
    return bool(u.path and u.path != "/")


def _clean_label(label: str | None) -> str:
    if not isinstance(label, str):
        return ""
    s = re.sub(r"[\r\n\t]+", " ", label).strip()
    return s[:MAX_LABEL_LEN]


def _safe_filename(name: str, fallback: str) -> str:
    s = SAFE_LABEL_RE.sub("_", name).strip("._-")
    return (s[:60] if s else fallback) + ".mp4"


def _load_unlocked(cfg) -> list[dict]:
    p = _jobs_path(cfg)
    if not p.is_file():
        return []
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:  # noqa: BLE001
        log.warning("could not read %s", p, exc_info=True)
        return []


def _save_unlocked(cfg, jobs: list[dict]) -> None:
    p = _jobs_path(cfg)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(jobs, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, p)


def _update_job(cfg, job_id: str, **changes) -> dict | None:
    with _lock:
        jobs = _load_unlocked(cfg)
        for j in jobs:
            if j.get("id") == job_id:
                j.update(changes)
                _save_unlocked(cfg, jobs)
                return dict(j)
    return None


def list_jobs(cfg) -> list[dict]:
    with _lock:
        jobs = _load_unlocked(cfg)
    return sorted(jobs, key=lambda x: x.get("created_at", 0), reverse=True)


def get_file_path(cfg, job_id: str) -> tuple[Path, str] | None:
    if not ID_RE.match(job_id or ""):
        return None
    with _lock:
        jobs = _load_unlocked(cfg)
        job = next((j for j in jobs if j.get("id") == job_id), None)
    if not job or job.get("status") != "done":
        return None
    rel = job.get("file") or ""
    if not rel:
        return None
    base = downloads_dir(cfg).resolve()
    target = (base / rel).resolve()
    if base not in target.parents or not target.is_file():
        return None
    dl_name = _safe_filename(job.get("label") or job.get("title") or job_id, job_id)
    return target, dl_name


def _run_download(cfg, job_id: str, url: str, label: str) -> None:
    ytdlp = ytdlp_bin()
    if not ytdlp:
        _update_job(
            cfg,
            job_id,
            status="failed",
            error="yt-dlp is not installed. Run install or pip install yt-dlp.",
            progress=0,
        )
        return

    job_dir = downloads_dir(cfg) / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    out_tmpl = str(job_dir / "video.%(ext)s")

    _update_job(cfg, job_id, status="downloading", progress=2)

    cmd = [
        ytdlp,
        "--no-playlist",
        "--no-warnings",
        "--newline",
        "--print",
        "before_dl:__TITLE__:%(title)s",
        "-f",
        "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b",
        "--merge-output-format",
        "mp4",
        "-o",
        out_tmpl,
        url,
    ]

    last_lines: list[str] = []
    title = ""
    last_pct = 2.0
    try:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        assert proc.stdout is not None
        for raw in proc.stdout:
            line = raw.strip()
            if not line:
                continue
            if line.startswith("__TITLE__:"):
                t = line[len("__TITLE__:") :].strip()
                if t and t != "NA":
                    title = t[:120]
                    _update_job(cfg, job_id, title=title)
                continue
            m = PCT_RE.search(line)
            if m:
                try:
                    pct = max(last_pct, min(99.0, float(m.group(1))))
                    if pct - last_pct >= 2 or pct >= 99:
                        last_pct = pct
                        _update_job(cfg, job_id, progress=round(pct, 1))
                except ValueError:
                    pass
                continue
            last_lines.append(line)
            if len(last_lines) > 12:
                last_lines.pop(0)
        rc = proc.wait(timeout=300)
    except subprocess.TimeoutExpired:
        try:
            proc.kill()
        except Exception:  # noqa: BLE001
            pass
        _update_job(cfg, job_id, status="failed", error="Download timed out after 5 minutes.", progress=0)
        return
    except Exception as e:  # noqa: BLE001
        log.exception("ig download failed for %s", job_id)
        _update_job(cfg, job_id, status="failed", error=f"{e.__class__.__name__}: {e}", progress=0)
        return

    if rc != 0:
        err = " ".join(last_lines[-4:]).strip() or f"yt-dlp exited with code {rc}"
        if "login required" in err.lower() or "empty media response" in err.lower():
            err += " (Instagram may require login/cookies for this post, or it may be private.)"
        _update_job(cfg, job_id, status="failed", error=err[:400], progress=0)
        shutil.rmtree(job_dir, ignore_errors=True)
        return

    files = sorted(
        (p for p in job_dir.iterdir() if p.is_file() and p.suffix.lower() in (".mp4", ".mov", ".webm", ".mkv")),
        key=lambda p: p.stat().st_size,
        reverse=True,
    )
    if not files:
        _update_job(cfg, job_id, status="failed", error="No video file was saved by yt-dlp.", progress=0)
        shutil.rmtree(job_dir, ignore_errors=True)
        return

    chosen = files[0]
    rel = f"{job_id}/{chosen.name}"
    size = chosen.stat().st_size
    _update_job(
        cfg,
        job_id,
        status="done",
        progress=100,
        file=rel,
        size=size,
        title=title or label or job_id,
        finished_at=time.time(),
        error="",
    )


def submit(cfg, url: str, label: str | None = None) -> dict:
    if not is_valid_ig_url(url):
        raise ValueError("Paste a valid Instagram post or reel link (https://www.instagram.com/reel/...)")
    if not ytdlp_bin():
        raise RuntimeError("yt-dlp is not installed on this machine.")

    clean_url = url.strip()
    clean_lbl = _clean_label(label)
    ts = time.strftime("%Y%m%d-%H%M%S", time.localtime())
    job_id = f"ig-{ts}-{secrets.token_hex(3)}"
    job = {
        "id": job_id,
        "url": clean_url,
        "label": clean_lbl,
        "title": clean_lbl,
        "status": "queued",
        "progress": 0,
        "file": "",
        "size": 0,
        "error": "",
        "created_at": time.time(),
    }

    with _lock:
        jobs = _load_unlocked(cfg)
        jobs.append(job)
        if len(jobs) > MAX_JOBS:
            # prune oldest finished/failed entries only
            jobs.sort(key=lambda x: x.get("created_at", 0))
            while len(jobs) > MAX_JOBS:
                idx = next(
                    (i for i, j in enumerate(jobs) if j.get("status") in ("done", "failed")),
                    None,
                )
                if idx is None:
                    break
                old = jobs.pop(idx)
                old_dir = downloads_dir(cfg) / str(old.get("id", ""))
                if old_dir.is_dir():
                    shutil.rmtree(old_dir, ignore_errors=True)
        _save_unlocked(cfg, jobs)

    t = threading.Thread(
        target=_run_download,
        args=(cfg, job_id, clean_url, clean_lbl),
        name=f"igdl-{job_id}",
        daemon=True,
    )
    t.start()
    return job


def delete_job(cfg, job_id: str) -> bool:
    if not ID_RE.match(job_id or ""):
        raise ValueError("bad job id")
    found = False
    with _lock:
        jobs = _load_unlocked(cfg)
        kept = []
        for j in jobs:
            if j.get("id") == job_id:
                found = True
            else:
                kept.append(j)
        if found:
            _save_unlocked(cfg, kept)
    if not found:
        raise KeyError(job_id)
    job_dir = (downloads_dir(cfg) / job_id).resolve()
    base = downloads_dir(cfg).resolve()
    if base in job_dir.parents and job_dir.is_dir():
        shutil.rmtree(job_dir, ignore_errors=True)
    return True
