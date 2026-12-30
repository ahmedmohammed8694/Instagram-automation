"""HTML / CSS / JS for the dedicated 'Create Videos' tab inside the clipper Settings panel.

Creates 3 to 6 original 9:16 Reels/Shorts from selected Sample Sets / Analyses / Briefs + owned local videos.
All created videos enter Reels -> 4. Review Queue with review_status='review_pending' (nothing posts without approval).
"""

HTML = r"""
<section class="csec" id="s-create" data-sec="create" aria-labelledby="h-create">
 <header class="cs-h">
  <h2 id="h-create">Create Videos</h2>
  <p class="cs-d">Generate 3–6 similar Reels &amp; Shorts from your samples<span class="cs-live" id="cv-sum"></span></p>
 </header>
 <div class="cbody">
  <div class="help">Uses <b>only your owned / saved local videos</b> (<code>data/clips/</code>, <code>data/reels/samples/</code>, or licensed downloads) and runs them through your <b>9:16 vertical, &lt;60s, loudnorm, and watermark</b> settings. Every created video waits in <b>Reels → Review Queue</b> until you click Approve.</div>

  <div class="sub">
   <h3>1. Choose Sample Reference &amp; Batch Size</h3>
   <div class="cgrid">
    <div class="fld" style="grid-column:1/-1">
     <label for="cv-sample">Sample set, Analysis report, or Video brief</label>
     <select id="cv-sample" class="cp-in"><option value="">Loading samples…</option></select>
    </div>
    <div class="fld">
     <label for="cv-count">How many videos to create (min 3, max 6)</label>
     <select id="cv-count" class="cp-in">
      <option value="3">3 videos (min)</option>
      <option value="4">4 videos</option>
      <option value="5">5 videos</option>
      <option value="6">6 videos (max)</option>
     </select>
    </div>
    <div class="fld" style="display:flex;align-items:flex-end">
     <button type="button" class="cbtn" id="cv-refresh" style="width:100%">Refresh samples &amp; videos</button>
    </div>
   </div>
  </div>

  <div class="sub">
   <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:6px">
    <h3 style="margin:0">2. Pick Source Videos <span class="help" id="cv-src-cnt">(leave unchecked to auto-pick)</span></h3>
    <button type="button" class="cbtn" id="cv-clr" style="padding:4px 10px;font-size:12px">Clear selection</button>
   </div>
   <div id="cv-sources" style="display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:6px;max-height:240px;overflow-y:auto"></div>
  </div>

  <div class="sub">
   <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap">
    <button type="button" class="cbtn" id="cv-btn" style="background:var(--acc);color:var(--acc-ink);border-color:transparent;padding:10px 18px;font-weight:700">Create similar videos → Review Queue</button>
    <a href="#settings/reels" class="cbtn" style="text-decoration:none">Open Review Queue</a>
    <span class="cmsg" id="cv-msg"></span>
   </div>
  </div>

  <div class="sub">
   <h3>3. Recently Created Videos <span class="help" id="cv-out-cnt"></span></h3>
   <div id="cv-out" style="display:flex;flex-direction:column;gap:8px"><div class="help">No videos created yet from this tab.</div></div>
  </div>
 </div>
</section>
"""

JS = r"""
(()=>{
const cv$=s=>document.querySelector(s);
const cvEsc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const cvGet=async u=>{const r=await fetch(u);const d=await r.json().catch(()=>({}));if(!r.ok||d.ok===false)throw new Error(d.error||("HTTP "+r.status));return d};
const cvPost=async(u,b)=>{const r=await fetch(u,{method:"POST",headers:{"X-Review":"1","Content-Type":"application/json"},body:JSON.stringify(b||{})});const d=await r.json().catch(()=>({}));if(!r.ok||d.ok===false)throw new Error(d.error||("HTTP "+r.status));return d};
const cvMsg=(t,k)=>{const e=cv$("#cv-msg");if(e){e.textContent=t||"";e.className="cmsg "+(k||"")}};

let cvSel=new Set(), cvLoaded=false;

function updateSrcCnt(){
 const el=cv$("#cv-src-cnt");if(!el)return;
 el.textContent=cvSel.size?`(${cvSel.size} selected)`:"(leave unchecked to auto-pick)";
}
function renderCreated(items){
 const box=cv$("#cv-out"), cnt=cv$("#cv-out-cnt");if(!box)return;
 const rows=(items||[]).slice(0,12);
 if(cnt)cnt.textContent=rows.length?`(${rows.length} shown)`:"";
 if(!rows.length){box.innerHTML='<div class="help">No videos created yet.</div>';return}
 box.innerHTML=rows.map(it=>`<div style="border:1px solid var(--line2);background:var(--field);border-radius:var(--radius);padding:10px 12px;display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap">
  <div style="min-width:0">
   <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap"><b>${cvEsc((it.copy&&it.copy.yt_title)||it.title||it.id)}</b><span class="badge ${it.review_status==="approved"?"ok":"warn"}">${cvEsc(it.review_status||"review_pending")}</span><span class="badge">${cvEsc(it.license||"owned")}</span></div>
   <div class="help" style="margin-top:3px">${cvEsc(it.pipeline_note||it.permission_note||"")}</div>
  </div>
  <a href="#settings/reels" class="cbtn" style="text-decoration:none;padding:5px 10px;font-size:12px">Review / Approve</a>
 </div>`).join("");
}
async function loadCreateTab(){
 try{
  const [rd,bd,vd]=await Promise.all([
   cvGet("/api/reels"),
   cvGet("/api/reels/briefs").catch(()=>({briefs:[]})),
   cvGet("/api/reels/saved-videos").catch(()=>({videos:[]})),
  ]);
  cvLoaded=true;
  const sel=cv$("#cv-sample");
  if(sel){
   const prev=sel.value;
   const opts=['<option value="">Default (use Analytics study &amp; best practices)</option>'];
   for(const s of (rd.sets||[]))opts.push(`<option value="set:${cvEsc(s.id)}">Sample set: ${cvEsc(s.name||s.id)} (${(s.links||[]).length} reels)</option>`);
   for(const a of (rd.analyses||[]))opts.push(`<option value="ana:${cvEsc(a.id)}">Analysis: ${cvEsc(a.set_name||a.id)}</option>`);
   for(const b of (bd.briefs||[]))opts.push(`<option value="brf:${cvEsc(b.id)}">Brief: ${cvEsc(b.topic||b.file_name||b.id)}</option>`);
   sel.innerHTML=opts.join("");
   if(prev&&[...sel.options].some(o=>o.value===prev))sel.value=prev;
  }
  const sbox=cv$("#cv-sources");
  const vids=vd.videos||[];
  if(sbox){
   if(!vids.length){
    sbox.innerHTML='<div class="help">No saved local videos found yet. Clip a stream or upload a sample video first.</div>';
   }else{
    sbox.innerHTML=vids.map(v=>`<div style="display:flex;flex-direction:column;gap:6px;border:1px solid var(--line2);background:var(--field);border-radius:var(--radius-sm);padding:8px 9px;font-size:12px">
    <label style="display:flex;gap:8px;align-items:flex-start;cursor:pointer">
     <input type="checkbox" class="cv-chk" data-rel="${cvEsc(v.rel_path)}"${cvSel.has(v.rel_path)?" checked":""}>
     <span style="min-width:0;overflow:hidden;text-overflow:ellipsis"><b>${cvEsc(v.name||v.rel_path)}</b><br><span class="help">${cvEsc(v.source_type)} · ${cvEsc(v.size_mb)} MB</span></span>
    </label>
    <div style="display:flex;justify-content:flex-end">
     <button type="button" class="cbtn cv-prev-btn" data-rel="${cvEsc(v.rel_path)}" data-name="${cvEsc(v.name||v.rel_path)}" data-meta="${cvEsc(v.source_type)} · ${cvEsc(v.size_mb)} MB" style="padding:3px 9px;font-size:11px">Preview</button>
    </div>
   </div>`).join("");
   }
  }
  renderCreated(rd.items||[]);
  updateSrcCnt();
 }catch(e){cvMsg(e.message,"bad")}
}
cv$("#cv-sources")?.addEventListener("change",e=>{
 const cb=e.target.closest(".cv-chk");if(!cb)return;
 if(cb.checked)cvSel.add(cb.dataset.rel);else cvSel.delete(cb.dataset.rel);
 updateSrcCnt();
});
cv$("#cv-sources")?.addEventListener("click",e=>{
 const pb=e.target.closest(".cv-prev-btn");if(!pb)return;
 e.preventDefault();
 openCvPreview(pb.dataset.rel,pb.dataset.name,pb.dataset.meta);
});
function openCvPreview(rel,name,meta){
 document.querySelectorAll(".cv-modal-bg").forEach(el=>el.remove());
 const bg=document.createElement("div");
 bg.className="cv-modal-bg";
 bg.style.cssText="position:fixed;inset:0;background:rgba(0,0,0,.72);display:flex;align-items:center;justify-content:center;z-index:9999;padding:16px";
 const box=document.createElement("div");
 box.style.cssText="width:100%;max-width:520px;background:var(--card,#141726);border:1px solid var(--line);border-radius:12px;padding:14px;display:flex;flex-direction:column;gap:10px;box-shadow:0 18px 50px rgba(0,0,0,.6)";
 const selNow=cvSel.has(rel);
 box.innerHTML=`<div style="display:flex;justify-content:space-between;align-items:flex-start;gap:10px">
   <div style="min-width:0"><b style="font-size:14px;word-break:break-word">${cvEsc(name)}</b><div class="help">${cvEsc(meta)}</div></div>
   <button type="button" class="cbtn cv-m-x" style="padding:4px 10px;font-size:12px">Close</button>
  </div>
  <video controls autoplay playsinline preload="metadata" src="/api/reels/saved-media?rel=${encodeURIComponent(rel)}" style="width:100%;max-height:62vh;background:#000;border-radius:8px;display:block"></video>
  <div style="display:flex;justify-content:space-between;align-items:center;gap:8px">
   <button type="button" class="cbtn cv-m-sel" style="background:var(--acc);color:var(--acc-ink);border-color:transparent;font-weight:700">${selNow?"Unselect video":"Select this video"}</button>
   <a class="cbtn" style="text-decoration:none;font-size:12px" href="/api/reels/saved-media?rel=${encodeURIComponent(rel)}" target="_blank">Open in tab</a>
  </div>`;
 bg.appendChild(box);
 const close=()=>bg.remove();
 bg.addEventListener("click",ev=>{if(ev.target===bg)close()});
 box.querySelector(".cv-m-x").addEventListener("click",close);
 box.querySelector(".cv-m-sel").addEventListener("click",()=>{
  if(cvSel.has(rel))cvSel.delete(rel);else cvSel.add(rel);
  document.querySelectorAll(".cv-chk").forEach(c=>{if(c.dataset.rel===rel)c.checked=cvSel.has(rel)});
  updateSrcCnt();
  close();
 });
 document.body.appendChild(bg);
}
cv$("#cv-clr")?.addEventListener("click",()=>{
 cvSel.clear();
 document.querySelectorAll(".cv-chk").forEach(c=>c.checked=false);
 updateSrcCnt();
});
cv$("#cv-refresh")?.addEventListener("click",()=>{cvMsg("Refreshing…");loadCreateTab().then(()=>cvMsg("Up to date.","ok"))});
cv$("#cv-btn")?.addEventListener("click",async()=>{
 const btn=cv$("#cv-btn");
 const sample_ref=cv$("#cv-sample")?.value||"";
 const count=Number(cv$("#cv-count")?.value||3);
 const rel_paths=cvSel.size?[...cvSel]:null;
 btn.disabled=true;cvMsg(`Creating ${count} vertical Reel(s) for approval…`);
 try{
  const d=await cvPost("/api/reels/create-batch",{sample_ref,count,rel_paths});
  renderCreated(d.items||[]);
  cvMsg(d.message||`Created ${d.created_count} video(s). Open Review Queue to approve.`,"ok");
 }catch(e){cvMsg(e.message,"bad")}finally{btn.disabled=false}
});

const navLink=document.querySelector('#cp-nav a[data-sec="create"]');
if(navLink)navLink.addEventListener("click",()=>{if(!cvLoaded)loadCreateTab()});
window.addEventListener("hashchange",()=>{if(location.hash==="#settings/create")loadCreateTab()});
if(location.hash==="#settings/create")setTimeout(()=>loadCreateTab(),50);
})();
"""
