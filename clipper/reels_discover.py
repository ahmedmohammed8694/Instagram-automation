"""Step 4 & Step 5: Official Meta Instagram Business Discovery + Hashtag Search discovery engine.

Strict compliance:
- Uses ONLY official Meta Graph API endpoints (`business_discovery`, `ig_hashtag_search`, `top_media`, `recent_media`).
- Enforces the 30 unique hashtags per IG account per 7-day rolling window with persistent caching (`data/reels/hashtag_cache.json`).
- Never invents missing metrics: unavailable fields stay `None` (rendered as "Not available", never `0`).
- Never scrapes Instagram or bypasses logins/protections.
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

from . import accounts, instagram

log = logging.getLogger("clipper.reels_discover")
_LOCK = threading.RLock()
HASHTAG_LIMIT_7D = 30
HASHTAG_WINDOW_S = 7 * 24 * 3600


def _now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _now_ts() -> float:
    return datetime.now(timezone.utc).timestamp()


def _data_dir(cfg) -> Path:
    base = getattr(cfg, "data_dir", None)
    if base is None:
        base = cfg.paths.data_dir
    d = Path(base) / "reels"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _cache_path(cfg) -> Path:
    return _data_dir(cfg) / "hashtag_cache.json"


def _results_path(cfg) -> Path:
    return _data_dir(cfg) / "ig_discover_results.json"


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


def _norm_tag(raw: str) -> str:
    t = re.sub(r"[^A-Za-z0-9_]", "", str(raw or "").strip().lstrip("#")).lower()
    return t[:50]


def _norm_handle(raw: str) -> str:
    return re.sub(r"[^A-Za-z0-9._]", "", str(raw or "").strip().lstrip("@")).lower()[:30]


def _extract_hook(caption: str) -> str:
    lines = [l.strip() for l in str(caption or "").splitlines() if l.strip()]
    return lines[0][:110] if lines else ""


def _extract_hashtags(caption: str) -> list[str]:
    return [f"#{t}" for t in dict.fromkeys(re.findall(r"#([A-Za-z0-9_]{2,40})", str(caption or "")))][:15]


def _ig_acct_and_token(cfg, account_id: str = ""):
    accts = [a for a in accounts.list(cfg, platform="instagram") if a.get("enabled", True)]
    if not accts:
        return None, None, None, "No enabled Instagram account connected. Connect one in Settings → Accounts."
    acct = next((a for a in accts if a.get("id") == account_id), None) or accts[0]
    try:
        _a, conn = instagram._need(cfg, acct)
        conn = instagram.ensure_fresh_connection(cfg, conn)
        tok = instagram.connection_token(cfg, conn)
        ver = str(getattr(getattr(cfg, "instagram", None), "api_version", "v21.0") or "v21.0")
        return acct, tok, ver, ""
    except Exception as e:  # noqa: BLE001
        return None, None, None, instagram.mask(str(e), "")[:200]


def hashtag_quota_status(cfg, account_id: str) -> dict[str, Any]:
    """Return how many unique hashtags were queried in the last 7 days for this IG account."""
    now = _now_ts()
    with _LOCK:
        cache = _read_json(_cache_path(cfg), {"accounts": {}})
    entry = ((cache.get("accounts") or {}).get(account_id)) or {}
    tags = entry.get("tags") if isinstance(entry.get("tags"), dict) else {}
    active = {k: v for k, v in tags.items() if now - float(v.get("queried_at") or 0) < HASHTAG_WINDOW_S}
    return {
        "used_7d": len(active),
        "limit_7d": HASHTAG_LIMIT_7D,
        "remaining_7d": max(0, HASHTAG_LIMIT_7D - len(active)),
        "tags": sorted(active.keys()),
    }


def _enrich_metrics_and_trends(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Compute views_per_day, engagement_rate, and vs_creator_median without inventing missing values."""
    now_dt = datetime.now(timezone.utc)
    by_creator: dict[str, list[dict[str, Any]]] = {}
    for r in rows:
        ts = str(r.get("timestamp") or "")
        age_days: float | None = None
        if ts:
            try:
                dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                age_days = max(0.25, (now_dt - dt).total_seconds() / 86400.0)
            except Exception:  # noqa: BLE001
                age_days = None
        r["age_days"] = round(age_days, 2) if age_days is not None else None
        vw = r.get("views")
        lk = r.get("likes")
        cm = r.get("comments")
        if isinstance(vw, (int, float)) and age_days:
            r["views_per_day"] = round(float(vw) / age_days, 1)
        else:
            r["views_per_day"] = None
        if isinstance(vw, (int, float)) and vw > 0:
            eng = (float(lk or 0) + float(cm or 0))
            r["engagement_rate"] = round((eng / float(vw)) * 100.0, 2)
        else:
            r["engagement_rate"] = None
        by_creator.setdefault(str(r.get("creator_handle") or "").lower(), []).append(r)

    for _ch, crows in by_creator.items():
        vvals = [float(x["views"]) for x in crows if isinstance(x.get("views"), (int, float)) and x["views"] > 0]
        lvals = [float(x["likes"]) for x in crows if isinstance(x.get("likes"), (int, float)) and x["likes"] > 0]
        med_v = statistics.median(vvals) if vvals else None
        med_l = statistics.median(lvals) if lvals else None
        for x in crows:
            if med_v and isinstance(x.get("views"), (int, float)):
                x["vs_creator_median"] = round(float(x["views"]) / med_v, 2)
            elif med_l and isinstance(x.get("likes"), (int, float)):
                x["vs_creator_median"] = round(float(x["likes"]) / med_l, 2)
            else:
                x["vs_creator_median"] = None
    return rows


def score_match(row: dict[str, Any], keywords: list[str], hashtags: list[str]) -> tuple[int, list[str]]:
    """Score a discovered post against sample keywords & hashtags and explain why it matched."""
    cap = str(row.get("caption") or "").lower()
    row_tags = {t.lower().lstrip("#") for t in (row.get("hashtags") or [])}
    kw_clean = [k.lower().strip() for k in keywords if str(k).strip()]
    ht_clean = [h.lower().strip().lstrip("#") for h in hashtags if str(h).strip()]
    reasons: list[str] = []
    score = 20
    kw_hits = [k for k in kw_clean if k in cap]
    if kw_hits:
        score += min(40, len(kw_hits) * 14)
        reasons.append("Topic/keywords: " + ", ".join(kw_hits[:3]))
    ht_hits = [h for h in ht_clean if h in row_tags]
    if ht_hits:
        score += min(30, len(ht_hits) * 12)
        reasons.append("Hashtags: " + ", ".join("#" + h for h in ht_hits[:3]))
    if row.get("media_product_type") == "REELS" or "/reel/" in str(row.get("permalink") or ""):
        score += 10
        reasons.append("Format: Reel")
    if row.get("hook"):
        reasons.append("Has opening hook caption")
    if not reasons:
        reasons.append("Returned by creator/hashtag query")
    return min(100, score), reasons[:4]


def fetch_business_discovery(cfg, username: str, *, account_id: str = "", limit: int = 20) -> tuple[list[dict[str, Any]], str]:
    """Read recent posts/Reels from another professional Instagram account via official Business Discovery."""
    handle = _norm_handle(username)
    if not handle:
        return [], "Invalid Instagram username."
    acct, tok, ver, err = _ig_acct_and_token(cfg, account_id)
    if err:
        return [], err
    uid = str(acct["remote_id"])
    fields = (
        f"business_discovery.username({handle})"
        f"{{username,followers_count,media_count,media.limit({min(25, max(1, int(limit)))})"
        f"{{id,caption,media_type,media_product_type,permalink,timestamp,like_count,comments_count,view_count,media_url,thumbnail_url}}}}"
    )
    try:
        d = instagram._call("GET", f"{instagram.GRAPH}/{ver}/{uid}?fields={fields}", tok, timeout=25.0)
    except instagram.IGError as e:
        return [], f"@{handle}: {instagram.mask(str(e), tok)[:200]}"
    except Exception as e:  # noqa: BLE001
        return [], f"@{handle}: {e.__class__.__name__}: {str(e)[:140]}"
    bd = d.get("business_discovery") or {}
    media = ((bd.get("media") or {}).get("data")) or []
    out: list[dict[str, Any]] = []
    for m in media:
        cap = str(m.get("caption") or "").strip()
        vw = m.get("view_count")
        lk = m.get("like_count")
        cm = m.get("comments_count")
        out.append({
            "id": f"bd-{m.get('id')}",
            "remote_id": str(m.get("id") or ""),
            "source": "business_discovery",
            "creator_handle": f"@{bd.get('username') or handle}",
            "permalink": str(m.get("permalink") or ""),
            "timestamp": str(m.get("timestamp") or ""),
            "media_product_type": str(m.get("media_product_type") or m.get("media_type") or ""),
            "views": int(vw) if isinstance(vw, (int, float)) else None,
            "likes": int(lk) if isinstance(lk, (int, float)) else None,
            "comments": int(cm) if isinstance(cm, (int, float)) else None,
            "caption": cap[:500],
            "hook": _extract_hook(cap),
            "hashtags": _extract_hashtags(cap),
            "length_s": None,  # Not exposed by Business Discovery
            "audio": None,     # Not exposed by Business Discovery
            "media_url": str(m.get("media_url") or "") or None,
            "thumbnail_url": str(m.get("thumbnail_url") or "") or None,
            "permission_status": "research_only",
        })
    return out, ""


def fetch_hashtag_media(cfg, tag: str, *, account_id: str = "", limit: int = 20) -> tuple[list[dict[str, Any]], str, bool]:
    """Query IG Hashtag Search with persistent 30 unique hashtags / 7 days cache.
    Returns (rows, error_msg, used_cache)."""
    clean = _norm_tag(tag)
    if not clean:
        return [], "Invalid hashtag.", False
    acct, tok, ver, err = _ig_acct_and_token(cfg, account_id)
    if err:
        return [], err
    aid = str(acct["id"])
    uid = str(acct["remote_id"])
    now = _now_ts()

    with _LOCK:
        cache = _read_json(_cache_path(cfg), {"accounts": {}})
        ac = (cache.setdefault("accounts", {})).setdefault(aid, {"tags": {}})
        tags = ac.setdefault("tags", {})
        # Prune entries older than 7 days
        for k in list(tags.keys()):
            if now - float(tags[k].get("queried_at") or 0) >= HASHTAG_WINDOW_S:
                tags.pop(k, None)
        if clean in tags and isinstance(tags[clean].get("rows"), list):
            return list(tags[clean]["rows"]), "", True
        if len(tags) >= HASHTAG_LIMIT_7D:
            return [], (
                f"Hashtag limit reached ({len(tags)}/{HASHTAG_LIMIT_7D} unique hashtags used in the last 7 days). "
                "Wait for an older hashtag slot to expire or reuse a cached hashtag."
            ), False

    # Call official IG Hashtag Search
    try:
        sr = instagram._call("GET", f"{instagram.GRAPH}/{ver}/ig_hashtag_search?user_id={uid}&q={clean}", tok, timeout=20.0)
        items = sr.get("data") or []
        if not items:
            return [], f"No hashtag ID returned for #{clean}.", False
        hid = str(items[0].get("id") or "")
        fields = "id,caption,media_type,permalink,timestamp,like_count,comments_count"
        mr = instagram._call("GET", f"{instagram.GRAPH}/{ver}/{hid}/top_media?user_id={uid}&fields={fields}&limit={min(25, max(1, int(limit)))}", tok, timeout=25.0)
        media = mr.get("data") or []
    except instagram.IGError as e:
        return [], f"#{clean}: {instagram.mask(str(e), tok)[:200]}", False
    except Exception as e:  # noqa: BLE001
        return [], f"#{clean}: {e.__class__.__name__}: {str(e)[:140]}", False

    rows: list[dict[str, Any]] = []
    for m in media:
        cap = str(m.get("caption") or "").strip()
        lk = m.get("like_count")
        cm = m.get("comments_count")
        rows.append({
            "id": f"ht-{m.get('id')}",
            "remote_id": str(m.get("id") or ""),
            "source": f"hashtag:#{clean}",
            "creator_handle": None,  # Hashtag Search does not expose creator username
            "permalink": str(m.get("permalink") or ""),
            "timestamp": str(m.get("timestamp") or ""),
            "media_product_type": str(m.get("media_type") or ""),
            "views": None,  # Official Hashtag Search does not return views
            "likes": int(lk) if isinstance(lk, (int, float)) else None,
            "comments": int(cm) if isinstance(cm, (int, float)) else None,
            "caption": cap[:500],
            "hook": _extract_hook(cap),
            "hashtags": _extract_hashtags(cap),
            "length_s": None,
            "audio": None,
            "media_url": None,
            "thumbnail_url": None,
            "permission_status": "research_only",
        })

    with _LOCK:
        cache = _read_json(_cache_path(cfg), {"accounts": {}})
        ac = (cache.setdefault("accounts", {})).setdefault(aid, {"tags": {}})
        ac.setdefault("tags", {})[clean] = {"queried_at": now, "hashtag_id": hid, "rows": rows}
        _write_json_atomic(_cache_path(cfg), cache)
    return rows, "", False


def search_similar(
    cfg,
    *,
    account_id: str = "",
    handles: list[str] | None = None,
    hashtags: list[str] | None = None,
    keywords: list[str] | None = None,
    offset: int = 0,
    page_size: int = 20,
) -> dict[str, Any]:
    """Run deduplicated Business Discovery + Hashtag Search, score matches, and compute trends."""
    handles = [h for h in (handles or []) if _norm_handle(h)]
    hashtags = [t for t in (hashtags or []) if _norm_tag(t)]
    keywords = [k for k in (keywords or []) if str(k).strip()]
    collected: list[dict[str, Any]] = []
    notes: list[str] = []

    for h in handles[:10]:
        rows, err = fetch_business_discovery(cfg, h, account_id=account_id, limit=20)
        if err:
            notes.append(err)
        collected.extend(rows)
    for t in hashtags[:5]:
        rows, err, cached = fetch_hashtag_media(cfg, t, account_id=account_id, limit=20)
        if err:
            notes.append(err)
        elif cached:
            notes.append(f"#{_norm_tag(t)}: served from 7-day cache (0 quota used)")
        collected.extend(rows)

    # Dedupe by permalink / remote_id
    seen: set[str] = set()
    deduped: list[dict[str, Any]] = []
    for r in collected:
        key = (str(r.get("permalink") or "").rstrip("/").lower()) or str(r.get("remote_id") or "")
        if not key or key in seen:
            continue
        seen.add(key)
        sc, reasons = score_match(r, keywords, hashtags)
        r["match_score"] = sc
        r["match_reasons"] = reasons
        deduped.append(r)

    deduped = _enrich_metrics_and_trends(deduped)
    deduped.sort(key=lambda x: (-int(x.get("match_score") or 0), -(x.get("views_per_day") or -1), -(x.get("likes") or -1)))

    with _LOCK:
        _write_json_atomic(_results_path(cfg), {"version": 1, "updated_at": _now_iso(), "results": deduped[:200], "notes": notes})

    start = max(0, int(offset or 0))
    ps = max(1, min(50, int(page_size or 20)))
    page = deduped[start:start + ps]
    return {
        "ok": True,
        "total": len(deduped),
        "offset": start,
        "has_more": (start + ps) < len(deduped),
        "results": page,
        "notes": notes,
        "hashtag_quota": hashtag_quota_status(cfg, account_id) if account_id else None,
    }
