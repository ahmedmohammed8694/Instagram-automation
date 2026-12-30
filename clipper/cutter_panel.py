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
.ct-modal-bg{position:fixed;inset:0;background:rgba(0,0,0,.62);display:flex;align-items:center;justify-content:center;z-index:9999;padding:16px}
.ct-modal{width:100%;max-width:420px;max-height:90vh;overflow:auto;background:var(--card,#141726);border:1px solid var(--line);border-radius:12px;padding:18px;display:flex;flex-direction:column;gap:12px;box-shadow:0 18px 50px rgba(0,0,0,.55)}
.ct-modal h3{margin:0;font-size:17px}
.ct-modal [hidden]{display:none!important}
.ct-acct-row{display:flex;align-items:center;gap:10px;padding:8px 6px;border-bottom:1px solid var(--line2);cursor:pointer;font-size:14px}
.ct-acct-row input[type=checkbox]{width:18px;height:18px;accent-color:var(--acc)}
.ct-plat{font-size:11px;font-weight:700;padding:2px 8px;border-radius:999px;color:#fff}
.ct-plat.instagram{background:#7e22ce}
.ct-plat.youtube{background:#dc2626}
.ct-rec-pill{border:1px solid var(--line);background:var(--sunk);color:var(--txt);border-radius:999px;padding:4px 10px;font:inherit;font-size:11px;cursor:pointer}
.ct-rec-pill:hover{border-color:var(--acc)}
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
    ${c.scores_line?`<div class="help" title="9-dimension score: Hook, Emotion, Surprise, Humor, Clarity, Payoff, Talk, Share, Rewatch" style="font-size:11px;padding:4px 7px;border-radius:6px;background:var(--field);border:1px solid var(--line2)">${c.analytics_used?"<span style='color:var(--acc-text);font-weight:700'>Analytics</span> · ":""}${ctEsc(c.scores_line)}</div>`:""}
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
 if(pb){const [jid,pn]=pb.dataset.ctpost.split("|");const job=ctJobs.find(x=>x.id===jid);const part=job?(job.parts||[]).find(x=>String(x.part)===String(pn)):null;openCtPostModal(jid,Number(pn),part?`${part.name} · ${job.group_label}`:`Part ${pn}`,pb)}});

async function openCtPostModal(jid,partNum,title,triggerBtn){
 document.querySelectorAll(".ct-modal-bg").forEach(el=>el.remove());
 const bg=document.createElement("div");bg.className="ct-modal-bg";
 const box=document.createElement("div");box.className="ct-modal";
 bg.appendChild(box);
 bg.addEventListener("click",ev=>{if(ev.target===bg)bg.remove()});
 box.innerHTML=`<h3>Post or Schedule…</h3><div class="help" style="margin:-6px 0 0">${ctEsc(title)}</div><div id="ct-m-accts" class="help">Loading connected accounts…</div>
  <label class="chk" style="margin-top:4px"><input type="checkbox" id="ct-m-sched"> <span>Schedule for later (IG &amp; YT)</span></label>
  <div id="ct-m-sched-box" hidden style="display:flex;flex-direction:column;gap:8px;padding:8px;border:1px solid var(--line2);border-radius:8px;background:var(--sunk)">
   <div style="display:flex;gap:10px;font-size:12px">
    <label class="chk"><input type="radio" name="ct-m-smode" value="same" checked> <span>Same time (merged)</span></label>
    <label class="chk"><input type="radio" name="ct-m-smode" value="each"> <span>Per account (individual)</span></label>
   </div>
   <div id="ct-m-same-wrap"><input type="datetime-local" id="ct-m-dt" style="width:100%;background:var(--field);color:var(--txt);border:1px solid var(--line);border-radius:6px;padding:6px 8px;font-size:13px"></div>
   <div id="ct-m-each-wrap" hidden style="display:flex;flex-direction:column;gap:6px"></div>
   <div id="ct-m-recs" style="display:flex;gap:6px;flex-wrap:wrap;align-items:center"></div>
  </div>
  <div class="cmsg" id="ct-m-msg"></div>
  <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:4px">
   <button type="button" class="cbtn" id="ct-m-go" style="background:var(--acc);color:var(--acc-ink);border-color:transparent;font-weight:700" disabled>Choose an account</button>
   <button type="button" class="cbtn" id="ct-m-close">Close</button>
  </div>`;
 document.body.appendChild(bg);
 box.querySelector("#ct-m-close").addEventListener("click",()=>bg.remove());

 let accts=[];
 try{
  const d=await ctGet("/api/accounts");
  accts=(d.accounts||[]).filter(a=>a.enabled!==false&&(a.platform==="instagram"||a.platform==="youtube"));
 }catch(err){box.querySelector("#ct-m-accts").textContent="Could not load accounts: "+err.message;return}
 const acctsBox=box.querySelector("#ct-m-accts");
 if(!accts.length){acctsBox.innerHTML='<div class="cmsg bad">No connected Instagram or YouTube accounts. Connect one in Settings → Accounts.</div>';return}

 const defDt=new Date(Date.now()+15*60*1000);
 const pad=n=>String(n).padStart(2,"0");
 const fmtLocal=d=>`${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
 box.querySelector("#ct-m-dt").value=fmtLocal(defDt);

 acctsBox.innerHTML=accts.map(a=>{
  const lbl=a.name||a.handle||a.id;
  const plat=a.platform==="youtube"?"YouTube":"Instagram";
  return `<label class="ct-acct-row"><input type="checkbox" class="ct-m-cb" value="${ctEsc(a.id)}"${a.id===DEFAULT_IG?" checked":""}> <b>${ctEsc(lbl)}</b> <span class="ct-plat ${ctEsc(a.platform)}">${plat}</span></label>`;
 }).join("");

 const schedCb=box.querySelector("#ct-m-sched");
 const schedBox=box.querySelector("#ct-m-sched-box");
 const sameWrap=box.querySelector("#ct-m-same-wrap");
 const eachWrap=box.querySelector("#ct-m-each-wrap");
 const goBtn=box.querySelector("#ct-m-go");
 const msgEl=box.querySelector("#ct-m-msg");

 const getSel=()=>[...box.querySelectorAll(".ct-m-cb:checked")].map(el=>el.value);
 const getMode=()=>box.querySelector('input[name="ct-m-smode"]:checked')?.value||"same";

 function refreshEach(){
  const sel=getSel();
  const base=box.querySelector("#ct-m-dt").value||fmtLocal(defDt);
  eachWrap.innerHTML=sel.map(id=>{
   const a=accts.find(x=>x.id===id)||{id};
   return `<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;font-size:12px"><span>${ctEsc(a.name||a.handle||id)}</span><input type="datetime-local" class="ct-m-edt" data-aid="${ctEsc(id)}" value="${ctEsc(base)}" style="background:var(--field);color:var(--txt);border:1px solid var(--line);border-radius:6px;padding:4px 6px;font-size:12px"></div>`;
  }).join("");
 }
 function syncGo(){
  const n=getSel().length;
  goBtn.disabled=n===0;
  if(!n)goBtn.textContent="Choose an account";
  else if(schedCb.checked)goBtn.textContent=`Schedule (${n})`;
  else goBtn.textContent=n===1?"Post to 1 account":`Post to ${n} accounts`;
  if(schedCb.checked&&getMode()==="each")refreshEach();
 }
 acctsBox.addEventListener("change",syncGo);
 schedCb.addEventListener("change",()=>{schedBox.hidden=!schedCb.checked;syncGo()});
 box.querySelectorAll('input[name="ct-m-smode"]').forEach(r=>r.addEventListener("change",()=>{
  const each=getMode()==="each";sameWrap.hidden=each;eachWrap.hidden=!each;if(each)refreshEach();
 }));
 syncGo();

 fetch("/api/analytics/recommend-times?timezone=Asia/Kolkata").then(r=>r.ok?r.json():null).then(d=>{
  const recs=(d&&Array.isArray(d.slots)?d.slots:[]).slice(0,3);
  if(!recs.length)return;
  const rbox=box.querySelector("#ct-m-recs");
  rbox.innerHTML=`<span class="help" style="width:100%">Recommended times (from Analytics):</span>`+recs.map(s=>`<button type="button" class="ct-rec-pill" data-iso="${ctEsc(s.iso||s.local_iso||"")}">${ctEsc(s.label||s.display||s.iso||"")}</button>`).join("");
  rbox.addEventListener("click",ev=>{
   const pill=ev.target.closest(".ct-rec-pill");if(!pill)return;
   const iso=(pill.dataset.iso||"").slice(0,16);if(!iso)return;
   box.querySelector("#ct-m-dt").value=iso;
   box.querySelectorAll(".ct-m-edt").forEach(el=>el.value=iso);
  });
 }).catch(()=>{});

 goBtn.addEventListener("click",async()=>{
  const sel=getSel();if(!sel.length)return;
  goBtn.disabled=true;msgEl.className="cmsg";
  const isSched=schedCb.checked;
  const payload={account_ids:sel,part_nums:[partNum],tz_name:"Asia/Kolkata",immediate:!isSched};
  if(isSched){
   if(getMode()==="each"){
    const smap={};box.querySelectorAll(".ct-m-edt").forEach(el=>{if(el.value)smap[el.dataset.aid]=el.value});
    payload.schedule_map=smap;payload.start_iso=box.querySelector("#ct-m-dt").value||"";
   }else{
    payload.start_iso=box.querySelector("#ct-m-dt").value||"";
   }
   msgEl.textContent=`Scheduling Part ${partNum} for ${sel.length} account(s)…`;
  }else{
   msgEl.textContent=`Posting Part ${partNum} to ${sel.length} account(s)…`;
  }
  try{
   const res=await ctPost(`/api/cutter/jobs/${encodeURIComponent(jid)}/schedule`,payload);
   await loadCutterSched();
   if(!isSched&&Array.isArray(res.posted_results)){
    const errs=res.posted_results.filter(r=>r.status==="failed");
    const okN=res.posted_results.filter(r=>r.status==="published").length;
    if(errs.length){msgEl.className="cmsg bad";msgEl.textContent=`Posted ${okN}, failed ${errs.length}: ${errs[0].error||""}`;goBtn.disabled=false;return}
   }
   bg.remove();switchCtTab("sched");
  }catch(err){msgEl.className="cmsg bad";msgEl.textContent=err.message;goBtn.disabled=false}
 });
}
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
