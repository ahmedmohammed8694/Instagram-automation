"""Shared analytics- and 9-dimension rubric-driven Description, Caption & Hashtags generator.

Evaluates every Reel, Clip, or Video Cutter part on the 9 Clipper quality dimensions:
    Hook, Emotion, Surprise, Humor, Clarity, Payoff, Talk, Share, Rewatch (0–10)
and combines those scores with:
    - the video/reel name, format, and content/transcript
    - the account's latest Analytics study (viral vs flops via `analytics.prompt_feedback_block`)
    - creator credit preservation (if provided)

Used by `cutter_tab.py`, `reels.py`, and available for any clip/video workflow.
"""
from __future__ import annotations

import json
import re
from typing import Any

from . import ai, analytics

DIMENSIONS: tuple[str, ...] = (
    "Hook",
    "Emotion",
    "Surprise",
    "Humor",
    "Clarity",
    "Payoff",
    "Talk",
    "Share",
    "Rewatch",
)


def _clamp_score(v: Any, default: int = 5) -> int:
    try:
        n = int(round(float(v)))
        return max(0, min(10, n))
    except (TypeError, ValueError):
        return default


def _extract_json(text: str) -> dict[str, Any] | None:
    if not text:
        return None
    s = str(text).strip()
    m = re.search(r"\{[\s\S]*\}", s)
    if not m:
        return None
    try:
        obj = json.loads(m.group(0))
        return obj if isinstance(obj, dict) else None
    except Exception:  # noqa: BLE001
        return None


def _normalize_scores(raw: dict[str, Any] | None, fallback: dict[str, int] | None = None) -> dict[str, int]:
    fb = fallback or {d: 5 for d in DIMENSIONS}
    out: dict[str, int] = {}
    src = {str(k).strip().lower(): v for k, v in (raw or {}).items()} if isinstance(raw, dict) else {}
    for d in DIMENSIONS:
        key = d.lower()
        if key in src:
            out[d] = _clamp_score(src[key], fb.get(d, 5))
        else:
            out[d] = _clamp_score(fb.get(d, 5), 5)
    return out


def extract_scores(obj: dict[str, Any] | None) -> dict[str, int] | None:
    """Pull existing 9-dimension scores from a clip/item dict if available (returns None if none found)."""
    if not isinstance(obj, dict):
        return None
    for k in ("scores", "rubric"):
        sub = obj.get(k)
        if isinstance(sub, dict) and any(d.lower() in {str(x).lower() for x in sub} for d in DIMENSIONS):
            return _normalize_scores(sub)
    aj = obj.get("ai_json")
    if isinstance(aj, str) and aj.strip():
        try:
            aj = json.loads(aj)
        except Exception:  # noqa: BLE001
            aj = None
    if isinstance(aj, dict):
        sub = aj.get("scores") or aj.get("rubric") or aj
        if isinstance(sub, dict) and any(d.lower() in {str(x).lower() for x in sub} for d in DIMENSIONS):
            return _normalize_scores(sub)
    return None


def format_scores_line(scores: dict[str, int] | None, top_n: int = 9) -> str:
    """Format scores sorted highest-first, e.g. 'Clarity 8, Hook 7, Emotion 7, ...'."""
    if not isinstance(scores, dict) or not scores:
        return ""
    norm = _normalize_scores(scores)
    ranked = sorted(DIMENSIONS, key=lambda d: (-norm[d], DIMENSIONS.index(d)))
    return ", ".join(f"{d} {norm[d]}" for d in ranked[:max(1, top_n)])


def _slug_tag(text: str) -> str:
    clean = re.sub(r"[^\w\u0E00-\u0E7F\u0900-\u097F]+", "", str(text or "").lower())
    return f"#{clean}" if len(clean) >= 2 else ""


def _build_hashtags(raw_tags: list[str] | None, title: str, niche: str, top_dims: list[str], limit: int = 15) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()

    def _add(tag: str) -> None:
        t = str(tag or "").strip()
        if not t:
            return
        if not t.startswith("#"):
            t = _slug_tag(t)
        else:
            t = "#" + re.sub(r"\s+", "", t.lstrip("#"))
        if len(t) < 2 or len(t) > 40:
            return
        key = t.lower()
        if key not in seen and len(out) < limit:
            seen.add(key)
            out.append(t)

    for t in (raw_tags or []):
        _add(t)
    if niche:
        _add(niche)
    for w in re.split(r"[\s|,\-–—/:()\[\]]+", title or "")[:6]:
        if len(w) >= 3 and w.lower() not in {"the", "and", "for", "with", "part", "episode"}:
            _add(w)
    if "Humor" in top_dims:
        _add("#funny")
    if "Emotion" in top_dims:
        _add("#emotional")
    if "Surprise" in top_dims:
        _add("#plottwist")
    for base in ("#reels", "#shorts", "#viralreels", "#trending", "#explorepage", "#fyp", "#mustwatch"):
        _add(base)
    return out[:limit]


def _heuristic_scores(title: str, content: str, duration_s: float = 0.0) -> dict[str, int]:
    """Conservative offline fallback scores based on title/content cues."""
    txt = f"{title} {content}".lower()
    s = {
        "Hook": 6,
        "Emotion": 5,
        "Surprise": 5,
        "Humor": 4,
        "Clarity": 7,
        "Payoff": 6,
        "Talk": 6 if len(content or "") > 40 else 4,
        "Share": 6,
        "Rewatch": 6 if 15 <= (duration_s or 45) <= 65 else 5,
    }
    if any(w in txt for w in ("love", "cry", "heart", "miss", "sorry", "tears", "emotional", "kiss", "remember")):
        s["Emotion"] = 7
        s["Share"] = max(s["Share"], 7)
    if any(w in txt for w in ("wait", "shock", "twist", "insane", "unbelievable", "omg", "clutch", "secret")):
        s["Surprise"] = 7
        s["Hook"] = 7
    if any(w in txt for w in ("funny", "lol", "laugh", "roast", "prank", "meme", "joke")):
        s["Humor"] = 7
        s["Share"] = max(s["Share"], 7)
    if "?" in title or any(w in txt for w in ("why", "how", "what", "who")):
        s["Hook"] = max(s["Hook"], 7)
        s["Clarity"] = 8
    return s


def _fallback_cta(top_dims: list[str]) -> str:
    if "Emotion" in top_dims:
        return "Send this to someone who needs to see this — what hit you hardest?"
    if "Humor" in top_dims:
        return "Tag a friend who would react like this! Follow for more."
    if "Surprise" in top_dims:
        return "Did you expect that ending? Comment below & follow for the next part!"
    return "Follow for more and comment your favorite moment below!"


def generate_best_copy(
    cfg,
    *,
    title: str,
    format_label: str = "Vertical 9:16 Reel / Short",
    content: str = "",
    duration_s: float = 0.0,
    credit_line: str = "",
    niche: str = "",
    base_hashtags: list[str] | None = None,
    existing_scores: dict[str, int] | None = None,
    no_spoilers: bool = False,
    caption_max: int = 2200,
    hashtag_limit: int = 15,
    use_ai: bool = True,
) -> dict[str, Any]:
    """Generate the best Description, Caption, 3 Hooks, Hashtags & 9-dimension scores.

    Always pulls the latest connected-account Analytics study (`analytics.prompt_feedback_block`).
    """
    scores = _normalize_scores(existing_scores, _heuristic_scores(title, content, duration_s))
    top_dims = sorted(DIMENSIONS, key=lambda d: (-scores[d], DIMENSIONS.index(d)))[:3]
    scores_line = format_scores_line(scores)
    top_line = format_scores_line(scores, top_n=3)

    hashtags = _build_hashtags(base_hashtags, title, niche, top_dims, limit=min(15, hashtag_limit))
    cta = _fallback_cta(top_dims)
    hooks = [
        f"{title} — wait for the moment that changes everything."[:120],
        f"Look closely at {title}… most people miss this detail."[:120],
        f"Would you react the same way? ({title})"[:120],
    ]
    yt_title = (title or hooks[0])[:95]
    credit_clean = str(credit_line or "").strip()

    parts = [hooks[0], "", cta]
    if credit_clean:
        parts += ["", credit_clean]
    parts += ["", " ".join(hashtags)]
    caption = "\n".join(parts)[:caption_max]
    description = caption

    analytics_block = ""
    try:
        analytics_block = analytics.prompt_feedback_block(cfg, max_chars=900)
    except Exception:  # noqa: BLE001
        analytics_block = ""

    ai_used = False
    if use_ai:
        spoiler_rule = "- Do NOT reveal later plot points.\n" if no_spoilers else ""
        credit_rule = f"- Keep this credit line intact: {credit_clean}\n" if credit_clean else ""
        prompt = (
            "You are a short-form social media copywriter. Write the BEST Description, Caption, 3 Hooks, and Hashtags.\n"
            f"Video / Reel name: {title}\n"
            f"Format: {format_label}" + (f" ({duration_s:.1f}s)" if duration_s else "") + "\n"
            f"Niche: {niche or 'general'}\n"
            f"Content / transcript snippet: {str(content or '(no speech / visual clip)')[:1400]}\n"
            f"Initial rubric cues (0-10): {scores_line}\n"
            f"{analytics_block}\n"
            "Score all 9 dimensions from 0 to 10 (exact keys):\n"
            "Hook, Emotion, Surprise, Humor, Clarity, Payoff, Talk, Share, Rewatch.\n"
            "Then tailor the hook, caption, description, CTA, and hashtags to amplify the TOP dimensions "
            "and follow the Account Analytics Study above.\n"
            "Rules:\n"
            f"{spoiler_rule}{credit_rule}"
            f"- Keep caption <= {caption_max} characters.\n"
            "- Include 10 to 15 relevant hashtags (mix of topic/series/niche/format).\n"
            "- Do NOT mislead viewers or promise virality.\n"
            'Return ONLY JSON: {"scores":{"Hook":0,"Emotion":0,"Surprise":0,"Humor":0,"Clarity":0,"Payoff":0,"Talk":0,"Share":0,"Rewatch":0},'
            '"hooks":["h1","h2","h3"],"yt_title":"max 95 chars","cta":"...","caption":"...","description":"...","hashtags":["#t1"]}'
        )
        try:
            raw = ai.run_claude_raw(cfg, prompt)
            obj = _extract_json(raw or "")
            if obj:
                if isinstance(obj.get("scores"), dict):
                    scores = _normalize_scores(obj["scores"], scores)
                    top_dims = sorted(DIMENSIONS, key=lambda d: (-scores[d], DIMENSIONS.index(d)))[:3]
                    scores_line = format_scores_line(scores)
                    top_line = format_scores_line(scores, top_n=3)
                new_hooks = [str(x).strip() for x in (obj.get("hooks") or []) if str(x).strip()][:3]
                if new_hooks:
                    hooks = new_hooks
                if obj.get("yt_title"):
                    yt_title = str(obj["yt_title"]).strip()[:95]
                if obj.get("cta"):
                    cta = str(obj["cta"]).strip()[:220]
                raw_tags = [str(x).strip() for x in (obj.get("hashtags") or []) if str(x).strip()]
                hashtags = _build_hashtags(raw_tags + (base_hashtags or []), title, niche, top_dims, limit=min(15, hashtag_limit))
                cap_txt = str(obj.get("caption") or "").strip()
                desc_txt = str(obj.get("description") or cap_txt).strip()
                if cap_txt:
                    if credit_clean and credit_clean not in cap_txt:
                        cap_txt = f"{cap_txt}\n\n{credit_clean}"
                    caption = cap_txt[:caption_max]
                if desc_txt:
                    if credit_clean and credit_clean not in desc_txt:
                        desc_txt = f"{desc_txt}\n\n{credit_clean}"
                    description = desc_txt[:caption_max]
                ai_used = True
        except Exception:  # noqa: BLE001
            pass

    return {
        "hooks": hooks,
        "selected_hook": hooks[0],
        "hook_line": hooks[0],
        "yt_title": yt_title,
        "cta": cta,
        "caption": caption,
        "description": description,
        "hashtags": hashtags,
        "scores": scores,
        "scores_line": scores_line,
        "top_scores_line": top_line,
        "analytics_used": bool(analytics_block),
        "ai_used": ai_used,
    }
