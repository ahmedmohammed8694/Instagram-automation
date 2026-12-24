CREATE TABLE IF NOT EXISTS clips (
  id TEXT PRIMARY KEY,
  channel TEXT,
  display_name TEXT,
  platform TEXT,
  niche TEXT,
  game TEXT,
  title TEXT,
  description TEXT,
  status TEXT DEFAULT 'pending',
  score REAL,
  brain_score REAL,
  duration REAL,
  youtube_url TEXT,
  instagram_url TEXT,
  ig_status TEXT,
  video_key TEXT,
  thumb_key TEXT,
  origin TEXT,
  created_wall REAL,
  synced_at TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_clips_status ON clips(status);
CREATE INDEX IF NOT EXISTS idx_clips_created ON clips(created_wall DESC);
CREATE INDEX IF NOT EXISTS idx_clips_brain_score ON clips(brain_score DESC);
