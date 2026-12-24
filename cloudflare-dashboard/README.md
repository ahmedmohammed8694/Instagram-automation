# Operator Clipper — Cloudflare Dashboard (Workers + D1 + R2)

Remote read/review dashboard for your Operator Clipper clips, hosted on Cloudflare while your Windows PC records and renders clips locally.

## Files
- `src/index.ts` — Cloudflare Worker (dashboard UI + sync API + R2 media server)
- `schema.sql` — D1 database schema (`clips` table)
- `wrangler.jsonc` — Worker configuration (D1, R2, observability & traces enabled)
- `sync_to_cloudflare.py` — Syncs local `data/clips.db` clips, thumbnails, and optional MP4s to Cloudflare

## Deploy Steps
```powershell
cd "d:\My Applications\Instagram Automation\cloudflare-dashboard"
npm install
npx wrangler login

# 1. Create D1 database & R2 bucket
npx wrangler d1 create operator-clipper-db
npx wrangler r2 bucket create operator-clipper-media

# 2. Paste the returned database_id into wrangler.jsonc, then initialize schema
npm run db:init:remote

# 3. Set a secret sync token (used by sync_to_cloudflare.py)
npx wrangler secret put SYNC_TOKEN

# 4. Deploy
npm run deploy
```

## Sync Local Clips from Windows PC
```powershell
$env:CLIPPER_CF_URL = "https://operator-clipper-dashboard.<your-subdomain>.workers.dev"
$env:CLIPPER_CF_TOKEN = "<your-SYNC_TOKEN>"
..\.venv\Scripts\python.exe sync_to_cloudflare.py --with-videos
```
