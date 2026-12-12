const $ = (s) => document.querySelector(s);
const views = ["overview","new-request","track","staff"];
let allRequests = [];

function showView(name) {
  views.forEach(v => $("#"+v).classList.toggle("active", v === name));
  document.querySelectorAll(".nav-item").forEach(b => b.classList.toggle("active", b.dataset.view === name));
  const labels = {"overview":"Overview","new-request":"New request","track":"Track a request","staff":"Staff dashboard"};
  $("#page-title").textContent = labels[name] || "Overview";
  if (name === "overview" || name === "staff") refresh();
}
document.querySelectorAll("[data-view]").forEach(b => b.addEventListener("click", () => showView(b.dataset.view)));
document.querySelectorAll("[data-go]").forEach(b => b.addEventListener("click", () => showView(b.dataset.go)));

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const urgencyPill = u => `<span class="pill ${u==="Critical"?"p-critical":u==="High"?"p-high":"p-normal"}">${esc(u)}</span>`;
const statusPill = s => `<span class="pill ${s==="Resolved"?"p-resolved":"p-open"}">${esc(s)}</span>`;

async function refresh() {
  try {
    const [r, st] = await Promise.all([fetch("/api/requests"), fetch("/api/stats")]);
    allRequests = await r.json(); const stats = await st.json();
    $("#stat-total").textContent=stats.total; $("#stat-open").textContent=stats.open;
    $("#stat-critical").textContent=stats.critical; $("#stat-resolved").textContent=stats.resolved;
    $("#recent-body").innerHTML = allRequests.slice(0,5).map(x => `<tr><td class="ticket">${esc(x.ticket)}</td><td><b>${esc(x.student_name)}</b></td><td>${esc(x.category)}</td><td>${esc(x.department)}</td><td>${urgencyPill(x.urgency)}</td><td>${statusPill(x.status)}</td></tr>`).join("") || `<tr><td colspan="6">No requests yet.</td></tr>`;
    renderStaff();
  } catch(e) { console.error(e); }
}

$("#request-form").addEventListener("submit", async e => {
  e.preventDefault();
  const f = new FormData(e.target);
  const data = Object.fromEntries(f.entries());
  data.confidential = f.has("confidential"); data.personal_assistance = f.has("personal_assistance");
  const msg = $("#form-message"); msg.textContent = "Submitting your request...";
  const res = await fetch("/api/requests", {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});
  const out = await res.json();
  if (!res.ok) { msg.textContent = out.error || "Could not submit request."; return; }
  msg.innerHTML = `✓ Request submitted. Your ID is <b>${esc(out.ticket)}</b>. Assigned to <b>${esc(out.department)}</b>. Save this ID to track your request.`;
  e.target.reset(); e.target.confidential.checked = true;
  await refresh();
});

async function trackRequest(ticket) {
  const box=$("#track-result"); box.innerHTML="";
  if (!ticket) { box.textContent="Enter a request ID."; return; }
  const res=await fetch("/api/requests/"+encodeURIComponent(ticket));
  const x=await res.json();
  if(!res.ok){box.innerHTML=`<div class="panel track-card">No request found for <b>${esc(ticket)}</b>. Check the ID and try again.</div>`;return;}
  box.innerHTML=`<div class="panel track-card"><div class="track-head"><div><h2>${esc(x.ticket)}</h2><p>${esc(x.category)} · Assigned to ${esc(x.department)}</p></div>${statusPill(x.status)}</div><p style="font-size:11px;color:#64788a;line-height:1.6;margin-top:18px">${esc(x.description)}</p><div class="timeline">${x.history.map(h=>`<div class="timeline-item"><b>${esc(h.status)}</b><small>${esc(h.created_at)}</small><p>${esc(h.note)}</p></div>`).join("")}</div></div>`;
}
$("#track-button").addEventListener("click",()=>trackRequest($("#track-id").value.trim()));
$("#track-id").addEventListener("keydown",e=>{if(e.key==="Enter")trackRequest(e.target.value.trim())});

function renderStaff(){
  if(!$("#staff-body"))return;
  const q=($("#staff-search")?.value||"").toLowerCase(), status=$("#status-filter")?.value||"";
  const rows=allRequests.filter(x=>(!status||x.status===status)&&[x.ticket,x.student_name,x.category,x.department].join(" ").toLowerCase().includes(q));
  $("#staff-body").innerHTML=rows.map(x=>`<tr><td class="ticket">${esc(x.ticket)}</td><td><b>${esc(x.student_name)}</b><br>${esc(x.student_email)}</td><td>${esc(x.category)}</td><td>${esc(x.department)}</td><td>${urgencyPill(x.urgency)}</td><td>${statusPill(x.status)}</td><td><button class="action-btn" data-ticket="${esc(x.ticket)}">Manage</button></td></tr>`).join("")||`<tr><td colspan="7">No matching requests.</td></tr>`;
  document.querySelectorAll("[data-ticket]").forEach(b=>b.addEventListener("click",()=>openDetail(b.dataset.ticket)));
}
$("#staff-search").addEventListener("input",renderStaff);
$("#status-filter").addEventListener("change",renderStaff);

async function openDetail(ticket){
  const x=allRequests.find(r=>r.ticket===ticket); if(!x)return;
  const d=$("#staff-detail"); d.classList.remove("hidden");
  d.innerHTML=`<h3>Manage request · ${esc(x.ticket)}</h3><div class="detail-grid"><div><label>Assigned department<select id="edit-dept">${["Academic Team","Counselling Team","Financial Support","Student Affairs","Hostel Administration"].map(v=>`<option ${v===x.department?"selected":""}>${v}</option>`).join("")}</select></label><label>Request status<select id="edit-status">${["Submitted","Assigned","Under review","Follow-up scheduled","Resolved"].map(v=>`<option ${v===x.status?"selected":""}>${v}</option>`).join("")}</select></label></div><div><label>Staff update / note<textarea id="edit-note" rows="4" placeholder="Add a short update for the case history..."></textarea></label><p style="font-size:10px;color:#81909e">Student: ${esc(x.student_name)} · ${esc(x.student_email)}<br>Urgency: ${esc(x.urgency)} · Confidential: ${x.confidential?"Yes":"No"}</p></div></div><button class="primary" id="save-update">Save staff update</button> <button class="action-btn" id="close-detail">Close</button><div id="save-msg" class="message"></div>`;
  $("#close-detail").onclick=()=>d.classList.add("hidden");
  $("#save-update").onclick=async()=>{
    const res=await fetch("/api/requests/"+encodeURIComponent(ticket),{method:"PATCH",headers:{"Content-Type":"application/json"},body:JSON.stringify({department:$("#edit-dept").value,status:$("#edit-status").value,note:$("#edit-note").value})});
    const out=await res.json(); $("#save-msg").textContent=out.success?"Update saved. The request history has been updated.":(out.error||"Unable to save.");
    await refresh(); openDetail(ticket);
  };
}
refresh();
