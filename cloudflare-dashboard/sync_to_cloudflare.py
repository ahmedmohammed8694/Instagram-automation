"""Sync Operator Clipper's local SQLite clips + optional media files to the Cloudflare Dashboard Worker.

Usage:
  set CLIPPER_CF_URL=https://operator-clipper-dashboard.<your-subdomain>.workers.dev
  set CLIPPER_CF_TOKEN=<your-SYNC_TOKEN>
  python cloudflare-dashboard/sync_to_cloudflare.py [--with-videos] [--limit 50]
"""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB = ROOT / "data" / "clips.db"


def http_json(url: str, method: str, payload: object, token: str) -> dict:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Content-Type": "application/json",
            "X-Sync-Token": token,
            "User-Agent": "operator-clipper-sync/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def upload_file(base_url: str, key: str, path: Path, content_type: str, token: str) -> str:
    url = f"{base_url.rstrip('/')}/api/upload/{key}"
    data = path.read_bytes()
    req = urllib.request.Request(
        url,
        data=data,
        method="PUT",
        headers={
            "Content-Type": content_type,
            "X-Sync-Token": token,
            "User-Agent": "operator-clipper-sync/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        res = json.loads(resp.read().decode("utf-8"))
        return str(res.get("key", key))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=str(DEFAULT_DB), help="Path to Operator Clipper SQLite database")
    ap.add_argument("--with-videos", action="store_true", help="Also upload MP4 clip files to R2")
    ap.add_argument("--limit", type=int, default=50, help="Max newest clips to sync")
    args = ap.parse_args()

    base_url = os.environ.get("CLIPPER_CF_URL", "").strip().rstrip("/")
    token = os.environ.get("CLIPPER_CF_TOKEN", "").strip()
    if not base_url or not token:
        raise SystemExit("Set CLIPPER_CF_URL and CLIPPER_CF_TOKEN environment variables first.")

    db_path = Path(args.db)
    if not db_path.exists():
        raise SystemExit(f"Database not found: {db_path} (start Operator Clipper once so it creates clips.db).")

    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT * FROM clips ORDER BY COALESCE(created_wall, 0) DESC LIMIT ?",
        (args.limit,),
    ).fetchall()
    conn.close()

    if not rows:
        print("No clips in local database yet.")
        return

    payload = []
    for r in rows:
        d = dict(r)
        cid = str(d["id"])
        thumb_key = None
        video_key = None

        thumb_path = Path(d["thumb"]) if d.get("thumb") else None
        if thumb_path and thumb_path.is_file():
            thumb_key = upload_file(base_url, f"thumbs/{cid}.jpg", thumb_path, "image/jpeg", token)

        if args.with_videos:
            vid_path = Path(d["path"]) if d.get("path") else None
            if vid_path and vid_path.is_file():
                video_key = upload_file(base_url, f"videos/{cid}.mp4", vid_path, "video/mp4", token)

        payload.append(
            {
                "id": cid,
                "channel": d.get("channel"),
                "display_name": d.get("display_name"),
                "platform": d.get("platform"),
                "niche": d.get("niche"),
                "game": d.get("game"),
                "title": d.get("title"),
                "description": d.get("description"),
                "status": d.get("status") or "pending",
                "score": d.get("score"),
                "brain_score": d.get("brain_score"),
                "duration": d.get("duration"),
                "youtube_url": d.get("url"),
                "instagram_url": d.get("ig_url"),
                "ig_status": d.get("ig_status"),
                "video_key": video_key,
                "thumb_key": thumb_key,
                "origin": d.get("origin"),
                "created_wall": d.get("created_wall"),
            }
        )

    res = http_json(f"{base_url}/api/clips", "POST", payload, token)
    print("Synced to Cloudflare:", res)


if __name__ == "__main__":
    main()
