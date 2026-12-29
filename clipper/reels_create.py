"""Create 3 to 6 similar original Reels/Shorts from selected sample details + owned/saved video sources.

Strictly compliant:
- Uses ONLY owned / saved local videos (`data/clips/`, `data/reels/samples/`, or licensed `data/reels/downloads/`).
- Never downloads or reposts other creators' unlicensed Instagram Reels.
- Runs each created video through the existing 9:16 vertical, <=59s, loudnorm, and watermark pipeline.
- Every generated video enters `4. Review Queue` with `review_status='review_pending'` — NOTHING posts without approval.
"""
from __future__ import annotations

import logging
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import reels, reels_brief

log = logging.getLogger("clipper.reels_create")
MIN_BATCH = 3
MAX_BATCH = 6


def _now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _extract_profile(cfg, sample_ref: str) -> dict[str, Any]:
    """Load topic, hashtags, keywords, winning pattern, target duration, and niche from sample/analysis/brief."""
    ref = str(sample_ref or "").strip()
    kind, _, sid = ref.partition(":")
    profile: dict[str, Any] = {
        "ref_label": ref or "Default",
        "niche": "",
        "language": "en",
        "keywords": [],
        "hashtags": [],
        "winning_pattern": "Strong opening hook inside the first 3 seconds, tight pacing, and a comment-prompting CTA.",
        "target_seconds": 45,
        "analysis_id": "",
        "target_platforms": ["instagram", "youtube"],
    }
    if kind == "set" and sid:
        s = reels.get_set(cfg, sid)
        if s:
            profile["ref_label"] = f"Sample set: {s.get('name') or sid}"
            profile["niche"] = s.get("niche") or ""
            profile["language"] = s.get("language") or "en"
            profile["target_platforms"] = s.get("target_platforms") or ["instagram", "youtube"]
            tags, kws = reels._extract_hashtags_and_words(s.get("links") or [])
            profile["hashtags"] = tags
            profile["keywords"] = kws
            profile["analysis_id"] = s.get("last_analysis_id") or ""
    elif kind == "ana" and sid:
        a = next((x for x in reels.list_analyses(cfg) if x.get("id") == sid), None)
        if a:
            profile["ref_label"] = f"Analysis: {a.get('set_name') or sid}"
            profile["niche"] = a.get("niche") or ""
            profile["language"] = a.get("language") or "en"
            profile["target_platforms"] = a.get("target_platforms") or ["instagram", "youtube"]
            profile["hashtags"] = list(a.get("hashtags") or [])
            svp = a.get("similar_video_profile") or {}
            profile["keywords"] = list(svp.get("keywords") or a.get("keywords") or [])
            profile["winning_pattern"] = a.get("winning_pattern") or profile["winning_pattern"]
            profile["target_seconds"] = max(15, min(59, int(svp.get("max_seconds") or 45)))
            profile["analysis_id"] = a.get("id") or ""
    elif kind == "brf" and sid:
        b = next((x for x in reels_brief.list_briefs(cfg) if x.get("id") == sid), None)
        if b:
            profile["ref_label"] = f"Brief: {b.get('topic') or b.get('file_name') or sid}"
            profile["niche"] = b.get("niche") or ""
            profile["hashtags"] = list(b.get("search_hashtags") or b.get("hashtags") or [])
            profile["keywords"] = list(b.get("search_keywords") or [])
            dur = float((b.get("probe") or {}).get("duration_s") or 45)
            profile["target_seconds"] = max(15, min(59, int(round(dur))))
            profile["winning_pattern"] = b.get("why_it_may_work") or profile["winning_pattern"]
    return profile


def _pick_source_videos(cfg, count: int, rel_paths: list[str] | None = None) -> list[dict[str, Any]]:
    """Select `count` valid owned/saved source videos."""
    chosen: list[dict[str, Any]] = []
    if rel_paths:
        for rp in rel_paths:
            p = reels_brief.resolve_saved_path(cfg, rp)
            if p and p.is_file():
                chosen.append({"path": p, "rel_path": rp, "name": p.stem, "source_type": "selected_saved"})
            if len(chosen) >= count:
                break
        if chosen:
            return chosen

    saved = reels_brief.list_saved_videos(cfg, limit=60)
    for row in saved:
        p = reels_brief.resolve_saved_path(cfg, row.get("rel_path") or "")
        if p and p.is_file():
            chosen.append({"path": p, "rel_path": row["rel_path"], "name": row.get("name") or p.stem, "source_type": row.get("source_type") or "saved_clip"})
        if len(chosen) >= count:
            break
    return chosen


def create_similar_batch(
    cfg,
    *,
    sample_ref: str = "",
    count: int = 3,
    rel_paths: list[str] | None = None,
) -> dict[str, Any]:
    """Create 3 to 6 vertical Reels/Shorts inspired by the selected sample and queue them for approval."""
    try:
        n = int(count)
    except (TypeError, ValueError):
        raise reels.ReelsError("Video count must be a number between 3 and 6.") from None
    if n < MIN_BATCH or n > MAX_BATCH:
        raise reels.ReelsError(f"Choose between {MIN_BATCH} and {MAX_BATCH} videos to create per batch.")

    profile = _extract_profile(cfg, sample_ref)
    sources = _pick_source_videos(cfg, n, rel_paths=rel_paths)
    if not sources:
        raise reels.ReelsError(
            "No saved local videos found in data/clips/, data/reels/samples/, or data/reels/downloads/. "
            "Clip a stream or upload your own sample video first."
        )

    target_s = max(15, min(59, int(profile.get("target_seconds") or 45)))
    created_items: list[dict[str, Any]] = []
    errors: list[str] = []

    for idx in range(n):
        src = sources[idx % len(sources)]
        src_path: Path = src["path"]
        item_id = f"ri-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:4]}"
        item_dir = reels.downloads_dir(cfg) / item_id
        item_dir.mkdir(parents=True, exist_ok=True)
        prep_path = item_dir / "prepared.mp4"

        ok, note = reels._process_video_pipeline(cfg, src_path, prep_path, max_seconds=target_s)
        if not prep_path.exists():
            errors.append(f"Video {idx + 1} ({src['name']}): {note}")
            continue

        title_hint = f"{src['name']} — {profile.get('niche') or 'Reel'} #{idx + 1}"[:120]
        item = {
            "id": item_id,
            "match_id": f"create-{idx + 1}",
            "url": "",
            "platform": "instagram",
            "title": title_hint,
            "creator": "Your Channel (original)",
            "thumbnail": "",
            "duration_seconds": target_s,
            "license": "owned",
            "license_label": "Owned by you (created from sample)",
            "permission_status": "owned",
            "permission_note": f"Created as video {idx + 1} of {n} inspired by {profile['ref_label']} from local source {src['rel_path']}.",
            "analysis_id": profile.get("analysis_id") or "",
            "source_file": str(src_path),
            "prepared_file": str(prep_path),
            "pipeline_status": "ready" if ok else "raw_ready",
            "pipeline_note": note,
            "review_status": "review_pending",  # NEVER auto-posts without user approval
            "created_at": _now_iso(),
            "updated_at": _now_iso(),
        }
        reels._write_json_atomic(item_dir / "record.json", {
            "source_local_file": src["rel_path"],
            "inspired_by": profile["ref_label"],
            "license": "owned",
            "permission_status": "owned",
            "created_at": item["created_at"],
        })
        created_items.append(item)

    if not created_items:
        raise reels.ReelsError("Could not create any videos: " + "; ".join(errors[:2]))

    with reels._LOCK:
        items = reels._load_items_unlocked(cfg)
        items.extend(created_items)
        reels._save_items_unlocked(cfg, items)

    # Auto-generate editable hook, caption, hashtags & settings for each created item
    final_items: list[dict[str, Any]] = []
    for it in created_items:
        try:
            final_items.append(reels.generate_item_copy(cfg, it["id"]))
        except Exception:  # noqa: BLE001
            final_items.append(it)

    return {
        "ok": True,
        "requested": n,
        "created_count": len(final_items),
        "inspired_by": profile["ref_label"],
        "message": f"Created {len(final_items)} video(s) in Review Queue. Nothing posts until you click Approve.",
        "created": final_items,
        "errors": errors,
        "items": reels.list_items(cfg),
    }
