"""HTML / CSS / JS for the Reels tab inside the clipper Settings panel.

Reuses the existing dashboard design tokens (--panel, --sunk, --field, --line, --acc, --f-disp, --f-ui,
.sub, .cbtn, .stt, .badge, .plat, .seg, .chk, .fld, .help, .cmsg) so it blends seamlessly with every other tab.
"""

NAV_LINK = r"""<a href="#settings/reels" data-sec="reels"><b>Reels</b><small>Sample reels, analysis and scheduling</small></a>"""

CSS = r"""
.rl-tabs{display:flex;flex-wrap:wrap;gap:6px;border-bottom:1px solid var(--line);padding-bottom:10px;margin-bottom:2px}
.rl-tab{border:1px solid var(--line);background:var(--sunk);color:var(--dim);border-radius:8px;padding:7px 13px;font:inherit;font-size:13px;font-weight:600;cursor:pointer}
.rl-tab:hover{background:var(--chip);color:var(--txt)}
.rl-tab.on{background:var(--acc);color:var(--acc-ink);border-color:transparent}
.rl-pane{display:none;flex-direction:column;gap:12px}
.rl-pane.on{display:flex}
.rl-acct-bar{display:flex;gap:8px;flex-wrap:wrap;align-items:center;font-size:12px;color:var(--dim);background:var(--sunk);border:1px solid var(--line2);border-radius:var(--radius);padding:8px 12px}
.rl-acct-bar a{color:var(--acc-text);font-weight:600;text-decoration:none}
.rl-acct-bar a:hover{text-decoration:underline}
.rl-counter{display:inline-flex;align-items:center;gap:8px;font-size:13px;font-weight:600;color:var(--txt)}
.rl-rows{display:flex;flex-direction:column;gap:10px}
.rl-row{border:1px solid var(--line2);background:var(--field);border-radius:var(--radius);padding:10px;display:flex;flex-direction:column;gap:8px}
.rl-row.bad{border-color:var(--bad)}
.rl-row.ok{border-color:var(--ok)}
.rl-row-top{display:grid;grid-template-columns:28px minmax(0,1fr) auto auto;gap:8px;align-items:center}
.rl-row-num{font-size:12px;font-weight:700;color:var(--dim);text-align:center}
.rl-row-top input{width:100%;background:var(--sunk);color:var(--txt);border:1px solid var(--line);border-radius:var(--radius-sm);padding:8px;font:inherit;min-width:0}
.rl-row-top input:focus{outline:2px solid var(--acc);border-color:transparent}
.rl-row-err{font-size:12px;color:var(--bad)}
.rl-row-note{font-size:12px;color:var(--dim)}
.rl-prev{display:grid;grid-template-columns:56px minmax(0,1fr);gap:10px;align-items:start;padding-top:4px;border-top:1px solid var(--line2)}
.rl-thumb{width:56px;height:78px;border-radius:6px;background:var(--chip);object-fit:cover;display:flex;align-items:center;justify-content:center;color:var(--dim);font-size:10px;text-align:center;overflow:hidden;border:1px solid var(--line2)}
.rl-thumb img{width:100%;height:100%;object-fit:cover;display:block}
.rl-meta-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:8px}
.rl-meta-grid input{background:var(--sunk);color:var(--txt);border:1px solid var(--line);border-radius:var(--radius-sm);padding:6px 8px;font:inherit;font-size:12px;width:100%;min-width:0}
.rl-sets{display:flex;flex-direction:column;gap:8px}
.rl-set-card{display:flex;gap:10px;align-items:center;justify-content:space-between;flex-wrap:wrap;border:1px solid var(--line2);background:var(--field);border-radius:var(--radius);padding:10px 12px}
.rl-set-card.active{border-color:var(--acc);background:var(--sel)}
.rl-set-info{display:flex;flex-direction:column;gap:3px;min-width:0}
.rl-set-info b{font-size:14px;color:var(--txt)}
.rl-set-info span{font-size:12px;color:var(--dim)}
.rl-set-actions{display:flex;gap:6px;flex-wrap:wrap}
.rl-plats{display:flex;gap:14px;align-items:center;flex-wrap:wrap;padding-top:6px}
.rl-empty{border:1px dashed var(--line);border-radius:var(--radius);padding:18px;text-align:center;color:var(--dim);font-size:13px}
.rl-stage-note{font-size:12px;color:var(--dim);border-left:3px solid var(--acc);padding:6px 10px;background:var(--field);border-radius:0 6px 6px 0}
.rl-rep-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:10px}
.rl-rep-card{border:1px solid var(--line2);background:var(--field);border-radius:var(--radius);padding:10px 12px;display:flex;flex-direction:column;gap:5px}
.rl-rep-card h4{margin:0;font-size:12px;color:var(--dim);text-transform:uppercase;letter-spacing:.03em}
.rl-rep-card p,.rl-rep-card li{margin:0;font-size:13px;color:var(--txt);line-height:1.45}
.rl-chips{display:flex;flex-wrap:wrap;gap:5px}
.rl-chip{background:var(--chip);color:var(--txt);border-radius:999px;padding:2px 9px;font-size:12px}
.rl-slot{display:flex;justify-content:space-between;align-items:center;border-top:1px solid var(--line2);padding:6px 0;font-size:13px}
.rl-slot:first-child{border-top:0}
.rl-slot b{color:var(--acc-text)}
.rl-mgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:10px}
.rl-mcard{border:1px solid var(--line2);background:var(--field);border-radius:var(--radius);overflow:hidden;display:flex;flex-direction:column}
.rl-mcard.sel{border-color:var(--acc);background:var(--sel)}
.rl-mcard .th{height:128px;background:var(--chip);position:relative;overflow:hidden;display:flex;align-items:center;justify-content:center;color:var(--dim);font-size:12px}
.rl-mcard .th img{width:100%;height:100%;object-fit:cover;display:block}
.rl-mcard .sc{position:absolute;top:6px;right:6px;background:#000c;color:#fff;font-size:11px;font-weight:700;padding:2px 7px;border-radius:999px}
.rl-mcard .bd{padding:10px;display:flex;flex-direction:column;gap:5px;flex:1;font-size:12px}
.rl-mcard .bd b{font-size:13px;color:var(--txt);line-height:1.3}
.rl-mcard .ft{display:flex;align-items:center;justify-content:space-between;gap:6px;padding:8px 10px;border-top:1px solid var(--line2)}
.rl-rcard{border:1px solid var(--line2);background:var(--field);border-radius:var(--radius);padding:12px;display:grid;grid-template-columns:150px minmax(0,1fr);gap:14px;align-items:start}
.rl-rcard video{width:150px;height:266px;background:#000;border-radius:8px;object-fit:contain;display:block}
.rl-rbody{display:flex;flex-direction:column;gap:8px;min-width:0}
.rl-rbody textarea{width:100%;min-height:64px;background:var(--sunk);color:var(--txt);border:1px solid var(--line);border-radius:var(--radius-sm);padding:7px;font:inherit;font-size:12px}
@media(max-width:640px){.rl-rcard{grid-template-columns:minmax(0,1fr)}.rl-rcard video{width:100%;height:220px}}
@media(max-width:640px){
 .rl-row-top{grid-template-columns:24px minmax(0,1fr)}
 .rl-row-top .cbtn{grid-column:span 1}
}
"""

HTML = r"""
<section class="csec" id="s-reels" data-sec="reels" aria-labelledby="h-reels">
 <header class="cs-h">
  <h2 id="h-reels">Reels</h2>
  <p class="cs-d">Sample reels, analysis and scheduling<span class="cs-live" id="rl-sum"></span></p>
 </header>
 <div class="cbody">
  <div class="rl-acct-bar" id="rl-acct-bar">Loading connected accounts…</div>
  <div class="rl-acct-bar" id="rl-ig-live" style="justify-content:space-between;gap:10px" hidden></div>

  <div class="rl-tabs" role="tablist" aria-label="Reels workflow">
   <button type="button" class="rl-tab on" role="tab" data-rltab="samples" aria-selected="true">1. Sample Reels</button>
   <button type="button" class="rl-tab" role="tab" data-rltab="analysis" aria-selected="false">2. Analysis</button>
   <button type="button" class="rl-tab" role="tab" data-rltab="similar" aria-selected="false">3. Find Similar</button>
   <button type="button" class="rl-tab" role="tab" data-rltab="review" aria-selected="false">4. Review Queue</button>
   <button type="button" class="rl-tab" role="tab" data-rltab="schedule" aria-selected="false">5. Schedule</button>
   <button type="button" class="rl-tab" role="tab" data-rltab="performance" aria-selected="false">6. Performance</button>
  </div>

  <!-- Sub-section 1: Sample Reels -->
  <div class="rl-pane on" id="rl-pane-samples" data-rlpane="samples">
   <div class="help">Add 2 to 10 Instagram Reel links to build a <b>Sample Reference Set</b>. Data is saved to <code>data/reels/sets.json</code>. Only public/official API info is read — no scraping, no bypassing logins.</div>

   <div class="sub">
    <div style="display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap">
     <h3 id="rl-form-title">New Sample Reference Set</h3>
     <span class="rl-counter"><span class="badge" id="rl-counter">0 of 10 added</span></span>
    </div>

    <div class="cgrid">
     <div class="fld" style="grid-column:1/-1">
      <label for="rl-name">Set name</label>
      <input type="text" id="rl-name" maxlength="80" placeholder="e.g. Fast-paced gaming hooks">
     </div>
     <div class="fld">
      <label for="rl-niche">Niche (optional)</label>
      <select id="rl-niche" class="nichesel"><option value="">Any / none</option></select>
     </div>
     <div class="fld">
      <label for="rl-lang">Language</label>
      <select id="rl-lang">
       <option value="en">English (en)</option>
       <option value="hi">Hindi / Hinglish (hi)</option>
       <option value="es">Spanish (es)</option>
       <option value="other">Other</option>
      </select>
     </div>
     <div class="fld">
      <span class="lab">Target platforms</span>
      <div class="rl-plats">
       <label class="chk"><input type="checkbox" id="rl-plat-ig" checked> Instagram Reels</label>
       <label class="chk"><input type="checkbox" id="rl-plat-yt" checked> YouTube Shorts</label>
      </div>
     </div>
    </div>

    <div class="rl-rows" id="rl-rows"></div>

    <div class="csave">
     <button type="button" class="cbtn sec" id="rl-add-row">+ Add another link</button>
     <button type="button" class="cbtn sec" id="rl-new-set">Clear / New set</button>
     <span style="flex:1"></span>
     <button type="button" class="cbtn sec" id="rl-save-btn">Save set</button>
     <button type="button" class="cbtn" id="rl-analyze-btn" disabled title="Add at least 2 valid Instagram Reel links">Analyze</button>
    </div>
    <div class="cmsg" id="rl-msg"></div>
   </div>

   <div class="sub">
    <div style="display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap">
     <h3>Saved Sample Reference Sets</h3>
     <span class="help" id="rl-sets-count">0 saved</span>
    </div>
    <div class="rl-sets" id="rl-sets"></div>
   </div>
  </div>

  <!-- Sub-section 2: Analysis -->
  <div class="rl-pane" id="rl-pane-analysis" data-rlpane="analysis">
   <div class="sub">
    <div style="display:flex;gap:10px;align-items:center;justify-content:space-between;flex-wrap:wrap">
     <h3>Run Analysis &amp; Audience Insights</h3>
     <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">
      <select id="rl-an-set" class="cp-in" style="width:auto;min-width:190px" aria-label="Reference set to analyze"></select>
      <input type="text" id="rl-tz" class="cp-in" style="width:140px" value="Asia/Kolkata" placeholder="Asia/Kolkata" aria-label="Time zone">
      <button type="button" class="cbtn sec" id="rl-aud-btn">Refresh insights</button>
      <button type="button" class="cbtn" id="rl-run-an-btn">Analyze set</button>
     </div>
    </div>
    <div class="cmsg" id="rl-an-msg"></div>
   </div>

   <div class="sub">
    <h3>Your Best Posting Time Slots</h3>
    <div class="rl-rep-grid" id="rl-audience-box">
     <div class="rl-empty">Click <b>Refresh insights</b> or <b>Analyze set</b> to inspect your Instagram and YouTube posting performance.</div>
    </div>
   </div>

   <div class="sub">
    <div style="display:flex;gap:10px;align-items:center;justify-content:space-between;flex-wrap:wrap">
     <h3>Winning Pattern Report</h3>
     <span class="help" id="rl-an-meta"></span>
    </div>
    <div id="rl-analysis-body">
     <div class="rl-empty">Select or save a Sample Reference Set with at least 2 valid links, then click <b>Analyze</b>.</div>
    </div>
   </div>

   <div class="sub">
    <h3>Saved Reports</h3>
    <div class="rl-sets" id="rl-an-history"></div>
   </div>
  </div>

  <!-- Sub-section 3: Find Similar -->
  <div class="rl-pane" id="rl-pane-similar" data-rlpane="similar">
   <div class="help">Searches <b>only legal sources</b>: 1) your own videos, 2) Creative Commons (CC BY), and 3) your Approved Creators list. Selected downloads are saved to <code>data/reels/downloads</code> with license records and run through your existing Look (9:16, &lt;60s), Watermark, and Sound settings.</div>

   <div class="sub">
    <div style="display:flex;gap:8px;align-items:center;justify-content:space-between;flex-wrap:wrap">
     <h3>Instagram Discovery &amp; Trend View <span class="badge" id="rl-ig-htq">Hashtag quota: —/30</span></h3>
     <button type="button" class="cbtn" id="rl-igd-btn" style="background:var(--acc);color:var(--acc-ink);border-color:transparent">Find similar (IG API)</button>
    </div>
    <div class="help" style="margin-bottom:8px">Official <b>Business Discovery</b> (public Business/Creator accounts, returns views) &amp; <b>Hashtag Search</b> (30 unique hashtags / 7 days, cached; views show as <i>Not available</i>). No scraping.</div>
    <div id="rl-fs-modes" style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:10px" role="tablist" aria-label="Find similar methods">
     <button type="button" class="rl-tab on" data-fsmode="sample">1. From Sample</button>
     <button type="button" class="rl-tab" data-fsmode="analytics">2. From Account Analytics</button>
     <button type="button" class="rl-tab" data-fsmode="custom">3. Hashtag / Hook / Subject</button>
     <button type="button" class="rl-tab" data-fsmode="trending">4. Trending Videos</button>
    </div>
    <div id="rl-mode-note" class="help" style="margin-bottom:8px;padding:6px 10px;border-left:3px solid var(--acc);background:var(--field);border-radius:0 6px 6px 0">Pick a saved sample set, analysis, or brief to auto-fill creators, hashtags &amp; keywords.</div>
    <div id="rl-mode-analytics-box" style="display:none;margin-bottom:8px;gap:8px;flex-wrap:wrap;align-items:center">
     <button type="button" class="cbtn" id="rl-mode-an-load">Load viral patterns from Analytics</button>
     <span class="help" id="rl-mode-an-sum" style="margin:0"></span>
    </div>
    <div id="rl-mode-trending-box" style="display:none;margin-bottom:8px;gap:8px;flex-wrap:wrap;align-items:center">
     <button type="button" class="cbtn" id="rl-mode-tr-load">Load top trending / highest engagement</button>
     <span class="help" id="rl-mode-tr-sum" style="margin:0"></span>
    </div>
    <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:8px" id="rl-sample-row">
     <select id="rl-igd-sample" class="cp-in" style="flex:1;min-width:220px"><option value="">Pick a saved sample set, analysis, or brief…</option></select>
     <button type="button" class="cbtn" id="rl-igd-apply">Use sample details</button>
    </div>
    <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;padding:8px 10px;margin-bottom:10px;border:1px solid var(--line2);border-radius:var(--radius);background:var(--sunk)">
     <b style="font-size:12px">Create similar videos from sample:</b>
     <select id="rl-cb-count" class="cp-in" aria-label="Number of videos to create">
      <option value="3">3 videos (min)</option>
      <option value="4">4 videos</option>
      <option value="5">5 videos</option>
      <option value="6">6 videos (max)</option>
     </select>
     <button type="button" class="cbtn" id="rl-cb-btn" style="background:var(--acc);color:var(--acc-ink);border-color:transparent">Create videos → Review Queue</button>
     <span class="cmsg" id="rl-cb-msg"></span>
    </div>
    <div class="cgrid">
     <div class="fld"><label>Creator handles (comma-separated)</label><input type="text" id="rl-igd-handles" placeholder="e.g. soulgame29, ma.techpvt"></div>
     <div class="fld"><label>Hashtags (comma-separated)</label><input type="text" id="rl-igd-tags" placeholder="e.g. #bgmi, #gaming, #reels"></div>
     <div class="fld"><label>Hook / Opening line (optional)</label><input type="text" id="rl-igd-hook" placeholder="e.g. Wait for the last second..."></div>
     <div class="fld"><label>Subject / Topic (optional)</label><input type="text" id="rl-igd-subject" placeholder="e.g. BGMI 1v4 clutch"></div>
     <div class="fld" style="grid-column:1/-1"><label>Match keywords / other details (comma-separated)</label><input type="text" id="rl-igd-kws" placeholder="e.g. clutch, headshot, tips"></div>
    </div>
    <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;justify-content:space-between;margin-top:8px">
     <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
      <input type="text" id="rl-igd-filter" class="cp-in" style="width:190px" placeholder="Filter caption/handle…">
      <select id="rl-igd-sort" class="cp-in">
       <option value="score">Sort: Match score</option>
       <option value="vpd">Sort: Views / day</option>
       <option value="er">Sort: Engagement %</option>
       <option value="median">Sort: vs Creator median</option>
       <option value="likes">Sort: Likes</option>
       <option value="date">Sort: Post date</option>
      </select>
     </div>
     <span class="cmsg" id="rl-igd-msg"></span>
    </div>
    <div style="overflow-x:auto;margin-top:10px">
     <table class="rl-tbl" style="width:100%;border-collapse:collapse;font-size:12px">
      <thead>
       <tr>
        <th style="text-align:left;padding:6px;border-bottom:1px solid var(--line2)">Creator / Post</th>
        <th style="text-align:left;padding:6px;border-bottom:1px solid var(--line2)">Hook &amp; Hashtags</th>
        <th style="text-align:right;padding:6px;border-bottom:1px solid var(--line2)">Views</th>
        <th style="text-align:right;padding:6px;border-bottom:1px solid var(--line2)">Likes</th>
        <th style="text-align:right;padding:6px;border-bottom:1px solid var(--line2)">Cmts</th>
        <th style="text-align:right;padding:6px;border-bottom:1px solid var(--line2)">Views/day</th>
        <th style="text-align:right;padding:6px;border-bottom:1px solid var(--line2)">vs Median</th>
        <th style="text-align:left;padding:6px;border-bottom:1px solid var(--line2)">Len / Audio</th>
        <th style="text-align:right;padding:6px;border-bottom:1px solid var(--line2)">Score</th>
        <th style="text-align:left;padding:6px;border-bottom:1px solid var(--line2)">Save</th>
       </tr>
      </thead>
      <tbody id="rl-igd-body"><tr><td colspan="10" class="help" style="padding:10px">Enter creator handles or hashtags and click <b>Find similar (IG API)</b>.</td></tr></tbody>
     </table>
    </div>
    <div style="display:flex;justify-content:center;margin-top:8px">
     <button type="button" class="cbtn" id="rl-igd-more" hidden>Load more</button>
    </div>
   </div>

   <div class="sub">
    <div style="display:flex;gap:8px;align-items:center;justify-content:space-between;flex-wrap:wrap">
     <h3>Search Legal Matches</h3>
     <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
      <input type="text" id="rl-fs-query" class="cp-in" style="width:220px" placeholder="Optional override keywords…">
      <button type="button" class="cbtn" id="rl-fs-btn">Find similar</button>
     </div>
    </div>
    <div class="cmsg" id="rl-fs-msg"></div>
   </div>

   <div class="sub">
    <div style="display:flex;gap:8px;align-items:center;justify-content:space-between;flex-wrap:wrap">
     <h3>Matches <span class="help" id="rl-m-cnt"></span></h3>
     <button type="button" class="cbtn" id="rl-dl-btn" disabled>Download &amp; prepare selected (0)</button>
    </div>
    <div class="rl-mgrid" id="rl-matches"><div class="rl-empty" style="grid-column:1/-1">Click <b>Find similar</b> or add a licensed/owned video below.</div></div>
   </div>

   <div class="sub">
    <h3>Add Your Own / Licensed Video Manually</h3>
    <div class="cgrid">
     <div class="fld" style="grid-column:1/-1"><label>Video URL (YouTube / direct owned source)</label><input type="url" id="rl-man-url" placeholder="https://www.youtube.com/watch?v=..."></div>
     <div class="fld"><label>Title</label><input type="text" id="rl-man-title" placeholder="Short title"></div>
     <div class="fld"><label>Creator</label><input type="text" id="rl-man-creator" placeholder="@handle or name"></div>
     <div class="fld"><label>License / permission status</label>
      <select id="rl-man-lic">
       <option value="owned">Owned by me</option>
       <option value="written_permission">Written permission</option>
       <option value="creative_commons">Creative Commons (CC BY)</option>
      </select>
     </div>
     <div class="fld"><label>Permission note (optional)</label><input type="text" id="rl-man-note" placeholder="e.g. DM approval 2026-12-20"></div>
    </div>
    <div class="csave"><button type="button" class="cbtn sec" id="rl-man-add">Add to matches</button></div>
   </div>

   <div class="sub">
    <h3>Approved Creators List</h3>
    <div class="cgrid">
     <div class="fld"><label>Creator @handle / name</label><input type="text" id="rl-cr-handle" placeholder="@creator"></div>
     <div class="fld"><label>Platform</label><select id="rl-cr-plat"><option value="youtube">YouTube</option><option value="instagram">Instagram</option></select></div>
     <div class="fld"><label>YouTube Channel ID (optional)</label><input type="text" id="rl-cr-chid" placeholder="UC..."></div>
     <div class="fld"><label>Permission note</label><input type="text" id="rl-cr-note" placeholder="Written permission / contract"></div>
    </div>
    <div class="csave"><button type="button" class="cbtn sec" id="rl-cr-add">Add approved creator</button></div>
    <div class="rl-sets" id="rl-creators"></div>
   </div>
  </div>

  <!-- Sub-section 4: Review Queue -->
  <div class="rl-pane" id="rl-pane-review" data-rlpane="review">
   <div class="help">Nothing is posted without your approval. Auto-generate &amp; edit captions, Shorts title, hashtags, CTA, credit line, and platform settings, then click <b>Approve</b> to unlock scheduling.</div>
   <div class="cmsg" id="rl-rv-msg"></div>
   <div id="rl-review-list" style="display:flex;flex-direction:column;gap:12px">
    <div class="rl-empty">No videos waiting for review yet. Download selected matches from <b>3. Find Similar</b>.</div>
   </div>
  </div>

  <!-- Sub-section 5: Schedule -->
  <div class="rl-pane" id="rl-pane-schedule" data-rlpane="schedule">
   <div class="sub">
    <h3>Spacing Rules &amp; Suggested Slot</h3>
    <div class="cgrid">
     <div class="fld"><label>Max posts per day</label><input type="number" id="rl-sc-maxday" min="1" max="20" value="3"></div>
     <div class="fld"><label>Min gap between posts (minutes)</label><input type="number" id="rl-sc-gap" min="15" max="1440" value="180"></div>
     <div class="fld"><label>Time zone</label><input type="text" id="rl-sc-tz" value="Asia/Kolkata"></div>
     <div class="fld"><span class="lab">Next suggested slot</span><div id="rl-sc-sug" class="badge ok" style="align-self:flex-start;margin-top:6px">—</div></div>
    </div>
    <div class="csave"><button type="button" class="cbtn sec" id="rl-sc-save">Save rules</button><span class="cmsg" id="rl-sc-msg"></span></div>
   </div>

   <div class="sub">
    <h3>Schedule an Approved Video</h3>
    <div class="cgrid">
     <div class="fld"><label>Approved video</label><select id="rl-sc-item"></select></div>
     <div class="fld"><label>Publish time (leave blank for suggested slot)</label><input type="datetime-local" id="rl-sc-when"></div>
    </div>
    <div class="csave"><button type="button" class="cbtn" id="rl-sc-add">Schedule post</button></div>
   </div>

   <div class="sub">
    <h3>Scheduled Posts</h3>
    <div class="rl-sets" id="rl-sc-list"><div class="rl-empty">No posts scheduled yet.</div></div>
   </div>
  </div>

  <!-- Sub-section 6: Performance -->
  <div class="rl-pane" id="rl-pane-performance" data-rlpane="performance">
   <div class="sub">
    <div style="display:flex;gap:10px;align-items:center;justify-content:space-between;flex-wrap:wrap">
     <h3>Performance Overview <span class="help" id="rl-pf-updated"></span></h3>
     <button type="button" class="cbtn" id="rl-pf-refresh">Refresh metrics</button>
    </div>
    <div class="cmsg" id="rl-pf-msg"></div>
    <div class="rl-rep-grid" id="rl-pf-totals"></div>
   </div>

   <div class="sub">
    <h3>Best &amp; Worst Performers + Best Actual Posting Times</h3>
    <div class="rl-rep-grid" id="rl-pf-bw"></div>
   </div>

   <div class="sub">
    <h3>All Tracked Posts</h3>
    <div style="overflow-x:auto"><table class="stt"><thead><tr><th>Platform</th><th>Title</th><th style="text-align:right">Views</th><th style="text-align:right">Likes</th><th style="text-align:right">Comments</th><th style="text-align:right">Shares</th><th style="text-align:right">Saves</th></tr></thead><tbody id="rl-pf-body"></tbody></table></div>
   </div>

   <div class="sub">
    <div style="display:flex;gap:10px;align-items:center;justify-content:space-between;flex-wrap:wrap">
     <h3>Unified Comments (no auto-replies)</h3>
     <select id="rl-cm-filter" class="cp-in" style="width:auto"><option value="">All platforms</option><option value="youtube">YouTube</option><option value="instagram">Instagram</option></select>
    </div>
    <div class="rl-sets" id="rl-cm-list"><div class="rl-empty">No comments loaded yet. Click <b>Refresh metrics</b>.</div></div>
   </div>
  </div>
 </div>
</section>
"""

JS = r"""
(()=>{
const R$=s=>document.querySelector(s), R$$=s=>[...document.querySelectorAll(s)];
const escR=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const rEsc=escR;
const rFetch=async(p,o)=>{const r=await fetch(p,o);let d={};try{d=await r.json()}catch(e){}if(!r.ok||d.ok===false)throw new Error(d.error||("HTTP "+r.status));return d};
const rPost=(p,b)=>rFetch(p,{method:"POST",headers:{"X-Review":"1","Content-Type":"application/json"},body:JSON.stringify(b||{})});
const rMsg=(t,k)=>{const e=R$("#rl-msg");if(e){e.textContent=t||"";e.className="cmsg "+(k||"")}};

const MIN_LINKS=2, MAX_LINKS=10;
const IG_HOSTS=new Set(["instagram.com","www.instagram.com","m.instagram.com"]);
const REEL_PATH_RE=/^\/(?:[A-Za-z0-9._]{1,30}\/)?(?:reels?|p)\/([A-Za-z0-9_-]{5,32})(?:\/.*)?$/;

let rlState={sets:[],niches:[],accounts:{},analyses:[],audience:{},approved_creators:[],matches:[],items:[],schedule:{posts:[],settings:{max_per_day:3,min_gap_minutes:180,timezone:"Asia/Kolkata"}},performance:{posts:[],comments:[],totals:{}}}, rlEditingId="", rlRows=[], rlLoaded=false, rlActiveReportId="", rlSelMatches=new Set();

function emptyRow(){return {url:"",shortcode:"",title:"",creator:"",caption:"",thumbnail:"",views:"",meta_source:"manual",error:"",note:"",valid:false,dup:false,fetching:false}}

function parseReelUrl(raw){
 let s=String(raw||"").trim();
 if(!s)return {ok:false,empty:true,error:""};
 if(!/^https?:\/\//i.test(s)){
  if(/^(?:www\.|m\.)?instagram\.com\//i.test(s))s="https://"+s;
  else return {ok:false,error:"Must be a full Instagram Reel link (e.g. https://www.instagram.com/reel/CODE/)."};
 }
 let u;
 try{u=new URL(s)}catch(e){return {ok:false,error:"Invalid URL format."}}
 if(!IG_HOSTS.has(u.hostname.toLowerCase()))return {ok:false,error:"Link must be from instagram.com."};
 const m=REEL_PATH_RE.exec(u.pathname||"");
 if(!m)return {ok:false,error:"Link must point to a specific Reel (/reel/CODE/ or /reels/CODE/)."};
 return {ok:true,shortcode:m[1],url:"https://www.instagram.com/reel/"+m[1]+"/"};
}

function validateRows(){
 const seen=new Set();
 let validCount=0;
 rlRows.forEach(row=>{
  row.valid=false;row.dup=false;row.error="";row.shortcode="";
  const res=parseReelUrl(row.url);
  if(res.empty)return;
  if(!res.ok){row.error=res.error;return}
  const key=res.shortcode.toLowerCase();
  if(seen.has(key)){row.dup=true;row.error="Duplicate Reel link ("+res.shortcode+").";return}
  seen.add(key);
  row.valid=true;row.shortcode=res.shortcode;
  validCount++;
 });
 const counter=R$("#rl-counter");
 if(counter){
  counter.textContent=validCount+" of "+MAX_LINKS+" added";
  counter.className="badge "+(validCount>=MIN_LINKS?"ok":"warn");
 }
 const abtn=R$("#rl-analyze-btn");
 if(abtn){
  abtn.disabled=validCount<MIN_LINKS;
  abtn.title=validCount<MIN_LINKS?"Add at least "+MIN_LINKS+" valid Instagram Reel links":"Run analysis on this Sample Reference Set";
 }
 const addBtn=R$("#rl-add-row");
 if(addBtn)addBtn.disabled=rlRows.length>=MAX_LINKS;
 return validCount;
}

function renderRows(){
 const box=R$("#rl-rows");if(!box)return;
 validateRows();
 box.replaceChildren();
 rlRows.forEach((row,idx)=>{
  const wrap=document.createElement("div");
  wrap.className="rl-row"+(row.error?" bad":(row.valid?" ok":""));
  wrap.dataset.idx=String(idx);

  const top=document.createElement("div");top.className="rl-row-top";
  const num=document.createElement("span");num.className="rl-row-num";num.textContent=String(idx+1);
  const inp=document.createElement("input");
  inp.type="url";inp.placeholder="https://www.instagram.com/reel/CODE/";inp.value=row.url;
  inp.autocapitalize="off";inp.spellcheck=false;inp.setAttribute("aria-label","Instagram Reel URL "+(idx+1));
  inp.addEventListener("input",()=>{
   row.url=inp.value;
   updateRowStatusUI();
  });

  const fbtn=document.createElement("button");
  fbtn.type="button";fbtn.className="cbtn sec";fbtn.style.padding="6px 10px";fbtn.style.fontSize="12px";
  fbtn.textContent=row.fetching?"Checking…":"Fetch info";
  fbtn.disabled=row.fetching;
  fbtn.addEventListener("click",()=>fetchRowMeta(idx));

  const rbtn=document.createElement("button");
  rbtn.type="button";rbtn.className="cbtn dng";rbtn.style.padding="6px 10px";rbtn.style.fontSize="12px";
  rbtn.textContent="Remove";
  rbtn.disabled=rlRows.length<=1;
  rbtn.addEventListener("click",()=>{
   rlRows.splice(idx,1);
   if(!rlRows.length)rlRows.push(emptyRow());
   renderRows();
  });

  top.append(num,inp,fbtn,rbtn);
  wrap.append(top);

  const errEl=document.createElement("div");errEl.className="rl-row-err";errEl.textContent=row.error;errEl.hidden=!row.error;
  wrap.append(errEl);

  const noteEl=document.createElement("div");noteEl.className="rl-row-note";noteEl.textContent=row.note;noteEl.hidden=!row.note;
  wrap.append(noteEl);

  if(row.valid||row.title||row.creator||row.thumbnail||row.views!==""){
   const prev=document.createElement("div");prev.className="rl-prev";
   const th=document.createElement("div");th.className="rl-thumb";
   if(row.thumbnail){
    const img=document.createElement("img");img.src=row.thumbnail;img.alt="Reel thumbnail";img.loading="lazy";
    img.onerror=()=>{th.textContent="No preview"};
    th.append(img);
   }else{th.textContent=row.shortcode?"Reel\n"+row.shortcode.slice(0,8):"No preview"}

   const mg=document.createElement("div");mg.className="rl-meta-grid";
   const mkIn=(ph,key,type="text")=>{
    const x=document.createElement("input");x.type=type;x.placeholder=ph;x.value=row[key]??"";
    x.addEventListener("input",()=>{row[key]=x.value});
    return x;
   };
   mg.append(mkIn("Title / hook (optional)","title"),mkIn("Creator @handle (optional)","creator"),mkIn("Views (optional)","views","number"));
   prev.append(th,mg);
   wrap.append(prev);
  }

  box.append(wrap);
 });
}

function updateRowStatusUI(){
 validateRows();
 R$$("#rl-rows .rl-row").forEach(el=>{
  const i=Number(el.dataset.idx);
  const row=rlRows[i];if(!row)return;
  el.classList.toggle("bad",!!row.error);
  el.classList.toggle("ok",!!row.valid&&!row.error);
  const err=el.querySelector(".rl-row-err");
  if(err){err.textContent=row.error;err.hidden=!row.error}
 });
}

async function fetchRowMeta(idx){
 const row=rlRows[idx];if(!row)return;
 const res=parseReelUrl(row.url);
 if(!res.ok){row.error=res.error||"Enter a valid Instagram Reel link first.";renderRows();return}
 row.fetching=true;row.note="";renderRows();
 try{
  const d=await rPost("/api/reels/lookup",{url:row.url});
  row.url=d.url||row.url;
  if(d.title&&!row.title)row.title=d.title;
  if(d.creator&&!row.creator)row.creator=d.creator;
  if(d.caption&&!row.caption)row.caption=d.caption;
  if(d.thumbnail)row.thumbnail=d.thumbnail;
  if(d.views!=null&&row.views==="")row.views=String(d.views);
  row.meta_source=d.meta_source||row.meta_source;
  row.note=d.note||"";
 }catch(err){
  row.error=err.message;
 }finally{
  row.fetching=false;
  renderRows();
 }
}

let rlActiveIgId="";
async function loadIgStatus(acctId){
 const box=R$("#rl-ig-live");if(!box)return;
 if(acctId!==undefined)rlActiveIgId=acctId;
 box.hidden=false;box.innerHTML='<span>Checking Instagram profile &amp; live 24h limit…</span>';
 try{
  const d=await rFetch("/api/reels/ig-status"+(rlActiveIgId?"?account="+encodeURIComponent(rlActiveIgId):""));
  rlActiveIgId=d.account_id||"";
  const profs=d.profiles||[];
  const sel=profs.length>1
   ? `<select id="rl-ig-sel" style="background:var(--field);color:var(--txt);border:1px solid var(--line);border-radius:6px;padding:3px 6px;font:inherit;font-size:12px">${profs.map(p=>`<option value="${rEsc(p.id)}"${p.id===rlActiveIgId?" selected":""}>${rEsc(p.profile_name)}${p.handle?" ("+rEsc(p.handle)+")":""}</option>`).join("")}</select>`
   : (d.profile_name?`<b>${rEsc(d.profile_name)}</b>${d.handle?" <span class='help'>("+rEsc(d.handle)+")</span>":""}`:"");
  const stBadge=d.status==="connected"?"ok":(d.status==="rate_limited"?"warn":"bad");
  const qText=(d.quota_used!=null&&d.quota_total!=null)?` · 24h limit: <b>${d.quota_used}/${d.quota_total}</b>`:"";
  const fixLink=(d.status!=="connected"&&d.status!=="rate_limited")?` <a href="#settings/accounts">Fix in Accounts</a>`:"";
  box.innerHTML=`<div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><span>Active IG:</span>${sel}<span class="badge ${stBadge}">${rEsc(d.status)}</span><span>${rEsc(d.message||"")}${qText}</span>${fixLink}</div><button type="button" class="cbtn" id="rl-ig-chk" style="padding:4px 9px;font-size:12px">Check connection</button>`;
  const sEl=R$("#rl-ig-sel");if(sEl)sEl.onchange=()=>loadIgStatus(sEl.value);
  const cEl=R$("#rl-ig-chk");if(cEl)cEl.onclick=()=>loadIgStatus(rlActiveIgId);
 }catch(e){
  box.innerHTML=`<span class="cmsg bad">Could not check Instagram status: ${rEsc(e.message)}</span>`;
 }
}
function renderAcctBar(){
 const bar=R$("#rl-acct-bar");if(!bar)return;
 const a=rlState.accounts||{};
 const parts=[];
 parts.push(a.has_instagram
  ?'<span class="badge ok">Instagram connected ('+a.instagram.length+')</span>'
  :'<span class="badge warn">Instagram not connected</span> <a href="#settings/accounts">Connect account</a>');
 parts.push(a.has_youtube
  ?'<span class="badge ok">YouTube connected ('+a.youtube.length+')</span>'
  :'<span class="badge warn">YouTube not connected</span> <a href="#settings/accounts">Connect account</a>');
 bar.innerHTML=parts.join(" &nbsp;·&nbsp; ");
}

function renderNichesSel(){
 const sel=R$("#rl-niche");if(!sel)return;
 const cur=sel.value;
 sel.replaceChildren();
 const def=document.createElement("option");def.value="";def.textContent="Any / none";sel.append(def);
 (rlState.niches||[]).forEach(n=>{
  const o=document.createElement("option");o.value=n.id;o.textContent=n.label||n.id;sel.append(o);
 });
 if([...sel.options].some(o=>o.value===cur))sel.value=cur;
}

function renderSets(){
 populateIgdSamples();
 const box=R$("#rl-sets"),cnt=R$("#rl-sets-count"),sum=R$("#rl-sum");if(!box)return;
 const sets=rlState.sets||[];
 if(cnt)cnt.textContent=sets.length+" saved";
 if(sum)sum.textContent=sets.length?sets.length+" sample set"+(sets.length===1?"":"s"):"";
 box.replaceChildren();
 if(!sets.length){
  box.innerHTML='<div class="rl-empty">No Sample Reference Sets saved yet. Add 2–10 Instagram Reel links above and click <b>Save set</b>.</div>';
  return;
 }
 sets.forEach(s=>{
  const card=document.createElement("div");
  card.className="rl-set-card"+(s.id===rlEditingId?" active":"");
  const info=document.createElement("div");info.className="rl-set-info";
  const b=document.createElement("b");b.textContent=s.name;
  const meta=document.createElement("span");
  const plats=(s.target_platforms||[]).map(p=>p==="instagram"?"Instagram":p==="youtube"?"YouTube Shorts":p).join(" + ");
  meta.textContent=(s.links||[]).length+" reels · "+(s.niche||"no niche")+" · "+(s.language||"en")+" · "+(plats||"both");
  info.append(b,meta);

  const act=document.createElement("div");act.className="rl-set-actions";
  const loadB=document.createElement("button");loadB.type="button";loadB.className="cbtn sec";loadB.style.padding="5px 10px";loadB.style.fontSize="12px";loadB.textContent="Load / Edit";
  loadB.addEventListener("click",()=>loadSetIntoForm(s));
  const delB=document.createElement("button");delB.type="button";delB.className="cbtn dng";delB.style.padding="5px 10px";delB.style.fontSize="12px";delB.textContent="Delete";
  delB.addEventListener("click",()=>deleteSet(s));
  act.append(loadB,delB);
  card.append(info,act);
  box.append(card);
 });
}

function loadSetIntoForm(s){
 rlEditingId=s.id||"";
 R$("#rl-form-title").textContent="Editing: "+(s.name||"Sample Reference Set");
 R$("#rl-name").value=s.name||"";
 R$("#rl-niche").value=s.niche||"";
 R$("#rl-lang").value=s.language||"en";
 const plats=s.target_platforms||["instagram","youtube"];
 R$("#rl-plat-ig").checked=plats.includes("instagram");
 R$("#rl-plat-yt").checked=plats.includes("youtube");
 rlRows=(s.links||[]).map(l=>Object.assign(emptyRow(),{
  url:l.url||"",title:l.title||"",creator:l.creator||"",caption:l.caption||"",
  thumbnail:l.thumbnail||"",views:l.views==null?"":String(l.views),meta_source:l.meta_source||"manual"
 }));
 if(rlRows.length<MIN_LINKS){while(rlRows.length<MIN_LINKS)rlRows.push(emptyRow())}
 renderRows();renderSets();rMsg("Loaded set \""+s.name+"\".","ok");
}

function clearForm(){
 rlEditingId="";
 R$("#rl-form-title").textContent="New Sample Reference Set";
 R$("#rl-name").value="";
 R$("#rl-niche").value="";
 R$("#rl-lang").value="en";
 R$("#rl-plat-ig").checked=true;
 R$("#rl-plat-yt").checked=true;
 rlRows=[emptyRow(),emptyRow()];
 renderRows();renderSets();rMsg("","");
}

async function saveCurrentSet(){
 const name=R$("#rl-name").value.trim();
 if(!name){rMsg("Give this Sample Reference Set a name before saving.","bad");R$("#rl-name").focus();return null}
 const vc=validateRows();
 if(rlRows.some(r=>r.error)){rMsg("Fix the highlighted Reel link errors before saving.","bad");return null}
 if(vc<MIN_LINKS){rMsg("Add at least "+MIN_LINKS+" valid Instagram Reel links.","bad");return null}
 const plats=[];
 if(R$("#rl-plat-ig").checked)plats.push("instagram");
 if(R$("#rl-plat-yt").checked)plats.push("youtube");
 if(!plats.length){rMsg("Select at least one target platform.","bad");return null}
 const links=rlRows.filter(r=>r.valid).map(r=>({
  url:r.url,title:r.title,creator:r.creator,caption:r.caption,thumbnail:r.thumbnail,
  views:r.views===""?null:Number(r.views),meta_source:r.meta_source||"manual"
 }));
 rMsg("Saving…","");
 try{
  const res=await rPost("/api/reels/sets",{
   id:rlEditingId,name,niche:R$("#rl-niche").value,language:R$("#rl-lang").value,
   target_platforms:plats,links
  });
  rlEditingId=res.set.id;
  rlState.sets=res.sets||rlState.sets;
  R$("#rl-form-title").textContent="Editing: "+res.set.name;
  renderSets();
  rMsg("Saved \""+res.set.name+"\" ("+res.set.links.length+" reels) to data/reels/sets.json.","ok");
  return res.set;
 }catch(err){
  rMsg(err.message,"bad");return null;
 }
}

async function deleteSet(s){
 if(!confirm("Delete Sample Reference Set \""+s.name+"\"?"))return;
 try{
  const res=await rPost("/api/reels/sets/"+encodeURIComponent(s.id)+"/delete",{});
  rlState.sets=res.sets||[];
  if(rlEditingId===s.id)clearForm();else renderSets();
  rMsg("Deleted \""+s.name+"\".","ok");
 }catch(err){rMsg(err.message,"bad")}
}

function selectRlTab(id){
 R$$(".rl-tab").forEach(b=>{const on=b.dataset.rltab===id;b.classList.toggle("on",on);b.setAttribute("aria-selected",on?"true":"false")});
 R$$(".rl-pane").forEach(p=>p.classList.toggle("on",p.dataset.rlpane===id));
}

function rAnMsg(t,k){const e=R$("#rl-an-msg");if(e){e.textContent=t||"";e.className="cmsg "+(k||"")}}

function renderAnalysisSelectors(){
 populateIgdSamples();
 const sel=R$("#rl-an-set");if(!sel)return;
 const cur=sel.value||rlEditingId;
 sel.replaceChildren();
 const sets=rlState.sets||[];
 if(!sets.length){
  const o=document.createElement("option");o.value="";o.textContent="No saved sets yet";sel.append(o);return;
 }
 sets.forEach(s=>{
  const o=document.createElement("option");o.value=s.id;o.textContent=s.name+" ("+(s.links||[]).length+" reels)";sel.append(o);
 });
 if([...sel.options].some(o=>o.value===cur))sel.value=cur;
}

function renderAudienceBox(aud){
 const box=R$("#rl-audience-box");if(!box)return;
 const a=aud||rlState.audience||{};
 if(!a.instagram&&!a.youtube){
  box.innerHTML='<div class="rl-empty">Click <b>Refresh insights</b> or <b>Analyze set</b> to inspect your Instagram and YouTube posting performance.</div>';
  return;
 }
 box.replaceChildren();
 [["instagram","Instagram Reels"],["youtube","YouTube Shorts"]].forEach(([key,label])=>{
  const info=a[key]||{status:"not_connected",message:"Not connected.",best_slots:[]};
  const card=document.createElement("div");card.className="rl-rep-card";
  const h=document.createElement("h4");
  h.innerHTML=escR(label)+' &nbsp;<span class="badge '+(info.status==="ok"?"ok":"warn")+'">'+escR(info.status||"unknown")+'</span>';
  card.append(h);
  const p=document.createElement("p");p.className="help";p.textContent=info.message||"";
  card.append(p);
  if(info.status==="not_connected"||info.status==="permission_needed"){
   const lnk=document.createElement("a");lnk.href="#settings/accounts";lnk.textContent="Open Accounts tab →";lnk.style.fontSize="12px";lnk.style.color="var(--acc-text)";
   card.append(lnk);
  }
  const slots=info.best_slots||[];
  if(slots.length){
   slots.forEach((sl,i)=>{
    const row=document.createElement("div");row.className="rl-slot";
    row.innerHTML='<span>#'+(i+1)+' <b>'+escR(sl.time_label)+'</b> <span class="help">('+escR(sl.timezone||a.timezone||"Asia/Kolkata")+')</span></span><span class="help">score '+escR(sl.avg_score)+' · '+escR(sl.sample_count)+' post(s)</span>';
    card.append(row);
   });
  }
  box.append(card);
 });
}

function renderReport(rep){
 const body=R$("#rl-analysis-body"),meta=R$("#rl-an-meta");if(!body)return;
 if(!rep){
  body.innerHTML='<div class="rl-empty">Select or save a Sample Reference Set with at least 2 valid links, then click <b>Analyze</b>.</div>';
  if(meta)meta.textContent="";
  return;
 }
 rlActiveReportId=rep.id||"";
 if(meta){
  meta.textContent=(rep.set_name||"")+" · "+(rep.created_at||"")+" · "+(rep.ai_used?"AI analysis":"Baseline analysis");
 }
 const fmt=rep.format||{};
 const prof=rep.similar_video_profile||{};
 const tags=(rep.hashtags||[]).map(t=>'<span class="rl-chip">'+escR(t)+'</span>').join("");
 const kws=(rep.keywords||[]).map(t=>'<span class="rl-chip">'+escR(t)+'</span>').join("");
 const pkws=(prof.keywords||[]).map(t=>'<span class="rl-chip">'+escR(t)+'</span>').join("");
 body.innerHTML=(rep.ai_note?'<div class="rl-stage-note" style="margin-bottom:10px">'+escR(rep.ai_note)+'</div>':'')+
  '<div class="rl-rep-grid">'+
   '<div class="rl-rep-card" style="grid-column:1/-1"><h4>Summary</h4><p>'+escR(rep.summary||"")+'</p></div>'+
   '<div class="rl-rep-card" style="grid-column:1/-1"><h4>Winning Pattern</h4><p>'+escR(rep.winning_pattern||"")+'</p></div>'+
   '<div class="rl-rep-card"><h4>Content Style &amp; Topic</h4><p><b>Topic:</b> '+escR(rep.topic||"")+'</p><p>'+escR(rep.content_style||"")+'</p></div>'+
   '<div class="rl-rep-card"><h4>Hook (First 3s) &amp; Pacing</h4><p><b>Hook:</b> '+escR(rep.hook_first_3s||"")+'</p><p><b>Pacing:</b> '+escR(rep.pacing_and_length||"")+'</p></div>'+
   '<div class="rl-rep-card"><h4>Format</h4><p><b>Aspect:</b> '+escR(fmt.aspect_ratio||"")+'</p><p><b>Captions:</b> '+escR(fmt.captions_style||"")+'</p><p><b>Audio:</b> '+escR(fmt.music_or_sound||"")+'</p><p><b>Overlays:</b> '+escR(fmt.text_overlays||"")+'</p><p><b>Editing:</b> '+escR(fmt.editing_style||"")+'</p></div>'+
   '<div class="rl-rep-card"><h4>Caption Style</h4><p>'+escR(rep.caption_style||"")+'</p><h4 style="margin-top:6px">Hashtags</h4><div class="rl-chips">'+tags+'</div><h4 style="margin-top:6px">Keywords</h4><div class="rl-chips">'+kws+'</div></div>'+
   '<div class="rl-rep-card" style="grid-column:1/-1"><h4>Similar Video Profile (used in Find Similar)</h4><p><b>Style:</b> '+escR(prof.style||"")+' · <b>Length:</b> '+escR(prof.min_seconds||15)+'–'+escR(prof.max_seconds||55)+'s · <b>Topics:</b> '+escR((prof.topics||[]).join(", "))+'</p><div class="rl-chips">'+pkws+'</div></div>'+
  '</div>';
 if(rep.audience)renderAudienceBox(rep.audience);
}

function renderAnalysisHistory(){
 const box=R$("#rl-an-history");if(!box)return;
 const reps=rlState.analyses||[];
 box.replaceChildren();
 if(!reps.length){box.innerHTML='<div class="rl-empty">No saved reports yet.</div>';return}
 reps.forEach(r=>{
  const card=document.createElement("div");
  card.className="rl-set-card"+(r.id===rlActiveReportId?" active":"");
  const info=document.createElement("div");info.className="rl-set-info";
  const b=document.createElement("b");b.textContent=(r.set_name||"Reference Set")+" — "+(r.topic||"");
  const sp=document.createElement("span");sp.textContent=(r.created_at||"")+" · "+r.sample_count+" reels · "+(r.ai_used?"AI":"Baseline");
  info.append(b,sp);
  const btn=document.createElement("button");btn.type="button";btn.className="cbtn sec";btn.style.padding="5px 10px";btn.style.fontSize="12px";btn.textContent="View";
  btn.addEventListener("click",()=>{renderReport(r);renderAnalysisHistory()});
  card.append(info,btn);
  box.append(card);
 });
}

async function runAnalysis(setId){
 const sid=setId||(R$("#rl-an-set")?R$("#rl-an-set").value:"");
 if(!sid){rAnMsg("Save or select a Sample Reference Set first.","bad");return}
 const tz=(R$("#rl-tz")?R$("#rl-tz").value.trim():"")||"Asia/Kolkata";
 const btn=R$("#rl-run-an-btn");if(btn)btn.disabled=true;
 rAnMsg("Analyzing sample reels and reading account insights…","");
 try{
  const d=await rPost("/api/reels/analyze",{set_id:sid,timezone:tz});
  rlState.analyses=d.analyses||[];
  rlState.audience=d.audience||rlState.audience;
  renderReport(d.report);
  renderAudienceBox(d.audience);
  renderAnalysisHistory();
  rAnMsg("Analysis report saved to data/reels/analyses.json.","ok");
 }catch(err){rAnMsg(err.message,"bad")}finally{if(btn)btn.disabled=false}
}

async function refreshAudience(){
 const tz=(R$("#rl-tz")?R$("#rl-tz").value.trim():"")||"Asia/Kolkata";
 const btn=R$("#rl-aud-btn");if(btn)btn.disabled=true;
 rAnMsg("Refreshing Instagram & YouTube audience insights…","");
 try{
  const d=await rPost("/api/reels/audience",{timezone:tz});
  rlState.audience=d.audience||{};
  renderAudienceBox(d.audience);
  rAnMsg("Audience insights updated ("+tz+").","ok");
 }catch(err){rAnMsg(err.message,"bad")}finally{if(btn)btn.disabled=false}
}

function rFsMsg(t,k){const e=R$("#rl-fs-msg");if(e){e.textContent=t||"";e.className="cmsg "+(k||"")}}

function renderCreators(){
 const box=R$("#rl-creators");if(!box)return;
 const rows=rlState.approved_creators||[];
 box.replaceChildren();
 if(!rows.length){box.innerHTML='<div class="rl-empty">No approved creators added yet.</div>';return}
 rows.forEach(c=>{
  const card=document.createElement("div");card.className="rl-set-card";
  const info=document.createElement("div");info.className="rl-set-info";
  const b=document.createElement("b");b.textContent=c.handle+" ("+c.platform+")";
  const sp=document.createElement("span");sp.textContent=(c.channel_id?c.channel_id+" · ":"")+(c.permission_note||"Approved");
  info.append(b,sp);
  const btn=document.createElement("button");btn.type="button";btn.className="cbtn dng";btn.style.padding="5px 10px";btn.style.fontSize="12px";btn.textContent="Remove";
  btn.addEventListener("click",async()=>{
   try{const d=await rPost("/api/reels/creators/"+encodeURIComponent(c.id)+"/delete",{});rlState.approved_creators=d.approved_creators||[];renderCreators()}catch(err){rFsMsg(err.message,"bad")}
  });
  card.append(info,btn);box.append(card);
 });
}

function renderMatches(){
 const box=R$("#rl-matches"),cnt=R$("#rl-m-cnt"),dl=R$("#rl-dl-btn");if(!box)return;
 const rows=rlState.matches||[];
 if(cnt)cnt.textContent=rows.length?"("+rows.length+")":"";
 if(dl){dl.disabled=rlSelMatches.size===0;dl.textContent="Download & prepare selected ("+rlSelMatches.size+")"}
 box.replaceChildren();
 if(!rows.length){box.innerHTML='<div class="rl-empty" style="grid-column:1/-1">Click <b>Find similar</b> or add a licensed/owned video below.</div>';return}
 rows.forEach(m=>{
  const card=document.createElement("div");card.className="rl-mcard"+(rlSelMatches.has(m.id)?" sel":"");
  const th=document.createElement("div");th.className="th";
  if(m.thumbnail){const img=document.createElement("img");img.src=m.thumbnail;img.alt="";img.loading="lazy";th.append(img)}else{th.textContent="Video"}
  const sc=document.createElement("span");sc.className="sc";sc.textContent=(m.match_score||0)+"% match";th.append(sc);
  const bd=document.createElement("div");bd.className="bd";
  const b=document.createElement("b");b.textContent=m.title||"Untitled";
  const cr=document.createElement("div");cr.className="help";cr.textContent=(m.creator||"Unknown")+" · "+(m.duration_seconds?m.duration_seconds+"s":"length n/a");
  const lic=document.createElement("span");lic.className="badge "+(m.license==="owned"?"ok":"warn");lic.textContent=m.license_label||m.license;lic.style.alignSelf="flex-start";
  bd.append(b,cr,lic);
  const ft=document.createElement("div");ft.className="ft";
  const lbl=document.createElement("label");lbl.className="chk";lbl.style.fontSize="12px";
  const cb=document.createElement("input");cb.type="checkbox";cb.checked=rlSelMatches.has(m.id);
  cb.addEventListener("change",()=>{if(cb.checked)rlSelMatches.add(m.id);else rlSelMatches.delete(m.id);renderMatches()});
  lbl.append(cb,document.createTextNode("Select"));
  const a=document.createElement("a");a.href=m.url;a.target="_blank";a.rel="noopener noreferrer";a.textContent="Open ↗";a.style.fontSize="12px";a.style.color="var(--acc-text)";
  ft.append(lbl,a);
  card.append(th,bd,ft);box.append(card);
 });
}

async function runFindSimilar(){
 const btn=R$("#rl-fs-btn");if(btn)btn.disabled=true;
 rFsMsg("Searching legal sources (own channel, approved creators, Creative Commons)…","");
 try{
  const d=await rPost("/api/reels/find-similar",{analysis_id:rlActiveReportId||"",query:R$("#rl-fs-query").value.trim()});
  rlState.matches=d.matches||[];rlSelMatches.clear();renderMatches();
  rFsMsg(d.message||"Done.",d.needs_setup?"warn":"ok");
 }catch(err){rFsMsg(err.message,"bad")}finally{if(btn)btn.disabled=false}
}

async function runDownloadSelected(){
 if(!rlSelMatches.size)return;
 const btn=R$("#rl-dl-btn");if(btn)btn.disabled=true;
 rFsMsg("Downloading "+rlSelMatches.size+" selected video(s) and applying Look/Watermark/Sound pipeline…","");
 try{
  const d=await rPost("/api/reels/download",{match_ids:[...rlSelMatches]});
  rlState.items=d.items||rlState.items;
  rlSelMatches.clear();renderMatches();
  const note="Prepared "+(d.created||[]).length+" video(s) for Review Queue."+(d.errors&&d.errors.length?" Errors: "+d.errors.join("; "):"");
  rFsMsg(note,d.errors&&d.errors.length?"warn":"ok");
 }catch(err){rFsMsg(err.message,"bad")}finally{if(btn)btn.disabled=false}
}

function rRvMsg(t,k){const e=R$("#rl-rv-msg");if(e){e.textContent=t||"";e.className="cmsg "+(k||"")}}
function rScMsg(t,k){const e=R$("#rl-sc-msg");if(e){e.textContent=t||"";e.className="cmsg "+(k||"")}}

function renderReviewQueue(){
 const box=R$("#rl-review-list");if(!box)return;
 const items=rlState.items||[];
 box.replaceChildren();
 if(!items.length){
  box.innerHTML='<div class="rl-empty">No videos waiting for review yet. Download selected matches from <b>3. Find Similar</b>.</div>';
  return;
 }
 items.forEach(it=>{
  const c=it.copy||{};
  const card=document.createElement("div");card.className="rl-rcard";
  const vid=document.createElement("video");vid.controls=true;vid.preload="metadata";
  if(it.prepared_file||it.source_file)vid.src="/api/reels/items/"+encodeURIComponent(it.id)+"/media";
  card.append(vid);

  const b=document.createElement("div");b.className="rl-rbody";
  const top=document.createElement("div");top.style.cssText="display:flex;gap:8px;align-items:center;flex-wrap:wrap;justify-content:space-between";
  const stCls=it.review_status==="approved"?"ok":(it.review_status==="rejected"?"bad":"warn");
  top.innerHTML='<b>'+escR(it.title||"Untitled")+'</b><span class="badge '+stCls+'">'+escR(it.review_status||"review_pending")+'</span>';
  b.append(top);
  const meta=document.createElement("div");meta.className="help";
  meta.textContent=(it.creator||"")+" · "+(it.license_label||it.license||"")+" · "+(it.pipeline_note||it.pipeline_status||"");
  b.append(meta);

  const fTitle=document.createElement("input");fTitle.type="text";fTitle.className="cp-in";fTitle.placeholder="YouTube Shorts title";fTitle.value=c.yt_title||it.title||"";
  const fCap=document.createElement("textarea");fCap.placeholder="Caption (hook, CTA, credit line, hashtags)";fCap.value=c.caption||"";
  const fTags=document.createElement("input");fTags.type="text";fTags.className="cp-in";fTags.placeholder="#hashtags separated by space";fTags.value=(c.hashtags||[]).join(" ");
  const fOpt=document.createElement("div");fOpt.style.cssText="display:flex;gap:12px;flex-wrap:wrap;font-size:12px;align-items:center";
  const lFb=document.createElement("label");lFb.className="chk";const cbFb=document.createElement("input");cbFb.type="checkbox";cbFb.checked=!!c.share_to_facebook;lFb.append(cbFb,document.createTextNode("Share to Facebook"));
  const lCm=document.createElement("label");lCm.className="chk";const cbCm=document.createElement("input");cbCm.type="checkbox";cbCm.checked=c.comments_enabled!==false;lCm.append(cbCm,document.createTextNode("Comments on"));
  const lKids=document.createElement("label");lKids.className="chk";const cbKids=document.createElement("input");cbKids.type="checkbox";cbKids.checked=!!c.yt_made_for_kids;lKids.append(cbKids,document.createTextNode("Made for kids"));
  const selVis=document.createElement("select");selVis.className="cp-in";selVis.style.width="auto";
  ["public","unlisted","private"].forEach(v=>{const o=document.createElement("option");o.value=v;o.textContent=v;selVis.append(o)});
  selVis.value=c.yt_visibility||"public";
  fOpt.append(lFb,lCm,lKids,selVis);
  b.append(fTitle,fCap,fTags,fOpt);

  const acts=document.createElement("div");acts.className="csave";
  const mkBtn=(txt,cls,fn)=>{const bt=document.createElement("button");bt.type="button";bt.className="cbtn "+cls;bt.style.padding="6px 11px";bt.style.fontSize="12px";bt.textContent=txt;bt.addEventListener("click",fn);return bt};
  acts.append(
   mkBtn("Auto-write copy","sec",async()=>{try{const d=await rPost("/api/reels/items/"+encodeURIComponent(it.id)+"/generate-copy",{});rlState.items=d.items||[];renderReviewQueue();rRvMsg("Generated copy for \""+(it.title||it.id)+"\".","ok")}catch(e){rRvMsg(e.message,"bad")}}),
   mkBtn("Save edits","sec",async()=>{try{const d=await rPost("/api/reels/items/"+encodeURIComponent(it.id)+"/copy",{yt_title:fTitle.value,caption:fCap.value,description:fCap.value,hashtags:fTags.value,share_to_facebook:cbFb.checked,comments_enabled:cbCm.checked,yt_made_for_kids:cbKids.checked,yt_visibility:selVis.value});rlState.items=d.items||[];renderReviewQueue();rRvMsg("Saved edits.","ok")}catch(e){rRvMsg(e.message,"bad")}}),
   mkBtn("Approve","",async()=>{try{const d=await rPost("/api/reels/items/"+encodeURIComponent(it.id)+"/review",{status:"approved"});rlState.items=d.items||[];renderReviewQueue();renderSchedule();rRvMsg("Approved! Ready to schedule in tab 5.","ok")}catch(e){rRvMsg(e.message,"bad")}}),
   mkBtn("Reject","dng",async()=>{try{const d=await rPost("/api/reels/items/"+encodeURIComponent(it.id)+"/review",{status:"rejected"});rlState.items=d.items||[];renderReviewQueue();renderSchedule();rRvMsg("Rejected.","warn")}catch(e){rRvMsg(e.message,"bad")}})
  );
  b.append(acts);card.append(b);box.append(card);
 });
}

function renderSchedule(){
 const sc=rlState.schedule||{posts:[],settings:{}};
 const st=sc.settings||{};
 if(R$("#rl-sc-maxday"))R$("#rl-sc-maxday").value=st.max_per_day??3;
 if(R$("#rl-sc-gap"))R$("#rl-sc-gap").value=st.min_gap_minutes??180;
 if(R$("#rl-sc-tz"))R$("#rl-sc-tz").value=st.timezone||"Asia/Kolkata";
 if(R$("#rl-sc-sug"))R$("#rl-sc-sug").textContent=sc.suggested_slot||"—";

 const sel=R$("#rl-sc-item");
 if(sel){
  sel.replaceChildren();
  const approved=(rlState.items||[]).filter(i=>i.review_status==="approved");
  if(!approved.length){const o=document.createElement("option");o.value="";o.textContent="No approved videos yet";sel.append(o)}
  else approved.forEach(i=>{const o=document.createElement("option");o.value=i.id;o.textContent=(i.copy&&i.copy.yt_title)||i.title||i.id;sel.append(o)});
 }

 const box=R$("#rl-sc-list");if(!box)return;
 const posts=sc.posts||[];
 box.replaceChildren();
 if(!posts.length){box.innerHTML='<div class="rl-empty">No posts scheduled yet.</div>';return}
 posts.forEach(p=>{
  const card=document.createElement("div");card.className="rl-set-card";
  const info=document.createElement("div");info.className="rl-set-info";
  const stCls=p.status==="posted"?"ok":(p.status==="failed"?"bad":"warn");
  const b=document.createElement("div");b.innerHTML='<b>'+escR(p.title||p.item_id)+'</b> &nbsp;<span class="badge '+stCls+'">'+escR(p.status)+'</span>';
  const sp=document.createElement("span");sp.textContent=(p.scheduled_for||"")+" · "+(p.platforms||[]).join(", ")+(p.last_error?" · Error: "+p.last_error:"");
  info.append(b,sp);
  const acts=document.createElement("div");acts.className="rl-set-actions";
  const mkB=(t,cls,fn)=>{const bt=document.createElement("button");bt.type="button";bt.className="cbtn "+cls;bt.style.padding="5px 10px";bt.style.fontSize="12px";bt.textContent=t;bt.addEventListener("click",fn);return bt};
  if(p.status!=="posted"){
   acts.append(mkB("Post now","",async()=>{try{const d=await rPost("/api/reels/schedule/"+encodeURIComponent(p.id)+"/post-now",{});rlState.schedule=d.schedule||sc;renderSchedule();rScMsg("Status: "+d.post.status+(d.post.last_error?" — "+d.post.last_error:""),d.post.status==="posted"?"ok":"bad")}catch(e){rScMsg(e.message,"bad")}}));
  }
  acts.append(mkB("Cancel","dng",async()=>{try{const d=await rPost("/api/reels/schedule/"+encodeURIComponent(p.id)+"/cancel",{});rlState.schedule=d.schedule||sc;renderSchedule();rScMsg("Canceled scheduled post.","ok")}catch(e){rScMsg(e.message,"bad")}}));
  card.append(info,acts);box.append(card);
 });
}

function rPfMsg(t,k){const e=R$("#rl-pf-msg");if(e){e.textContent=t||"";e.className="cmsg "+(k||"")}}

function renderPerformance(){
 const pf=rlState.performance||{};
 const upd=R$("#rl-pf-updated");if(upd)upd.textContent=pf.last_updated?"Last updated: "+pf.last_updated:"Not refreshed yet";
 const tot=pf.totals||{};
 const tbox=R$("#rl-pf-totals");
 if(tbox){
  tbox.innerHTML=[
   ["Posts",tot.posts||0],["Views",tot.views||0],["Likes",tot.likes||0],
   ["Comments",tot.comments||0],["Shares",tot.shares||0],["Saves",tot.saves||0]
  ].map(([k,v])=>'<div class="rl-rep-card"><h4>'+k+'</h4><p style="font-size:20px;font-weight:700">'+Number(v).toLocaleString()+'</p></div>').join("");
 }
 const bw=R$("#rl-pf-bw");
 if(bw){
  const bp=pf.best_post,wp=pf.worst_post,sl=pf.best_times_actual||[];
  bw.innerHTML=
   '<div class="rl-rep-card"><h4>Best Performer</h4><p>'+(bp?'<b>'+escR(bp.title)+'</b><br>'+Number(bp.views||0).toLocaleString()+' views · '+Number(bp.likes||0).toLocaleString()+' likes':'No posts tracked yet.')+'</p></div>'+
   '<div class="rl-rep-card"><h4>Worst Performer</h4><p>'+(wp?'<b>'+escR(wp.title)+'</b><br>'+Number(wp.views||0).toLocaleString()+' views · '+Number(wp.likes||0).toLocaleString()+' likes':'Need at least 2 posts to compare.')+'</p></div>'+
   '<div class="rl-rep-card"><h4>Best Times (Actual Results)</h4>'+(sl.length?sl.map((s,i)=>'<div class="rl-slot"><span>#'+(i+1)+' <b>'+escR(s.time_label)+'</b></span><span class="help">'+escR(s.sample_count)+' post(s)</span></div>').join(""):'<p class="help">Refresh metrics to compute actual peak slots.</p>')+'</div>';
 }
 const tb=R$("#rl-pf-body");
 if(tb){
  const rows=pf.posts||[];
  tb.innerHTML=rows.length?rows.map(p=>'<tr><td><span class="plat '+escR(p.platform)+'">'+escR(p.platform)+'</span></td><td>'+escR(p.title)+'</td><td class="num">'+Number(p.views||0).toLocaleString()+'</td><td class="num">'+Number(p.likes||0).toLocaleString()+'</td><td class="num">'+Number(p.comments||0).toLocaleString()+'</td><td class="num">'+Number(p.shares||0).toLocaleString()+'</td><td class="num">'+Number(p.saves||0).toLocaleString()+'</td></tr>').join(""):'<tr><td colspan="7" class="help">No metrics loaded yet. Click Refresh metrics.</td></tr>';
 }
 renderComments();
}

function renderComments(){
 const box=R$("#rl-cm-list");if(!box)return;
 const f=R$("#rl-cm-filter")?R$("#rl-cm-filter").value:"";
 const rows=((rlState.performance||{}).comments||[]).filter(c=>!f||c.platform===f);
 box.replaceChildren();
 if(!rows.length){box.innerHTML='<div class="rl-empty">No comments loaded yet for this filter.</div>';return}
 rows.forEach(c=>{
  const card=document.createElement("div");card.className="rl-set-card";card.style.flexDirection="column";card.style.alignItems="stretch";
  const top=document.createElement("div");top.innerHTML='<span class="plat '+escR(c.platform)+'">'+escR(c.platform)+'</span> &nbsp;<b>'+escR(c.author)+'</b> <span class="help">on '+escR(c.video_title)+'</span>'+(c.replied?' &nbsp;<span class="badge ok">Replied</span>':'');
  const txt=document.createElement("div");txt.style.fontSize="13px";txt.textContent=c.text;
  const repIn=document.createElement("input");repIn.type="text";repIn.className="cp-in";repIn.placeholder="Write or AI-draft a reply (sent only when you click Send)…";repIn.value=c.reply_text||c.suggested_reply||"";
  const acts=document.createElement("div");acts.className="csave";
  const sBtn=document.createElement("button");sBtn.type="button";sBtn.className="cbtn sec";sBtn.style.padding="5px 10px";sBtn.style.fontSize="12px";sBtn.textContent="AI suggest reply";
  sBtn.addEventListener("click",async()=>{try{const d=await rPost("/api/reels/comments/"+encodeURIComponent(c.id)+"/suggest",{});rlState.performance=d.performance;renderComments();rPfMsg("Drafted reply — review before sending.","ok")}catch(e){rPfMsg(e.message,"bad")}});
  const sendB=document.createElement("button");sendB.type="button";sendB.className="cbtn";sendB.style.padding="5px 10px";sendB.style.fontSize="12px";sendB.textContent="Approve & Send reply";sendB.disabled=!!c.replied;
  sendB.addEventListener("click",async()=>{try{const d=await rPost("/api/reels/comments/"+encodeURIComponent(c.id)+"/reply",{reply_text:repIn.value});rlState.performance=d.performance;renderComments();rPfMsg("Reply sent!","ok")}catch(e){rPfMsg(e.message,"bad")}});
  acts.append(sBtn,sendB);
  card.append(top,txt,repIn,acts);box.append(card);
 });
}

async function loadReels(){
 try{
  const d=await rFetch("/api/reels");
  rlState=d;rlLoaded=true;
  renderAcctBar();renderNichesSel();renderSets();renderAnalysisSelectors();renderAudienceBox(d.audience);
  renderAnalysisHistory();renderCreators();renderMatches();renderReviewQueue();renderSchedule();renderPerformance();
  if((d.analyses||[]).length)renderReport(d.analyses[0]);
  if(!rlRows.length){rlRows=[emptyRow(),emptyRow()];renderRows()}
  loadIgStatus();
  loadIgHashtagQuota();
  populateIgdSamples();
 }catch(err){rMsg(err.message,"bad")}
}

// Wire events
R$$(".rl-tab").forEach(b=>b.addEventListener("click",()=>selectRlTab(b.dataset.rltab)));
const addBtn=R$("#rl-add-row");if(addBtn)addBtn.addEventListener("click",()=>{
 if(rlRows.length>=MAX_LINKS)return;
 rlRows.push(emptyRow());renderRows();
});
const newBtn=R$("#rl-new-set");if(newBtn)newBtn.addEventListener("click",clearForm);
const saveBtn=R$("#rl-save-btn");if(saveBtn)saveBtn.addEventListener("click",saveCurrentSet);
const analyzeBtn=R$("#rl-analyze-btn");if(analyzeBtn)analyzeBtn.addEventListener("click",async()=>{
 const saved=await saveCurrentSet();
 if(!saved)return;
 renderAnalysisSelectors();
 if(R$("#rl-an-set"))R$("#rl-an-set").value=saved.id;
 selectRlTab("analysis");
 await runAnalysis(saved.id);
});
const runAnBtn=R$("#rl-run-an-btn");if(runAnBtn)runAnBtn.addEventListener("click",()=>runAnalysis());
const audBtn=R$("#rl-aud-btn");if(audBtn)audBtn.addEventListener("click",refreshAudience);
const fsBtn=R$("#rl-fs-btn");if(fsBtn)fsBtn.addEventListener("click",runFindSimilar);
const dlBtn=R$("#rl-dl-btn");if(dlBtn)dlBtn.addEventListener("click",runDownloadSelected);
const manAddBtn=R$("#rl-man-add");if(manAddBtn)manAddBtn.addEventListener("click",async()=>{
 try{
  const d=await rPost("/api/reels/matches/manual",{
   url:R$("#rl-man-url").value.trim(),title:R$("#rl-man-title").value.trim(),
   creator:R$("#rl-man-creator").value.trim(),license:R$("#rl-man-lic").value,
   permission_note:R$("#rl-man-note").value.trim(),analysis_id:rlActiveReportId||""
  });
  rlState.matches=d.matches||[];renderMatches();
  R$("#rl-man-url").value="";R$("#rl-man-title").value="";R$("#rl-man-creator").value="";R$("#rl-man-note").value="";
  rFsMsg("Added manual video to matches.","ok");
 }catch(err){rFsMsg(err.message,"bad")}
});
const crAddBtn=R$("#rl-cr-add");if(crAddBtn)crAddBtn.addEventListener("click",async()=>{
 try{
  const d=await rPost("/api/reels/creators",{
   handle:R$("#rl-cr-handle").value.trim(),platform:R$("#rl-cr-plat").value,
   channel_id:R$("#rl-cr-chid").value.trim(),permission_note:R$("#rl-cr-note").value.trim()
  });
  rlState.approved_creators=d.approved_creators||[];renderCreators();
  R$("#rl-cr-handle").value="";R$("#rl-cr-chid").value="";R$("#rl-cr-note").value="";
  rFsMsg("Added approved creator.","ok");
 }catch(err){rFsMsg(err.message,"bad")}
});
const scSaveBtn=R$("#rl-sc-save");if(scSaveBtn)scSaveBtn.addEventListener("click",async()=>{
 try{
  const d=await rPost("/api/reels/schedule/settings",{
   max_per_day:Number(R$("#rl-sc-maxday").value||3),
   min_gap_minutes:Number(R$("#rl-sc-gap").value||180),
   timezone:R$("#rl-sc-tz").value.trim()||"Asia/Kolkata"
  });
  rlState.schedule=d.schedule;renderSchedule();rScMsg("Saved spacing rules.","ok");
 }catch(e){rScMsg(e.message,"bad")}
});
const scAddBtn=R$("#rl-sc-add");if(scAddBtn)scAddBtn.addEventListener("click",async()=>{
 const iid=R$("#rl-sc-item").value;
 if(!iid){rScMsg("Approve a video in Review Queue first.","bad");return}
 try{
  const d=await rPost("/api/reels/schedule",{item_id:iid,scheduled_for:R$("#rl-sc-when").value||""});
  rlState.schedule=d.schedule;renderSchedule();rScMsg("Scheduled for "+d.post.scheduled_for+".","ok");
 }catch(e){rScMsg(e.message,"bad")}
});
const pfBtn=R$("#rl-pf-refresh");if(pfBtn)pfBtn.addEventListener("click",async()=>{
 pfBtn.disabled=true;rPfMsg("Refreshing Instagram & YouTube metrics…","");
 try{
  const tz=(R$("#rl-tz")?R$("#rl-tz").value.trim():"")||"Asia/Kolkata";
  const d=await rPost("/api/reels/performance/refresh",{timezone:tz});
  rlState.performance=d.performance;renderPerformance();
  const n=(d.performance.notes||[]).join(" | ");
  rPfMsg(n||"Metrics refreshed.","ok");
 }catch(e){rPfMsg(e.message,"bad")}finally{pfBtn.disabled=false}
});
const cmF=R$("#rl-cm-filter");if(cmF)cmF.addEventListener("change",renderComments);

// Lazy-load when Reels tab is opened via hash or sidebar click
const navLink=document.querySelector('#cp-nav a[data-sec="reels"]');
if(navLink)navLink.addEventListener("click",()=>{if(!rlLoaded)loadReels()});
window.addEventListener("hashchange",()=>{if(location.hash==="#settings/reels")loadReels()});
if(location.hash==="#settings/reels")setTimeout(()=>loadReels(),50);

// ---------- Step 4 & 5: Official Instagram Discovery & Trend View UI
let rlIgdRows=[], rlIgdOffset=0, rlIgdHasMore=false, rlBriefsCache=[];
function _writeIgdSampleOpts(sel){
 const prev=sel.value;
 const opts=['<option value="">Pick a saved sample set, analysis, or brief…</option>'];
 for(const s of (rlState.sets||[])){
  opts.push(`<option value="set:${rEsc(s.id)}">Sample set: ${rEsc(s.name||s.id)} (${(s.links||[]).length} reels)</option>`);
 }
 for(const a of (rlState.analyses||[])){
  opts.push(`<option value="ana:${rEsc(a.id)}">Analysis: ${rEsc(a.set_name||a.id)}</option>`);
 }
 for(const b of (rlBriefsCache||[])){
  opts.push(`<option value="brf:${rEsc(b.id)}">Brief: ${rEsc(b.topic||b.file_name||b.id)}</option>`);
 }
 sel.innerHTML=opts.join("");
 if(prev&&[...sel.options].some(o=>o.value===prev))sel.value=prev;
}
function populateIgdSamples(){
 const sel=R$("#rl-igd-sample");if(!sel)return;
 // Immediately populate sets & analyses without waiting on network
 _writeIgdSampleOpts(sel);
 // Then append briefs asynchronously
 rFetch("/api/reels/briefs").then(bd=>{
  if(Array.isArray(bd.briefs)){rlBriefsCache=bd.briefs;_writeIgdSampleOpts(sel)}
 }).catch(()=>{});
}
function applyIgdSample(){
 const sel=R$("#rl-igd-sample"), msgEl=R$("#rl-igd-msg");
 const v=sel?.value||"";
 if(!v){if(msgEl){msgEl.textContent="Pick a sample set, analysis, or brief first.";msgEl.className="cmsg bad"}return}
 const [kind,id]=v.split(":",2);
 let handles=[], tags=[], kws=[];
 if(kind==="set"){
  const s=(rlState.sets||[]).find(x=>x.id===id);if(!s)return;
  const hSet=new Set(), tSet=new Set(), wSet=new Set();
  for(const l of (s.links||[])){
   if(l.creator)hSet.add(String(l.creator).replace(/^@/,"").trim());
   const blob=(String(l.title||"")+" "+String(l.caption||""));
   for(const m of blob.matchAll(/#([A-Za-z0-9_]{2,35})/g))tSet.add("#"+m[1]);
   for(const m of blob.toLowerCase().matchAll(/[a-z]{4,20}/g)){
    if(!["this","that","with","from","your","have","what","when","just","will","reel","reels","https","instagram"].includes(m[0]))wSet.add(m[0]);
   }
  }
  handles=[...hSet].slice(0,10);tags=[...tSet].slice(0,8);kws=[...wSet].slice(0,8);
 }else if(kind==="ana"){
  const a=(rlState.analyses||[]).find(x=>x.id===id);if(!a)return;
  tags=(a.hashtags||[]).slice(0,8);
  kws=((a.similar_video_profile||{}).keywords||a.keywords||[]).slice(0,8);
  const srcSet=(rlState.sets||[]).find(x=>x.id===a.set_id);
  if(srcSet)handles=[...new Set((srcSet.links||[]).map(l=>String(l.creator||"").replace(/^@/,"").trim()).filter(Boolean))].slice(0,10);
 }else if(kind==="brf"){
  const b=rlBriefsCache.find(x=>x.id===id);if(!b)return;
  tags=(b.search_hashtags||b.hashtags||[]).slice(0,8);
  kws=(b.search_keywords||[]).slice(0,8);
  if(b.creator)handles=[String(b.creator).replace(/^@/,"").trim()];
 }
 if(handles.length&&R$("#rl-igd-handles"))R$("#rl-igd-handles").value=handles.join(", ");
 if(tags.length&&R$("#rl-igd-tags"))R$("#rl-igd-tags").value=tags.join(", ");
 if(kws.length&&R$("#rl-igd-kws"))R$("#rl-igd-kws").value=kws.join(", ");
 if(kws.length&&R$("#rl-fs-query"))R$("#rl-fs-query").value=kws.slice(0,4).join(" ");
 if(msgEl){msgEl.textContent=`Loaded from sample (${handles.length} creator(s), ${tags.length} hashtag(s), ${kws.length} keyword(s)). Click Find similar!`;msgEl.className="cmsg ok"}
}
R$("#rl-igd-apply")?.addEventListener("click",applyIgdSample);
R$("#rl-igd-sample")?.addEventListener("change",()=>{if(R$("#rl-igd-sample").value)applyIgdSample()});

// 4-Method Find Similar switcher
const FS_NOTES={
 sample:"Method 1 — From Sample: pick a saved sample set, analysis, or brief to auto-fill creators, hashtags & keywords.",
 analytics:"Method 2 — From Account Analytics: pulls viral videos & winning patterns from your Analytics tab to find suitable high-engagement matches.",
 custom:"Method 3 — Hashtag / Hook / Subject: enter your own hashtags, hook line, subject, and keywords to discover matching videos.",
 trending:"Method 4 — Trending Videos: ranks current top-performing videos by views/day and engagement rate from your connected accounts & Trends.",
};
function setFsMode(mode){
 R$$("#rl-fs-modes [data-fsmode]").forEach(b=>b.classList.toggle("on",b.dataset.fsmode===mode));
 const note=R$("#rl-mode-note");if(note)note.textContent=FS_NOTES[mode]||"";
 const sRow=R$("#rl-sample-row");if(sRow)sRow.style.display=mode==="sample"?"flex":"none";
 const aBox=R$("#rl-mode-analytics-box");if(aBox)aBox.style.display=mode==="analytics"?"flex":"none";
 const tBox=R$("#rl-mode-trending-box");if(tBox)tBox.style.display=mode==="trending"?"flex":"none";
 if(mode==="analytics")loadFromAnalytics();
 if(mode==="trending")loadTrendingMode();
}
async function loadFromAnalytics(){
 const sum=R$("#rl-mode-an-sum"), msgEl=R$("#rl-igd-msg");
 if(sum)sum.textContent="Loading Analytics viral videos…";
 try{
  const d=await rFetch("/api/analytics?account=all");
  const viral=d.viral_videos||[];
  const handles=[...new Set((d.accounts||[]).filter(a=>a.platform==="instagram"&&a.handle).map(a=>String(a.handle).replace(/^@/,"")))];
  const kwSet=new Set(), tagSet=new Set();
  for(const v of viral){
   const blob=String(v.title||"");
   for(const m of blob.matchAll(/#([A-Za-z0-9_]{2,35})/g))tagSet.add("#"+m[1]);
   for(const m of blob.toLowerCase().matchAll(/[a-z]{4,20}/g)){
    if(!["this","that","with","from","your","have","what","when","just","will","live","stream","shorts","reel","reels"].includes(m[0]))kwSet.add(m[0]);
   }
  }
  const kws=[...kwSet].slice(0,10), tags=[...tagSet].slice(0,8);
  if(handles.length&&R$("#rl-igd-handles"))R$("#rl-igd-handles").value=handles.join(", ");
  if(tags.length&&R$("#rl-igd-tags"))R$("#rl-igd-tags").value=tags.join(", ");
  if(kws.length&&R$("#rl-igd-kws"))R$("#rl-igd-kws").value=kws.join(", ");
  if(kws.length&&R$("#rl-fs-query"))R$("#rl-fs-query").value=kws.slice(0,4).join(" ");
  if(sum)sum.textContent=`Loaded ${viral.length} viral video pattern(s) (${handles.length} IG handle(s), ${kws.length} keyword(s)).`;
  if(msgEl){msgEl.textContent="Ready — click Find similar (IG API) or Find similar below!";msgEl.className="cmsg ok"}
 }catch(e){if(sum)sum.textContent="Analytics error: "+e.message}
}
async function loadTrendingMode(){
 const sum=R$("#rl-mode-tr-sum"), sortEl=R$("#rl-igd-sort");
 if(sum)sum.textContent="Loading trending videos by engagement & views/day…";
 try{
  const d=await rFetch("/api/analytics?account=all");
  const rows=(d.videos||[]).map(v=>({
   id:"tr-"+v.id,
   creator_handle:v.account_name||v.platform,
   permalink:v.url||"",
   timestamp:v.published_at||"",
   hook:v.title||"",
   caption:v.title||"",
   hashtags:[],
   views:v.views??null,
   likes:v.likes??null,
   comments:v.comments??null,
   views_per_day:(()=>{if(v.views==null)return null;const dt=v.published_at?new Date(v.published_at):null;const days=dt&&!isNaN(dt)?Math.max(0.25,(Date.now()-dt.getTime())/86400000):null;return days?Math.round((Number(v.views)/days)*10)/10:null})(),
   engagement_rate:v.engagement_rate??null,
   vs_creator_median:v.median_ratio??null,
   length_s:v.duration_s??null,
   audio:null,
   match_score:Math.min(100,Math.round(Number(v.median_ratio||1)*30+Number(v.engagement_rate||0)*4)),
   match_reasons:v.reasons||["Ranked from current account performance"],
  }));
  rlIgdRows=rows;rlIgdHasMore=false;
  if(sortEl)sortEl.value="er";
  renderIgdTable();
  if(sum)sum.textContent=`Showing ${rows.length} ranked video(s) sorted by engagement.`;
 }catch(e){if(sum)sum.textContent="Error: "+e.message}
}
R$$("#rl-fs-modes [data-fsmode]").forEach(b=>b.addEventListener("click",()=>setFsMode(b.dataset.fsmode)));
R$("#rl-mode-an-load")?.addEventListener("click",loadFromAnalytics);
R$("#rl-mode-tr-load")?.addEventListener("click",loadTrendingMode);
R$("#rl-cb-btn")?.addEventListener("click",async()=>{
 const btn=R$("#rl-cb-btn"), msgEl=R$("#rl-cb-msg");
 const sample_ref=R$("#rl-igd-sample")?.value||"";
 const count=Number(R$("#rl-cb-count")?.value||3);
 btn.disabled=true;
 if(msgEl){msgEl.textContent=`Creating ${count} vertical Reel(s) for approval…`;msgEl.className="cmsg"}
 try{
  const d=await rPost("/api/reels/create-batch",{sample_ref,count});
  rlState.items=d.items||rlState.items;
  renderReviewQueue();
  if(msgEl){msgEl.textContent=d.message||`Created ${d.created_count} video(s). Open Review Queue to approve.`;msgEl.className="cmsg ok"}
 }catch(e){
  if(msgEl){msgEl.textContent=e.message;msgEl.className="cmsg bad"}
 }finally{btn.disabled=false}
});
const naVal=v=>(v===null||v===undefined||v==="")?'<span class="help" style="margin:0">Not available</span>':rEsc(typeof v==="number"?v.toLocaleString():v);
async function loadIgHashtagQuota(){
 const el=R$("#rl-ig-htq");if(!el)return;
 try{
  const d=await rFetch("/api/reels/hashtag-quota"+(rlActiveIgId?"?account="+encodeURIComponent(rlActiveIgId):""));
  const q=d.quota||{};
  if(q.used_7d!=null)el.textContent=`Hashtag quota: ${q.used_7d}/${q.limit_7d||30} (7d)`;
 }catch(e){}
}
function renderIgdTable(){
 const tb=R$("#rl-igd-body");if(!tb)return;
 const q=(R$("#rl-igd-filter")?.value||"").trim().toLowerCase();
 const sort=R$("#rl-igd-sort")?.value||"score";
 let rows=[...rlIgdRows];
 if(q)rows=rows.filter(r=>(String(r.creator_handle||"")+" "+String(r.caption||"")+" "+(r.hashtags||[]).join(" ")).toLowerCase().includes(q));
 if(sort==="vpd")rows.sort((a,b)=>(b.views_per_day??-1)-(a.views_per_day??-1));
 else if(sort==="er")rows.sort((a,b)=>(b.engagement_rate??-1)-(a.engagement_rate??-1));
 else if(sort==="median")rows.sort((a,b)=>(b.vs_creator_median??-1)-(a.vs_creator_median??-1));
 else if(sort==="likes")rows.sort((a,b)=>(b.likes??-1)-(a.likes??-1));
 else if(sort==="date")rows.sort((a,b)=>String(b.timestamp||"").localeCompare(String(a.timestamp||"")));
 else rows.sort((a,b)=>(b.match_score??0)-(a.match_score??0));
 if(!rows.length){tb.innerHTML='<tr><td colspan="10" class="help" style="padding:10px">No matching results.</td></tr>';return}
 tb.innerHTML=rows.map(r=>{
  const dt=r.timestamp?String(r.timestamp).slice(0,10):"Not available";
  const link=r.permalink?`<a href="${rEsc(r.permalink)}" target="_blank" rel="noopener" style="color:var(--acc-text)">Open ↗</a>`:naVal(null);
  const hook=r.hook?rEsc(r.hook.slice(0,70)):'<span class="help" style="margin:0">Not available</span>';
  const tags=(r.hashtags||[]).slice(0,5).map(t=>`<span class="rl-chip">${rEsc(t)}</span>`).join(" ");
  const why=(r.match_reasons||[]).join(" · ");
  const med=r.vs_creator_median!=null?r.vs_creator_median.toFixed(2)+"×":naVal(null);
  const la=`${r.length_s!=null?r.length_s+"s":"N/A"} / ${r.audio?"Yes":"Not available"}`;
  return `<tr style="border-bottom:1px solid var(--line2)">
   <td style="padding:7px 6px;vertical-align:top"><b>${r.creator_handle?rEsc(r.creator_handle):'Not available'}</b><br>${link}<br><span class="help">${rEsc(dt)}</span></td>
   <td style="padding:7px 6px;vertical-align:top;max-width:260px">${hook}<div style="margin-top:3px;display:flex;flex-wrap:wrap;gap:3px">${tags}</div><div class="help" style="margin-top:3px">${rEsc(why)}</div></td>
   <td style="padding:7px 6px;text-align:right;vertical-align:top">${naVal(r.views)}</td>
   <td style="padding:7px 6px;text-align:right;vertical-align:top">${naVal(r.likes)}</td>
   <td style="padding:7px 6px;text-align:right;vertical-align:top">${naVal(r.comments)}</td>
   <td style="padding:7px 6px;text-align:right;vertical-align:top">${naVal(r.views_per_day)}</td>
   <td style="padding:7px 6px;text-align:right;vertical-align:top">${med}</td>
   <td style="padding:7px 6px;vertical-align:top;white-space:nowrap">${rEsc(la)}</td>
   <td style="padding:7px 6px;text-align:right;vertical-align:top"><b>${rEsc(r.match_score??0)}</b></td>
   <td style="padding:7px 6px;vertical-align:top"><button type="button" class="cbtn" style="padding:3px 8px;font-size:11px" data-igdsave="${rEsc(r.id)}">Save</button></td>
  </tr>`;
 }).join("");
 const more=R$("#rl-igd-more");if(more)more.hidden=!rlIgdHasMore;
}
async function runIgDiscover(append){
 const btn=R$("#rl-igd-btn"), msgEl=R$("#rl-igd-msg");
 const split=s=>String(s||"").split(/[\s,]+/).map(x=>x.trim()).filter(Boolean);
 const handles=split(R$("#rl-igd-handles")?.value);
 const hashtags=split(R$("#rl-igd-tags")?.value);
 const extra=[R$("#rl-igd-hook")?.value||"",R$("#rl-igd-subject")?.value||""].join(" ").split(/[\s,]+/).map(x=>x.trim()).filter(x=>x.length>=3);
 const keywords=[...new Set(split(R$("#rl-igd-kws")?.value).concat(extra))];
 if(!handles.length&&!hashtags.length){if(msgEl){msgEl.textContent="Enter at least one creator handle or hashtag.";msgEl.className="cmsg bad"}return}
 if(!append){rlIgdOffset=0;rlIgdRows=[]}
 if(btn)btn.disabled=true;
 if(msgEl){msgEl.textContent="Searching official Instagram API…";msgEl.className="cmsg"}
 try{
  const d=await rPost("/api/reels/discover",{account_id:rlActiveIgId,handles,hashtags,keywords,offset:rlIgdOffset,page_size:20});
  rlIgdRows=append?rlIgdRows.concat(d.results||[]):(d.results||[]);
  rlIgdOffset=rlIgdRows.length;rlIgdHasMore=!!d.has_more;
  renderIgdTable();loadIgHashtagQuota();
  const noteTxt=(d.notes||[]).length?" ("+d.notes.join("; ")+")":"";
  if(msgEl){msgEl.textContent=`Showing ${rlIgdRows.length} of ${d.total||0} result(s)${noteTxt}`;msgEl.className="cmsg ok"}
 }catch(e){
  if(msgEl){msgEl.textContent=e.message;msgEl.className="cmsg bad"}
 }finally{if(btn)btn.disabled=false}
}
R$("#rl-igd-btn")?.addEventListener("click",()=>runIgDiscover(false));
R$("#rl-igd-more")?.addEventListener("click",()=>runIgDiscover(true));
R$("#rl-igd-filter")?.addEventListener("input",renderIgdTable);
R$("#rl-igd-sort")?.addEventListener("change",renderIgdTable);
R$("#rl-igd-body")?.addEventListener("click",async e=>{
 const sb=e.target.closest("[data-igdsave]");if(!sb)return;
 const row=rlIgdRows.find(x=>x.id===sb.dataset.igdsave);if(!row)return;
 sb.disabled=true;
 try{
  await rPost("/api/reels/save-record",{
   source_creator_handle:row.creator_handle||"Unknown creator",
   our_profile_name:rlActiveIgId||"connected-account",
   source_url:row.permalink,
   permission_status:"research_only",
   media_url:row.media_url||"",
   title:row.hook||row.caption||"Saved Reel",
  });
  sb.textContent="Saved";
 }catch(err){sb.disabled=false;rMsg(err.message,"bad")}
});
if(location.hash==="#settings/reels")loadReels();
})();
"""
