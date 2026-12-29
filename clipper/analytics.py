"""Unified Account Analytics & Viral-vs-Flop Study backend.

Reads all connected YouTube & Instagram accounts via official APIs (reusing `clipper.accounts`,
`clipper.instagram`, and `clipper.youtube` — zero secrets stored or returned), caches snapshots in
`<data_dir>/analytics.json`, flags Viral / Rising / Normal / Underperforming videos relative to
each account's median performance, and runs an AI (or statistical fallback) study explaining *why*
top videos took off and how to apply those lessons to future posts.
"""
from __future__ import annotations

import json
import logging
import os
import re
import statistics
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from . import accounts, ai

log = logging.getLogger("clipper.analytics")

_LOCK = threading.RLock()
DEFAULT_TIMEZONE = "Asia/Kolkata"
_FALLBACK_OFFSETS = {
    "Asia/Kolkata": timedelta(hours=5, minutes=30),
    "UTC": timedelta(0),
}


def _safe_tz(tz_name: str | None):
    name = str(tz_name or DEFAULT_TIMEZONE).strip() or DEFAULT_TIMEZONE
    try:
        return name, ZoneInfo(name)
    except Exception:  # noqa: BLE001
        return name, timezone(_FALLBACK_OFFSETS.get(name, timedelta(hours=5, minutes=30)), name=name)


def _now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _data_dir(cfg) -> Path:
    base = getattr(cfg, "data_dir", None)
    if base is None:
        base = cfg.paths.data_dir
    d = Path(base)
    d.mkdir(parents=True, exist_ok=True)
    return d


def _store_path(cfg) -> Path:
    return _data_dir(cfg) / "analytics.json"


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


def _iso_duration_s(iso: str) -> int:
    m = re.match(r"^PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$", str(iso or ""))
    if not m:
        return 0
    return int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60 + int(m.group(3) or 0)


def _eng_score(v: dict[str, Any]) -> float:
    return (
        float(v.get("views") or 0) * 1.0
        + float(v.get("likes") or 0) * 5.0
        + float(v.get("comments") or 0) * 12.0
        + float(v.get("shares") or 0) * 18.0
        + float(v.get("saves") or 0) * 14.0
    )


def _eng_rate(v: dict[str, Any]) -> float:
    views = float(v.get("views") or 0)
    if views <= 0:
        return 0.0
    eng = (
        float(v.get("likes") or 0)
        + float(v.get("comments") or 0)
        + float(v.get("shares") or 0)
        + float(v.get("saves") or 0)
    )
    return round((eng / views) * 100.0, 2)


def _diagnose_reasons(v: dict[str, Any], median_views: float, median_er: float, best_hours: set[int], tz) -> list[str]:
    reasons: list[str] = []
    views = float(v.get("views") or 0)
    er = float(v.get("engagement_rate") or 0)
    comments = int(v.get("comments") or 0)
    shares = int(v.get("shares") or 0)
    saves = int(v.get("saves") or 0)
    dur = v.get("duration_s")
    title = str(v.get("title") or "")
    if median_views > 0 and views >= median_views * 2.5:
        reasons.append("Strong reach (≥2.5× median)")
    elif median_views > 0 and views < median_views * 0.5:
        reasons.append("Low reach (<0.5× median)")
    if median_er > 0 and er >= median_er * 1.35:
        reasons.append(f"High engagement ({er:.1f}%)")
    elif median_er > 0 and er < median_er * 0.6 and views > 0:
        reasons.append(f"Weak engagement ({er:.1f}%)")
    if shares + saves > 0:
        reasons.append(f"High share/save signal ({shares + saves})")
    if comments == 0 and views >= 50:
        reasons.append("No comments — add a question CTA")
    if "?" in title or "!" in title:
        reasons.append("Hook punctuation in title")
    if isinstance(dur, (int, float)) and dur > 0:
        if dur <= 35:
            reasons.append("Short & punchy (≤35s)")
        elif dur >= 58:
            reasons.append("Near/over 60s length")
    ts = str(v.get("published_at") or "")
    if ts and best_hours:
        try:
            dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            hr = dt.astimezone(tz).hour
            if hr in best_hours:
                reasons.append("Posted in peak hour")
            else:
                reasons.append("Posted outside peak hours")
        except Exception:  # noqa: BLE001
            pass
    return reasons[:4]


def _rank_slots(videos: list[dict[str, Any]], tz, tz_name: str) -> list[dict[str, Any]]:
    buckets: dict[tuple[int, int], list[float]] = {}
    for v in videos:
        ts = str(v.get("published_at") or "")
        if not ts:
            continue
        try:
            dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            local = dt.astimezone(tz)
        except Exception:  # noqa: BLE001
            continue
        buckets.setdefault((local.weekday(), local.hour), []).append(float(v.get("score") or 0))
    days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    ranked = []
    for (wd, hr), vals in buckets.items():
        ranked.append((sum(vals) / len(vals), len(vals), wd, hr))
    ranked.sort(key=lambda x: (-x[0], -x[1], x[2], x[3]))
    out = []
    for avg, cnt, wd, hr in ranked[:6]:
        h12 = f"{(hr % 12) or 12}:00 {'AM' if hr < 12 else 'PM'}"
        out.append({
            "day": days[wd],
            "weekday": wd,
            "hour": hr,
            "time_label": f"{days[wd]} {h12}",
            "timezone": tz_name,
            "avg_score": round(avg, 1),
            "sample_count": cnt,
        })
    return out


def _tag_videos_and_summarize(videos: list[dict[str, Any]], tz, tz_name: str) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Compute relative viral tier (viral/rising/normal/underperforming) per account median."""
    by_acct: dict[str, list[dict[str, Any]]] = {}
    for v in videos:
        v["score"] = round(_eng_score(v), 1)
        v["engagement_rate"] = _eng_rate(v)
        by_acct.setdefault(str(v.get("account_id") or ""), []).append(v)

    overall_slots = _rank_slots(videos, tz, tz_name)
    best_hours = {s["hour"] for s in overall_slots[:3]}

    for aid, rows in by_acct.items():
        views_list = [float(r.get("views") or 0) for r in rows if float(r.get("views") or 0) > 0]
        er_list = [float(r.get("engagement_rate") or 0) for r in rows if float(r.get("views") or 0) > 0]
        med_v = float(statistics.median(views_list)) if views_list else 0.0
        med_er = float(statistics.median(er_list)) if er_list else 0.0
        for r in rows:
            vw = float(r.get("views") or 0)
            ratio = (vw / med_v) if med_v > 0 else 1.0
            r["median_ratio"] = round(ratio, 2)
            if med_v > 0 and ratio >= 2.5:
                r["tier"] = "viral"
            elif med_v > 0 and ratio >= 1.4:
                r["tier"] = "rising"
            elif med_v > 0 and ratio < 0.5:
                r["tier"] = "underperforming"
            else:
                r["tier"] = "normal"
            r["reasons"] = _diagnose_reasons(r, med_v, med_er, best_hours, tz)

    videos_sorted = sorted(videos, key=lambda x: (-float(x.get("score") or 0), str(x.get("published_at") or "")))
    totals = {
        "videos": len(videos_sorted),
        "views": sum(int(v.get("views") or 0) for v in videos_sorted),
        "likes": sum(int(v.get("likes") or 0) for v in videos_sorted),
        "comments": sum(int(v.get("comments") or 0) for v in videos_sorted),
        "shares": sum(int(v.get("shares") or 0) for v in videos_sorted),
        "saves": sum(int(v.get("saves") or 0) for v in videos_sorted),
        "viral": sum(1 for v in videos_sorted if v.get("tier") == "viral"),
        "rising": sum(1 for v in videos_sorted if v.get("tier") == "rising"),
        "underperforming": sum(1 for v in videos_sorted if v.get("tier") == "underperforming"),
    }
    avg_er = round(sum(float(v.get("engagement_rate") or 0) for v in videos_sorted) / max(len(videos_sorted), 1), 2) if videos_sorted else 0.0
    totals["avg_engagement_rate"] = avg_er
    return videos_sorted, {"totals": totals, "best_slots": overall_slots}


def _empty_state() -> dict[str, Any]:
    return {
        "version": 1,
        "last_updated": "",
        "timezone": DEFAULT_TIMEZONE,
        "accounts": [],
        "videos": [],
        "totals": {
            "videos": 0, "views": 0, "likes": 0, "comments": 0, "shares": 0, "saves": 0,
            "viral": 0, "rising": 0, "underperforming": 0, "avg_engagement_rate": 0.0,
        },
        "best_slots": [],
        "studies": {},
        "notes": [],
    }


def _connected_accounts_pub(cfg) -> list[dict[str, Any]]:
    out = []
    for a in accounts.list(cfg):
        pub = accounts.public(cfg, a)
        out.append({
            "id": str(pub.get("id") or ""),
            "name": str(pub.get("name") or pub.get("id") or ""),
            "handle": str(pub.get("handle") or ""),
            "platform": str(pub.get("platform") or ""),
            "enabled": bool(pub.get("enabled", True)),
            "state": str(pub.get("state") or ""),
        })
    return out


def get_dashboard(cfg, account_id: str = "") -> dict[str, Any]:
    """Return cached analytics snapshot, optionally filtered to one account_id."""
    with _LOCK:
        raw = _read_json(_store_path(cfg), None)
    base = _empty_state()
    if isinstance(raw, dict):
        base.update(raw)
    live_accts = _connected_accounts_pub(cfg)
    # Merge cached followers/counts onto live account list
    cached_map = {str(a.get("id") or ""): a for a in (base.get("accounts") or []) if isinstance(a, dict)}
    merged_accts = []
    for la in live_accts:
        ca = cached_map.get(la["id"], {})
        merged_accts.append({
            **la,
            "followers": ca.get("followers"),
            "video_count": ca.get("video_count", 0),
            "total_views": ca.get("total_views", 0),
            "median_views": ca.get("median_views", 0),
            "viral_count": ca.get("viral_count", 0),
            "error": ca.get("error", ""),
        })

    aid = str(account_id or "").strip()
    tzn, tz = _safe_tz(base.get("timezone"))
    videos = list(base.get("videos") or [])
    if aid and aid != "all":
        videos = [v for v in videos if str(v.get("account_id") or "") == aid]
        filtered_totals = {
            "videos": len(videos),
            "views": sum(int(v.get("views") or 0) for v in videos),
            "likes": sum(int(v.get("likes") or 0) for v in videos),
            "comments": sum(int(v.get("comments") or 0) for v in videos),
            "shares": sum(int(v.get("shares") or 0) for v in videos),
            "saves": sum(int(v.get("saves") or 0) for v in videos),
            "viral": sum(1 for v in videos if v.get("tier") == "viral"),
            "rising": sum(1 for v in videos if v.get("tier") == "rising"),
            "underperforming": sum(1 for v in videos if v.get("tier") == "underperforming"),
            "avg_engagement_rate": round(sum(float(v.get("engagement_rate") or 0) for v in videos) / max(len(videos), 1), 2) if videos else 0.0,
        }
        best_slots = _rank_slots(videos, tz, tzn)
        acct_followers = next((a.get("followers") for a in merged_accts if a["id"] == aid), None)
        filtered_totals["followers"] = acct_followers
    else:
        filtered_totals = dict(base.get("totals") or _empty_state()["totals"])
        f_vals = [int(a["followers"]) for a in merged_accts if isinstance(a.get("followers"), (int, float))]
        filtered_totals["followers"] = sum(f_vals) if f_vals else None
        best_slots = list(base.get("best_slots") or [])

    studies = base.get("studies") if isinstance(base.get("studies"), dict) else {}
    study_key = aid if (aid and aid != "all") else "all"
    viral_videos = [v for v in videos if v.get("tier") in ("viral", "rising")][:8]
    if not viral_videos and videos:
        viral_videos = videos[:5]
    flop_videos = sorted(
        [v for v in videos if v.get("tier") == "underperforming"] or videos[-5:],
        key=lambda x: float(x.get("views") or 0),
    )[:8]

    return {
        "ok": True,
        "selected_account": study_key,
        "last_updated": base.get("last_updated", ""),
        "timezone": tzn,
        "accounts": merged_accts,
        "totals": filtered_totals,
        "best_slots": best_slots,
        "viral_videos": viral_videos,
        "underperforming_videos": flop_videos,
        "videos": videos,
        "study": studies.get(study_key),
        "study_logs": list(base.get("study_history") or [])[:15],
        "notes": list(base.get("notes") or []),
    }


def refresh_all(cfg, tz_name: str | None = None, limit_per_account: int = 30) -> dict[str, Any]:
    """Fetch fresh metrics for every connected YouTube & Instagram account via official APIs."""
    tzn, tz = _safe_tz(tz_name)
    all_accts = accounts.list(cfg)
    videos: list[dict[str, Any]] = []
    acct_summaries: list[dict[str, Any]] = []
    notes: list[str] = []

    for acct in all_accts:
        pub = accounts.public(cfg, acct)
        aid = str(pub.get("id") or "")
        plat = str(pub.get("platform") or "")
        aname = str(pub.get("name") or aid)
        handle = str(pub.get("handle") or "")
        if not pub.get("enabled", True):
            acct_summaries.append({"id": aid, "name": aname, "handle": handle, "platform": plat, "followers": None, "error": "Disabled"})
            continue

        acct_videos: list[dict[str, Any]] = []
        followers: int | None = None
        err_msg = ""

        if plat == "instagram":
            try:
                from . import instagram
                res = instagram.own_media_stats(cfg, acct, limit=limit_per_account)
                if res.get("error"):
                    err_msg = str(res["error"])
                elif res.get("insights_error"):
                    notes.append(f"{aname} (IG insights): {res['insights_error']}")
                for m in res.get("media") or []:
                    acct_videos.append({
                        "id": f"ig-{aid}-{m.get('id')}",
                        "remote_id": str(m.get("id") or ""),
                        "account_id": aid,
                        "account_name": aname,
                        "platform": "instagram",
                        "title": (str(m.get("caption") or "").strip() or "Instagram Reel")[:120],
                        "url": str(m.get("permalink") or ""),
                        "published_at": str(m.get("timestamp") or ""),
                        "views": int(m.get("views") or 0),
                        "likes": int(m.get("like_count") or 0),
                        "comments": int(m.get("comments_count") or 0),
                        "shares": int(m.get("shares") or 0),
                        "saves": int(m.get("saved") or 0),
                        "avg_watch_s": round(float(m["ig_reels_avg_watch_time"]) / 1000.0, 1) if m.get("ig_reels_avg_watch_time") is not None else None,
                        "duration_s": None,
                    })
            except Exception as e:  # noqa: BLE001
                err_msg = f"{e.__class__.__name__}: {str(e)[:140]}"

        elif plat == "youtube":
            try:
                from googleapiclient.discovery import build
                from . import youtube
                creds = youtube.credentials_for(cfg, acct)
                svc = build("youtube", "v3", credentials=creds, cache_discovery=False)
                ch = svc.channels().list(part="contentDetails,statistics", mine=True).execute()
                citems = ch.get("items") or []
                if citems:
                    cst = citems[0].get("statistics") or {}
                    if cst.get("subscriberCount") is not None:
                        followers = int(cst.get("subscriberCount") or 0)
                    uploads = citems[0].get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads")
                    if uploads:
                        pl = svc.playlistItems().list(part="contentDetails", playlistId=uploads, maxResults=min(50, limit_per_account)).execute()
                        vids = [it["contentDetails"]["videoId"] for it in (pl.get("items") or []) if it.get("contentDetails", {}).get("videoId")]
                        if vids:
                            vd = svc.videos().list(part="snippet,statistics,contentDetails", id=",".join(vids[:50])).execute()
                            for v in vd.get("items") or []:
                                vid = v.get("id")
                                sn = v.get("snippet") or {}
                                st = v.get("statistics") or {}
                                cd = v.get("contentDetails") or {}
                                acct_videos.append({
                                    "id": f"yt-{aid}-{vid}",
                                    "remote_id": str(vid or ""),
                                    "account_id": aid,
                                    "account_name": aname,
                                    "platform": "youtube",
                                    "title": str(sn.get("title") or "YouTube Short")[:120],
                                    "url": f"https://www.youtube.com/watch?v={vid}",
                                    "published_at": str(sn.get("publishedAt") or ""),
                                    "views": int(st.get("viewCount") or 0),
                                    "likes": int(st.get("likeCount") or 0),
                                    "comments": int(st.get("commentCount") or 0),
                                    "shares": 0,
                                    "saves": 0,
                                    "avg_watch_s": None,
                                    "duration_s": _iso_duration_s(cd.get("duration", "")),
                                })
            except Exception as e:  # noqa: BLE001
                err_msg = f"{e.__class__.__name__}: {str(e)[:140]}"

        if err_msg:
            notes.append(f"{aname} ({plat}): {err_msg}")
        videos.extend(acct_videos)
        acct_summaries.append({
            "id": aid,
            "name": aname,
            "handle": handle,
            "platform": plat,
            "followers": followers,
            "error": err_msg,
        })

    tagged, summary = _tag_videos_and_summarize(videos, tz, tzn)
    # Fill per-account rollup stats
    for s in acct_summaries:
        rows = [v for v in tagged if v.get("account_id") == s["id"]]
        vlist = [float(r.get("views") or 0) for r in rows if float(r.get("views") or 0) > 0]
        s["video_count"] = len(rows)
        s["total_views"] = sum(int(r.get("views") or 0) for r in rows)
        s["median_views"] = round(float(statistics.median(vlist)), 0) if vlist else 0
        s["viral_count"] = sum(1 for r in rows if r.get("tier") == "viral")

    with _LOCK:
        prev = _read_json(_store_path(cfg), {})
        studies = prev.get("studies") if isinstance(prev, dict) and isinstance(prev.get("studies"), dict) else {}
        payload = {
            "version": 1,
            "last_updated": _now_iso(),
            "timezone": tzn,
            "accounts": acct_summaries,
            "videos": tagged,
            "totals": summary["totals"],
            "best_slots": summary["best_slots"],
            "studies": studies,
            "notes": notes[:20],
        }
        _write_json_atomic(_store_path(cfg), payload)
        # Feed winning slots back into Reels audience.json for smart scheduling
        if summary["best_slots"]:
            aud_path = _data_dir(cfg) / "reels" / "audience.json"
            aud = _read_json(aud_path, {})
            if isinstance(aud, dict):
                aud["actual_best_slots"] = summary["best_slots"][:3]
                aud["updated_at"] = _now_iso()
                _write_json_atomic(aud_path, aud)

    return get_dashboard(cfg)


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


def _build_fallback_study(dash: dict[str, Any]) -> dict[str, Any]:
    viral = dash.get("viral_videos") or []
    flops = dash.get("underperforming_videos") or []
    slots = dash.get("best_slots") or []
    slot_labels = [s["time_label"] for s in slots[:3] if s.get("time_label")]
    viral_titles = [v["title"] for v in viral[:3] if v.get("title")]
    return {
        "ai_used": False,
        "scope": dash.get("selected_account") or "all",
        "created_at": _now_iso(),
        "summary": (
            f"Analyzed {len(dash.get('videos') or [])} videos "
            f"({dash.get('totals', {}).get('viral', 0)} viral, {dash.get('totals', {}).get('underperforming', 0)} underperforming). "
            "Configure an AI provider in Settings → AI for deeper creative breakdowns."
        ),
        "why_viral": (
            "Top performers drove stronger reach and engagement"
            + (f" — standout titles: {', '.join(repr(t[:40]) for t in viral_titles)}." if viral_titles else ".")
        ),
        "why_underperformed": (
            f"{len(flops)} lower-reach video(s) fell below 50% of their account median. Check opening hook speed, title curiosity, and posting hour."
            if flops else "Not enough low-performing samples yet to isolate clear flop patterns."
        ),
        "best_posting_times": slot_labels or ["Post consistently and refresh after more uploads."],
        "winning_patterns": [
            "Lead with an immediate hook inside the first 2 seconds.",
            "Keep titles punchy with clear stakes or curiosity (questions/numbers perform well).",
            "Add a comment-prompting CTA to lift engagement signals (comments, shares, saves).",
        ],
        "action_plan": [
            "Double down on the topics/formats of your top 3 viral videos.",
            "Schedule upcoming clips during your top 3 actual winning time slots.",
            "Re-hook or shorten formats that sit below 50% of account median views.",
        ],
    }


def run_study(cfg, account_id: str = "") -> dict[str, Any]:
    """Generate a Viral-vs-Underperforming study using the configured AI hub (with statistical fallback)."""
    dash = get_dashboard(cfg, account_id=account_id)
    videos = dash.get("videos") or []
    study_key = dash.get("selected_account") or "all"
    if not videos:
        study = _build_fallback_study(dash)
        study["summary"] = "No synced videos yet. Click Refresh Data first to pull videos from your connected accounts."
    else:
        viral_lines = "\n".join(
            f"- [{v['platform']}] {v['account_name']}: \"{v['title']}\" | {v['views']} views, {v['likes']} likes, "
            f"{v['comments']} comments, {v.get('shares', 0)} shares, {v.get('saves', 0)} saves, ER={v['engagement_rate']}%, "
            f"ratio={v.get('median_ratio')}x, reasons={v.get('reasons')}"
            for v in (dash.get("viral_videos") or [])[:6]
        )
        flop_lines = "\n".join(
            f"- [{v['platform']}] {v['account_name']}: \"{v['title']}\" | {v['views']} views, {v['likes']} likes, "
            f"{v['comments']} comments, ER={v['engagement_rate']}%, ratio={v.get('median_ratio')}x, reasons={v.get('reasons')}"
            for v in (dash.get("underperforming_videos") or [])[:6]
        )
        slot_txt = ", ".join(s["time_label"] for s in (dash.get("best_slots") or [])[:3]) or "unknown"
        prompt = (
            "You are a viral short-form growth analyst studying real YouTube Shorts & Instagram Reels performance.\n"
            f"Scope: {study_key} | Total videos: {len(videos)} | Best time slots: {slot_txt}\n\n"
            f"TOP / VIRAL VIDEOS:\n{viral_lines}\n\n"
            f"UNDERPERFORMING VIDEOS:\n{flop_lines}\n\n"
            "Return ONLY valid JSON with these exact keys:\n"
            '{"summary":"2 concise sentences","why_viral":"string","why_underperformed":"string",'
            '"best_posting_times":["slot1","slot2"],"winning_patterns":["p1","p2","p3"],'
            '"action_plan":["step1","step2","step3"]}'
        )
        study = _build_fallback_study(dash)
        try:
            raw = ai.run_claude_raw(cfg, prompt)
            obj = _extract_json_obj(raw or "")
            if obj:
                study.update({
                    "ai_used": True,
                    "summary": str(obj.get("summary") or study["summary"]).strip(),
                    "why_viral": str(obj.get("why_viral") or study["why_viral"]).strip(),
                    "why_underperformed": str(obj.get("why_underperformed") or study["why_underperformed"]).strip(),
                    "best_posting_times": [str(x).strip() for x in (obj.get("best_posting_times") or study["best_posting_times"]) if str(x).strip()][:5],
                    "winning_patterns": [str(x).strip() for x in (obj.get("winning_patterns") or study["winning_patterns"]) if str(x).strip()][:6],
                    "action_plan": [str(x).strip() for x in (obj.get("action_plan") or study["action_plan"]) if str(x).strip()][:6],
                })
        except Exception as e:  # noqa: BLE001
            log.info("Analytics AI study fallback: %s", e)

    with _LOCK:
        raw = _read_json(_store_path(cfg), _empty_state())
        if not isinstance(raw, dict):
            raw = _empty_state()
        studies = raw.get("studies") if isinstance(raw.get("studies"), dict) else {}
        studies[study_key] = study
        raw["studies"] = studies
        # Append timestamped log entry for training history
        hist = raw.get("study_history") if isinstance(raw.get("study_history"), list) else []
        log_entry = {
            "id": f"anlog-{datetime.now().strftime('%Y%m%d-%H%M%S')}",
            "scope": study_key,
            "created_at": study.get("created_at") or _now_iso(),
            "ai_used": bool(study.get("ai_used")),
            "summary": study.get("summary", ""),
            "why_viral": study.get("why_viral", ""),
            "why_underperformed": study.get("why_underperformed", ""),
            "winning_patterns": list(study.get("winning_patterns") or []),
            "action_plan": list(study.get("action_plan") or []),
            "best_posting_times": list(study.get("best_posting_times") or []),
            "totals": dict(dash.get("totals") or {}),
        }
        hist.insert(0, log_entry)
        raw["study_history"] = hist[:50]
        _write_json_atomic(_store_path(cfg), raw)
        # Also save a standalone timestamped report file in data/analytics_logs/
        try:
            log_dir = _data_dir(cfg) / "analytics_logs"
            log_dir.mkdir(parents=True, exist_ok=True)
            _write_json_atomic(log_dir / f"{log_entry['id']}_{re.sub(r'[^a-zA-Z0-9_-]', '_', study_key)}.json", log_entry)
        except Exception:  # noqa: BLE001
            pass
    return study


def list_study_logs(cfg, limit: int = 20) -> list[dict[str, Any]]:
    with _LOCK:
        raw = _read_json(_store_path(cfg), {})
    hist = raw.get("study_history") if isinstance(raw, dict) and isinstance(raw.get("study_history"), list) else []
    return hist[:limit]


def recommended_times_for_accounts(cfg, tz_name: str | None = None) -> dict[str, Any]:
    """Return top 3 upcoming concrete datetime-local slots derived from Analytics best_slots (or general fallback)."""
    tzn, tz = _safe_tz(tz_name)
    with _LOCK:
        raw = _read_json(_store_path(cfg), {})
    slots = (raw.get("best_slots") if isinstance(raw, dict) else None) or []
    is_general = len(slots) == 0
    if is_general:
        slots = [
            {"weekday": 1, "hour": 19, "time_label": "Tue 7:00 PM", "sample_count": 0},
            {"weekday": 3, "hour": 20, "time_label": "Thu 8:00 PM", "sample_count": 0},
            {"weekday": 5, "hour": 12, "time_label": "Sat 12:00 PM", "sample_count": 0},
        ]
    now = datetime.now(tz) + timedelta(minutes=20)
    out = []
    for s in slots[:3]:
        hr = int(s.get("hour") if isinstance(s.get("hour"), int) else 19)
        wd = s.get("weekday")
        # Find next occurrence of that weekday+hour (or today/tomorrow if weekday missing)
        cand = None
        for d_off in range(0, 8):
            day = (now + timedelta(days=d_off)).date()
            if isinstance(wd, int) and day.weekday() != wd:
                continue
            c = datetime(day.year, day.month, day.day, hr, 0, tzinfo=tz)
            if c > now:
                cand = c
                break
        if cand is None:
            day = (now + timedelta(days=1)).date()
            cand = datetime(day.year, day.month, day.day, hr, 0, tzinfo=tz)
        out.append({
            "label": cand.strftime("%a %I:%M %p"),
            "input_value": cand.strftime("%Y-%m-%dT%H:%M"),
            "iso": cand.isoformat(timespec="minutes"),
            "sample_count": int(s.get("sample_count") or 0),
            "source": "general" if is_general else "analytics",
        })
    return {"ok": True, "timezone": tzn, "is_general": is_general, "slots": out}


def prompt_feedback_block(cfg, max_chars: int = 1200) -> str:
    """Compact prompt block from the latest Analytics study (viral vs flops) for automatic use in every clip."""
    try:
        raw = _read_json(_store_path(cfg), None)
        if not isinstance(raw, dict):
            return ""
        studies = raw.get("studies") if isinstance(raw.get("studies"), dict) else {}
        st = studies.get("all") or next(iter(studies.values()), None)
        best_slots = raw.get("best_slots") or []
        if not isinstance(st, dict) and not best_slots:
            return ""
        lines: list[str] = []
        if isinstance(st, dict):
            if st.get("why_viral"):
                lines.append(f"- What went viral: {str(st['why_viral']).strip()[:240]}")
            if st.get("why_underperformed"):
                lines.append(f"- Avoid (underperformed): {str(st['why_underperformed']).strip()[:220]}")
            pats = [str(x).strip() for x in (st.get("winning_patterns") or []) if str(x).strip()][:4]
            if pats:
                lines.append("- Winning patterns: " + "; ".join(pats))
            acts = [str(x).strip() for x in (st.get("action_plan") or []) if str(x).strip()][:4]
            if acts:
                lines.append("- Apply automatically: " + "; ".join(acts))
        if best_slots:
            labels = [str(s.get("time_label") or "") for s in best_slots[:3] if s.get("time_label")]
            if labels:
                lines.append("- Best posting times (actual results): " + ", ".join(labels))
        if not lines:
            return ""
        block = (
            "\nACCOUNT ANALYTICS STUDY (real performance from your connected YouTube & Instagram accounts; "
            "automatically apply these lessons when picking the hook, timing, title, description, and pacing):\n"
            + "\n".join(lines) + "\n"
        )
        return block[:max_chars]
    except Exception:  # noqa: BLE001
        return ""
