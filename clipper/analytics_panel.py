"""HTML / CSS / JS for the Analytics & Viral Study tab inside the clipper Settings panel.

Reuses the existing dashboard design tokens (--panel, --sunk, --field, --line, --acc, --ok, --bad,
.sub, .cbtn, .badge, .help, .cmsg) so it blends seamlessly with every other tab.
"""

CSS = r"""
.an-top{display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:space-between;background:var(--sunk);border:1px solid var(--line2);border-radius:var(--radius);padding:10px 12px}
.an-actions{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.an-accts{display:grid;grid-template-columns:repeat(auto-fill,minmax(175px,1fr));gap:8px}
.an-acct{border:1px solid var(--line2);background:var(--field);color:var(--txt);border-radius:var(--radius);padding:10px 12px;text-align:left;cursor:pointer;display:flex;flex-direction:column;gap:4px;font:inherit;transition:border-color .15s,background .15s}
.an-acct:hover{border-color:var(--acc)}
.an-acct.on{border-color:var(--acc);background:var(--sel)}
.an-acct .r1{display:flex;align-items:center;justify-content:space-between;gap:6px;width:100%}
.an-acct b{font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.an-acct .subt{font-size:11px;color:var(--dim);display:flex;justify-content:space-between;gap:6px}
.an-kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(128px,1fr));gap:8px}
.an-kpi{border:1px solid var(--line2);background:var(--field);border-radius:var(--radius);padding:10px 12px}
.an-kpi .lbl{font-size:11px;color:var(--dim);text-transform:uppercase;letter-spacing:.03em}
.an-kpi .val{font-size:20px;font-weight:700;margin-top:2px;color:var(--txt)}
.an-kpi .val.ok{color:var(--ok)}
.an-kpi .val.bad{color:var(--bad)}
.an-kpi .val.acc{color:var(--acc-text)}
.an-split{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px}
.an-list{display:flex;flex-direction:column;gap:8px}
.an-vcard{border:1px solid var(--line2);background:var(--field);border-radius:var(--radius);padding:10px 12px;display:flex;flex-direction:column;gap:5px}
.an-vcard.viral{border-left:3px solid var(--ok)}
.an-vcard.rising{border-left:3px solid var(--acc)}
.an-vcard.underperforming{border-left:3px solid var(--bad)}
.an-vcard .vh{display:flex;justify-content:space-between;align-items:flex-start;gap:8px}
.an-vcard .vt{font-size:13px;font-weight:600;color:var(--txt);text-decoration:none;line-height:1.3}
.an-vcard .vt:hover{text-decoration:underline;color:var(--acc-text)}
.an-vcard .vm{font-size:12px;color:var(--dim);display:flex;flex-wrap:wrap;gap:8px}
.an-chips{display:flex;flex-wrap:wrap;gap:4px}
.an-chip{font-size:11px;padding:2px 7px;border-radius:999px;background:var(--chip);color:var(--dim)}
.an-study-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:10px}
.an-study-box{border:1px solid var(--line2);background:var(--field);border-radius:var(--radius);padding:10px 12px}
.an-study-box h4{margin:0 0 6px;font-size:11px;color:var(--dim);text-transform:uppercase;letter-spacing:.03em}
.an-study-box p,.an-study-box li{margin:0;font-size:13px;color:var(--txt);line-height:1.45}
.an-study-box ul{margin:0;padding-left:16px;display:flex;flex-direction:column;gap:4px}
.an-slots{display:flex;flex-direction:column;gap:6px}
.an-slot{display:grid;grid-template-columns:96px minmax(0,1fr) 74px;gap:10px;align-items:center;font-size:12px}
.an-sbar{height:10px;border-radius:999px;background:var(--sunk);overflow:hidden;border:1px solid var(--line2)}
.an-sbar i{display:block;height:100%;background:var(--acc)}
.an-tbl-wrap{overflow-x:auto}
.an-tbl{width:100%;border-collapse:collapse;font-size:12px}
.an-tbl th,.an-tbl td{padding:7px 8px;border-bottom:1px solid var(--line2);text-align:left;vertical-align:middle}
.an-tbl th{color:var(--dim);font-weight:600;white-space:nowrap}
.an-tbl td.num,.an-tbl th.num{text-align:right;white-space:nowrap}
.an-tbl a{color:var(--txt);text-decoration:none}
.an-tbl a:hover{color:var(--acc-text);text-decoration:underline}
.an-filt{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.an-filt input,.an-filt select{background:var(--sunk);color:var(--txt);border:1px solid var(--line);border-radius:var(--radius-sm);padding:6px 10px;font:inherit;font-size:12px}
.an-empty{border:1px dashed var(--line);border-radius:var(--radius);padding:18px;text-align:center;color:var(--dim);font-size:13px}
.an-plat-yt{background:#dc262622;color:#fca5a5;border:1px solid #dc262655;font-size:10px;padding:1px 6px;border-radius:4px;font-weight:700}
.an-plat-ig{background:#d946ef22;color:#f0abfc;border:1px solid #d946ef55;font-size:10px;padding:1px 6px;border-radius:4px;font-weight:700}
"""

HTML = r"""
<section class="csec" id="s-analytics" data-sec="analytics" aria-labelledby="h-analytics">
 <header class="cs-h">
  <h2 id="h-analytics">Analytics</h2>
  <p class="cs-d">Account dashboard &amp; viral vs underperforming study<span class="cs-live" id="an-sum"></span></p>
 </header>
 <div class="cbody">
  <div class="an-top">
   <div class="help" id="an-updated" style="margin:0">Click <b>Refresh all accounts</b> to load live metrics from YouTube &amp; Instagram.</div>
   <div class="an-actions">
    <button type="button" class="cbtn" id="an-study-btn">Analyze viral vs flops (AI)</button>
    <button type="button" class="cbtn" id="an-refresh-btn" style="background:var(--acc);color:var(--acc-ink);border-color:transparent">Refresh all accounts</button>
    <span class="cmsg" id="an-msg"></span>
   </div>
  </div>

  <div class="sub">
   <h3>Select account</h3>
   <div class="an-accts" id="an-accts"><div class="an-empty">Loading accounts…</div></div>
  </div>

  <div class="an-kpis" id="an-kpis"></div>

  <div class="sub" id="an-study-sub">
   <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
    <h3>Study &amp; growth insights <span class="badge" id="an-study-scope">All accounts</span></h3>
    <span class="help" id="an-study-meta" style="margin:0"></span>
   </div>
   <div id="an-study-body"><div class="an-empty">No study yet. Refresh data, then click <b>Analyze viral vs flops (AI)</b> to learn what drove views and what to change for future posts.</div></div>
   <div id="an-logs-wrap" style="margin-top:10px" hidden>
    <div class="help" style="margin-bottom:4px"><b>Saved report logs</b> (automatically used to train future clips, hooks, captions &amp; recommended post times)</div>
    <div id="an-logs" style="display:flex;flex-direction:column;gap:6px"></div>
   </div>
  </div>

  <div class="an-split">
   <div class="sub">
    <h3>Top / viral videos</h3>
    <div class="an-list" id="an-viral"><div class="an-empty">No data yet.</div></div>
   </div>
   <div class="sub">
    <h3>Underperforming videos</h3>
    <div class="an-list" id="an-flops"><div class="an-empty">No data yet.</div></div>
   </div>
  </div>

  <div class="sub">
   <h3>Best posting times by actual results (<span id="an-tz">Asia/Kolkata</span>)</h3>
   <div class="an-slots" id="an-slots"><div class="an-empty">Refresh data to compute winning posting times.</div></div>
  </div>

  <div class="sub">
   <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:6px">
    <h3 style="margin:0">All videos</h3>
    <div class="an-filt">
     <input type="text" id="an-search" placeholder="Search title or account…">
     <select id="an-sort">
      <option value="score">Sort: Viral score</option>
      <option value="views_desc">Sort: Highest views</option>
      <option value="views_asc">Sort: Lowest views</option>
      <option value="er_desc">Sort: Engagement %</option>
      <option value="recent">Sort: Newest first</option>
     </select>
    </div>
   </div>
   <div class="an-tbl-wrap">
    <table class="an-tbl">
     <thead>
      <tr>
       <th>Video</th>
       <th>Account</th>
       <th>Status</th>
       <th class="num">Views</th>
       <th class="num">Likes</th>
       <th class="num">Comments</th>
       <th class="num">Shares/Saves</th>
       <th class="num">Eng %</th>
       <th class="num">vs Median</th>
      </tr>
     </thead>
     <tbody id="an-tbody"><tr><td colspan="9" class="help">No videos synced yet.</td></tr></tbody>
    </table>
   </div>
  </div>

  <div class="help" id="an-notes" hidden></div>
 </div>
</section>
"""

JS = r"""
(()=>{
const an$=s=>document.querySelector(s);
const anEsc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const anNum=n=>Number(n||0).toLocaleString();
const anGet=async u=>{const r=await fetch(u);const d=await r.json().catch(()=>({}));if(!r.ok||d.ok===false)throw new Error(d.error||("HTTP "+r.status));return d};
const anPost=async(u,b)=>{const r=await fetch(u,{method:"POST",headers:{"X-Review":"1","Content-Type":"application/json"},body:JSON.stringify(b||{})});const d=await r.json().catch(()=>({}));if(!r.ok||d.ok===false)throw new Error(d.error||("HTTP "+r.status));return d};
const anMsg=(t,k)=>{const e=an$("#an-msg");if(e){e.textContent=t||"";e.className="cmsg "+(k||"")}};

let anState=null, anAcct="all", anLoaded=false;

function anPlatTag(p){
 return p==="instagram"?`<span class="an-plat-ig">IG</span>`:`<span class="an-plat-yt">YT</span>`;
}
function anTierBadge(t){
 const map={viral:"ok",rising:"warn",underperforming:"bad",normal:""};
 const lbl={viral:"viral",rising:"rising",underperforming:"low",normal:"normal"};
 return `<span class="badge ${map[t]||""}">${anEsc(lbl[t]||t||"normal")}</span>`;
}
function anRenderAccounts(d){
 const box=an$("#an-accts");if(!box)return;
 const accts=d.accounts||[];
 const totalViews=accts.reduce((s,a)=>s+Number(a.total_views||0),0);
 const totalVideos=accts.reduce((s,a)=>s+Number(a.video_count||0),0);
 const totalViral=accts.reduce((s,a)=>s+Number(a.viral_count||0),0);
 let html=`<button type="button" class="an-acct${anAcct==="all"?" on":""}" data-anacct="all">
  <div class="r1"><b>All accounts</b><span class="badge ok">${accts.length}</span></div>
  <div class="subt"><span>${anNum(totalViews)} views</span><span>${totalViral} viral · ${totalVideos} vids</span></div>
 </button>`;
 for(const a of accts){
  const sub=a.followers!=null?`${anNum(a.followers)} subs`:(a.video_count?`${a.video_count} vids`:"not synced");
  html+=`<button type="button" class="an-acct${anAcct===a.id?" on":""}" data-anacct="${anEsc(a.id)}">
   <div class="r1"><b>${anEsc(a.name||a.id)}</b>${anPlatTag(a.platform)}</div>
   <div class="subt"><span>${anEsc(sub)}</span><span>${a.viral_count?`${a.viral_count} viral`:(a.error?"error":anNum(a.total_views||0)+" views")}</span></div>
  </button>`;
 }
 box.innerHTML=html;
}
function anRenderKpis(d){
 const t=d.totals||{};
 const cards=[
  ["Views",anNum(t.views),""],
  ["Likes",anNum(t.likes),""],
  ["Comments",anNum(t.comments),""],
  ["Shares + Saves",anNum((t.shares||0)+(t.saves||0)),""],
  ["Followers / Subs",t.followers!=null?anNum(t.followers):"—","acc"],
  ["Avg Eng %",(Number(t.avg_engagement_rate||0)).toFixed(2)+"%","acc"],
  ["Viral",anNum(t.viral),"ok"],
  ["Underperforming",anNum(t.underperforming),"bad"],
 ];
 an$("#an-kpis").innerHTML=cards.map(([l,v,c])=>`<div class="an-kpi"><div class="lbl">${anEsc(l)}</div><div class="val ${c}">${anEsc(v)}</div></div>`).join("");
}
function anRenderStudy(d){
 const scope=an$("#an-study-scope"), meta=an$("#an-study-meta"), body=an$("#an-study-body");
 const accts=d.accounts||[];
 const sel=anAcct==="all"?"All accounts":((accts.find(a=>a.id===anAcct)||{}).name||anAcct);
 scope.textContent=sel;
 const st=d.study;
 if(!st){
  meta.textContent="";
  body.innerHTML=`<div class="an-empty">No study saved for <b>${anEsc(sel)}</b> yet. Click <b>Analyze viral vs flops (AI)</b> to generate insights.</div>`;
  return;
 }
 meta.textContent=(st.ai_used?"AI analysis":"Baseline stats")+(st.created_at?" · "+String(st.created_at).slice(0,16).replace("T"," "):"");
 const mkList=arr=>(arr||[]).map(x=>`<li>${anEsc(x)}</li>`).join("")||"<li>—</li>";
 body.innerHTML=`
  <div class="help" style="margin-bottom:8px;color:var(--txt)">${anEsc(st.summary||"")}</div>
  <div class="an-study-grid">
   <div class="an-study-box"><h4>Why viral videos worked</h4><p>${anEsc(st.why_viral||"—")}</p></div>
   <div class="an-study-box"><h4>Why lower videos underperformed</h4><p>${anEsc(st.why_underperformed||"—")}</p></div>
   <div class="an-study-box"><h4>Winning patterns to reuse</h4><ul>${mkList(st.winning_patterns)}</ul></div>
   <div class="an-study-box"><h4>Action plan for next posts</h4><ul>${mkList(st.action_plan)}</ul></div>
  </div>`;
}
function anVideoCard(v){
 const cls=v.tier||"normal";
 const reasons=(v.reasons||[]).map(r=>`<span class="an-chip">${anEsc(r)}</span>`).join("");
 return `<div class="an-vcard ${anEsc(cls)}">
  <div class="vh">
   <a class="vt" href="${anEsc(v.url||"#")}" target="_blank" rel="noopener">${anEsc(v.title||"Untitled")}</a>
   ${anTierBadge(v.tier)}
  </div>
  <div class="vm">
   <span>${anPlatTag(v.platform)} ${anEsc(v.account_name||"")}</span>
   <span><b>${anNum(v.views)}</b> views</span>
   <span><b>${anNum(v.likes)}</b> likes</span>
   <span><b>${anNum(v.comments)}</b> cmts</span>
   <span>${Number(v.engagement_rate||0).toFixed(1)}% ER</span>
   <span>${Number(v.median_ratio||1).toFixed(1)}× median</span>
  </div>
  ${reasons?`<div class="an-chips">${reasons}</div>`:""}
 </div>`;
}
function anRenderSlots(d){
 an$("#an-tz").textContent=d.timezone||"Asia/Kolkata";
 const slots=d.best_slots||[];
 if(!slots.length){an$("#an-slots").innerHTML=`<div class="an-empty">Refresh data to compute winning posting times.</div>`;return}
 const max=Math.max(...slots.map(s=>Number(s.avg_score||0)),1);
 an$("#an-slots").innerHTML=slots.map(s=>{
  const pct=Math.max(6,Math.round((Number(s.avg_score||0)/max)*100));
  return `<div class="an-slot"><b>${anEsc(s.time_label)}</b><div class="an-sbar"><i style="width:${pct}%"></i></div><span class="help" style="text-align:right;margin:0">${anEsc(s.sample_count)} post${s.sample_count==1?"":"s"}</span></div>`;
 }).join("");
}
function anRenderTable(d){
 const q=(an$("#an-search").value||"").trim().toLowerCase();
 const sort=an$("#an-sort").value||"score";
 let rows=[...(d.videos||[])];
 if(q)rows=rows.filter(v=>String(v.title||"").toLowerCase().includes(q)||String(v.account_name||"").toLowerCase().includes(q));
 if(sort==="views_desc")rows.sort((a,b)=>(b.views||0)-(a.views||0));
 else if(sort==="views_asc")rows.sort((a,b)=>(a.views||0)-(b.views||0));
 else if(sort==="er_desc")rows.sort((a,b)=>(b.engagement_rate||0)-(a.engagement_rate||0));
 else if(sort==="recent")rows.sort((a,b)=>String(b.published_at||"").localeCompare(String(a.published_at||"")));
 else rows.sort((a,b)=>(b.score||0)-(a.score||0));
 const tb=an$("#an-tbody");
 if(!rows.length){tb.innerHTML=`<tr><td colspan="9" class="help">No matching videos.</td></tr>`;return}
 tb.innerHTML=rows.map(v=>`<tr>
  <td><a href="${anEsc(v.url||"#")}" target="_blank" rel="noopener">${anEsc(v.title||"Untitled")}</a></td>
  <td style="white-space:nowrap">${anPlatTag(v.platform)} ${anEsc(v.account_name||"")}</td>
  <td>${anTierBadge(v.tier)}</td>
  <td class="num">${anNum(v.views)}</td>
  <td class="num">${anNum(v.likes)}</td>
  <td class="num">${anNum(v.comments)}</td>
  <td class="num">${anNum((v.shares||0)+(v.saves||0))}</td>
  <td class="num">${Number(v.engagement_rate||0).toFixed(1)}%</td>
  <td class="num">${Number(v.median_ratio||1).toFixed(1)}×</td>
 </tr>`).join("");
}
function anRender(d){
 anState=d;
 const t=d.totals||{};
 an$("#an-sum").textContent=` · ${anNum(t.videos||0)} videos · ${anNum(t.viral||0)} viral`;
 an$("#an-updated").innerHTML=d.last_updated
  ?`Last updated: <b>${anEsc(String(d.last_updated).slice(0,19).replace("T"," "))}</b> (${anEsc(d.timezone||"Asia/Kolkata")}). Winning slots also feed into <b>Reels → Schedule</b>.`
  :`Click <b>Refresh all accounts</b> to load live metrics from YouTube &amp; Instagram.`;
 anRenderAccounts(d);
 anRenderKpis(d);
 anRenderStudy(d);
 an$("#an-viral").innerHTML=(d.viral_videos||[]).map(anVideoCard).join("")||`<div class="an-empty">No viral videos yet.</div>`;
 an$("#an-flops").innerHTML=(d.underperforming_videos||[]).map(anVideoCard).join("")||`<div class="an-empty">No underperforming videos yet.</div>`;
 anRenderSlots(d);
 anRenderTable(d);
 const notes=d.notes||[], nb=an$("#an-notes");
 nb.hidden=!notes.length;
 nb.textContent=notes.length?"API notes: "+notes.join(" | "):"";
 const logs=d.study_logs||[], lw=an$("#an-logs-wrap"), lb=an$("#an-logs");
 if(lw&&lb){
  lw.hidden=!logs.length;
  lb.innerHTML=logs.slice(0,10).map(l=>`<div class="an-vcard" style="padding:7px 10px">
   <div class="vh"><b style="font-size:12px">${anEsc(l.scope||"all")} · ${anEsc(String(l.created_at||"").slice(0,19).replace("T"," "))}</b><span class="badge ${l.ai_used?"ok":""}">${l.ai_used?"AI":"stats"}</span></div>
   <div class="help" style="margin:0">${anEsc((l.summary||"").slice(0,160))}</div>
  </div>`).join("");
 }
}
async function loadAnalytics(acct){
 if(acct)anAcct=acct;
 try{
  const d=await anGet("/api/analytics?account="+encodeURIComponent(anAcct));
  anLoaded=true;anRender(d);
 }catch(e){anMsg(e.message,"bad")}
}
an$("#an-accts").addEventListener("click",e=>{
 const b=e.target.closest("[data-anacct]");if(!b)return;
 loadAnalytics(b.dataset.anacct);
});
an$("#an-refresh-btn").addEventListener("click",async()=>{
 const b=an$("#an-refresh-btn");b.disabled=true;anMsg("Refreshing all accounts…");
 try{
  await anPost("/api/analytics/refresh",{timezone:"Asia/Kolkata"});
  await loadAnalytics(anAcct);
  anMsg("Updated!","ok");
 }catch(e){anMsg(e.message,"bad")}finally{b.disabled=false}
});
an$("#an-study-btn").addEventListener("click",async()=>{
 const b=an$("#an-study-btn");b.disabled=true;anMsg("Analyzing viral vs flops…");
 try{
  await anPost("/api/analytics/study",{account:anAcct});
  await loadAnalytics(anAcct);
  anMsg("Study saved!","ok");
 }catch(e){anMsg(e.message,"bad")}finally{b.disabled=false}
});
an$("#an-search").addEventListener("input",()=>{if(anState)anRenderTable(anState)});
an$("#an-sort").addEventListener("change",()=>{if(anState)anRenderTable(anState)});

const navLink=document.querySelector('#cp-nav a[data-sec="analytics"]');
if(navLink)navLink.addEventListener("click",()=>{if(!anLoaded)loadAnalytics(anAcct)});
window.addEventListener("hashchange",()=>{if(location.hash==="#settings/analytics")loadAnalytics(anAcct)});
if(location.hash==="#settings/analytics")loadAnalytics(anAcct);
})();
"""
