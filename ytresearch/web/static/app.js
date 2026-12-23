"use strict";
const $=id=>document.getElementById(id);
const api="/api/v1";
const message=x=>{if($("message"))$("message").textContent=String(x);};
async function call(path,body){
 const opts=body===undefined?{}:{method:"POST",headers:{"Content-Type":"application/json","X-YTR-Action":"1"},body:JSON.stringify(body)};
 const res=await fetch(api+path,opts);
 if(!res.ok){let j;try{j=await res.json();}catch{}throw Error(j?.detail?.code||("HTTP "+res.status));}
 return res.json();
}
function button(id,fn){const el=$(id);if(!el)return;el.onclick=async()=>{el.disabled=true;try{await fn();}catch(e){message(e.message);}finally{el.disabled=false;}};}
async function quota(){
 const q=await call("/usage"), host=$("quota");if(!host)return;
 host.replaceChildren();
 if(!q.snapshot){host.textContent="사용량 미확인";return;}
 const time=document.createElement("small");time.textContent="조회: "+q.snapshot.captured_at;host.append(time);
 for(const b of q.snapshot.buckets){const row=document.createElement("div");row.className="quota";row.textContent=b.group+" · "+b.window+" · "+(100*b.remaining_fraction).toFixed(2)+"% · 초기화 "+(b.reset_time||"미확인");host.append(row);}
}
let offset=0;
async function jobs(){
 const host=$("jobs");if(!host)return;
 const rows=await call("/jobs?limit=50&offset="+offset);host.replaceChildren();
 for(const j of rows){const row=document.createElement("div");row.className="job";
 const a=document.createElement("a");a.href="/jobs/"+encodeURIComponent(j.id);a.textContent=j.video_id+" · "+j.state;row.append(a);
 const desc=document.createElement("p");desc.textContent=j.created_at+(j.result?" · "+(j.result.export.size_bytes/1e6).toFixed(2)+" MB":"");row.append(desc);host.append(row);}
 if($("previous"))$("previous").disabled=offset===0;
 if($("next"))$("next").disabled=rows.length<50;
}
let current=null, shown=null;
async function detail(){
 const host=$("detail");if(!host)return;
 const key=encodeURIComponent(host.dataset.job);const j=await call("/jobs/"+key);current=j;
 $("state").textContent=j.state+" · 신규 실행 예약 "+j.reserved_dispatches+" · 확인된 프롬프트 프레임 "+j.verified_prompt_frames+(j.current_chunk?" · Chunk "+j.current_chunk:"")+(j.error?" · "+j.error:"");
 $("plan").textContent=j.plan?JSON.stringify(j.plan,null,2):"";
 $("approval-label").hidden=$("approve").hidden=j.state!=="WAITING_APPROVAL";
 $("cancel").hidden=!["QUEUED_PREPARE","WAITING_APPROVAL","QUEUED_RUN"].includes(j.state);
 $("result").hidden=!j.download_available;
 if(j.download_available && shown!==j.result.export.zip_sha256){
   $("metrics").textContent=JSON.stringify(j.result,null,2);$("download").href=api+"/jobs/"+key+"/download";
   for(const name of ["report","transcript"]){const r=await fetch(api+"/jobs/"+key+"/"+name);$(name).textContent=r.ok?await r.text():"열람 불가";}
   shown=j.result.export.zip_sha256;
 }
}
button("refresh",async()=>{await call("/usage/refresh",{});await quota();});
button("previous",async()=>{offset=Math.max(0,offset-50);await jobs();});
button("next",async()=>{offset+=50;await jobs();});
button("approve",async()=>{if(!$("agy-consent").checked||!current?.plan)throw Error("실행 동의 필요");await call("/jobs/"+current.id+"/approve",{plan_sha256:current.plan_sha256,chunk_indices:current.plan.indices,max_new_attempts:current.plan.indices.length,confirm_agy_execution:true});$("agy-consent").checked=false;await detail();});
button("cancel",async()=>{if(current){await call("/jobs/"+current.id+"/cancel",{});await detail();}});
if($("submit"))$("submit").onsubmit=async e=>{e.preventDefault();const btn=e.target.querySelector("button");btn.disabled=true;try{const j=await call("/jobs",{url:$("url").value,confirm_download:$("consent").checked});location.href="/jobs/"+encodeURIComponent(j.id);}catch(err){message(err.message);}finally{btn.disabled=false;}};
async function tick(){try{if($("health")){const h=await call("/health");$("health").textContent=h.live_config_enabled?"실행 설정 허용 · 실제 준비 검증 필요":"GATE 0 미완료 / 실제 실행 차단";await quota();}await jobs();await detail();}catch(e){message(e.message);}finally{setTimeout(tick,3000);}}
tick();
