export interface Env {
  DB: D1Database;
  CLIPS_BUCKET: R2Bucket;
  SYNC_TOKEN?: string;
}

interface ClipRow {
  id: string;
  channel: string | null;
  display_name: string | null;
  platform: string | null;
  niche: string | null;
  game: string | null;
  title: string | null;
  description: string | null;
  status: string;
  score: number | null;
  brain_score: number | null;
  duration: number | null;
  youtube_url: string | null;
  instagram_url: string | null;
  ig_status: string | null;
  video_key: string | null;
  thumb_key: string | null;
  origin: string | null;
  created_wall: number | null;
  synced_at: string;
}

function json(data: unknown, status = 200): Response {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": "no-store",
    },
  });
}

function requireAuth(request: Request, env: Env): Response | null {
  if (!env.SYNC_TOKEN) {
    return json({ error: "SYNC_TOKEN secret is not configured on this Worker." }, 503);
  }
  const provided = request.headers.get("X-Sync-Token") || "";
  if (provided !== env.SYNC_TOKEN) {
    return json({ error: "Unauthorized" }, 401);
  }
  return null;
}

function sanitizeKey(raw: string): string | null {
  const key = raw.replace(/^\/+/, "");
  if (!key || key.includes("..") || key.length > 200) return null;
  if (!/^[a-zA-Z0-9._\-/]+$/.test(key)) return null;
  return key;
}

async function handleApi(request: Request, env: Env, url: URL): Promise<Response> {
  const path = url.pathname;
  const method = request.method;

  if (method === "GET" && path === "/api/health") {
    return json({ ok: true, service: "operator-clipper-dashboard" });
  }

  if (method === "GET" && path === "/api/stats") {
    const row = await env.DB.prepare(
      `SELECT
        COUNT(*) AS total,
        SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) AS pending,
        SUM(CASE WHEN status = 'uploaded' OR ig_status = 'posted' THEN 1 ELSE 0 END) AS posted,
        SUM(CASE WHEN status = 'rejected' OR status = 'skipped' THEN 1 ELSE 0 END) AS rejected,
        ROUND(AVG(COALESCE(brain_score, score)), 1) AS avg_score
       FROM clips`
    ).first<{
      total: number;
      pending: number;
      posted: number;
      rejected: number;
      avg_score: number | null;
    }>();

    return json({
      total: row?.total ?? 0,
      pending: row?.pending ?? 0,
      posted: row?.posted ?? 0,
      rejected: row?.rejected ?? 0,
      avg_score: row?.avg_score ?? 0,
    });
  }

  if (method === "GET" && path === "/api/clips") {
    const status = (url.searchParams.get("status") || "").trim().toLowerCase();
    const q = (url.searchParams.get("q") || "").trim();
    const sort = url.searchParams.get("sort") === "score" ? "score" : "recent";
    const limit = Math.min(Math.max(Number(url.searchParams.get("limit") || 60), 1), 200);

    const where: string[] = [];
    const params: (string | number)[] = [];

    if (status === "posted") {
      where.push("(status = 'uploaded' OR ig_status = 'posted')");
    } else if (status === "pending") {
      where.push("status = 'pending'");
    } else if (status === "rejected") {
      where.push("status IN ('rejected', 'skipped')");
    }

    if (q) {
      where.push("(title LIKE ? OR display_name LIKE ? OR channel LIKE ? OR niche LIKE ?)");
      const like = `%${q}%`;
      params.push(like, like, like, like);
    }

    const whereSql = where.length ? `WHERE ${where.join(" AND ")}` : "";
    const orderSql =
      sort === "score"
        ? "ORDER BY COALESCE(brain_score, score, 0) DESC, COALESCE(created_wall, 0) DESC"
        : "ORDER BY COALESCE(created_wall, 0) DESC";

    params.push(limit);
    const { results } = await env.DB.prepare(
      `SELECT * FROM clips ${whereSql} ${orderSql} LIMIT ?`
    )
      .bind(...params)
      .all<ClipRow>();

    return json({ clips: results ?? [] });
  }

  if (method === "POST" && path === "/api/clips") {
    const authErr = requireAuth(request, env);
    if (authErr) return authErr;

    let body: Partial<ClipRow> | Partial<ClipRow>[];
    try {
      body = (await request.json()) as Partial<ClipRow> | Partial<ClipRow>[];
    } catch {
      return json({ error: "Invalid JSON body" }, 400);
    }

    const items = Array.isArray(body) ? body : [body];
    if (!items.length || items.length > 100) {
      return json({ error: "Provide 1 to 100 clip objects." }, 400);
    }

    const stmt = env.DB.prepare(`
      INSERT INTO clips (
        id, channel, display_name, platform, niche, game, title, description,
        status, score, brain_score, duration, youtube_url, instagram_url,
        ig_status, video_key, thumb_key, origin, created_wall, synced_at
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))
      ON CONFLICT(id) DO UPDATE SET
        channel = excluded.channel,
        display_name = excluded.display_name,
        platform = excluded.platform,
        niche = excluded.niche,
        game = excluded.game,
        title = excluded.title,
        description = excluded.description,
        status = excluded.status,
        score = excluded.score,
        brain_score = excluded.brain_score,
        duration = excluded.duration,
        youtube_url = excluded.youtube_url,
        instagram_url = excluded.instagram_url,
        ig_status = excluded.ig_status,
        video_key = COALESCE(excluded.video_key, clips.video_key),
        thumb_key = COALESCE(excluded.thumb_key, clips.thumb_key),
        origin = excluded.origin,
        created_wall = excluded.created_wall,
        synced_at = datetime('now')
    `);

    const batch = [];
    for (const c of items) {
      if (!c.id || typeof c.id !== "string") continue;
      batch.push(
        stmt.bind(
          c.id,
          c.channel ?? null,
          c.display_name ?? null,
          c.platform ?? null,
          c.niche ?? null,
          c.game ?? null,
          c.title ?? null,
          c.description ?? null,
          c.status ?? "pending",
          c.score ?? null,
          c.brain_score ?? null,
          c.duration ?? null,
          c.youtube_url ?? null,
          c.instagram_url ?? null,
          c.ig_status ?? null,
          c.video_key ?? null,
          c.thumb_key ?? null,
          c.origin ?? null,
          c.created_wall ?? null
        )
      );
    }

    if (!batch.length) {
      return json({ error: "No valid clip objects (each needs string id)." }, 400);
    }

    await env.DB.batch(batch);
    console.log(JSON.stringify({ event: "clips_synced", count: batch.length }));
    return json({ ok: true, synced: batch.length });
  }

  if (method === "PUT" && path.startsWith("/api/upload/")) {
    const authErr = requireAuth(request, env);
    if (authErr) return authErr;

    const key = sanitizeKey(decodeURIComponent(path.slice("/api/upload/".length)));
    if (!key) return json({ error: "Invalid object key" }, 400);

    const contentType = request.headers.get("Content-Type") || "application/octet-stream";
    if (!request.body) return json({ error: "Empty request body" }, 400);

    await env.CLIPS_BUCKET.put(key, request.body, {
      httpMetadata: { contentType },
    });
    console.log(JSON.stringify({ event: "media_uploaded", key, contentType }));
    return json({ ok: true, key, url: `/media/${key}` });
  }

  if (method === "DELETE" && path.startsWith("/api/clips/")) {
    const authErr = requireAuth(request, env);
    if (authErr) return authErr;

    const id = decodeURIComponent(path.slice("/api/clips/".length));
    if (!id) return json({ error: "Missing clip id" }, 400);
    await env.DB.prepare("DELETE FROM clips WHERE id = ?").bind(id).run();
    return json({ ok: true, deleted: id });
  }

  return json({ error: "Not found" }, 404);
}

async function handleMedia(env: Env, url: URL): Promise<Response> {
  const key = sanitizeKey(decodeURIComponent(url.pathname.slice("/media/".length)));
  if (!key) return new Response("Invalid key", { status: 400 });

  const obj = await env.CLIPS_BUCKET.get(key);
  if (!obj) return new Response("Not found", { status: 404 });

  const headers = new Headers();
  obj.writeHttpMetadata(headers);
  headers.set("etag", obj.httpEtag);
  headers.set("Cache-Control", "public, max-age=86400");
  return new Response(obj.body, { headers });
}

const DASHBOARD_HTML = `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Operator Clipper · Cloud Dashboard</title>
  <style>
    :root {
      --bg: #0b0d12;
      --surface: #141822;
      --surface-2: #1c2230;
      --border: #262e40;
      --text: #eef1f7;
      --muted: #8b95ab;
      --accent: #f59e0b;
      --green: #22c55e;
      --red: #ef4444;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.45;
    }
    header {
      position: sticky;
      top: 0;
      z-index: 10;
      background: rgba(11, 13, 18, 0.9);
      backdrop-filter: blur(12px);
      border-bottom: 1px solid var(--border);
      padding: 14px 20px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }
    .brand { display: flex; align-items: center; gap: 10px; font-weight: 700; font-size: 1.05rem; }
    .dot { width: 10px; height: 10px; border-radius: 50%; background: var(--accent); }
    .stats {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
      gap: 12px;
      padding: 18px 20px 6px;
      max-width: 1280px;
      margin: 0 auto;
    }
    .stat {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 14px 16px;
    }
    .stat .label { font-size: 0.78rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }
    .stat .val { font-size: 1.65rem; font-weight: 700; margin-top: 4px; }
    .controls {
      max-width: 1280px;
      margin: 0 auto;
      padding: 12px 20px 18px;
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
      justify-content: space-between;
    }
    .pills { display: flex; gap: 8px; flex-wrap: wrap; }
    button.pill {
      background: var(--surface);
      color: var(--muted);
      border: 1px solid var(--border);
      padding: 7px 14px;
      border-radius: 999px;
      cursor: pointer;
      font-size: 0.85rem;
      font-weight: 600;
    }
    button.pill.active { background: var(--accent); color: #111; border-color: var(--accent); }
    .search-wrap { display: flex; gap: 8px; flex: 1; max-width: 380px; }
    input, select {
      background: var(--surface);
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 8px 12px;
      font-size: 0.88rem;
      width: 100%;
    }
    select { width: auto; }
    main {
      max-width: 1280px;
      margin: 0 auto;
      padding: 0 20px 48px;
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(290px, 1fr));
      gap: 16px;
    }
    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 14px;
      overflow: hidden;
      display: flex;
      flex-direction: column;
    }
    .media {
      background: #06070a;
      aspect-ratio: 9 / 12;
      max-height: 360px;
      display: flex;
      align-items: center;
      justify-content: center;
      position: relative;
    }
    .media video, .media img { width: 100%; height: 100%; object-fit: cover; }
    .media .placeholder { color: var(--muted); font-size: 0.85rem; }
    .score {
      position: absolute;
      top: 10px;
      right: 10px;
      background: rgba(11, 13, 18, 0.85);
      border: 1px solid var(--accent);
      color: var(--accent);
      font-weight: 800;
      font-size: 0.9rem;
      padding: 4px 9px;
      border-radius: 8px;
    }
    .body { padding: 14px; display: flex; flex-direction: column; gap: 8px; flex: 1; }
    .title { font-weight: 600; font-size: 0.96rem; margin: 0; }
    .meta { display: flex; flex-wrap: wrap; gap: 6px; font-size: 0.75rem; color: var(--muted); }
    .tag { background: var(--surface-2); padding: 2px 8px; border-radius: 6px; }
    .status-pending { color: var(--accent); }
    .status-uploaded, .status-posted { color: var(--green); }
    .status-rejected, .status-skipped { color: var(--red); }
    .links { display: flex; gap: 8px; margin-top: auto; padding-top: 8px; flex-wrap: wrap; }
    .links a, .links button {
      font-size: 0.8rem;
      padding: 6px 10px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--surface-2);
      color: var(--text);
      text-decoration: none;
      cursor: pointer;
    }
    .empty {
      grid-column: 1 / -1;
      text-align: center;
      padding: 56px 20px;
      color: var(--muted);
      background: var(--surface);
      border: 1px dashed var(--border);
      border-radius: 14px;
    }
  </style>
</head>
<body>
  <header>
    <div class="brand"><span class="dot"></span> Operator Clipper · Cloudflare Dashboard</div>
    <div style="font-size:0.82rem;color:var(--muted)">Workers · D1 · R2 · Gemini</div>
  </header>

  <section class="stats">
    <div class="stat"><div class="label">Total Clips</div><div class="val" id="s-total">—</div></div>
    <div class="stat"><div class="label">Up Next</div><div class="val" id="s-pending" style="color:var(--accent)">—</div></div>
    <div class="stat"><div class="label">Posted</div><div class="val" id="s-posted" style="color:var(--green)">—</div></div>
    <div class="stat"><div class="label">Avg Score</div><div class="val" id="s-avg">—</div></div>
  </section>

  <section class="controls">
    <div class="pills">
      <button class="pill active" data-status="">All</button>
      <button class="pill" data-status="pending">Up next</button>
      <button class="pill" data-status="posted">Posted</button>
      <button class="pill" data-status="rejected">Rejected</button>
    </div>
    <div class="search-wrap">
      <input id="q" placeholder="Search title, streamer, niche…" />
      <select id="sort">
        <option value="recent">Newest</option>
        <option value="score">Best score</option>
      </select>
    </div>
  </section>

  <main id="grid"></main>

  <script>
    let currentStatus = "";
    const grid = document.getElementById("grid");

    async function loadStats() {
      const r = await fetch("/api/stats");
      const s = await r.json();
      document.getElementById("s-total").textContent = s.total;
      document.getElementById("s-pending").textContent = s.pending;
      document.getElementById("s-posted").textContent = s.posted;
      document.getElementById("s-avg").textContent = s.avg_score || "0.0";
    }

    function esc(v) {
      return String(v ?? "").replace(/[&<>"']/g, m => ({ "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;" }[m]));
    }

    async function loadClips() {
      const q = document.getElementById("q").value.trim();
      const sort = document.getElementById("sort").value;
      const params = new URLSearchParams();
      if (currentStatus) params.set("status", currentStatus);
      if (q) params.set("q", q);
      if (sort) params.set("sort", sort);
      const r = await fetch("/api/clips?" + params.toString());
      const { clips } = await r.json();
      if (!clips.length) {
        grid.innerHTML = '<div class="empty">No synced clips yet. Run <code>sync_to_cloudflare.py</code> on your PC to push clips here.</div>';
        return;
      }
      grid.innerHTML = clips.map(c => {
        const sc = c.brain_score ?? c.score;
        const scoreBadge = sc != null ? \`<span class="score">\${Number(sc).toFixed(1)}</span>\` : "";
        let media = '<div class="placeholder">No preview uploaded</div>';
        if (c.video_key) {
          const poster = c.thumb_key ? \`poster="/media/\${esc(c.thumb_key)}"\` : "";
          media = \`<video src="/media/\${esc(c.video_key)}" \${poster} controls preload="metadata"></video>\`;
        } else if (c.thumb_key) {
          media = \`<img src="/media/\${esc(c.thumb_key)}" alt="" />\`;
        }
        const stLabel = c.ig_status === "posted" && c.status !== "uploaded" ? "posted" : c.status;
        const ytBtn = c.youtube_url ? \`<a href="\${esc(c.youtube_url)}" target="_blank" rel="noopener">YouTube</a>\` : "";
        const igBtn = c.instagram_url ? \`<a href="\${esc(c.instagram_url)}" target="_blank" rel="noopener">Instagram</a>\` : "";
        const copyUrls = [c.youtube_url, c.instagram_url].filter(Boolean).join("\\n");
        const copyBtn = copyUrls ? \`<button onclick='navigator.clipboard.writeText(\${JSON.stringify(copyUrls)})'>Copy links</button>\` : "";
        return \`
          <article class="card">
            <div class="media">\${media}\${scoreBadge}</div>
            <div class="body">
              <h3 class="title">\${esc(c.title || c.id)}</h3>
              <div class="meta">
                <span class="tag status-\${esc(stLabel)}">\${esc(stLabel)}</span>
                \${c.display_name || c.channel ? \`<span class="tag">\${esc(c.display_name || c.channel)}</span>\` : ""}
                \${c.niche ? \`<span class="tag">\${esc(c.niche)}</span>\` : ""}
                \${c.duration ? \`<span class="tag">\${Math.round(c.duration)}s</span>\` : ""}
              </div>
              <div class="links">\${ytBtn}\${igBtn}\${copyBtn}</div>
            </div>
          </article>\`;
      }).join("");
    }

    document.querySelectorAll("button.pill").forEach(btn => {
      btn.addEventListener("click", () => {
        document.querySelectorAll("button.pill").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        currentStatus = btn.dataset.status || "";
        loadClips();
      });
    });
    document.getElementById("q").addEventListener("input", () => loadClips());
    document.getElementById("sort").addEventListener("change", () => loadClips());

    loadStats();
    loadClips();
  </script>
</body>
</html>`;

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const url = new URL(request.url);
    if (url.pathname.startsWith("/api/")) {
      return handleApi(request, env, url);
    }
    if (url.pathname.startsWith("/media/")) {
      return handleMedia(env, url);
    }
    if (url.pathname === "/" || url.pathname === "/index.html") {
      return new Response(DASHBOARD_HTML, {
        headers: {
          "Content-Type": "text/html; charset=utf-8",
          "Cache-Control": "no-cache",
        },
      });
    }
    return new Response("Not found", { status: 404 });
  },
} satisfies ExportedHandler<Env>;
