"""HTML / CSS / JS for the dedicated 'Video Cutter' tab (#settings/cutter).

Default IG profile: ahm0_ahmed (@ahm0_ahmed) | Time zone: Asia/Kolkata.
Displays created parts grouped by video details ([Series name] — Ep[N]) with Up-next-style post options.
"""

CSS = r"""
.ct-tabs{display:flex;flex-wrap:wrap;gap:6px;border-bottom:1px solid var(--line);padding-bottom:10px;margin-bottom:2px}
.ct-tab{border:1px solid var(--line);background:var(--sunk);color:var(--dim);border-radius:8px;padding:7px 13px;font:inherit;font-size:13px;font-weight:600;cursor:pointer}
.ct-tab.on{background:var(--acc);color:var(--acc-ink);border-color:transparent}
.ct-pane{display:none;flex-direction:column;gap:12px}
.ct-pane.on{display:flex}
.ct-grp{border:1px solid var(--line2);background:var(--field);border-radius:var(--radius);padding:12px;display:flex;flex-direction:column;gap:10px}
.ct-gh{display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;border-bottom:1px solid var(--line2);padding-bottom:8px}
.ct-pgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:10px}
.ct-pcard{border:1px solid var(--line2);background:var(--sunk);border-radius:var(--radius);padding:10px;display:flex;flex-direction:column;gap:7px}
.ct-pcard video{width:100%;max-height:260px;background:#000;border-radius:8px;object-fit:contain;display:block}
.ct-pcard textarea{width:100%;min-height:70px;background:var(--field);color:var(--txt);border:1px solid var(--line);border-radius:var(--radius-sm);padding:6px 8px;font:inherit;font-size:12px}
.ct-prevtxt{font-size:13px;font-weight:700;padding:8px 12px;border-radius:8px;background:#000b;color:#fff;text-align:center;border:1px dashed var(--line)}
.ct-hook{font-size:11px;padding:3px 7px;border-radius:6px;border:1px solid var(--line);background:var(--field);color:var(--dim);cursor:pointer;text-align:left}
.ct-hook.on{border-color:var(--acc);color:var(--txt);background:var(--sel)}
"""

HTML = r"""
<section class="csec" id="s-cutter" data-sec="cutter" aria-labelledby="h-cutter">
 <header class="cs-h">
  <h2 id="h-cutter">Video Cutter</h2>
  <p class="cs-d">Split long videos into numbered parts &amp; post to Instagram Reels · default <b>ahm0_ahmed (@ahm0_ahmed)</b> (Asia/Kolkata)</p>
 </header>
 <div class="cbody">
  <div class="ct-tabs" role="tablist">
   <button type="button" class="ct-tab on" data-cttab="cut">1. Create &amp; Cut</button>
   <button type="button" class="ct-tab" data-cttab="parts">2. Parts Created</button>
   <button type="button" class="ct-tab" data-cttab="sched">3. Schedule Queue</button>
  </div>

  <!-- Sub-tab 1: Create & Cut -->
  <div class="ct-pane on" id="ct-pane-cut">
   <div class="sub">
    <h3>Step 1: Video Input (Upload file or YouTube metadata lookup)</h3>
    <div class="cgrid">
     <div class="fld" style="grid-column:1/-1">
      <label for="ct-yt-url">Paste YouTube link (metadata only — never downloads from YouTube)</label>
      <div style="display:flex;gap:8px;flex-wrap:wrap">
       <input type="url" id="ct-yt-url" style="flex:1;min-width:220px" placeholder="https://www.youtube.com/watch?v=...">
       <button type="button" class="cbtn" id="ct-yt-btn">Lookup details</button>
      </div>
     </div>
    </div>
    <div id="ct-yt-meta" class="help" hidden style="margin-top:8px;padding:8px 10px;border:1px solid var(--line2);border-radius:8px;background:var(--sunk)"></div>
    <div class="fld" style="margin-top:10px">
     <label for="ct-file">Upload original video file from your computer (MP4, MOV, MKV, WEBM · max 300 MB)</label>
     <input type="file" id="ct-file" accept=".mp4,.mov,.mkv,.webm,video/*">
     <div class="cmsg" id="ct-up-msg"></div>
    </div>
    <label class="chk" style="margin-top:8px"><input type="checkbox" id="ct-rights"> <span>I confirm we own this video or have written permission to cut and repost it.</span></label>
   </div>

   <div class="sub">
    <h3>Step 2: Video Details</h3>
    <div class="cgrid">
     <div class="fld"><label for="ct-series">Series name (required)</label><input type="text" id="ct-series" maxlength="80" placeholder="e.g. Love Game"></div>
     <div class="fld"><label for="ct-ep">Episode number (required, whole number)</label><input type="number" id="ct-ep" min="1" step="1" value="1"></div>
     <div class="fld"><label for="ct-len">Part length (seconds, 10–180 · 90s recommended)</label><input type="number" id="ct-len" min="10" max="180" value="90"></div>
     <div class="fld"><label for="ct-addtxt">Add text on video</label><select id="ct-addtxt"><option value="yes">Yes — add [Series] Ep[N] Pt [M]</option><option value="no">No — add no text</option></select></div>
     <div class="fld"><label for="ct-crop">Vertical 9:16 framing</label><select id="ct-crop"><option value="crop">Crop to fill 9:16</option><option value="fit">Fit inside 9:16 (black bars)</option></select></div>
     <div class="fld"><label>Text preview</label><div class="ct-prevtxt" id="ct-txt-prev">Love Game Ep1 Pt 1</div></div>
    </div>
    <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-top:10px">
     <button type="button" class="cbtn" id="ct-plan-btn" style="background:var(--acc);color:var(--acc-ink);border-color:transparent">Plan cut points</button>
     <span class="cmsg" id="ct-plan-msg"></span>
    </div>
   </div>

   <div class="sub" id="ct-cut-box" hidden>
    <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
     <h3>Step 3: Review &amp; Adjust Cut Points <span class="help" id="ct-cut-sum"></span></h3>
     <button type="button" class="cbtn" id="ct-export-btn" style="background:var(--acc);color:var(--acc-ink);border-color:transparent">Export all parts</button>
    </div>
    <div id="ct-cut-list" style="display:flex;flex-direction:column;gap:6px;margin-top:8px"></div>
    <div class="cmsg" id="ct-exp-msg" style="margin-top:6px"></div>
   </div>
  </div>

  <!-- Sub-tab 2: Parts Created (grouped by Series & Episode) -->
  <div class="ct-pane" id="ct-pane-parts">
   <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
    <div class="help" style="margin:0">Grouped by <b>Series name — Ep[N]</b>. Each part has Up-next-style <b>Download</b>, <b>Post now</b>, and <b>Schedule</b> options.</div>
    <button type="button" class="cbtn" id="ct-refresh-parts">Refresh parts</button>
   </div>
   <div id="ct-groups" style="display:flex;flex-direction:column;gap:12px"><div class="help">No exported parts yet.</div></div>
  </div>

  <!-- Sub-tab 3: Schedule Queue -->
  <div class="ct-pane" id="ct-pane-sched">
   <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
    <div class="help" style="margin:0">Parts post in strict order (<b>Pt 1 → Pt 2 → Pt 3…</b>). If one part fails, all later parts in that batch pause automatically.</div>
    <button type="button" class="cbtn" id="ct-refresh-sched">Refresh queue</button>
   </div>
   <div id="ct-sched-list" style="display:flex;flex-direction:column;gap:8px"><div class="help">No scheduled parts yet.</div></div>
  </div>
 </div>
</section>
"""

JS = r"""
(()=>{
const ct$=s=>document.querySelector(s), ct$$=s=>[...document.querySelectorAll(s)];
const ctEsc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const ctGet=async u=>{const r=await fetch(u);const d=await r.json().catch(()=>({}));if(!r.ok||d.ok===false)throw new Error(d.error||("HTTP "+r.status));return d};
const ctPost=async(u,b)=>{const r=await fetch(u,{method:"POST",headers:{"X-Review":"1","Content-Type":"application/json"},body:JSON.stringify(b||{})});const d=await r.json().catch(()=>({}));if(!r.ok||d.ok===false)throw new Error(d.error||("HTTP "+r.status));return d};
const ctMsg=(sel,t,k)=>{const e=ct$(sel);if(e){e.textContent=t||"";e.className="cmsg "+(k||"")}};

let ctSourceRel="", ctActiveJobId="", ctPlannedCuts=[], ctJobs=[], ctSched=[], ctLoaded=false;
const DEFAULT_IG="ig-ahm0-ahmed";

function switchCtTab(name){
 ct$$(".ct-tab").forEach(b=>b.classList.toggle("on",b.dataset.cttab===name));
 ct$$(".ct-pane").forEach(p=>p.classList.toggle("on",p.id==="ct-pane-"+name));
 if(name==="parts")loadCutter();
 if(name==="sched")loadCutterSched();
}
ct$$(".ct-tab").forEach(b=>b.addEventListener("click",()=>switchCtTab(b.dataset.cttab)));

function updatePrevTxt(){
 const s=(ct$("#ct-series")?.value||"Love Game").trim()||"Series";
 const e=ct$("#ct-ep")?.value||"1";
 const add=(ct$("#ct-addtxt")?.value||"yes")==="yes";
 const box=ct$("#ct-txt-prev");if(!box)return;
 box.textContent=add?`${s} Ep${e} Pt 1`:"(No text will be added)";
 box.style.opacity=add?"1":".55";
}
["#ct-series","#ct-ep","#ct-addtxt"].forEach(id=>ct$(id)?.addEventListener("input",updatePrevTxt));
ct$("#ct-addtxt")?.addEventListener("change",updatePrevTxt);

ct$("#ct-yt-btn")?.addEventListener("click",async()=>{
 const url=(ct$("#ct-yt-url")?.value||"").trim(), box=ct$("#ct-yt-meta");
 if(!url){ctMsg("#ct-up-msg","Paste a YouTube link first.","bad");return}
 ctMsg("#ct-up-msg","Looking up YouTube metadata…");
 try{
  const d=await ctPost("/api/cutter/youtube-lookup",{url});
  box.hidden=false;
  box.innerHTML=`<div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap">${d.thumbnail?`<img src="${ctEsc(d.thumbnail)}" style="width:96px;height:54px;object-fit:cover;border-radius:6px">`:""}<div><b>${ctEsc(d.title)}</b><div class="help">${ctEsc(d.channel)} · ${d.duration_s||0}s</div><div class="help" style="color:var(--acc-text)">${ctEsc(d.message)}</div></div></div>`;
  if(d.title&&!ct$("#ct-series").value.trim())ct$("#ct-series").value=d.title.slice(0,50);
  updatePrevTxt();ctMsg("#ct-up-msg","Metadata loaded. Upload the original file below to cut.","ok");
 }catch(e){ctMsg("#ct-up-msg",e.message,"bad")}
});

ct$("#ct-file")?.addEventListener("change",async e=>{
 const f=e.target.files?.[0];if(!f)return;
 if(f.size>300*1024*1024){ctMsg("#ct-up-msg","File exceeds 300 MB limit.","bad");return}
 ctMsg("#ct-up-msg",`Uploading ${f.name} (${(f.size/1e6).toFixed(1)} MB)…`);
 try{
  const resp=await fetch("/api/cutter/upload",{method:"POST",headers:{"X-Review":"1","X-Filename":encodeURIComponent(f.name),"Content-Type":"application/octet-stream"},body:f});
  const d=await resp.json().catch(()=>({}));
  if(!resp.ok||d.ok===false)throw new Error(d.error||("HTTP "+resp.status));
  ctSourceRel=d.rel_path;
  ctMsg("#ct-up-msg",`Uploaded ${d.file_name} (${d.size_mb} MB · ${d.probe?.duration_s||0}s · ${d.probe?.aspect_ratio||""})`,"ok");
 }catch(err){ctMsg("#ct-up-msg",err.message,"bad")}
});

function renderCutPoints(){
 const box=ct$("#ct-cut-list");if(!box)return;
 ct$("#ct-cut-sum").textContent=`(${ctPlannedCuts.length} part${ctPlannedCuts.length==1?"":"s"})`;
 box.innerHTML=ctPlannedCuts.map((c,i)=>`<div style="display:grid;grid-template-columns:70px 1fr 1fr 80px;gap:8px;align-items:center;font-size:12px">
  <b>Part ${i+1}</b>
  <label>Start (s): <input type="number" step="0.1" class="ct-cs" data-i="${i}" value="${c.start}" style="width:84px;background:var(--sunk);color:var(--txt);border:1px solid var(--line);border-radius:6px;padding:4px"></label>
  <label>End (s): <input type="number" step="0.1" class="ct-ce" data-i="${i}" value="${c.end}" style="width:84px;background:var(--sunk);color:var(--txt);border:1px solid var(--line);border-radius:6px;padding:4px"></label>
  <span class="help">${(Number(c.end)-Number(c.start)).toFixed(1)}s</span>
 </div>`).join("");
}

ct$("#ct-plan-btn")?.addEventListener("click",async()=>{
 if(!ctSourceRel){ctMsg("#ct-plan-msg","Upload a video file first.","bad");return}
 ctMsg("#ct-plan-msg","Analysing pauses & planning cuts…");
 try{
  const d=await ctPost("/api/cutter/plan",{
   source_rel_path:ctSourceRel,
   youtube_url:(ct$("#ct-yt-url")?.value||"").trim(),
   series_name:ct$("#ct-series")?.value||"",
   episode_number:ct$("#ct-ep")?.value||"1",
   part_length:Number(ct$("#ct-len")?.value||90),
   add_text:ct$("#ct-addtxt")?.value==="yes",
   crop_mode:ct$("#ct-crop")?.value||"crop",
   rights_confirmed:!!ct$("#ct-rights")?.checked,
  });
  ctActiveJobId=d.job.id;ctPlannedCuts=d.job.cut_points||[];
  ct$("#ct-cut-box").hidden=false;renderCutPoints();
  ctMsg("#ct-plan-msg",`Planned ${ctPlannedCuts.length} part(s). Adjust boundaries if needed, then click Export all parts.`,"ok");
 }catch(e){ctMsg("#ct-plan-msg",e.message,"bad")}
});

ct$("#ct-export-btn")?.addEventListener("click",async()=>{
 if(!ctActiveJobId)return;
 ct$$(".ct-cs").forEach(el=>{const i=Number(el.dataset.i);ctPlannedCuts[i].start=Number(el.value||0)});
 ct$$(".ct-ce").forEach(el=>{const i=Number(el.dataset.i);ctPlannedCuts[i].end=Number(el.value||0)});
 const b=ct$("#ct-export-btn");b.disabled=true;
 ctMsg("#ct-exp-msg",`Exporting ${ctPlannedCuts.length} part(s)… this may take a minute.`);
 try{
  const d=await ctPost(`/api/cutter/jobs/${encodeURIComponent(ctActiveJobId)}/export`,{cuts:ctPlannedCuts});
  ctMsg("#ct-exp-msg",`Exported ${d.job.parts.length} part(s)! Switching to Parts Created…`,"ok");
  await loadCutter();switchCtTab("parts");
 }catch(e){ctMsg("#ct-exp-msg",e.message,"bad")}finally{b.disabled=false}
});

function renderGroups(){
 const box=ct$("#ct-groups");if(!box)return;
 const ready=ctJobs.filter(j=>(j.parts||[]).length>0);
 if(!ready.length){box.innerHTML='<div class="help">No exported parts yet.</div>';return}
 box.innerHTML=ready.map(j=>{
  const canPost=!!(j.details&&j.details.rights_confirmed);
  const partsHtml=(j.parts||[]).map(p=>{
   const c=p.copy||{};
   const hooks=(c.hooks||[]).map(h=>`<button type="button" class="ct-hook${c.selected_hook===h?" on":""}" data-cthook="${ctEsc(j.id)}|${p.part}" data-h="${ctEsc(h)}">${ctEsc(h)}</button>`).join("");
   return `<div class="ct-pcard">
    <div style="display:flex;justify-content:space-between;align-items:center;gap:6px">
     <b>${ctEsc(p.name)}${p.overlay_text?` · <span class="help">${ctEsc(p.overlay_text)}</span>`:""}</b>
     <span class="badge">${p.duration}s · ${p.size_mb} MB</span>
    </div>
    <video controls preload="none" src="/api/cutter/media/${ctEsc(j.id)}/${p.part}"></video>
    <div style="display:flex;flex-direction:column;gap:4px">${hooks}</div>
    <textarea class="ct-cap" data-cap="${ctEsc(j.id)}|${p.part}">${ctEsc(c.caption||"")}</textarea>
    <div style="display:flex;gap:6px;flex-wrap:wrap">
     <button type="button" class="cbtn" style="padding:4px 8px;font-size:11px" data-ctsave="${ctEsc(j.id)}|${p.part}">Save</button>
     <button type="button" class="cbtn" style="padding:4px 8px;font-size:11px" data-ctregen="${ctEsc(j.id)}|${p.part}">Regenerate</button>
     <a class="cbtn" style="padding:4px 8px;font-size:11px;text-decoration:none" href="/api/cutter/media/${ctEsc(j.id)}/${p.part}?dl=1">Download</a>
     <button type="button" class="cbtn" style="padding:4px 8px;font-size:11px;background:var(--acc);color:var(--acc-ink);border-color:transparent" data-ctpost="${ctEsc(j.id)}|${p.part}"${canPost?"":" disabled title='Confirm rights first'"}>Post now</button>
    </div>
   </div>`;
  }).join("");
  return `<div class="ct-grp">
   <div class="ct-gh">
    <div><b style="font-size:15px">${ctEsc(j.group_label)}</b> <span class="badge ok">${j.parts.length} parts</span> ${canPost?'<span class="badge ok">Rights confirmed</span>':'<span class="badge bad">Confirm rights to post</span>'}</div>
    <div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center">
     <a class="cbtn" style="text-decoration:none;padding:5px 10px;font-size:12px" href="/api/cutter/jobs/${ctEsc(j.id)}/zip">Download all (ZIP)</a>
     <input type="datetime-local" class="ct-bstart" data-jid="${ctEsc(j.id)}" style="background:var(--sunk);color:var(--txt);border:1px solid var(--line);border-radius:6px;padding:4px 6px;font-size:12px">
     <input type="number" class="ct-bgap" data-jid="${ctEsc(j.id)}" value="120" min="15" max="1440" title="Gap in minutes" style="width:68px;background:var(--sunk);color:var(--txt);border:1px solid var(--line);border-radius:6px;padding:4px 6px;font-size:12px">
     <button type="button" class="cbtn" style="background:var(--acc);color:var(--acc-ink);border-color:transparent;padding:5px 10px;font-size:12px" data-ctbulk="${ctEsc(j.id)}"${canPost?"":" disabled"}>Bulk schedule all</button>
    </div>
   </div>
   <div class="ct-pgrid">${partsHtml}</div>
  </div>`;
 }).join("");
}

function renderSched(){
 const box=ct$("#ct-sched-list");if(!box)return;
 if(!ctSched.length){box.innerHTML='<div class="help">No scheduled parts yet.</div>';return}
 box.innerHTML=ctSched.map(r=>{
  const k=r.status==="published"?"ok":(r.status==="failed"||r.status==="paused_after_failure"?"bad":"warn");
  return `<div style="border:1px solid var(--line2);background:var(--field);border-radius:var(--radius);padding:10px 12px;display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap">
   <div><b>${ctEsc(r.group_label)} · ${ctEsc(r.name)}</b> <span class="badge ${k}">${ctEsc(r.status)}</span>
    <div class="help">${ctEsc(String(r.scheduled_for||"").replace("T"," "))} (${ctEsc(r.timezone||"Asia/Kolkata")}) · ${ctEsc(r.account_id)}</div>
    ${r.error?`<div class="cmsg bad">${ctEsc(r.error)}</div>`:""}
   </div>
   ${r.status!=="published"?`<button type="button" class="cbtn dng" style="padding:4px 10px;font-size:12px" data-ctcancel="${ctEsc(r.id)}">Cancel</button>`:""}
  </div>`;
 }).join("");
}

async function loadCutter(){
 try{const d=await ctGet("/api/cutter/jobs");ctJobs=d.jobs||[];ctLoaded=true;renderGroups()}catch(e){}
}
async function loadCutterSched(){
 try{const d=await ctGet("/api/cutter/schedule");ctSched=d.items||[];renderSched()}catch(e){}
}
ct$("#ct-refresh-parts")?.addEventListener("click",loadCutter);
ct$("#ct-refresh-sched")?.addEventListener("click",loadCutterSched);

ct$("#ct-groups")?.addEventListener("click",async e=>{
 const hb=e.target.closest("[data-cthook]");
 if(hb){const [jid,pn]=hb.dataset.cthook.split("|");await ctPost(`/api/cutter/jobs/${encodeURIComponent(jid)}/parts/${pn}/copy`,{selected_hook:hb.dataset.h});loadCutter();return}
 const sb=e.target.closest("[data-ctsave]");
 if(sb){const [jid,pn]=sb.dataset.ctsave.split("|");const ta=ct$(`[data-cap="${jid}|${pn}"]`);sb.disabled=true;
  try{await ctPost(`/api/cutter/jobs/${encodeURIComponent(jid)}/parts/${pn}/copy`,{caption:ta.value});sb.textContent="Saved"}finally{setTimeout(()=>{sb.disabled=false;sb.textContent="Save"},800)}return}
 const rb=e.target.closest("[data-ctregen]");
 if(rb){const [jid,pn]=rb.dataset.ctregen.split("|");rb.disabled=true;try{await ctPost(`/api/cutter/jobs/${encodeURIComponent(jid)}/parts/${pn}/regenerate`,{});await loadCutter()}finally{rb.disabled=false}return}
 const bb=e.target.closest("[data-ctbulk]");
 if(bb){const jid=bb.dataset.ctbulk;const start=ct$(`.ct-bstart[data-jid="${jid}"]`)?.value||"";const gap=Number(ct$(`.ct-bgap[data-jid="${jid}"]`)?.value||120);bb.disabled=true;
  try{await ctPost(`/api/cutter/jobs/${encodeURIComponent(jid)}/schedule`,{account_id:DEFAULT_IG,start_iso:start,gap_minutes:gap,tz_name:"Asia/Kolkata"});await loadCutterSched();switchCtTab("sched")}
  catch(err){alert(err.message)}finally{bb.disabled=false}return}
 const pb=e.target.closest("[data-ctpost]");
 if(pb){const [jid,pn]=pb.dataset.ctpost.split("|");pb.disabled=true;
  try{await ctPost(`/api/cutter/jobs/${encodeURIComponent(jid)}/schedule`,{account_id:DEFAULT_IG,part_nums:[Number(pn)],start_iso:"",gap_minutes:15,tz_name:"Asia/Kolkata"});await loadCutterSched();switchCtTab("sched")}
  catch(err){alert(err.message)}finally{pb.disabled=false}}
});
ct$("#ct-sched-list")?.addEventListener("click",async e=>{
 const cb=e.target.closest("[data-ctcancel]");if(!cb)return;
 await ctPost(`/api/cutter/schedule/${encodeURIComponent(cb.dataset.ctcancel)}/cancel`,{});loadCutterSched();
});

const navLink=document.querySelector('#cp-nav a[data-sec="cutter"]');
if(navLink)navLink.addEventListener("click",()=>{if(!ctLoaded){loadCutter();loadCutterSched()}});
window.addEventListener("hashchange",()=>{if(location.hash==="#settings/cutter"){loadCutter();loadCutterSched()}});
if(location.hash==="#settings/cutter")setTimeout(()=>{loadCutter();loadCutterSched()},50);
})();
"""
