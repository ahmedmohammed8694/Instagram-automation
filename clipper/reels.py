"""Reels Studio backend: Sample Reference Sets, analysis, discovery, review, scheduling, and performance.

All data lives under `<data_dir>/reels/` as atomic JSON files (matching the rest of the clipper dashboard).
Never stores passwords or raw API tokens — always reuses `clipper.accounts` and the OS Keychain.
Never scrapes Instagram or bypasses logins, rate limits, or platform protections.
"""
from __future__ import annotations

import json
import logging
import os
import re
import shutil
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from . import accounts, ai, edits, ig_download, niches, secrets, watermark

log = logging.getLogger("clipper.reels")

_LOCK = threading.RLock()

MIN_SAMPLE_LINKS = 2
MAX_SAMPLE_LINKS = 10
DEFAULT_TIMEZONE = "Asia/Kolkata"
VALID_PLATFORMS = ("instagram", "youtube")

# Matches Instagram Reel (and /reels/ /p/ video) links with optional username segment:
#   https://www.instagram.com/reel/CxYz12345/
#   https://instagram.com/reels/CxYz12345/?igsh=...
#   https://www.instagram.com/someuser/reel/CxYz12345/
_REEL_PATH_RE = re.compile(
    r"^/(?:[A-Za-z0-9._]{1,30}/)?(?:reels?|p)/([A-Za-z0-9_-]{5,32})(?:/.*)?$"
)
_IG_HOSTS = {"instagram.com", "www.instagram.com", "m.instagram.com"}


class ReelsError(ValueError):
    """Validation or request error returned to the UI with HTTP 400."""


# ---------------------------------------------------------------------------
# Paths & atomic JSON helpers
# ---------------------------------------------------------------------------

def reels_dir(cfg) -> Path:
    base = getattr(cfg, "data_dir", None)
    if base is None:
        base = cfg.paths.data_dir
    d = Path(base) / "reels"
    d.mkdir(parents=True, exist_ok=True)
    return d


def downloads_dir(cfg) -> Path:
    d = reels_dir(cfg) / "downloads"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _file(cfg, name: str) -> Path:
    return reels_dir(cfg) / name


def _read_json(path: Path, default: Any) -> Any:
    try:
        if not path.exists():
            return default
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        log.warning("Failed to read %s; using default", path)
        return default


def _write_json_atomic(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + f".{os.getpid()}.tmp")
    text = json.dumps(data, indent=2, ensure_ascii=False)
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


# ---------------------------------------------------------------------------
# URL validation & normalization
# ---------------------------------------------------------------------------

def parse_reel_url(raw: str) -> dict[str, str]:
    """Validate and normalize a single Instagram Reel URL.

    Returns {"url": canonical_url, "shortcode": shortcode} or raises ReelsError.
    """
    s = str(raw or "").strip()
    if not s:
        raise ReelsError("Enter an Instagram Reel URL.")
    if len(s) > 500:
        raise ReelsError("URL is too long.")
    if not re.match(r"^https?://", s, re.IGNORECASE):
        if s.lower().startswith(("instagram.com/", "www.instagram.com/", "m.instagram.com/")):
            s = "https://" + s
        else:
            raise ReelsError("Must be a full Instagram Reel link (e.g. https://www.instagram.com/reel/CODE/).")
    try:
        u = urllib.parse.urlparse(s)
    except ValueError as e:
        raise ReelsError(f"Invalid URL: {e}") from e
    if u.scheme.lower() not in ("http", "https"):
        raise ReelsError("URL must start with https://.")
    host = (u.hostname or "").lower()
    if host not in _IG_HOSTS:
        raise ReelsError("Link must be from instagram.com (e.g. https://www.instagram.com/reel/CODE/).")
    m = _REEL_PATH_RE.match(u.path or "")
    if not m:
        raise ReelsError("Link must point to a specific Instagram Reel (/reel/CODE/ or /reels/CODE/).")
    code = m.group(1)
    canonical = f"https://www.instagram.com/reel/{code}/"
    return {"url": canonical, "shortcode": code}


def validate_reel_links(items: list[dict[str, Any]] | list[str], require_min: bool = True) -> list[dict[str, Any]]:
    """Validate a list of sample reel links, blocking bad links and duplicates."""
    if not isinstance(items, list):
        raise ReelsError("Links must be a list.")
    if len(items) > MAX_SAMPLE_LINKS:
        raise ReelsError(f"Maximum {MAX_SAMPLE_LINKS} sample reels allowed per set.")
    seen: set[str] = set()
    cleaned: list[dict[str, Any]] = []
    for idx, entry in enumerate(items, start=1):
        if isinstance(entry, str):
            raw_url = entry
            meta: dict[str, Any] = {}
        elif isinstance(entry, dict):
            raw_url = str(entry.get("url") or "")
            meta = entry
        else:
            raise ReelsError(f"Row {idx}: invalid item.")
        if not raw_url.strip():
            continue
        try:
            parsed = parse_reel_url(raw_url)
        except ReelsError as e:
            raise ReelsError(f"Row {idx}: {e}") from e
        key = parsed["shortcode"].lower()
        if key in seen:
            raise ReelsError(f"Row {idx}: duplicate Reel link ({parsed['shortcode']}).")
        seen.add(key)
        views_raw = meta.get("views")
        views_val: int | None = None
        if views_raw not in (None, ""):
            try:
                v = int(str(views_raw).replace(",", "").strip())
                if v >= 0:
                    views_val = v
            except ValueError:
                views_val = None
        cleaned.append({
            "url": parsed["url"],
            "shortcode": parsed["shortcode"],
            "title": str(meta.get("title") or "").strip()[:200],
            "creator": str(meta.get("creator") or "").strip()[:100],
            "caption": str(meta.get("caption") or "").strip()[:2200],
            "thumbnail": _safe_http_url(meta.get("thumbnail")),
            "views": views_val,
            "meta_source": str(meta.get("meta_source") or "manual")[:40],
        })
    if require_min and len(cleaned) < MIN_SAMPLE_LINKS:
        raise ReelsError(f"Add at least {MIN_SAMPLE_LINKS} valid Instagram Reel links.")
    return cleaned


def _safe_http_url(raw: Any) -> str:
    s = str(raw or "").strip()
    if not s or len(s) > 1000:
        return ""
    if s.lower().startswith(("https://", "http://")):
        return s
    return ""


# ---------------------------------------------------------------------------
# Public metadata lookup via Official Meta oEmbed API (NO SCRAPING)
# ---------------------------------------------------------------------------

def _meta_oembed_token(cfg) -> str:
    """Return a Meta access token from an existing connection if available (never logged/returned)."""
    try:
        from . import instagram
        for conn in accounts.connections(cfg):
            if conn.get("platform") == "meta" or conn.get("kind") == "meta":
                try:
                    tok = instagram.connection_token(cfg, conn)
                    if tok:
                        return tok
                except Exception:  # noqa: BLE001
                    continue
        for acct in accounts.list(cfg, platform="instagram"):
            conn = accounts.acct_connection(cfg, acct)
            if conn:
                try:
                    tok = instagram.connection_token(cfg, conn)
                    if tok:
                        return tok
                except Exception:  # noqa: BLE001
                    continue
    except Exception:  # noqa: BLE001
        pass
    return ""


def lookup_reel_meta(cfg, raw_url: str) -> dict[str, Any]:
    """Validate an Instagram Reel link and fetch public info via official Meta oEmbed when authorized.

    Never scrapes Instagram or bypasses logins/rate limits. If no Meta token or oEmbed permission is
    present, returns valid=True with available=False so the user can fill details manually.
    """
    parsed = parse_reel_url(raw_url)
    base = {
        "ok": True,
        "url": parsed["url"],
        "shortcode": parsed["shortcode"],
        "available": False,
        "meta_source": "manual",
        "title": "",
        "creator": "",
        "caption": "",
        "thumbnail": "",
        "views": None,
        "note": "",
    }
    tok = _meta_oembed_token(cfg)
    if not tok:
        base["note"] = (
            "Valid Instagram Reel link. Public preview via official Meta oEmbed requires a connected "
            "Instagram account in Accounts (with oEmbed Read access). You can still enter title, creator, "
            "caption, or views manually."
        )
        return base
    ver = getattr(getattr(cfg, "instagram", None), "api_version", "v21.0") or "v21.0"
    qs = urllib.parse.urlencode({
        "url": parsed["url"],
        "fields": "author_name,title,thumbnail_url,provider_name",
        "access_token": tok,
    })
    oembed_url = f"https://graph.facebook.com/{ver}/instagram_oembed?{qs}"
    req = urllib.request.Request(oembed_url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        author = str(data.get("author_name") or "").strip()
        title = str(data.get("title") or "").strip()
        thumb = _safe_http_url(data.get("thumbnail_url"))
        base.update({
            "available": bool(author or title or thumb),
            "meta_source": "oembed",
            "title": title[:200],
            "creator": f"@{author.lstrip('@')}" if author else "",
            "thumbnail": thumb,
            "note": "Public preview loaded via official Meta oEmbed. View counts are not exposed for third-party reels by the official API.",
        })
        return base
    except urllib.error.HTTPError as e:
        code = e.code
        err_body = ""
        try:
            err_body = e.read().decode("utf-8", errors="replace").replace(tok, "***")
        except Exception:  # noqa: BLE001
            pass
        log.info("Meta oEmbed lookup for %s returned HTTP %s", parsed["shortcode"], code)
        if '"code":10' in err_body or "#10" in err_body or "Meta oEmbed Read" in err_body:
            # Before falling back, check if this Reel belongs to the user's own connected IG account
            own_match = _lookup_own_ig_reel(cfg, parsed["shortcode"])
            if own_match:
                base.update(own_match)
                return base
            base["note"] = (
                "Link is valid — no error blocking you. Third-party auto-preview is disabled by Meta until "
                "your app passes \"Meta oEmbed Read\" App Review. Alternative: click Analyze right away, "
                "or paste the reel's title/creator/caption below (optional)."
            )
        elif code in (400, 401, 403):
            base["note"] = (
                "Link is valid. Official Meta oEmbed did not grant access yet. "
                "You can fill title, creator, or views manually and click Analyze."
            )
        else:
            base["note"] = f"Link is valid. Official Meta oEmbed returned HTTP {code}. You can fill details manually."
        return base
    except Exception:  # noqa: BLE001
        base["note"] = "Link is valid. Could not reach official Meta oEmbed right now. You can fill details manually."
        return base


def _lookup_own_ig_reel(cfg, shortcode: str) -> dict[str, Any] | None:
    """If the pasted Reel belongs to the user's own connected Instagram account, read it via official API."""
    sc = str(shortcode or "").strip()
    if not sc:
        return None
    try:
        from . import instagram
        for acct in accounts.list(cfg, platform="instagram"):
            if not acct.get("enabled", True):
                continue
            res = instagram.own_media_stats(cfg, acct, limit=50)
            for m in res.get("media") or []:
                perm = str(m.get("permalink") or "")
                if f"/{sc}/" in perm or perm.rstrip("/").endswith(f"/{sc}"):
                    cap = str(m.get("caption") or "").strip()
                    return {
                        "available": True,
                        "meta_source": "instagram_graph_api",
                        "title": cap[:120],
                        "creator": f"@{str(res.get('username') or '').lstrip('@')}" if res.get("username") else "",
                        "caption": cap[:2200],
                        "views": int(m["views"]) if isinstance(m.get("views"), (int, float)) else None,
                        "note": "Loaded from your connected Instagram account via official Graph API.",
                    }
    except Exception:  # noqa: BLE001
        pass
    return None


# ---------------------------------------------------------------------------
# Sample Reference Sets CRUD
# ---------------------------------------------------------------------------

def _load_sets_unlocked(cfg) -> list[dict[str, Any]]:
    data = _read_json(_file(cfg, "sets.json"), {"sets": []})
    sets = data.get("sets") if isinstance(data, dict) else None
    return sets if isinstance(sets, list) else []


def _save_sets_unlocked(cfg, sets: list[dict[str, Any]]) -> None:
    _write_json_atomic(_file(cfg, "sets.json"), {"version": 1, "updated_at": _now_iso(), "sets": sets})


def list_sets(cfg) -> list[dict[str, Any]]:
    with _LOCK:
        sets = _load_sets_unlocked(cfg)
    return sorted(sets, key=lambda s: s.get("updated_at") or s.get("created_at") or "", reverse=True)


def get_set(cfg, set_id: str) -> dict[str, Any] | None:
    sid = str(set_id or "").strip()
    if not sid:
        return None
    with _LOCK:
        for s in _load_sets_unlocked(cfg):
            if s.get("id") == sid:
                return s
    return None


def _clean_platforms(raw: Any) -> list[str]:
    if isinstance(raw, str):
        raw = [raw]
    if not isinstance(raw, list):
        return ["instagram", "youtube"]
    out = []
    for p in raw:
        v = str(p or "").strip().lower()
        if v == "both":
            return ["instagram", "youtube"]
        if v in VALID_PLATFORMS and v not in out:
            out.append(v)
    return out or ["instagram", "youtube"]


def save_set(cfg, payload: dict[str, Any]) -> dict[str, Any]:
    """Create or update a Sample Reference Set."""
    if not isinstance(payload, dict):
        raise ReelsError("JSON object expected.")
    name = " ".join(str(payload.get("name") or "").split())[:80]
    if not name:
        raise ReelsError("Give this Sample Reference Set a name.")
    links = validate_reel_links(payload.get("links") or [], require_min=True)
    niche = str(payload.get("niche") or "").strip()[:40]
    if niche:
        valid_niches = {n.get("id") for n in _list_niches_safe(cfg)}
        if valid_niches and niche not in valid_niches:
            raise ReelsError(f"Unknown niche: {niche}")
    language = str(payload.get("language") or "en").strip().lower()[:10] or "en"
    target_platforms = _clean_platforms(payload.get("target_platforms"))
    now = _now_iso()
    req_id = str(payload.get("id") or "").strip()

    with _LOCK:
        sets = _load_sets_unlocked(cfg)
        existing = next((s for s in sets if s.get("id") == req_id), None) if req_id else None
        if existing:
            existing.update({
                "name": name,
                "niche": niche,
                "language": language,
                "target_platforms": target_platforms,
                "links": links,
                "updated_at": now,
            })
            saved = existing
        else:
            saved = {
                "id": f"rset-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:4]}",
                "name": name,
                "niche": niche,
                "language": language,
                "target_platforms": target_platforms,
                "links": links,
                "last_analysis_id": "",
                "created_at": now,
                "updated_at": now,
            }
            sets.append(saved)
        _save_sets_unlocked(cfg, sets)
    return saved


def delete_set(cfg, set_id: str) -> bool:
    sid = str(set_id or "").strip()
    if not sid:
        return False
    with _LOCK:
        sets = _load_sets_unlocked(cfg)
        new_sets = [s for s in sets if s.get("id") != sid]
        if len(new_sets) == len(sets):
            return False
        _save_sets_unlocked(cfg, new_sets)
    return True


# ---------------------------------------------------------------------------
# Shared dashboard helpers (reusing existing modules)
# ---------------------------------------------------------------------------

def _list_niches_safe(cfg) -> list[dict[str, Any]]:
    try:
        rows = niches.list_packs(cfg)
        out = []
        for p in rows:
            nid = str(p.get("id") or "").strip()
            label = str(p.get("name") or p.get("label") or nid).strip()
            if nid:
                out.append({"id": nid, "label": label})
        return out
    except Exception:  # noqa: BLE001
        try:
            packs, _errs = niches.load_all(cfg)
            return [
                {"id": str(nid), "label": str(getattr(pack, "name", None) or getattr(pack, "label", None) or nid)}
                for nid, pack in (packs or {}).items()
            ]
        except Exception:  # noqa: BLE001
            return []


def account_status(cfg) -> dict[str, Any]:
    """Read-only summary of connected YouTube & Instagram accounts (zero secrets)."""
    ig_list = []
    yt_list = []
    try:
        for a in accounts.list(cfg):
            pub = accounts.public(cfg, a)
            entry = {
                "id": pub.get("id", ""),
                "name": pub.get("name", ""),
                "handle": pub.get("handle", ""),
                "state": pub.get("state", ""),
                "enabled": bool(pub.get("enabled", True)),
            }
            if pub.get("platform") == "instagram":
                ig_list.append(entry)
            elif pub.get("platform") == "youtube":
                yt_list.append(entry)
    except Exception:  # noqa: BLE001
        log.warning("Could not read account list for Reels tab")
    return {
        "instagram": ig_list,
        "youtube": yt_list,
        "has_instagram": len(ig_list) > 0,
        "has_youtube": len(yt_list) > 0,
        "has_oembed_token": bool(_meta_oembed_token(cfg)),
    }


def instagram_profile_status(cfg, account_id: str = "") -> dict[str, Any]:
    """Check one or all connected Instagram accounts: refresh token if needed, read live publishing limit,
    and return a helpful status/error message without ever exposing tokens."""
    from . import instagram
    ig_accts = accounts.list(cfg, platform="instagram")
    if not ig_accts:
        return {
            "ok": True,
            "status": "not_connected",
            "account_id": "",
            "profile_name": "",
            "handle": "",
            "quota_used": None,
            "quota_total": None,
            "quota_remaining": None,
            "message": "No Instagram account connected. Go to Settings → Accounts to connect a Business or Creator account linked to a Facebook Page.",
            "profiles": [],
        }

    profiles: list[dict[str, Any]] = []
    for acct in ig_accts:
        pub = accounts.public(cfg, acct)
        aid = str(pub.get("id") or "")
        pname = str(pub.get("name") or aid)
        handle = str(pub.get("handle") or "")
        entry: dict[str, Any] = {
            "id": aid,
            "profile_name": pname,
            "handle": handle,
            "enabled": bool(pub.get("enabled", True)),
            "status": "connected",
            "quota_used": None,
            "quota_total": None,
            "quota_remaining": None,
            "message": "Connected via official Instagram Graph API.",
        }
        if not entry["enabled"]:
            entry["status"] = "disabled"
            entry["message"] = "Account is disabled in Settings → Accounts."
            profiles.append(entry)
            continue
        try:
            _a, conn = instagram._need(cfg, acct)
            instagram.ensure_fresh_connection(cfg, conn)
            used, total = instagram.quota_for(cfg, acct)
            entry["quota_used"] = int(used)
            entry["quota_total"] = int(total)
            entry["quota_remaining"] = max(0, int(total) - int(used))
            entry["message"] = f"Connected · Live 24h limit: {used}/{total} used ({entry['quota_remaining']} left)."
        except instagram.IGAuthError as e:
            low = str(e).lower()
            if "expired" in low or "invalid" in low or "190" in low or "102" in low:
                entry["status"] = "token_expired"
                entry["message"] = (
                    f"Token expired or revoked for {pname}. Go to Settings → Accounts → Reconnect Meta "
                    "to generate a fresh long-lived token."
                )
            else:
                entry["status"] = "permission_needed"
                entry["message"] = (
                    f"Missing Instagram permission for {pname}. Required: {instagram.PERMISSIONS}. "
                    "Reconnect in Settings → Accounts and approve all requested permissions."
                )
        except instagram.IGRateLimit as e:
            entry["status"] = "rate_limited"
            entry["message"] = f"Instagram rate limit reached for {pname}: {str(e)[:180]}"
        except instagram.SetupNeeded as e:
            entry["status"] = "not_connected"
            entry["message"] = str(e)[:220]
        except Exception as e:  # noqa: BLE001
            entry["status"] = "error"
            entry["message"] = f"Could not verify {pname}: {e.__class__.__name__}: {str(e)[:160]}"
        profiles.append(entry)

    sel_id = str(account_id or "").strip()
    active = next((p for p in profiles if p["id"] == sel_id), None) or profiles[0]
    return {
        "ok": True,
        "account_id": active["id"],
        "profile_name": active["profile_name"],
        "handle": active["handle"],
        "status": active["status"],
        "quota_used": active["quota_used"],
        "quota_total": active["quota_total"],
        "quota_remaining": active["quota_remaining"],
        "message": active["message"],
        "profiles": profiles,
    }


def overview(cfg) -> dict[str, Any]:
    """Full state payload for the Reels tab (Stage 1 + Stage 2)."""
    return {
        "ok": True,
        "min_links": MIN_SAMPLE_LINKS,
        "max_links": MAX_SAMPLE_LINKS,
        "timezone": DEFAULT_TIMEZONE,
        "data_dir": str(reels_dir(cfg)),
        "sets": list_sets(cfg),
        "niches": _list_niches_safe(cfg),
        "accounts": account_status(cfg),
        "analyses": list_analyses(cfg),
        "audience": _read_json(_file(cfg, "audience.json"), {}),
        "approved_creators": list_approved_creators(cfg),
        "matches": list_matches(cfg),
        "items": list_items(cfg),
        "schedule": get_schedule_view(cfg),
        "performance": get_performance_view(cfg),
        "stage": 5,
    }


# ---------------------------------------------------------------------------
# Stage 2 (Part 3): AI Sample Reference Set Analysis & Audience Insights
# ---------------------------------------------------------------------------

_FALLBACK_OFFSETS = {
    "Asia/Kolkata": timedelta(hours=5, minutes=30),
    "Asia/Calcutta": timedelta(hours=5, minutes=30),
    "IST": timedelta(hours=5, minutes=30),
    "UTC": timedelta(0),
    "GMT": timedelta(0),
    "America/New_York": timedelta(hours=-5),
    "America/Los_Angeles": timedelta(hours=-8),
    "America/Chicago": timedelta(hours=-6),
    "Europe/London": timedelta(0),
    "Europe/Berlin": timedelta(hours=1),
    "Asia/Dubai": timedelta(hours=4),
    "Asia/Singapore": timedelta(hours=8),
    "Asia/Tokyo": timedelta(hours=9),
}


def _safe_tz(tz_name: str | None):
    name = str(tz_name or DEFAULT_TIMEZONE).strip() or DEFAULT_TIMEZONE
    try:
        return name, ZoneInfo(name)
    except Exception:  # noqa: BLE001
        if name in _FALLBACK_OFFSETS:
            return name, timezone(_FALLBACK_OFFSETS[name], name=name)
        return DEFAULT_TIMEZONE, timezone(_FALLBACK_OFFSETS[DEFAULT_TIMEZONE], name=DEFAULT_TIMEZONE)


def _load_analyses_unlocked(cfg) -> list[dict[str, Any]]:
    data = _read_json(_file(cfg, "analyses.json"), {"reports": []})
    reps = data.get("reports") if isinstance(data, dict) else None
    return reps if isinstance(reps, list) else []


def _save_analyses_unlocked(cfg, reports: list[dict[str, Any]]) -> None:
    _write_json_atomic(_file(cfg, "analyses.json"), {"version": 1, "updated_at": _now_iso(), "reports": reports})


def list_analyses(cfg) -> list[dict[str, Any]]:
    with _LOCK:
        reps = _load_analyses_unlocked(cfg)
    return sorted(reps, key=lambda r: r.get("created_at") or "", reverse=True)


def _extract_hashtags_and_words(links: list[dict[str, Any]]) -> tuple[list[str], list[str]]:
    tags: list[str] = []
    seen_t: set[str] = set()
    word_counts: dict[str, int] = {}
    stop = {"the", "and", "for", "that", "this", "with", "you", "your", "are", "from", "just", "have", "what", "when", "how", "why", "will", "not", "but", "was", "all", "can", "more", "out", "get", "one", "reel", "reels", "instagram", "https", "http", "www", "com"}
    for l in links:
        blob = " ".join([str(l.get("title") or ""), str(l.get("caption") or "")])
        for m in re.findall(r"#([A-Za-z0-9_]{2,40})", blob):
            k = m.lower()
            if k not in seen_t:
                seen_t.add(k)
                tags.append("#" + m)
        for w in re.findall(r"[A-Za-z]{4,24}", blob.lower()):
            if w in stop:
                continue
            word_counts[w] = word_counts.get(w, 0) + 1
    top_words = [w for w, _ in sorted(word_counts.items(), key=lambda x: (-x[1], x[0]))[:10]]
    return tags[:15], top_words


def _fallback_report(ref_set: dict[str, Any], note: str) -> dict[str, Any]:
    links = ref_set.get("links") or []
    tags, words = _extract_hashtags_and_words(links)
    niche = ref_set.get("niche") or "general"
    lang = ref_set.get("language") or "en"
    creators = sorted({str(l.get("creator") or "").strip() for l in links if str(l.get("creator") or "").strip()})
    views = [int(l["views"]) for l in links if isinstance(l.get("views"), (int, float))]
    avg_views = int(sum(views) / len(views)) if views else None
    kw_seed = words or [niche, "shorts", "reels", "viral", "highlights"]
    return {
        "content_style": f"Short-form {niche} reels ({len(links)} sample links, language: {lang}). Add titles/captions or configure an AI provider in the AI tab for deeper style breakdown.",
        "topic": niche.capitalize() if niche else "Mixed / general",
        "hook_first_3s": "Open immediately with the peak moment, bold claim, or visual surprise inside the first 2–3 seconds.",
        "pacing_and_length": "Fast cuts with tight pacing; recommended 18–45 seconds (under 60s for YouTube Shorts).",
        "format": {
            "aspect_ratio": "9:16 vertical (1080×1920)",
            "captions_style": "High-contrast centered dynamic captions synced to speech",
            "music_or_sound": "Crisp voiceover/original audio with subtle background energy",
            "text_overlays": "Short hook headline overlay in first 3 seconds",
            "editing_style": "Tight jump cuts, zero dead air, punch-in zooms on key beats",
        },
        "caption_style": "Short hook line + 1-line value/question CTA + creator credit + 8–12 focused hashtags.",
        "hashtags": tags or [f"#{re.sub(r'[^a-z0-9]', '', niche.lower()) or 'reels'}", "#shorts", "#reels", "#viral", "#trending"],
        "keywords": kw_seed[:10],
        "winning_pattern": (
            f"Based on {len(links)} sample reels"
            + (f" (avg entered views: {avg_views:,})" if avg_views else "")
            + (f" from {', '.join(creators[:4])}" if creators else "")
            + ": strong visual/verbal hook early, concise vertical storytelling, clear payoff."
        ),
        "summary": f"Reference set \"{ref_set.get('name')}\" analyzed locally using metadata from {len(links)} Instagram Reel links.",
        "similar_video_profile": {
            "keywords": kw_seed[:8],
            "topics": [niche] if niche else ["entertainment", "highlights"],
            "min_seconds": 15,
            "max_seconds": 55,
            "style": f"Fast-paced vertical 9:16 {niche} clips with strong opening hook",
        },
        "ai_used": False,
        "ai_note": note,
    }


def _performance_feedback_summary(cfg) -> str:
    """Summarize actual performance results so future analyses and captions improve over time."""
    perf = _read_json(_file(cfg, "performance.json"), None)
    bits: list[str] = []
    if isinstance(perf, dict):
        best = perf.get("best_post")
        if isinstance(best, dict) and best.get("title"):
            bits.append(
                f"Best past post ({best.get('platform', '')}): \"{str(best.get('title'))[:80]}\" "
                f"({best.get('views', 0)} views, {best.get('likes', 0)} likes, {best.get('comments', 0)} comments)"
            )
        worst = perf.get("worst_post")
        if isinstance(worst, dict) and worst.get("title") and worst.get("id") != (best or {}).get("id"):
            bits.append(
                f"Lowest past post ({worst.get('platform', '')}): \"{str(worst.get('title'))[:80]}\" "
                f"({worst.get('views', 0)} views)"
            )
        actual = perf.get("best_times_actual") or []
        if actual:
            labels = [str(s.get("time_label") or "") for s in actual[:3] if s.get("time_label")]
            if labels:
                bits.append("Best posting times by actual results: " + ", ".join(labels))
    try:
        from . import analytics
        ab = analytics.prompt_feedback_block(cfg, max_chars=1200)
        if ab:
            bits.append(ab.strip())
    except Exception:  # noqa: BLE001
        pass
    return "\n".join(bits)


def _build_analysis_prompt(ref_set: dict[str, Any], perf_feedback: str = "") -> str:
    links = ref_set.get("links") or []
    lines = []
    for i, l in enumerate(links, 1):
        lines.append(
            f"{i}. URL: {l.get('url')} | Creator: {l.get('creator') or 'unknown'} | "
            f"Views: {l.get('views') if l.get('views') is not None else 'unknown'} | "
            f"Title/Hook: {l.get('title') or 'none'} | Caption: {(l.get('caption') or 'none')[:400]}"
        )
    fb_block = f"\nPast performance feedback from your own accounts:\n{perf_feedback}\n" if perf_feedback else ""
    return (
        "You are a short-form video strategist analyzing a Sample Reference Set of Instagram Reels.\n"
        f"Set name: {ref_set.get('name')}\n"
        f"Niche: {ref_set.get('niche') or 'general'}\n"
        f"Language: {ref_set.get('language') or 'en'}\n"
        f"Target platforms: {', '.join(ref_set.get('target_platforms') or ['instagram', 'youtube'])}\n\n"
        "Sample Reels:\n" + "\n".join(lines) + "\n" + fb_block + "\n"
        "Return ONLY valid JSON with these exact keys:\n"
        "{\n"
        '  "content_style": "string",\n'
        '  "topic": "string",\n'
        '  "hook_first_3s": "string",\n'
        '  "pacing_and_length": "string",\n'
        '  "format": {\n'
        '    "aspect_ratio": "9:16 vertical",\n'
        '    "captions_style": "string",\n'
        '    "music_or_sound": "string",\n'
        '    "text_overlays": "string",\n'
        '    "editing_style": "string"\n'
        '  },\n'
        '  "caption_style": "string",\n'
        '  "hashtags": ["#tag1", "#tag2"],\n'
        '  "keywords": ["kw1", "kw2"],\n'
        '  "winning_pattern": "string",\n'
        '  "summary": "short plain-language summary",\n'
        '  "similar_video_profile": {\n'
        '    "keywords": ["kw1", "kw2"],\n'
        '    "topics": ["topic1"],\n'
        '    "min_seconds": 15,\n'
        '    "max_seconds": 55,\n'
        '    "style": "string"\n'
        '  }\n'
        "}\n"
        "Note: Be honest if sample titles/captions are sparse — infer reasonable short-form best practices for the niche and mention it in summary."
    )


def _normalize_ai_report(obj: dict[str, Any], ref_set: dict[str, Any]) -> dict[str, Any]:
    fb = _fallback_report(ref_set, "")
    fmt = obj.get("format") if isinstance(obj.get("format"), dict) else {}
    prof = obj.get("similar_video_profile") if isinstance(obj.get("similar_video_profile"), dict) else {}
    hashtags = [str(x).strip() for x in (obj.get("hashtags") or []) if str(x).strip()]
    hashtags = [h if h.startswith("#") else "#" + h for h in hashtags][:15]
    keywords = [str(x).strip() for x in (obj.get("keywords") or []) if str(x).strip()][:15]
    prof_kw = [str(x).strip() for x in (prof.get("keywords") or keywords) if str(x).strip()][:12]
    prof_topics = [str(x).strip() for x in (prof.get("topics") or fb["similar_video_profile"]["topics"]) if str(x).strip()][:8]
    try:
        min_s = max(5, min(55, int(prof.get("min_seconds") or 15)))
    except (TypeError, ValueError):
        min_s = 15
    try:
        max_s = max(min_s + 5, min(60, int(prof.get("max_seconds") or 55)))
    except (TypeError, ValueError):
        max_s = 55
    return {
        "content_style": str(obj.get("content_style") or fb["content_style"]).strip(),
        "topic": str(obj.get("topic") or fb["topic"]).strip(),
        "hook_first_3s": str(obj.get("hook_first_3s") or fb["hook_first_3s"]).strip(),
        "pacing_and_length": str(obj.get("pacing_and_length") or fb["pacing_and_length"]).strip(),
        "format": {
            "aspect_ratio": str(fmt.get("aspect_ratio") or fb["format"]["aspect_ratio"]).strip(),
            "captions_style": str(fmt.get("captions_style") or fb["format"]["captions_style"]).strip(),
            "music_or_sound": str(fmt.get("music_or_sound") or fb["format"]["music_or_sound"]).strip(),
            "text_overlays": str(fmt.get("text_overlays") or fb["format"]["text_overlays"]).strip(),
            "editing_style": str(fmt.get("editing_style") or fb["format"]["editing_style"]).strip(),
        },
        "caption_style": str(obj.get("caption_style") or fb["caption_style"]).strip(),
        "hashtags": hashtags or fb["hashtags"],
        "keywords": keywords or fb["keywords"],
        "winning_pattern": str(obj.get("winning_pattern") or fb["winning_pattern"]).strip(),
        "summary": str(obj.get("summary") or fb["summary"]).strip(),
        "similar_video_profile": {
            "keywords": prof_kw or fb["similar_video_profile"]["keywords"],
            "topics": prof_topics,
            "min_seconds": min_s,
            "max_seconds": max_s,
            "style": str(prof.get("style") or fb["similar_video_profile"]["style"]).strip(),
        },
        "ai_used": True,
        "ai_note": "",
    }


def _rank_slots_from_timestamps(samples: list[tuple[str, float]], tz: ZoneInfo, tz_name: str) -> list[dict[str, Any]]:
    """Aggregate (ISO timestamp, engagement_score) into top 3 weekday+hour slots in tz."""
    buckets: dict[tuple[int, int], list[float]] = {}
    for ts, score in samples:
        if not ts:
            continue
        try:
            dt = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            local = dt.astimezone(tz)
        except Exception:  # noqa: BLE001
            continue
        key = (local.weekday(), local.hour)
        buckets.setdefault(key, []).append(float(score or 0.0))
    if not buckets:
        return []
    days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    ranked = []
    for (wd, hr), scores in buckets.items():
        avg = sum(scores) / len(scores)
        ranked.append((avg, len(scores), wd, hr))
    ranked.sort(key=lambda x: (-x[0], -x[1], x[2], x[3]))
    out = []
    for avg, cnt, wd, hr in ranked[:3]:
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


def _ig_audience_insights(cfg, tz_name: str, tz: ZoneInfo) -> dict[str, Any]:
    ig_accts = [a for a in accounts.list(cfg, platform="instagram") if a.get("enabled", True)]
    if not ig_accts:
        return {
            "platform": "instagram",
            "status": "not_connected",
            "message": "No Instagram account connected. Connect a Business/Creator account linked to a Facebook Page in the Accounts tab.",
            "best_slots": [],
            "account_count": 0,
            "posts_analyzed": 0,
        }
    try:
        from . import instagram
    except Exception as e:  # noqa: BLE001
        return {"platform": "instagram", "status": "error", "message": str(e), "best_slots": [], "account_count": len(ig_accts), "posts_analyzed": 0}
    samples: list[tuple[str, float]] = []
    errors: list[str] = []
    for acct in ig_accts:
        res = instagram.own_media_stats(cfg, acct, limit=25)
        if res.get("error"):
            errors.append(res["error"])
        elif res.get("insights_error"):
            errors.append(res["insights_error"])
        for m in res.get("media") or []:
            score = (
                float(m.get("views") or 0) * 1.0
                + float(m.get("like_count") or 0) * 5.0
                + float(m.get("comments_count") or 0) * 10.0
                + float(m.get("shares") or 0) * 15.0
                + float(m.get("saved") or 0) * 12.0
            )
            samples.append((m.get("timestamp") or "", score))
    best = _rank_slots_from_timestamps(samples, tz, tz_name)
    if not best:
        return {
            "platform": "instagram",
            "status": "permission_needed" if errors else "no_data",
            "message": "; ".join(errors[:2]) or "No recent Instagram media with insight timestamps found yet.",
            "best_slots": [],
            "account_count": len(ig_accts),
            "posts_analyzed": len(samples),
        }
    return {
        "platform": "instagram",
        "status": "ok",
        "message": ("; ".join(errors[:1]) if errors else f"Analyzed {len(samples)} recent posts via official Instagram Graph API."),
        "best_slots": best,
        "account_count": len(ig_accts),
        "posts_analyzed": len(samples),
    }


def _yt_audience_insights(cfg, tz_name: str, tz: ZoneInfo) -> dict[str, Any]:
    yt_accts = [a for a in accounts.list(cfg, platform="youtube") if a.get("enabled", True)]
    if not yt_accts:
        return {
            "platform": "youtube",
            "status": "not_connected",
            "message": "No YouTube channel connected. Connect your channel in the Accounts tab.",
            "best_slots": [],
            "account_count": 0,
            "posts_analyzed": 0,
        }
    try:
        from googleapiclient.discovery import build
        from . import youtube
    except Exception as e:  # noqa: BLE001
        return {"platform": "youtube", "status": "error", "message": f"YouTube client unavailable: {e}", "best_slots": [], "account_count": len(yt_accts), "posts_analyzed": 0}
    samples: list[tuple[str, float]] = []
    errors: list[str] = []
    for acct in yt_accts:
        try:
            creds = youtube.credentials_for(cfg, acct)
            svc = build("youtube", "v3", credentials=creds, cache_discovery=False)
            ch = svc.channels().list(part="contentDetails", mine=True).execute()
            items = ch.get("items") or []
            if not items:
                continue
            uploads = items[0].get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads")
            if not uploads:
                continue
            pl = svc.playlistItems().list(part="contentDetails", playlistId=uploads, maxResults=25).execute()
            vids = [it["contentDetails"]["videoId"] for it in (pl.get("items") or []) if it.get("contentDetails", {}).get("videoId")]
            if not vids:
                continue
            vd = svc.videos().list(part="snippet,statistics", id=",".join(vids[:25])).execute()
            for v in vd.get("items") or []:
                sn = v.get("snippet") or {}
                st = v.get("statistics") or {}
                score = (
                    float(st.get("viewCount") or 0) * 1.0
                    + float(st.get("likeCount") or 0) * 5.0
                    + float(st.get("commentCount") or 0) * 10.0
                )
                samples.append((sn.get("publishedAt") or "", score))
        except Exception as e:  # noqa: BLE001
            errors.append(f"{acct.get('name') or acct.get('id')}: {e.__class__.__name__}: {str(e)[:140]}")
    best = _rank_slots_from_timestamps(samples, tz, tz_name)
    if not best:
        return {
            "platform": "youtube",
            "status": "permission_needed" if errors else "no_data",
            "message": "; ".join(errors[:2]) or "No recent YouTube uploads found to compute best posting slots.",
            "best_slots": [],
            "account_count": len(yt_accts),
            "posts_analyzed": len(samples),
        }
    return {
        "platform": "youtube",
        "status": "ok",
        "message": ("; ".join(errors[:1]) if errors else f"Analyzed {len(samples)} recent uploads via official YouTube Data API."),
        "best_slots": best,
        "account_count": len(yt_accts),
        "posts_analyzed": len(samples),
    }


def analyze_audience_insights(cfg, tz_name: str | None = None) -> dict[str, Any]:
    """Read own Instagram & YouTube performance data to suggest best 3 posting time slots per platform."""
    tzn, tz = _safe_tz(tz_name)
    result = {
        "timezone": tzn,
        "updated_at": _now_iso(),
        "instagram": _ig_audience_insights(cfg, tzn, tz),
        "youtube": _yt_audience_insights(cfg, tzn, tz),
    }
    with _LOCK:
        _write_json_atomic(_file(cfg, "audience.json"), result)
    return result


def _extract_any_json(text: str) -> dict[str, Any] | None:
    """Extract the first JSON object from an AI reply (tolerates markdown fences and prose)."""
    if not text:
        return None
    t = text.strip()
    t = re.sub(r"^```[a-zA-Z]*\s*|\s*```$", "", t)
    dec = json.JSONDecoder()
    for m in re.finditer(r"\{", t):
        try:
            obj, _ = dec.raw_decode(t[m.start():])
        except ValueError:
            continue
        if isinstance(obj, dict):
            return obj
    return None


def analyze_set(cfg, set_id: str, tz_name: str | None = None) -> dict[str, Any]:
    """Run AI analysis on a saved Sample Reference Set plus audience insights, and persist the report."""
    ref_set = get_set(cfg, set_id)
    if not ref_set:
        raise ReelsError("Sample Reference Set not found.")
    if len(ref_set.get("links") or []) < MIN_SAMPLE_LINKS:
        raise ReelsError(f"Add at least {MIN_SAMPLE_LINKS} valid Instagram Reel links before analyzing.")

    report_body: dict[str, Any]
    try:
        perf_fb = _performance_feedback_summary(cfg)
        prompt = _build_analysis_prompt(ref_set, perf_feedback=perf_fb)
        raw = ai.run_claude_raw(cfg, prompt)
        parsed = _extract_any_json(raw or "")
        if isinstance(parsed, dict) and parsed:
            report_body = _normalize_ai_report(parsed, ref_set)
        else:
            report_body = _fallback_report(ref_set, "AI returned non-JSON output; showing structured baseline analysis.")
    except Exception as e:  # noqa: BLE001
        log.info("Reels AI analysis fallback: %s", e)
        report_body = _fallback_report(ref_set, f"AI backend unavailable ({e.__class__.__name__}). Showing baseline analysis — configure a provider in the AI tab for deeper insights.")

    audience = analyze_audience_insights(cfg, tz_name=tz_name)
    report = {
        "id": f"ran-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:4]}",
        "set_id": ref_set["id"],
        "set_name": ref_set.get("name") or "",
        "niche": ref_set.get("niche") or "",
        "language": ref_set.get("language") or "en",
        "target_platforms": ref_set.get("target_platforms") or ["instagram", "youtube"],
        "sample_count": len(ref_set.get("links") or []),
        "created_at": _now_iso(),
        **report_body,
        "audience": audience,
    }
    with _LOCK:
        reports = _load_analyses_unlocked(cfg)
        reports.append(report)
        _save_analyses_unlocked(cfg, reports[-30:])
        sets = _load_sets_unlocked(cfg)
        for s in sets:
            if s.get("id") == ref_set["id"]:
                s["last_analysis_id"] = report["id"]
                s["updated_at"] = _now_iso()
        _save_sets_unlocked(cfg, sets)
    return report


# ---------------------------------------------------------------------------
# Stage 3 (Part 4): Approved Creators, Legal Find Similar & Pipeline
# ---------------------------------------------------------------------------

VALID_LICENSES = ("owned", "creative_commons", "written_permission")


def _load_approved_unlocked(cfg) -> list[dict[str, Any]]:
    data = _read_json(_file(cfg, "approved_creators.json"), {"creators": []})
    rows = data.get("creators") if isinstance(data, dict) else None
    return rows if isinstance(rows, list) else []


def list_approved_creators(cfg) -> list[dict[str, Any]]:
    with _LOCK:
        return list(_load_approved_unlocked(cfg))


def add_approved_creator(cfg, payload: dict[str, Any]) -> dict[str, Any]:
    handle = " ".join(str(payload.get("handle") or "").split())[:100]
    if not handle:
        raise ReelsError("Enter a creator name, @handle, or YouTube channel ID.")
    platform = str(payload.get("platform") or "youtube").strip().lower()
    if platform not in ("youtube", "instagram"):
        platform = "youtube"
    url = _safe_http_url(payload.get("url"))
    permission_note = " ".join(str(payload.get("permission_note") or "").split())[:300]
    rec = {
        "id": f"cr-{uuid.uuid4().hex[:8]}",
        "handle": handle,
        "platform": platform,
        "channel_id": str(payload.get("channel_id") or "").strip()[:80],
        "url": url,
        "permission_note": permission_note or "Approved by user",
        "created_at": _now_iso(),
    }
    with _LOCK:
        rows = _load_approved_unlocked(cfg)
        rows.append(rec)
        _write_json_atomic(_file(cfg, "approved_creators.json"), {"version": 1, "updated_at": _now_iso(), "creators": rows})
    return rec


def remove_approved_creator(cfg, creator_id: str) -> bool:
    cid = str(creator_id or "").strip()
    with _LOCK:
        rows = _load_approved_unlocked(cfg)
        new_rows = [r for r in rows if r.get("id") != cid]
        if len(new_rows) == len(rows):
            return False
        _write_json_atomic(_file(cfg, "approved_creators.json"), {"version": 1, "updated_at": _now_iso(), "creators": new_rows})
    return True


def _load_matches_unlocked(cfg) -> list[dict[str, Any]]:
    data = _read_json(_file(cfg, "matches.json"), {"matches": []})
    rows = data.get("matches") if isinstance(data, dict) else None
    return rows if isinstance(rows, list) else []


def _save_matches_unlocked(cfg, matches: list[dict[str, Any]]) -> None:
    _write_json_atomic(_file(cfg, "matches.json"), {"version": 1, "updated_at": _now_iso(), "matches": matches})


def list_matches(cfg) -> list[dict[str, Any]]:
    with _LOCK:
        rows = _load_matches_unlocked(cfg)
    return sorted(rows, key=lambda r: (-float(r.get("match_score") or 0), r.get("created_at") or ""))


def _load_items_unlocked(cfg) -> list[dict[str, Any]]:
    data = _read_json(_file(cfg, "items.json"), {"items": []})
    rows = data.get("items") if isinstance(data, dict) else None
    return rows if isinstance(rows, list) else []


def _save_items_unlocked(cfg, items: list[dict[str, Any]]) -> None:
    _write_json_atomic(_file(cfg, "items.json"), {"version": 1, "updated_at": _now_iso(), "items": items})


def list_items(cfg) -> list[dict[str, Any]]:
    with _LOCK:
        rows = _load_items_unlocked(cfg)
    return sorted(rows, key=lambda r: r.get("updated_at") or r.get("created_at") or "", reverse=True)


def _iso_duration_to_seconds(iso: str) -> int:
    m = re.match(r"^PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$", str(iso or ""))
    if not m:
        return 0
    return int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60 + int(m.group(3) or 0)


def _match_score(title: str, desc: str, duration_s: int, profile: dict[str, Any], license_type: str) -> int:
    blob = f"{title} {desc}".lower()
    kws = [str(k).lower().strip() for k in (profile.get("keywords") or []) if str(k).strip()]
    hits = sum(1 for k in kws if k in blob)
    kw_score = int((hits / max(len(kws), 1)) * 55) if kws else 35
    lo = int(profile.get("min_seconds") or 10)
    hi = int(profile.get("max_seconds") or 60)
    if duration_s <= 0:
        dur_score = 10
    elif lo <= duration_s <= hi:
        dur_score = 25
    elif duration_s <= 90:
        dur_score = 15
    else:
        dur_score = 5
    lic_bonus = {"owned": 20, "written_permission": 15, "creative_commons": 12}.get(license_type, 0)
    return max(10, min(100, kw_score + dur_score + lic_bonus))


def _youtube_api_key() -> str:
    for name in ("youtube_api", "youtube:api_key"):
        try:
            v = secrets.get(name)
            if v:
                return str(v).strip()
        except Exception:  # noqa: BLE001
            continue
    return os.environ.get("YOUTUBE_API_KEY", "").strip()


def _yt_service_readonly(cfg):
    """Build a YouTube Data API v3 client using either a connected OAuth account or stored API key."""
    try:
        from googleapiclient.discovery import build
        from . import youtube
    except Exception:  # noqa: BLE001
        return None, "google-api-python-client is not installed."
    yt_accts = [a for a in accounts.list(cfg, platform="youtube") if a.get("enabled", True)]
    for acct in yt_accts:
        try:
            creds = youtube.credentials_for(cfg, acct)
            return build("youtube", "v3", credentials=creds, cache_discovery=False), "oauth"
        except Exception:  # noqa: BLE001
            continue
    key = _youtube_api_key()
    if key:
        return build("youtube", "v3", developerKey=key, cache_discovery=False), "api_key"
    return None, "Connect a YouTube channel in Accounts or add a YouTube Data API key in Trends."


def _fetch_yt_durations(svc, video_ids: list[str]) -> dict[str, dict[str, Any]]:
    if not video_ids:
        return {}
    out: dict[str, dict[str, Any]] = {}
    vd = svc.videos().list(part="contentDetails,status,statistics", id=",".join(video_ids[:25])).execute()
    for v in vd.get("items") or []:
        vid = v.get("id")
        if not vid:
            continue
        out[vid] = {
            "duration_s": _iso_duration_to_seconds((v.get("contentDetails") or {}).get("duration", "")),
            "license": (v.get("status") or {}).get("license", "youtube"),
            "views": int((v.get("statistics") or {}).get("viewCount") or 0),
        }
    return out


def find_similar(cfg, analysis_id: str | None = None, custom_query: str = "", max_results: int = 12) -> dict[str, Any]:
    """Search ONLY legal sources: own videos, approved creators, and YouTube Creative Commons."""
    reports = list_analyses(cfg)
    rep = next((r for r in reports if r.get("id") == analysis_id), None) if analysis_id else (reports[0] if reports else None)
    profile = (rep or {}).get("similar_video_profile") or {
        "keywords": ["highlights", "shorts"],
        "topics": ["general"],
        "min_seconds": 15,
        "max_seconds": 59,
        "style": "vertical short-form",
    }
    query = " ".join(str(custom_query or "").split()).strip() or " ".join((profile.get("keywords") or [])[:4]) or "shorts"
    max_results = max(3, min(20, int(max_results or 12)))

    svc, mode = _yt_service_readonly(cfg)
    if svc is None:
        return {
            "ok": True,
            "needs_setup": True,
            "message": mode + " You can also add your own or written-permission videos manually below.",
            "query": query,
            "matches": list_matches(cfg),
        }

    found: list[dict[str, Any]] = []
    seen_urls: set[str] = set()
    errors: list[str] = []

    def _add_yt_items(items_raw: list[dict[str, Any]], source_type: str, license_type: str, note: str):
        vids = []
        for it in items_raw:
            vid = (it.get("id") or {}).get("videoId") if isinstance(it.get("id"), dict) else it.get("id")
            if vid:
                vids.append(vid)
        details = {}
        try:
            details = _fetch_yt_durations(svc, vids)
        except Exception as e:  # noqa: BLE001
            errors.append(f"details: {e.__class__.__name__}")
        for it in items_raw:
            vid = (it.get("id") or {}).get("videoId") if isinstance(it.get("id"), dict) else it.get("id")
            if not vid:
                continue
            url = f"https://www.youtube.com/watch?v={vid}"
            if url in seen_urls:
                continue
            seen_urls.add(url)
            sn = it.get("snippet") or {}
            det = details.get(vid) or {}
            dur = int(det.get("duration_s") or 0)
            title = str(sn.get("title") or "").strip()
            desc = str(sn.get("description") or "").strip()
            thumb = ((sn.get("thumbnails") or {}).get("medium") or (sn.get("thumbnails") or {}).get("default") or {}).get("url") or ""
            creator = str(sn.get("channelTitle") or "").strip()
            score = _match_score(title, desc, dur, profile, license_type)
            found.append({
                "id": f"m-yt-{vid}",
                "platform": "youtube",
                "source_type": source_type,
                "url": url,
                "title": title[:160],
                "creator": creator[:100],
                "thumbnail": _safe_http_url(thumb),
                "duration_seconds": dur,
                "views": det.get("views"),
                "license": license_type,
                "license_label": {"owned": "Owned by you", "written_permission": "Approved creator (permission)", "creative_commons": "Creative Commons (CC BY)"}.get(license_type, license_type),
                "permission_note": note,
                "match_score": score,
                "analysis_id": (rep or {}).get("id", ""),
                "created_at": _now_iso(),
            })

    # 1. Own videos (only if OAuth available)
    if mode == "oauth":
        try:
            ch = svc.channels().list(part="contentDetails", mine=True).execute()
            c_items = ch.get("items") or []
            uploads = c_items[0].get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads") if c_items else None
            if uploads:
                pl = svc.playlistItems().list(part="snippet,contentDetails", playlistId=uploads, maxResults=10).execute()
                own_raw = [{"id": {"videoId": it["contentDetails"]["videoId"]}, "snippet": it.get("snippet") or {}}
                           for it in (pl.get("items") or []) if it.get("contentDetails", {}).get("videoId")]
                _add_yt_items(own_raw, "own", "owned", "Your connected YouTube channel")
        except Exception as e:  # noqa: BLE001
            errors.append(f"own channel: {e.__class__.__name__}")

    # 2. Approved YouTube creators
    for cr in list_approved_creators(cfg):
        if cr.get("platform") != "youtube" or not cr.get("channel_id"):
            continue
        try:
            res = svc.search().list(part="snippet", channelId=cr["channel_id"], q=query, type="video", maxResults=5, videoDuration="short").execute()
            _add_yt_items(res.get("items") or [], "approved_creator", "written_permission", cr.get("permission_note") or "Approved creator")
        except Exception as e:  # noqa: BLE001
            errors.append(f"creator {cr.get('handle')}: {e.__class__.__name__}")

    # 3. Creative Commons YouTube Shorts
    try:
        res = svc.search().list(
            part="snippet", q=query, type="video", videoLicense="creativeCommon",
            videoDuration="short", maxResults=max_results,
        ).execute()
        _add_yt_items(res.get("items") or [], "creative_commons", "creative_commons", "YouTube Creative Commons (CC BY) license")
    except Exception as e:  # noqa: BLE001
        errors.append(f"creative_commons: {e.__class__.__name__}")

    found.sort(key=lambda x: (-x["match_score"], x["created_at"]))
    with _LOCK:
        _save_matches_unlocked(cfg, found[:40])
    msg = f"Found {len(found)} legal match(es) for \"{query}\"."
    if errors:
        msg += " Notes: " + "; ".join(errors[:2])
    return {"ok": True, "needs_setup": False, "message": msg, "query": query, "matches": found[:40]}


def add_manual_match(cfg, payload: dict[str, Any]) -> dict[str, Any]:
    """Allow the user to add their own video or a video with written permission."""
    raw_url = str(payload.get("url") or "").strip()
    if not _safe_http_url(raw_url):
        raise ReelsError("Enter a valid https:// video link.")
    title = " ".join(str(payload.get("title") or "").split())[:160] or "Manual video"
    creator = " ".join(str(payload.get("creator") or "").split())[:100] or "You"
    lic = str(payload.get("license") or "owned").strip().lower()
    if lic not in VALID_LICENSES:
        raise ReelsError("License must be one of: owned, creative_commons, written_permission.")
    note = " ".join(str(payload.get("permission_note") or "").split())[:300]
    dur = 0
    try:
        dur = max(0, int(payload.get("duration_seconds") or 0))
    except (TypeError, ValueError):
        dur = 0
    rec = {
        "id": f"m-man-{uuid.uuid4().hex[:8]}",
        "platform": "youtube" if "youtu" in raw_url.lower() else "other",
        "source_type": "own" if lic == "owned" else ("creative_commons" if lic == "creative_commons" else "approved_creator"),
        "url": raw_url,
        "title": title,
        "creator": creator,
        "thumbnail": _safe_http_url(payload.get("thumbnail")),
        "duration_seconds": dur,
        "views": None,
        "license": lic,
        "license_label": {"owned": "Owned by you", "written_permission": "Written permission", "creative_commons": "Creative Commons (CC BY)"}[lic],
        "permission_note": note or ("Owned by user" if lic == "owned" else "License/permission recorded by user"),
        "match_score": 95 if lic == "owned" else 85,
        "analysis_id": str(payload.get("analysis_id") or ""),
        "created_at": _now_iso(),
    }
    with _LOCK:
        matches = _load_matches_unlocked(cfg)
        matches.insert(0, rec)
        _save_matches_unlocked(cfg, matches[:50])
    return rec


def _process_video_pipeline(cfg, src: Path, dst: Path, max_seconds: int = 59) -> tuple[bool, str]:
    """Run downloaded video through existing Look (9:16, <60s), Sound (loudnorm), and Watermark settings."""
    ff = edits._ffmpeg() or shutil.which("ffmpeg")
    if not ff:
        shutil.copy2(src, dst)
        return False, "ffmpeg not found; kept original video without re-encoding."
    clip_cfg = getattr(cfg, "clip", None)
    audio_cfg = getattr(cfg, "audio", None)
    cfg_max = int(getattr(clip_cfg, "max_seconds", 59) or 59)
    limit_s = max(5, min(59, max_seconds, cfg_max))
    loudnorm = bool(getattr(audio_cfg, "loudnorm", True))

    vf = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1"
    tmp_out = dst.with_suffix(".tmp.mp4")
    cmd = [ff, "-y", "-i", str(src), "-t", str(limit_s), "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p"]
    if loudnorm:
        cmd += ["-af", "loudnorm=I=-14:TP=-1.5:LRA=11"]
    cmd += ["-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(tmp_out)]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        if (proc.returncode != 0 or not tmp_out.exists()) and loudnorm:
            # Retry without loudnorm (e.g. silent or near-silent audio tracks where loudnorm emits NaN)
            tmp_out.unlink(missing_ok=True)
            cmd_noln = [ff, "-y", "-i", str(src), "-t", str(limit_s), "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(tmp_out)]
            proc = subprocess.run(cmd_noln, capture_output=True, text=True, timeout=180)
            loudnorm = False
        if proc.returncode != 0 or not tmp_out.exists():
            return False, f"ffmpeg failed: {(proc.stderr or '')[-180:]}"
        # Apply existing watermark setting when enabled
        wm_text = watermark.text_for(cfg, None) if hasattr(cfg, "watermark") else None
        if wm_text:
            try:
                watermark.apply(cfg, tmp_out, wm_text, dst)
                tmp_out.unlink(missing_ok=True)
                return True, f"Processed 9:16 ≤{limit_s}s + watermark ({wm_text})" + (" + loudnorm" if loudnorm else "")
            except Exception as e:  # noqa: BLE001
                log.warning("Watermark apply failed; using unwatermarked: %s", e)
        os.replace(tmp_out, dst)
        return True, f"Processed 9:16 ≤{limit_s}s" + (" + loudnorm" if loudnorm else "")
    except Exception as e:  # noqa: BLE001
        tmp_out.unlink(missing_ok=True)
        return False, f"Pipeline error: {e}"


def download_and_prepare(cfg, match_ids: list[str]) -> dict[str, Any]:
    """Download ONLY selected legal matches into data/reels/downloads/ and run the existing media pipeline."""
    if not isinstance(match_ids, list) or not match_ids:
        raise ReelsError("Select at least one video to download.")
    ytdlp = ig_download.ytdlp_bin() or shutil.which("yt-dlp")
    matches_by_id = {m.get("id"): m for m in list_matches(cfg)}
    created: list[dict[str, Any]] = []
    errors: list[str] = []

    for mid in match_ids[:10]:
        m = matches_by_id.get(mid)
        if not m:
            errors.append(f"{mid}: match not found")
            continue
        lic = str(m.get("license") or "").lower()
        if lic not in VALID_LICENSES:
            errors.append(f"{m.get('title')}: blocked — missing legal reuse license")
            continue
        url = str(m.get("url") or "")
        if "instagram.com" in url.lower():
            errors.append(f"{m.get('title')}: Instagram scraping is disabled; download only owned/CC/permitted sources.")
            continue
        item_id = f"ri-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:4]}"
        item_dir = downloads_dir(cfg) / item_id
        item_dir.mkdir(parents=True, exist_ok=True)
        src_path = item_dir / "source.mp4"
        prep_path = item_dir / "prepared.mp4"

        dl_status = "pending"
        dl_note = ""
        if ytdlp:
            try:
                cmd = [ytdlp, "-f", "mp4/best[ext=mp4]/best", "-o", str(src_path), "--no-playlist", url]
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
                if proc.returncode == 0 and src_path.exists():
                    ok, note = _process_video_pipeline(cfg, src_path, prep_path)
                    dl_status = "ready" if ok else "raw_ready"
                    dl_note = note
                else:
                    dl_status = "download_failed"
                    dl_note = (proc.stderr or "yt-dlp failed")[-200:]
            except Exception as e:  # noqa: BLE001
                dl_status = "download_failed"
                dl_note = str(e)[:200]
        else:
            dl_status = "needs_ytdlp"
            dl_note = "yt-dlp is not installed; license record saved so you can provide the file."

        record = {
            "id": item_id,
            "match_id": mid,
            "url": url,
            "platform": m.get("platform") or "youtube",
            "title": m.get("title") or "",
            "creator": m.get("creator") or "",
            "thumbnail": m.get("thumbnail") or "",
            "duration_seconds": m.get("duration_seconds") or 0,
            "license": lic,
            "license_label": m.get("license_label") or lic,
            "permission_note": m.get("permission_note") or "",
            "analysis_id": m.get("analysis_id") or "",
            "source_file": str(src_path) if src_path.exists() else "",
            "prepared_file": str(prep_path) if prep_path.exists() else "",
            "pipeline_status": dl_status,
            "pipeline_note": dl_note,
            "review_status": "review_pending",
            "created_at": _now_iso(),
            "updated_at": _now_iso(),
        }
        _write_json_atomic(item_dir / "record.json", {
            "original_link": url,
            "creator": record["creator"],
            "license": lic,
            "permission_note": record["permission_note"],
            "downloaded_at": record["created_at"],
        })
        created.append(record)

    if created:
        with _LOCK:
            items = _load_items_unlocked(cfg)
            items.extend(created)
            _save_items_unlocked(cfg, items)
    return {"ok": True, "created": created, "errors": errors, "items": list_items(cfg)}


def get_item_media(cfg, item_id: str, kind: str = "prepared") -> Path | None:
    iid = str(item_id or "").strip()
    if not re.fullmatch(r"ri-[A-Za-z0-9-]+", iid):
        return None
    item_dir = downloads_dir(cfg) / iid
    p = item_dir / ("prepared.mp4" if kind == "prepared" else "source.mp4")
    if p.exists():
        return p
    alt = item_dir / "source.mp4"
    return alt if alt.exists() else None


# ---------------------------------------------------------------------------
# Stage 4 (Parts 5 & 6): Auto-Generated Captions, Review Queue & Scheduler
# ---------------------------------------------------------------------------

def _default_hashtags(base: list[str], niche: str = "") -> list[str]:
    extras = ["#shorts", "#reels", "#viral", "#trending", "#explore", "#fyp", "#mustwatch", "#video", "#creator", "#daily"]
    if niche:
        clean = re.sub(r"[^a-z0-9]", "", niche.lower())
        if clean:
            extras.insert(0, f"#{clean}")
    out: list[str] = []
    seen: set[str] = set()
    for t in list(base) + extras:
        s = str(t or "").strip()
        if not s:
            continue
        if not s.startswith("#"):
            s = "#" + re.sub(r"\s+", "", s)
        k = s.lower()
        if k not in seen:
            seen.add(k)
            out.append(s)
        if len(out) >= 12:
            break
    return out


def generate_item_copy(cfg, item_id: str) -> dict[str, Any]:
    """Auto-generate editable caption, Shorts title, description, 8-15 hashtags, hook, CTA & credit."""
    with _LOCK:
        items = _load_items_unlocked(cfg)
        item = next((i for i in items if i.get("id") == item_id), None)
        if not item:
            raise ReelsError("Video item not found.")

    reports = list_analyses(cfg)
    rep = next((r for r in reports if r.get("id") == item.get("analysis_id")), None) if item.get("analysis_id") else (reports[0] if reports else None)
    niche = (rep or {}).get("niche") or ""
    pattern = (rep or {}).get("winning_pattern") or "Strong opening hook, concise pacing, clear payoff."
    base_tags = (rep or {}).get("hashtags") or []
    base_kws = (rep or {}).get("keywords") or []
    creator = item.get("creator") or "Original Creator"
    src_url = item.get("url") or ""
    credit_line = f"Credit: {creator}" + (f" ({src_url})" if src_url else "")

    hook = f"Wait for the ending — {item.get('title') or 'you need to see this'}!"[:120]
    cta = "Follow for more daily highlights! What did you think? Comment below."
    hashtags = _default_hashtags(base_tags, niche)
    keywords = list(dict.fromkeys([str(k).strip() for k in (base_kws + [niche, "shorts", "reels"]) if str(k).strip()]))[:15]
    yt_title = (item.get("title") or hook)[:95]
    caption = f"{hook}\n\n{cta}\n\n{credit_line}\n\n{' '.join(hashtags)}"
    description = f"{hook}\n\n{cta}\n\n{credit_line}\n\n{' '.join(hashtags)}"

    ai_used = False
    try:
        perf_fb = _performance_feedback_summary(cfg)
        fb_line = f"\nPast performance feedback:\n{perf_fb}\n" if perf_fb else ""
        prompt = (
            "Write short-form social copy for a vertical 9:16 Reel / YouTube Short.\n"
            f"Video title: {item.get('title')}\nCreator: {creator}\nSource URL: {src_url}\n"
            f"Winning pattern: {pattern}\nNiche: {niche or 'general'}\n{fb_line}"
            "Return ONLY JSON with keys:\n"
            '{"hook_line":"...","cta":"...","yt_title":"max 95 chars","caption":"...","description":"...","hashtags":["#t1"],"keywords":["k1"]}\n'
            "Include 8 to 15 relevant hashtags. Keep credit line intact."
        )
        raw = ai.run_claude_raw(cfg, prompt)
        obj = _extract_any_json(raw or "")
        if isinstance(obj, dict) and obj:
            hook = str(obj.get("hook_line") or hook).strip()[:160]
            cta = str(obj.get("cta") or cta).strip()[:200]
            yt_title = str(obj.get("yt_title") or yt_title).strip()[:95]
            raw_tags = [str(t).strip() for t in (obj.get("hashtags") or []) if str(t).strip()]
            hashtags = _default_hashtags(raw_tags + base_tags, niche)[:15]
            keywords = list(dict.fromkeys([str(k).strip() for k in (obj.get("keywords") or keywords) if str(k).strip()]))[:15]
            caption = str(obj.get("caption") or f"{hook}\n\n{cta}").strip()
            if credit_line not in caption:
                caption = f"{caption}\n\n{credit_line}"
            description = str(obj.get("description") or caption).strip()
            if credit_line not in description:
                description = f"{description}\n\n{credit_line}"
            ai_used = True
    except Exception:  # noqa: BLE001
        pass

    meta = {
        "hook_line": hook,
        "cta": cta,
        "credit_line": credit_line,
        "caption": caption,
        "yt_title": yt_title,
        "description": description,
        "hashtags": hashtags,
        "keywords": keywords,
        "cover_frame_s": 1.0,
        "audio_choice": "original",
        "share_to_facebook": False,
        "comments_enabled": True,
        "yt_category": "24",  # Entertainment
        "yt_language": (rep or {}).get("language") or "en",
        "yt_made_for_kids": False,
        "yt_visibility": "public",
        "yt_tags": keywords[:15],
        "target_platforms": (rep or {}).get("target_platforms") or ["instagram", "youtube"],
        "ai_generated": ai_used,
    }
    with _LOCK:
        items = _load_items_unlocked(cfg)
        for i in items:
            if i.get("id") == item_id:
                i["copy"] = meta
                i["updated_at"] = _now_iso()
                saved = i
                break
        _save_items_unlocked(cfg, items)
    return saved


def update_item_copy(cfg, item_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Save user edits to any caption / metadata / platform setting field."""
    with _LOCK:
        items = _load_items_unlocked(cfg)
        item = next((i for i in items if i.get("id") == item_id), None)
        if not item:
            raise ReelsError("Video item not found.")
        copy = dict(item.get("copy") or {})
        for k in ("hook_line", "cta", "credit_line", "caption", "yt_title", "description", "audio_choice", "yt_category", "yt_language", "yt_visibility"):
            if k in payload:
                copy[k] = str(payload.get(k) or "").strip()
        if "hashtags" in payload:
            raw = payload["hashtags"]
            if isinstance(raw, str):
                raw = [x.strip() for x in re.split(r"[\s,]+", raw) if x.strip()]
            copy["hashtags"] = [t if t.startswith("#") else "#" + t for t in raw][:15]
        if "keywords" in payload:
            raw = payload["keywords"]
            if isinstance(raw, str):
                raw = [x.strip() for x in raw.split(",") if x.strip()]
            copy["keywords"] = [str(x).strip() for x in raw if str(x).strip()][:20]
        if "yt_tags" in payload:
            raw = payload["yt_tags"]
            if isinstance(raw, str):
                raw = [x.strip() for x in raw.split(",") if x.strip()]
            copy["yt_tags"] = [str(x).strip() for x in raw if str(x).strip()][:25]
        if "cover_frame_s" in payload:
            try:
                copy["cover_frame_s"] = max(0.0, float(payload["cover_frame_s"] or 0.0))
            except (TypeError, ValueError):
                pass
        for bk in ("share_to_facebook", "comments_enabled", "yt_made_for_kids"):
            if bk in payload:
                copy[bk] = bool(payload[bk])
        if "target_platforms" in payload:
            copy["target_platforms"] = _clean_platforms(payload["target_platforms"])
        item["copy"] = copy
        item["updated_at"] = _now_iso()
        _save_items_unlocked(cfg, items)
        return item


def set_item_review_status(cfg, item_id: str, status: str) -> dict[str, Any]:
    """Approve, reject, or return an item to pending review."""
    st = str(status or "").strip().lower()
    if st not in ("approved", "rejected", "review_pending"):
        raise ReelsError("Invalid review status.")
    with _LOCK:
        items = _load_items_unlocked(cfg)
        item = next((i for i in items if i.get("id") == item_id), None)
        if not item:
            raise ReelsError("Video item not found.")
        item["review_status"] = st
        item["reviewed_at"] = _now_iso()
        item["updated_at"] = _now_iso()
        _save_items_unlocked(cfg, items)
        return item


# ---------------------------------------------------------------------------
# Schedule & spacing rules (max posts/day, min gap between posts)
# ---------------------------------------------------------------------------

def _load_schedule_unlocked(cfg) -> dict[str, Any]:
    data = _read_json(_file(cfg, "schedule.json"), {})
    if not isinstance(data, dict):
        data = {}
    settings = data.get("settings") if isinstance(data.get("settings"), dict) else {}
    settings.setdefault("max_per_day", 3)
    settings.setdefault("min_gap_minutes", 180)
    settings.setdefault("timezone", DEFAULT_TIMEZONE)
    settings.setdefault("auto_refresh_hours", 6)
    posts = data.get("posts") if isinstance(data.get("posts"), list) else []
    return {"version": 1, "settings": settings, "posts": posts}


def _save_schedule_unlocked(cfg, data: dict[str, Any]) -> None:
    data["updated_at"] = _now_iso()
    _write_json_atomic(_file(cfg, "schedule.json"), data)


def get_schedule_view(cfg) -> dict[str, Any]:
    with _LOCK:
        data = _load_schedule_unlocked(cfg)
    data["posts"] = sorted(data["posts"], key=lambda p: p.get("scheduled_for") or "")
    data["suggested_slot"] = _suggest_next_slot(cfg, data)
    return data


def update_schedule_settings(cfg, payload: dict[str, Any]) -> dict[str, Any]:
    with _LOCK:
        data = _load_schedule_unlocked(cfg)
        s = data["settings"]
        if "max_per_day" in payload:
            s["max_per_day"] = max(1, min(20, int(payload["max_per_day"] or 3)))
        if "min_gap_minutes" in payload:
            s["min_gap_minutes"] = max(15, min(1440, int(payload["min_gap_minutes"] or 180)))
        if "timezone" in payload:
            tzn, _ = _safe_tz(str(payload["timezone"] or DEFAULT_TIMEZONE))
            s["timezone"] = tzn
        if "auto_refresh_hours" in payload:
            try:
                s["auto_refresh_hours"] = max(1, min(48, int(payload["auto_refresh_hours"] or 6)))
            except (TypeError, ValueError):
                pass
        _save_schedule_unlocked(cfg, data)
    return get_schedule_view(cfg)


def _suggest_next_slot(cfg, sched_data: dict[str, Any]) -> str:
    """Suggest the next free time slot using audience insights + spacing rules."""
    settings = sched_data["settings"]
    tzn, tz = _safe_tz(settings.get("timezone"))
    aud = _read_json(_file(cfg, "audience.json"), {})
    best_hours: list[int] = []
    # Prefer actual past performance slots first (feedback loop), then platform insights
    for sl in aud.get("actual_best_slots") or []:
        h = sl.get("hour")
        if isinstance(h, int) and h not in best_hours:
            best_hours.append(h)
    for plat in ("instagram", "youtube"):
        for sl in (aud.get(plat) or {}).get("best_slots") or []:
            h = sl.get("hour")
            if isinstance(h, int) and h not in best_hours:
                best_hours.append(h)
    if not best_hours:
        best_hours = [18, 12, 20]  # sensible default peak hours in IST
    gap = timedelta(minutes=int(settings.get("min_gap_minutes") or 180))
    max_day = int(settings.get("max_per_day") or 3)
    active = [p for p in sched_data["posts"] if p.get("status") in ("scheduled", "posting", "posted")]
    active_dts: list[datetime] = []
    for p in active:
        try:
            dt = datetime.fromisoformat(str(p.get("scheduled_for") or "").replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=tz)
            active_dts.append(dt.astimezone(tz))
        except Exception:  # noqa: BLE001
            pass

    now = datetime.now(tz) + timedelta(minutes=30)
    for day_offset in range(0, 14):
        day = (now + timedelta(days=day_offset)).date()
        count_day = sum(1 for d in active_dts if d.date() == day)
        if count_day >= max_day:
            continue
        for hr in best_hours:
            cand = datetime(day.year, day.month, day.day, hr, 0, tzinfo=tz)
            if cand <= now:
                continue
            if all(abs(cand - d) >= gap for d in active_dts):
                return cand.isoformat(timespec="minutes")
    return (now + timedelta(hours=2)).isoformat(timespec="minutes")


def _check_spacing(sched_data: dict[str, Any], target_iso: str, skip_post_id: str = "") -> None:
    settings = sched_data["settings"]
    tzn, tz = _safe_tz(settings.get("timezone"))
    try:
        target = datetime.fromisoformat(str(target_iso).replace("Z", "+00:00"))
        if target.tzinfo is None:
            target = target.replace(tzinfo=tz)
        target = target.astimezone(tz)
    except Exception as e:  # noqa: BLE001
        raise ReelsError(f"Invalid schedule date/time: {e}") from e
    gap = timedelta(minutes=int(settings.get("min_gap_minutes") or 180))
    max_day = int(settings.get("max_per_day") or 3)
    same_day = 0
    for p in sched_data["posts"]:
        if p.get("id") == skip_post_id or p.get("status") not in ("scheduled", "posting"):
            continue
        try:
            dt = datetime.fromisoformat(str(p.get("scheduled_for") or "").replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=tz)
            dt = dt.astimezone(tz)
        except Exception:  # noqa: BLE001
            continue
        if dt.date() == target.date():
            same_day += 1
        if abs(target - dt) < gap:
            raise ReelsError(f"Too close to another scheduled post ({dt.strftime('%Y-%m-%d %H:%M')} {tzn}). Min gap is {int(settings['min_gap_minutes'])} min.")
    if same_day >= max_day:
        raise ReelsError(f"Daily cap reached ({max_day} posts/day on {target.date()}). Change max posts/day or pick another day.")


def schedule_item(cfg, item_id: str, scheduled_for: str = "", platforms: list[str] | None = None) -> dict[str, Any]:
    """Schedule an APPROVED video. Refuses unapproved items."""
    with _LOCK:
        items = _load_items_unlocked(cfg)
        item = next((i for i in items if i.get("id") == item_id), None)
        if not item:
            raise ReelsError("Video item not found.")
        if item.get("review_status") != "approved":
            raise ReelsError("Approve this video in Review Queue before scheduling. Nothing posts without your approval.")
        lic = str(item.get("license") or item.get("permission_status") or "").strip().lower()
        if lic not in VALID_LICENSES:
            raise ReelsError(
                "Blocked: this video has no reuse permission (license/permission_status must be owned, "
                "written_permission, or creative_commons). Other creators' videos are for research only."
            )
        data = _load_schedule_unlocked(cfg)
        when = str(scheduled_for or "").strip() or _suggest_next_slot(cfg, data)
        _check_spacing(data, when)
        plats = _clean_platforms(platforms or (item.get("copy") or {}).get("target_platforms") or ["instagram", "youtube"])
        post = {
            "id": f"rp-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:4]}",
            "item_id": item_id,
            "title": (item.get("copy") or {}).get("yt_title") or item.get("title") or "Untitled",
            "platforms": plats,
            "scheduled_for": when,
            "status": "scheduled",
            "attempts": 0,
            "last_error": "",
            "published": {},
            "created_at": _now_iso(),
            "updated_at": _now_iso(),
        }
        data["posts"].append(post)
        _save_schedule_unlocked(cfg, data)
        return post


def reschedule_post(cfg, post_id: str, new_time: str) -> dict[str, Any]:
    with _LOCK:
        data = _load_schedule_unlocked(cfg)
        post = next((p for p in data["posts"] if p.get("id") == post_id), None)
        if not post:
            raise ReelsError("Scheduled post not found.")
        if post.get("status") not in ("scheduled", "failed"):
            raise ReelsError("Only scheduled or failed posts can be rescheduled.")
        _check_spacing(data, new_time, skip_post_id=post_id)
        post["scheduled_for"] = new_time
        post["status"] = "scheduled"
        post["last_error"] = ""
        post["updated_at"] = _now_iso()
        _save_schedule_unlocked(cfg, data)
        return post


def cancel_post(cfg, post_id: str) -> bool:
    with _LOCK:
        data = _load_schedule_unlocked(cfg)
        post = next((p for p in data["posts"] if p.get("id") == post_id), None)
        if not post:
            return False
        data["posts"] = [p for p in data["posts"] if p.get("id") != post_id]
        _save_schedule_unlocked(cfg, data)
        return True


def _publish_one_platform(cfg, item: dict[str, Any], platform: str) -> str:
    """Post to Instagram Reels or YouTube Shorts via existing official API helpers."""
    lic = str(item.get("license") or item.get("permission_status") or "").strip().lower()
    if lic not in VALID_LICENSES:
        raise RuntimeError(
            "Blocked: video lacks reuse permission (owned / written_permission / creative_commons required)."
        )
    media_path = get_item_media(cfg, item["id"], "prepared")
    if not media_path or not media_path.exists():
        raise RuntimeError("Prepared video file not found in data/reels/downloads/.")
    copy = item.get("copy") or {}
    cover_s = copy.get("cover_frame_s")
    thumb_ms = int(float(cover_s) * 1000) if isinstance(cover_s, (int, float)) and cover_s >= 0 else None
    clip_like = {
        "id": item["id"],
        "video": str(media_path),
        "title": copy.get("yt_title") or item.get("title") or "",
        "description": copy.get("description") or copy.get("caption") or "",
        "caption": copy.get("caption") or "",
        "hashtags": copy.get("hashtags") or [],
        "tags": copy.get("yt_tags") or copy.get("keywords") or [],
        "made_for_kids": bool(copy.get("yt_made_for_kids", False)),
        "visibility": copy.get("yt_visibility") or "public",
        "share_to_feed": bool(copy.get("share_to_feed", True)),
        "share_to_facebook": bool(copy.get("share_to_facebook", False)),
        "cover_url": str(copy.get("cover_url") or ""),
        "thumb_offset": thumb_ms,
        "trial_graduation": str(copy.get("trial_graduation") or ""),
    }
    if platform == "instagram":
        from . import instagram
        ig_accts = [a for a in accounts.list(cfg, platform="instagram") if a.get("enabled", True)]
        if not ig_accts:
            raise RuntimeError("No Instagram account connected. Connect one in the Accounts tab.")
        res = instagram.publish_to(cfg, ig_accts[0], clip_like)
        return str((res or ("", ""))[0])
    if platform == "youtube":
        from . import youtube
        yt_accts = [a for a in accounts.list(cfg, platform="youtube") if a.get("enabled", True)]
        if not yt_accts:
            raise RuntimeError("No YouTube channel connected. Connect one in the Accounts tab.")
        res = youtube.upload_to(cfg, yt_accts[0], clip_like)
        return str((res or ("", ""))[0])
    raise RuntimeError(f"Unsupported platform: {platform}")


def publish_post_now(cfg, post_id: str) -> dict[str, Any]:
    """Execute posting with 1 automatic retry on failure, then mark failed with reason."""
    with _LOCK:
        data = _load_schedule_unlocked(cfg)
        post = next((p for p in data["posts"] if p.get("id") == post_id), None)
        if not post:
            raise ReelsError("Scheduled post not found.")
        item = next((i for i in _load_items_unlocked(cfg) if i.get("id") == post.get("item_id")), None)
        if not item:
            raise ReelsError("Referenced video item not found.")
        if item.get("review_status") != "approved":
            raise ReelsError("Item must be approved before posting.")
        post["status"] = "posting"
        post["updated_at"] = _now_iso()
        _save_schedule_unlocked(cfg, data)

    published: dict[str, str] = dict(post.get("published") or {})
    errors: list[str] = []
    attempts = int(post.get("attempts") or 0)
    for plat in post.get("platforms") or []:
        if plat in published and published[plat]:
            continue
        last_err = ""
        for retry in range(2):  # initial attempt + 1 retry
            attempts += 1
            try:
                pid = _publish_one_platform(cfg, item, plat)
                published[plat] = pid or "posted"
                last_err = ""
                break
            except Exception as e:  # noqa: BLE001
                last_err = f"{plat}: {e.__class__.__name__}: {str(e)[:180]}"
        if last_err:
            errors.append(last_err)

    with _LOCK:
        data = _load_schedule_unlocked(cfg)
        for p in data["posts"]:
            if p.get("id") == post_id:
                p["attempts"] = attempts
                p["published"] = published
                p["last_error"] = "; ".join(errors)
                p["status"] = "failed" if errors else "posted"
                p["updated_at"] = _now_iso()
                result = p
                break
        _save_schedule_unlocked(cfg, data)
    return result


# ---------------------------------------------------------------------------
# Stage 5 (Part 7): Performance Tracking, Comments & Feedback Loop
# ---------------------------------------------------------------------------

def _empty_perf() -> dict[str, Any]:
    return {
        "version": 1,
        "last_updated": "",
        "timezone": DEFAULT_TIMEZONE,
        "totals": {"posts": 0, "views": 0, "likes": 0, "comments": 0, "shares": 0, "saves": 0},
        "posts": [],
        "best_post": None,
        "worst_post": None,
        "best_times_actual": [],
        "follower_history": [],
        "comments": [],
        "notes": [],
    }


def get_performance_view(cfg) -> dict[str, Any]:
    with _LOCK:
        data = _read_json(_file(cfg, "performance.json"), None)
    if not isinstance(data, dict):
        return _empty_perf()
    base = _empty_perf()
    base.update(data)
    return base


def _perf_score(p: dict[str, Any]) -> float:
    return (
        float(p.get("views") or 0) * 1.0
        + float(p.get("likes") or 0) * 5.0
        + float(p.get("comments") or 0) * 10.0
        + float(p.get("shares") or 0) * 15.0
        + float(p.get("saves") or 0) * 12.0
    )


def refresh_performance(cfg, tz_name: str | None = None) -> dict[str, Any]:
    """Refresh per-video metrics, follower snapshots, best/worst comparison, and recent comments via official APIs."""
    tzn, tz = _safe_tz(tz_name)
    prev = get_performance_view(cfg)
    posts: list[dict[str, Any]] = []
    comments: list[dict[str, Any]] = []
    notes: list[str] = []
    followers_snap: dict[str, int] = {}

    # Instagram metrics
    ig_accts = [a for a in accounts.list(cfg, platform="instagram") if a.get("enabled", True)]
    if not ig_accts:
        notes.append("Instagram: not connected (connect in Accounts tab for IG insights).")
    else:
        try:
            from . import instagram
            for acct in ig_accts:
                res = instagram.own_media_stats(cfg, acct, limit=25)
                if res.get("error"):
                    notes.append(f"Instagram ({acct.get('name') or acct.get('id')}): {res['error']}")
                elif res.get("insights_error"):
                    notes.append(f"Instagram: {res['insights_error']}")
                for m in res.get("media") or []:
                    posts.append({
                        "id": f"ig-{m.get('id')}",
                        "platform": "instagram",
                        "title": (m.get("caption") or "Instagram Reel")[:90],
                        "url": m.get("permalink") or "",
                        "published_at": m.get("timestamp") or "",
                        "views": int(m.get("views") or 0),
                        "likes": int(m.get("like_count") or 0),
                        "comments": int(m.get("comments_count") or 0),
                        "shares": int(m.get("shares") or 0),
                        "saves": int(m.get("saved") or 0),
                        "avg_watch_time": m.get("ig_reels_avg_watch_time"),
                    })
        except Exception as e:  # noqa: BLE001
            notes.append(f"Instagram metrics error: {e.__class__.__name__}: {str(e)[:120]}")

    # YouTube metrics & comments
    yt_accts = [a for a in accounts.list(cfg, platform="youtube") if a.get("enabled", True)]
    if not yt_accts:
        notes.append("YouTube: not connected (connect in Accounts tab for YT analytics).")
    else:
        try:
            from googleapiclient.discovery import build
            from . import youtube
            for acct in yt_accts:
                try:
                    creds = youtube.credentials_for(cfg, acct)
                    svc = build("youtube", "v3", credentials=creds, cache_discovery=False)
                    ch = svc.channels().list(part="contentDetails,statistics", mine=True).execute()
                    citems = ch.get("items") or []
                    if not citems:
                        continue
                    subs = int((citems[0].get("statistics") or {}).get("subscriberCount") or 0)
                    followers_snap[f"youtube:{acct.get('id')}"] = subs
                    uploads = citems[0].get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads")
                    if not uploads:
                        continue
                    pl = svc.playlistItems().list(part="contentDetails", playlistId=uploads, maxResults=20).execute()
                    vids = [it["contentDetails"]["videoId"] for it in (pl.get("items") or []) if it.get("contentDetails", {}).get("videoId")]
                    if vids:
                        vd = svc.videos().list(part="snippet,statistics", id=",".join(vids[:20])).execute()
                        yt_titles: dict[str, str] = {}
                        for v in vd.get("items") or []:
                            vid = v.get("id")
                            sn = v.get("snippet") or {}
                            st = v.get("statistics") or {}
                            vtitle = str(sn.get("title") or "YouTube Short")[:90]
                            if vid:
                                yt_titles[vid] = vtitle
                            posts.append({
                                "id": f"yt-{vid}",
                                "platform": "youtube",
                                "title": vtitle,
                                "url": f"https://www.youtube.com/watch?v={vid}",
                                "published_at": str(sn.get("publishedAt") or ""),
                                "views": int(st.get("viewCount") or 0),
                                "likes": int(st.get("likeCount") or 0),
                                "comments": int(st.get("commentCount") or 0),
                                "shares": 0,
                                "saves": 0,
                                "avg_watch_time": None,
                            })
                        try:
                            ct = svc.commentThreads().list(part="snippet", videoId=vids[0], maxResults=10, textFormat="plainText").execute()
                            for th in ct.get("items") or []:
                                top = ((th.get("snippet") or {}).get("topLevelComment") or {})
                                ts = top.get("snippet") or {}
                                comments.append({
                                    "id": f"ytc-{top.get('id')}",
                                    "remote_id": top.get("id") or "",
                                    "platform": "youtube",
                                    "video_id": vids[0],
                                    "video_title": yt_titles.get(vids[0], vids[0]),
                                    "author": str(ts.get("authorDisplayName") or "viewer"),
                                    "text": str(ts.get("textDisplay") or "")[:400],
                                    "published_at": str(ts.get("publishedAt") or ""),
                                    "suggested_reply": "",
                                    "replied": False,
                                    "reply_text": "",
                                })
                        except Exception as ce:  # noqa: BLE001
                            notes.append(f"YouTube comments: {ce.__class__.__name__} (enable youtube.force-ssl scope to read/reply).")
                except Exception as e:  # noqa: BLE001
                    notes.append(f"YouTube ({acct.get('name') or acct.get('id')}): {e.__class__.__name__}: {str(e)[:120]}")
        except Exception as e:  # noqa: BLE001
            notes.append(f"YouTube client error: {e.__class__.__name__}")

    totals = {
        "posts": len(posts),
        "views": sum(int(p.get("views") or 0) for p in posts),
        "likes": sum(int(p.get("likes") or 0) for p in posts),
        "comments": sum(int(p.get("comments") or 0) for p in posts),
        "shares": sum(int(p.get("shares") or 0) for p in posts),
        "saves": sum(int(p.get("saves") or 0) for p in posts),
    }
    scored = sorted(posts, key=_perf_score, reverse=True)
    best_post = scored[0] if scored else None
    worst_post = scored[-1] if len(scored) > 1 else None
    actual_slots = _rank_slots_from_timestamps([(p.get("published_at") or "", _perf_score(p)) for p in posts], tz, tzn)

    history = list(prev.get("follower_history") or [])
    if followers_snap:
        history.append({"at": _now_iso(), "counts": followers_snap})
        history = history[-90:]

    result = {
        "version": 1,
        "last_updated": _now_iso(),
        "timezone": tzn,
        "totals": totals,
        "posts": scored,
        "best_post": best_post,
        "worst_post": worst_post,
        "best_times_actual": actual_slots,
        "follower_history": history,
        "comments": comments or list(prev.get("comments") or []),
        "notes": notes,
    }
    with _LOCK:
        _write_json_atomic(_file(cfg, "performance.json"), result)
        # Feedback loop: feed actual best times back into audience.json when we have real data
        if actual_slots:
            aud = _read_json(_file(cfg, "audience.json"), {})
            if isinstance(aud, dict):
                aud["actual_best_slots"] = actual_slots
                aud["updated_at"] = _now_iso()
                _write_json_atomic(_file(cfg, "audience.json"), aud)
    return result


def suggest_comment_reply(cfg, comment_id: str) -> dict[str, Any]:
    """Draft an AI reply suggestion for a comment. NEVER auto-sends — user must approve and click Send."""
    with _LOCK:
        data = get_performance_view(cfg)
        cm = next((c for c in data.get("comments") or [] if c.get("id") == comment_id), None)
        if not cm:
            raise ReelsError("Comment not found.")
    suggestion = f"Thanks so much for watching, {cm.get('author') or 'friend'}! Glad you enjoyed this one."
    try:
        prompt = (
            "Write ONE short, warm, authentic creator reply (max 180 chars) to this comment on a Reel/Short.\n"
            f"Video: {cm.get('video_title')}\nComment by {cm.get('author')}: {cm.get('text')}\n"
            "Return only the reply text, no quotes."
        )
        raw = (ai.run_claude_raw(cfg, prompt) or "").strip().strip('"')
        if raw:
            suggestion = raw[:240]
    except Exception:  # noqa: BLE001
        pass
    with _LOCK:
        data = get_performance_view(cfg)
        for c in data.get("comments") or []:
            if c.get("id") == comment_id:
                c["suggested_reply"] = suggestion
                cm = c
                break
        _write_json_atomic(_file(cfg, "performance.json"), data)
    return cm


# ---------------------------------------------------------------------------
# Background scheduler (Part 6) & auto-refresh worker (Part 7)
# ---------------------------------------------------------------------------

def run_due_scheduled_posts(cfg, now: datetime | None = None) -> list[dict[str, Any]]:
    """Publish any scheduled posts whose scheduled_for timestamp has passed (approved items only)."""
    with _LOCK:
        data = _load_schedule_unlocked(cfg)
        tzn, tz = _safe_tz(data["settings"].get("timezone"))
        ref_now = now.astimezone(tz) if now else datetime.now(tz)
        due_ids: list[str] = []
        for p in data["posts"]:
            if p.get("status") != "scheduled":
                continue
            raw_when = str(p.get("scheduled_for") or "").strip()
            if not raw_when:
                continue
            try:
                dt = datetime.fromisoformat(raw_when.replace("Z", "+00:00"))
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=tz)
                dt = dt.astimezone(tz)
            except Exception:  # noqa: BLE001
                continue
            if dt <= ref_now:
                due_ids.append(str(p.get("id") or ""))
    results: list[dict[str, Any]] = []
    for pid in due_ids:
        if not pid:
            continue
        try:
            results.append(publish_post_now(cfg, pid))
        except Exception as e:  # noqa: BLE001
            log.warning("Scheduled post %s failed in worker: %s", pid, e)
    return results


def _should_auto_refresh_perf(cfg, hours: int) -> bool:
    perf = _read_json(_file(cfg, "performance.json"), None)
    last = str((perf or {}).get("last_updated") or "").strip() if isinstance(perf, dict) else ""
    if not last:
        acct = account_status(cfg)
        return bool(acct.get("has_instagram") or acct.get("has_youtube"))
    try:
        dt = datetime.fromisoformat(last.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc) - dt.astimezone(timezone.utc)) >= timedelta(hours=max(1, hours))
    except Exception:  # noqa: BLE001
        return False


def start_background_worker(cfg, poll_seconds: float = 30.0) -> tuple[threading.Event, threading.Thread]:
    """Start a daemon thread that executes due scheduled posts and refreshes performance periodically."""
    stop_event = threading.Event()

    def _loop() -> None:
        while not stop_event.is_set():
            try:
                run_due_scheduled_posts(cfg)
            except Exception as e:  # noqa: BLE001
                log.warning("Reels scheduler tick error: %s", e)
            try:
                with _LOCK:
                    sc = _load_schedule_unlocked(cfg)
                    hrs = int(sc["settings"].get("auto_refresh_hours") or 6)
                    tz_name = str(sc["settings"].get("timezone") or DEFAULT_TIMEZONE)
                if _should_auto_refresh_perf(cfg, hrs):
                    refresh_performance(cfg, tz_name=tz_name)
            except Exception as e:  # noqa: BLE001
                log.warning("Reels auto-refresh tick error: %s", e)
            stop_event.wait(max(5.0, float(poll_seconds)))

    t = threading.Thread(target=_loop, name="reels-scheduler", daemon=True)
    t.start()
    return stop_event, t


# ---------------------------------------------------------------------------
# Step 6: Labeled save record & Step 8: Best time to post (with general fallback)
# ---------------------------------------------------------------------------

def save_labeled_record(cfg, payload: dict[str, Any]) -> dict[str, Any]:
    """Save a video/brief research record with mandatory attribution & permission labels.
    Gracefully records unavailable media_url without scraping or failing."""
    source_url = _safe_http_url(payload.get("source_url"))
    if not source_url:
        raise ReelsError("A valid https:// source_url is required.")
    source_handle = " ".join(str(payload.get("source_creator_handle") or "").split())[:100] or "Unknown creator"
    our_profile = " ".join(str(payload.get("our_profile_name") or "").split())[:100] or "Unspecified profile"
    perm = str(payload.get("permission_status") or "research_only").strip().lower()
    if perm not in (*VALID_LICENSES, "research_only"):
        raise ReelsError("permission_status must be owned, written_permission, creative_commons, or research_only.")
    media_url = _safe_http_url(payload.get("media_url"))
    can_download = bool(media_url and perm in VALID_LICENSES)
    rec = {
        "id": f"sv-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:4]}",
        "source_creator_handle": source_handle,
        "our_profile_name": our_profile,
        "source_url": source_url,
        "permission_status": perm,
        "eligible_to_post": perm in VALID_LICENSES,
        "download_status": "eligible" if can_download else ("blocked_research_only" if perm == "research_only" else "unavailable"),
        "download_note": (
            "Media URL available and reuse permission recorded." if can_download
            else ("Saved for research only — upload your own video to post." if perm == "research_only"
                  else "Video file URL not available from the official API (downloads off or licensed audio). Permalink saved.")
        ),
        "title": " ".join(str(payload.get("title") or "").split())[:160],
        "saved_at": _now_iso(),
    }
    with _LOCK:
        path = _file(cfg, "saved_records.json")
        data = _read_json(path, {"records": []})
        rows = data.get("records") if isinstance(data, dict) else []
        rows.append(rec)
        _write_json_atomic(path, {"version": 1, "updated_at": _now_iso(), "records": rows[-100:]})
    return rec


def suggest_best_times(cfg, tz_name: str | None = None, min_posts: int = 3) -> dict[str, Any]:
    """Suggest 3 posting times per week in the user's time zone from actual own insights/history.
    If data is too thin (< min_posts), return clearly labelled general starting times.
    Never promises more engagement."""
    tzn, _tz = _safe_tz(tz_name)
    aud = _read_json(_file(cfg, "audience.json"), {})
    actual = (aud.get("actual_best_slots") if isinstance(aud, dict) else None) or []
    ig_slots = ((aud.get("instagram") or {}).get("best_slots") if isinstance(aud, dict) else None) or []
    yt_slots = ((aud.get("youtube") or {}).get("best_slots") if isinstance(aud, dict) else None) or []
    combined = actual or ig_slots or yt_slots
    total_samples = sum(int(s.get("sample_count") or 0) for s in combined)

    if len(combined) >= 1 and total_samples >= min_posts:
        out = []
        for s in combined[:3]:
            cnt = int(s.get("sample_count") or 0)
            out.append({
                "time_label": s.get("time_label") or "",
                "timezone": tzn,
                "is_general": False,
                "sample_count": cnt,
                "explanation": f"Based on {cnt} past post(s) in this slot from your own account data (not a guarantee of results).",
            })
        return {
            "ok": True,
            "timezone": tzn,
            "is_general": False,
            "total_samples": total_samples,
            "slots": out,
        }

    # General starting times when account history is too thin
    general = [
        {"day": "Tue", "hour": 19, "time_label": "Tue 7:00 PM"},
        {"day": "Thu", "hour": 20, "time_label": "Thu 8:00 PM"},
        {"day": "Sat", "hour": 12, "time_label": "Sat 12:00 PM"},
    ]
    return {
        "ok": True,
        "timezone": tzn,
        "is_general": True,
        "total_samples": total_samples,
        "note": "General starting times (not enough past post data yet). These will automatically adapt as you post and refresh insights.",
        "slots": [
            {
                "time_label": g["time_label"],
                "timezone": tzn,
                "is_general": True,
                "sample_count": 0,
                "explanation": "General starting time (insufficient account history; not a guarantee of results).",
            }
            for g in general
        ],
    }


def send_comment_reply(cfg, comment_id: str, reply_text: str) -> dict[str, Any]:
    """Send a user-approved comment reply via official API."""
    text = str(reply_text or "").strip()
    if not text:
        raise ReelsError("Reply text cannot be empty.")
    with _LOCK:
        data = get_performance_view(cfg)
        cm = next((c for c in data.get("comments") or [] if c.get("id") == comment_id), None)
        if not cm:
            raise ReelsError("Comment not found.")
    plat = cm.get("platform")
    if plat == "youtube":
        from googleapiclient.discovery import build
        from . import youtube
        yt_accts = [a for a in accounts.list(cfg, platform="youtube") if a.get("enabled", True)]
        if not yt_accts:
            raise ReelsError("Connect a YouTube channel in Accounts before replying.")
        try:
            creds = youtube.credentials_for(cfg, yt_accts[0])
            svc = build("youtube", "v3", credentials=creds, cache_discovery=False)
            svc.comments().insert(
                part="snippet",
                body={"snippet": {"parentId": cm.get("remote_id"), "textOriginal": text}},
            ).execute()
        except Exception as e:  # noqa: BLE001
            raise ReelsError(f"YouTube reply failed: {e.__class__.__name__}: {str(e)[:160]}") from e
    else:
        raise ReelsError("Replying to Instagram comments requires Meta App Review for instagram_manage_comments. Reply directly in the Instagram app for now.")

    with _LOCK:
        data = get_performance_view(cfg)
        for c in data.get("comments") or []:
            if c.get("id") == comment_id:
                c["replied"] = True
                c["reply_text"] = text
                c["replied_at"] = _now_iso()
                cm = c
                break
        _write_json_atomic(_file(cfg, "performance.json"), data)
    return cm


# ---------------------------------------------------------------------------
# Background scheduler (Part 6) & auto-refresh worker (Part 7)
# ---------------------------------------------------------------------------

def run_due_scheduled_posts(cfg, now: datetime | None = None) -> list[dict[str, Any]]:
    """Publish any scheduled posts whose scheduled_for timestamp has passed (approved items only)."""
    with _LOCK:
        data = _load_schedule_unlocked(cfg)
        tzn, tz = _safe_tz(data["settings"].get("timezone"))
        ref_now = now.astimezone(tz) if now else datetime.now(tz)
        due_ids: list[str] = []
        for p in data["posts"]:
            if p.get("status") != "scheduled":
                continue
            raw_when = str(p.get("scheduled_for") or "").strip()
            if not raw_when:
                continue
            try:
                dt = datetime.fromisoformat(raw_when.replace("Z", "+00:00"))
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=tz)
                dt = dt.astimezone(tz)
            except Exception:  # noqa: BLE001
                continue
            if dt <= ref_now:
                due_ids.append(str(p.get("id") or ""))
    results: list[dict[str, Any]] = []
    for pid in due_ids:
        if not pid:
            continue
        try:
            results.append(publish_post_now(cfg, pid))
        except Exception as e:  # noqa: BLE001
            log.warning("Scheduled post %s failed in worker: %s", pid, e)
    return results


def _should_auto_refresh_perf(cfg, hours: int) -> bool:
    perf = _read_json(_file(cfg, "performance.json"), None)
    last = str((perf or {}).get("last_updated") or "").strip() if isinstance(perf, dict) else ""
    if not last:
        acct = account_status(cfg)
        return bool(acct.get("has_instagram") or acct.get("has_youtube"))
    try:
        dt = datetime.fromisoformat(last.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc) - dt.astimezone(timezone.utc)) >= timedelta(hours=max(1, hours))
    except Exception:  # noqa: BLE001
        return False


def start_background_worker(cfg, poll_seconds: float = 30.0) -> tuple[threading.Event, threading.Thread]:
    """Start a daemon thread that executes due scheduled posts and refreshes performance periodically."""
    stop_event = threading.Event()

    def _loop() -> None:
        while not stop_event.is_set():
            try:
                run_due_scheduled_posts(cfg)
            except Exception as e:  # noqa: BLE001
                log.warning("Reels scheduler tick error: %s", e)
            try:
                with _LOCK:
                    sc = _load_schedule_unlocked(cfg)
                    hrs = int(sc["settings"].get("auto_refresh_hours") or 6)
                    tz_name = str(sc["settings"].get("timezone") or DEFAULT_TIMEZONE)
                if _should_auto_refresh_perf(cfg, hrs):
                    refresh_performance(cfg, tz_name=tz_name)
            except Exception as e:  # noqa: BLE001
                log.warning("Reels auto-refresh tick error: %s", e)
            stop_event.wait(max(5.0, float(poll_seconds)))

    t = threading.Thread(target=_loop, name="reels-scheduler", daemon=True)
    t.start()
    return stop_event, t


# ---------------------------------------------------------------------------
# Step 6: Labeled save record & Step 8: Best time to post (with general fallback)
# ---------------------------------------------------------------------------

def save_labeled_record(cfg, payload: dict[str, Any]) -> dict[str, Any]:
    """Save a video/brief research record with mandatory attribution & permission labels.
    Gracefully records unavailable media_url without scraping or failing."""
    source_url = _safe_http_url(payload.get("source_url"))
    if not source_url:
        raise ReelsError("A valid https:// source_url is required.")
    source_handle = " ".join(str(payload.get("source_creator_handle") or "").split())[:100] or "Unknown creator"
    our_profile = " ".join(str(payload.get("our_profile_name") or "").split())[:100] or "Unspecified profile"
    perm = str(payload.get("permission_status") or "research_only").strip().lower()
    if perm not in (*VALID_LICENSES, "research_only"):
        raise ReelsError("permission_status must be owned, written_permission, creative_commons, or research_only.")
    media_url = _safe_http_url(payload.get("media_url"))
    can_download = bool(media_url and perm in VALID_LICENSES)
    rec = {
        "id": f"sv-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:4]}",
        "source_creator_handle": source_handle,
        "our_profile_name": our_profile,
        "source_url": source_url,
        "permission_status": perm,
        "eligible_to_post": perm in VALID_LICENSES,
        "download_status": "eligible" if can_download else ("blocked_research_only" if perm == "research_only" else "unavailable"),
        "download_note": (
            "Media URL available and reuse permission recorded." if can_download
            else ("Saved for research only — upload your own video to post." if perm == "research_only"
                  else "Video file URL not available from the official API (downloads off or licensed audio). Permalink saved.")
        ),
        "title": " ".join(str(payload.get("title") or "").split())[:160],
        "saved_at": _now_iso(),
    }
    with _LOCK:
        path = _file(cfg, "saved_records.json")
        data = _read_json(path, {"records": []})
        rows = data.get("records") if isinstance(data, dict) else []
        rows.append(rec)
        _write_json_atomic(path, {"version": 1, "updated_at": _now_iso(), "records": rows[-100:]})
    return rec


def suggest_best_times(cfg, tz_name: str | None = None, min_posts: int = 3) -> dict[str, Any]:
    """Suggest 3 posting times per week in the user's time zone from actual own insights/history.
    If data is too thin (< min_posts), return clearly labelled general starting times.
    Never promises more engagement."""
    tzn, _tz = _safe_tz(tz_name)
    aud = _read_json(_file(cfg, "audience.json"), {})
    actual = (aud.get("actual_best_slots") if isinstance(aud, dict) else None) or []
    ig_slots = ((aud.get("instagram") or {}).get("best_slots") if isinstance(aud, dict) else None) or []
    yt_slots = ((aud.get("youtube") or {}).get("best_slots") if isinstance(aud, dict) else None) or []
    combined = actual or ig_slots or yt_slots
    total_samples = sum(int(s.get("sample_count") or 0) for s in combined)

    if len(combined) >= 1 and total_samples >= min_posts:
        out = []
        for s in combined[:3]:
            cnt = int(s.get("sample_count") or 0)
            out.append({
                "time_label": s.get("time_label") or "",
                "timezone": tzn,
                "is_general": False,
                "sample_count": cnt,
                "explanation": f"Based on {cnt} past post(s) in this slot from your own account data (not a guarantee of results).",
            })
        return {
            "ok": True,
            "timezone": tzn,
            "is_general": False,
            "total_samples": total_samples,
            "slots": out,
        }

    # General starting times when account history is too thin
    general = [
        {"day": "Tue", "hour": 19, "time_label": "Tue 7:00 PM"},
        {"day": "Thu", "hour": 20, "time_label": "Thu 8:00 PM"},
        {"day": "Sat", "hour": 12, "time_label": "Sat 12:00 PM"},
    ]
    return {
        "ok": True,
        "timezone": tzn,
        "is_general": True,
        "total_samples": total_samples,
        "note": "General starting times (not enough past post data yet). These will automatically adapt as you post and refresh insights.",
        "slots": [
            {
                "time_label": g["time_label"],
                "timezone": tzn,
                "is_general": True,
                "sample_count": 0,
                "explanation": "General starting time (insufficient account history; not a guarantee of results).",
            }
            for g in general
        ],
    }
