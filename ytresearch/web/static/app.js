"use strict";
const $=id=>document.getElementById(id);
const API="/api/v1", page=document.body.dataset.page, detailKey=$("detail")?.dataset.job;
const prefix=detailKey?"/jobs/"+encodeURIComponent(detailKey):"";
const activeStates=new Set(["PREPARING","RUNNING_AGY","EXPORTING","PACKAGING"]);
const waitingStates=new Set(["QUEUED_PREPARE","WAITING_APPROVAL","QUEUED_RUN"]);
const stateNames={QUEUED_PREPARE:"준비 대기",PREPARING:"영상 준비 중",WAITING_APPROVAL:"실행 승인 대기",QUEUED_RUN:"AGY 실행 대기",RUNNING_AGY:"AI 분석 중",EXPORTING:"연구 자료 생성 중",PACKAGING:"ZIP 검증 중",REVIEW_REQUIRED:"결과 검토 필요",BLOCKED:"작업 차단",CANCELLED:"취소됨"};
const stateHelp={QUEUED_PREPARE:"작업이 등록되었습니다. Worker가 처리할 때까지 기다립니다.",PREPARING:"영상 다운로드 및 준비 계약을 확인합니다.",WAITING_APPROVAL:"준비된 계획을 확인하고 별도로 AGY 실행을 승인하세요.",QUEUED_RUN:"실행 승인 기록이 저장되었습니다.",RUNNING_AGY:"AGY 응답을 수집 중입니다. 새로 제출하지 마세요.",EXPORTING:"기존 응답을 연구 자료로 변환합니다.",PACKAGING:"ZIP 및 연구 파일의 무결성을 확인합니다.",REVIEW_REQUIRED:"추출 결과의 원문 정확도 검토가 필요합니다.",BLOCKED:"준비 또는 실행 조건이 충족되지 않았습니다.",CANCELLED:"대기 작업이 취소되었습니다."};
const errorNames={YOUTUBE_AUTH_REQUIRED:"YouTube 인증이 필요합니다. 관리자 인증 설정을 확인하고 기존 작업을 재실행하지 마세요.",YOUTUBE_AUTH_CREDENTIAL_UNAVAILABLE:"YouTube 인증정보를 읽을 수 없습니다. 관리자에게 등록 상태 확인을 요청하세요.",YOUTUBE_AUTH_CREDENTIAL_INVALID:"YouTube 인증정보의 형식 또는 접근 권한이 올바르지 않습니다.",YOUTUBE_METADATA_NETWORK_FAILED:"YouTube 영상 정보 조회 중 네트워크 오류가 발생했습니다.",YOUTUBE_METADATA_TIMEOUT:"YouTube 영상 정보 조회 시간이 초과되었습니다.",YOUTUBE_METADATA_COMMAND_FAILED:"YouTube 영상 정보를 가져오지 못했습니다.",YOUTUBE_METADATA_RESPONSE_INVALID:"YouTube 영상 정보 응답 형식이 올바르지 않습니다.",YOUTUBE_METADATA_CONTRACT_FAILED:"영상 ID, 유형, 라이브 상태 또는 재생 시간 검증에 실패했습니다.",VIDEO_DURATION_LIMIT:"영상 길이가 현재 운영 제한을 초과합니다.",ENGINE_INDEX_PERMISSION:"Engine Git Index의 서비스 계정 읽기 권한을 확인하세요.",PRECHECK_PIN_FAILED:"Engine 고정 버전 또는 실행 환경 검증에 실패했습니다.",PRECHECK_FAILED:"영상 준비 사전 조건을 충족하지 못했습니다.",DISK_SPACE_BLOCKED:"서버 여유 저장 공간이 부족하여 중단했습니다.",LOW_MEMORY_HEADROOM_BLOCKED:"서버의 가용 메모리 또는 Swap 여유가 부족하여 중단했습니다.",EXISTING_JOB_REVIEW_REQUIRED:"같은 영상의 기존 작업 기록이 있어 검토가 필요합니다. 자동 재실행하지 않습니다.",ACQUISITION_PLAN_FAILED:"원본 영상 확보 계획 생성에 실패했습니다.",SOURCE_DOWNLOAD_FAILED:"원본 영상 다운로드 단계가 중단되었습니다.",SOURCE_DOWNLOAD_AUTH_REQUIRED:"원본 다운로드 단계에서 YouTube 인증이 요구되었습니다. 자동 재실행하지 않습니다.",SOURCE_DOWNLOAD_TIMEOUT:"원본 다운로드 시간이 초과되었습니다. 실패 기록을 보존합니다.",SOURCE_VERIFY_FAILED:"다운로드 원본의 형식, 식별자 또는 무결성 검증에 실패했습니다.",CHUNK_PREPARE_FAILED:"연구용 영상 Chunk 준비에 실패했습니다.",PLAN_REGISTER_FAILED:"준비된 미디어의 실행 계획 등록 또는 소유권 검증에 실패했습니다.",ACCESS_DENIED:"접근이 거부되었습니다. 로그인 상태를 확인하세요.",CSRF_REJECTED:"요청 출처 검증 실패. 현재 도메인에서 다시 열어 주세요.",QUEUE_FULL:"대기열 한도에 도달했습니다.",ACCEPTANCE_VIDEO_ONLY:"현재 승인된 단일 인수 영상만 등록하거나 실행할 수 있습니다.",UNSUPPORTED_URL:"지원되는 YouTube 영상 URL을 입력하세요.",DOWNLOAD_CONSENT_REQUIRED:"다운로드 동의가 필요합니다.",AGY_CONSENT_REQUIRED:"정확한 계획과 실행 동의가 필요합니다.",PLAN_CHANGED:"실행 계획이 변경되었습니다. 다시 확인하세요.",APPROVAL_ALREADY_CONSUMED:"기존 승인 기록이 있습니다. 재실행하지 마세요.",GATE0_OR_OPERATION_DISABLED:"현재 실제 실행 설정이 꺼져 있습니다.",USAGE_UNAVAILABLE:"사용량 조회에 실패했습니다. 기존 관측값을 유지합니다.",EXPORT_INTEGRITY_BLOCKED:"Export 무결성 검증 실패. 자료 열람을 중단합니다.",ZIP_INTEGRITY_BLOCKED:"ZIP 검증 실패. 운영자 확인이 필요합니다.",ARTIFACT_MISSING:"등록된 자료를 찾을 수 없습니다.",ARTIFACT_TOO_LARGE:"개별 파일 열람 한도를 초과했습니다. 전체 ZIP을 사용하세요.",INVALID_PNG:"이미지 형식 또는 무결성이 올바르지 않습니다.",INVALID_TEXT:"텍스트 인코딩을 확인할 수 없습니다.",PREVIEW_UNSUPPORTED:"이 형식은 다운로드로만 제공됩니다.",OPERATION_STOPPED_NO_RETRY:"처리가 중단되었습니다. 기존 실행 기록을 보존하고 재실행하지 마세요.",INTERRUPTED_NO_REPLAY:"Worker 중단 기록이 있습니다. 자동 재실행하지 않습니다.",QUOTA_STOPPED_NO_RETRY:"할당량 조건 때문에 중단되었습니다. 전송하지 않은 Chunk는 이어서 실행할 수 있습니다.",INTERRUPTED_BEFORE_EXTERNAL:"외부 요청을 보내기 전에 Worker가 중단되었습니다.",CHUNK_RESULT_UNCERTAIN:"전송한 Chunk의 결과를 확인할 수 없습니다. 해당 Chunk는 다시 보내지 않습니다.",CHUNK_FAILED_NO_RETRY:"일부 Chunk의 결과를 확보하지 못했습니다. 해당 구간은 결과에서 빠져 있으며 다시 보내지 않습니다.",RUN_INCOMPLETE_CAN_CONTINUE:"실행이 끝까지 완료되지 않았습니다. 전송하지 않은 Chunk를 이어서 실행하거나 확보한 응답으로 연구 자료를 만들 수 있습니다.",EXPORT_FAILED:"확보한 응답을 연구 자료로 만드는 단계가 실패했습니다. 응답은 보존되어 있습니다.",HOLD_ACTIVE:"결과가 확인되지 않은 실행이 있어 대기열이 멈춰 있습니다. 해당 작업의 보류를 먼저 해제하세요.",HOLD_NOT_ACTIVE:"이미 해제되었거나 보류 상태가 아닙니다.",HOLD_CONFIRMATION_REQUIRED:"남아 있는 실행 프로세스가 없는지 확인해야 합니다.",CANNOT_CONTINUE:"현재 상태에서는 이어서 실행할 수 없습니다.",NOTHING_TO_CONTINUE:"이어서 실행할 Chunk가 없습니다.",MP4_REQUIRED:"MP4 형식의 영상 파일만 등록할 수 있습니다.",UPLOAD_TOO_LARGE:"파일이 현재 원본 크기 한도를 초과합니다.",UPLOAD_IN_PROGRESS:"다른 파일을 업로드하고 있습니다. 끝난 뒤 다시 시도하세요.",UPLOAD_NOT_SUPPORTED:"현재 운영 프로파일은 MP4 업로드를 지원하지 않습니다.",JOB_NOT_FOUND:"작업을 찾을 수 없습니다.",STATE_CHANGED:"작업 상태가 변경되었습니다. 새로고침한 뒤 확인하세요.",CANNOT_CANCEL:"이미 실행 중이거나 종료된 작업은 취소할 수 없습니다.",NETWORK:"서버 연결에 실패했습니다. 실행 버튼을 반복하지 말고 상태를 확인하세요."};
const label=s=>stateNames[s]||s||"미확인";
const stateLabel=j=>j.state==="REVIEW_REQUIRED"&&j.error?"처리 중단 · 검토 필요":label(j.state);
const el=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=String(text);if(cls)n.className=cls;return n;};
const set=(id,v)=>{if($(id))$(id).textContent=String(v);};
const hide=(id,value)=>{if($(id))$(id).hidden=value;};
const disable=(id,value)=>{if($(id))$(id).disabled=value;};
const message=e=>{const code=e?.message||String(e);set("message",(errorNames[code]||code));hide("message",false);};
const clearMessage=()=>hide("message",true);
const err=code=>new Error(code);
const again=j=>j.can_register_again?" 외부 요청 전에 중단되었으므로 같은 영상을 다시 등록할 수 있습니다.":"";
const failure=j=>j.error?(errorNames[j.error]||j.error)+again(j):"";
const jobName=(j,title=j.title)=>[title,j.video_id].filter(Boolean).join(" · ")||"업로드한 MP4";
const fixed=(x,n=2)=>typeof x==="number"&&Number.isFinite(x)?x.toFixed(n):"미확인";
const mb=x=>typeof x==="number"&&Number.isFinite(x)?fixed(x/1e6)+" MB":"미확인";
function timecode(ms){if(typeof ms!=="number"||!Number.isFinite(ms)||ms<0)return "미확인";const s=Math.floor(ms/1000);return String(Math.floor(s/60)).padStart(2,"0")+":"+String(s%60).padStart(2,"0")+"."+String(Math.floor(ms%1000)).padStart(3,"0");}
function duration(ms){return typeof ms==="number"&&Number.isFinite(ms)?fixed(ms/1000,3)+"초":"미확인";}
function pref(k,fallback){try{return localStorage.getItem("ytr."+k)||fallback;}catch{return fallback;}}
function savePref(k,v){try{localStorage.setItem("ytr."+k,v);}catch{}}
function choice(k,values,def){const v=pref(k,def);return values.includes(v)?v:def;}
let zone=choice("timezone",["Asia/Seoul","UTC","local"],"Asia/Seoul");
function date(v){if(!v)return "미확인";const d=new Date(v);if(Number.isNaN(+d))return "미확인";return new Intl.DateTimeFormat("ko-KR",{dateStyle:"medium",timeStyle:"short",...(zone==="local"?{}:{timeZone:zone})}).format(d)+(zone==="Asia/Seoul"?" KST":zone==="UTC"?" UTC":"");}
function resetRemaining(v){if(!v)return "미확인";const ms=Date.parse(v)-Date.now();if(!Number.isFinite(ms))return "미확인";if(ms<=0)return "초기화 예정 시각 지남 · 재조회 필요";let min=Math.ceil(ms/60000);return Math.floor(min/1440)+"일 "+Math.floor(min%1440/60)+"시간 "+min%60+"분 남음";}
function initPrefs(){for(const [id,values,def,attr] of [["theme",["system","light","dark"],"system","theme"],["density",["comfortable","compact"],"comfortable","density"],["timezone",["Asia/Seoul","UTC","local"],"Asia/Seoul",null]]){const v=choice(id,values,def);$(id).value=v;if(attr)document.documentElement.dataset[attr]=v;$(id).addEventListener("change",()=>{const x=$(id).value;if(!values.includes(x))return;savePref(id,x);if(attr)document.documentElement.dataset[attr]=x;else{zone=x;renderQuota();if(lastJobs)renderJobs(lastJobs);if(current){renderDetail(current);renderEvents();renderResult(current);}}});}}
function openDialog(id){const d=$(id);if(d&&!d.open)d.showModal();}
function closeDialog(id){const d=$(id);if(d?.open)d.close();}
for(const id of ["help","settings"])$(id+"-open").addEventListener("click",()=>openDialog(id+"-dialog"));
document.querySelectorAll("[data-close]").forEach(b=>b.addEventListener("click",()=>closeDialog(b.dataset.close)));
async function copy(value){if(typeof value!=="string"||!value.length)throw err("복사할 자료가 없습니다.");if(!navigator.clipboard?.writeText)throw err("클립보드 권한을 확인하세요.");await navigator.clipboard.writeText(value);}
async function request(path,body,text=false){
 const options={cache:"no-store",credentials:"same-origin"};
 if(body!==undefined)Object.assign(options,{method:"POST",headers:{"Content-Type":"application/json","X-YTR-Action":"1"},body:JSON.stringify(body)});
 let res;
 try{res=await fetch(API+path,options);}catch{throw err("NETWORK");}
 if(!res.ok){let j;try{j=await res.json();}catch{}throw err(j?.detail?.code||("HTTP "+res.status));}
 return text?res.text():res.json();
}
const inFlight=new Map();
function once(key,fn){if(inFlight.has(key))return inFlight.get(key);const p=Promise.resolve().then(fn).finally(()=>inFlight.delete(key));inFlight.set(key,p);return p;}
const actions=new Set();
function action(id,fn){const node=$(id);if(!node)return;node.addEventListener("click",async()=>{if(actions.has(id))return;actions.add(id);node.disabled=true;clearMessage();try{await fn();}catch(e){message(e);}finally{actions.delete(id);node.disabled=false;controls();if(id==="previous"||id==="next"){disable("previous",offset===0);disable("next",(lastJobs?.length||0)<50);}for(const kind of Object.keys(texts))if(id===kind+"-prev"||id===kind+"-next")showText(kind);if(id==="gallery-prev"||id==="gallery-next"){const n=listing?.items.filter(x=>x.category==="visual").length||0;disable("gallery-prev",galleryPage===0);disable("gallery-next",galleryPage+1>=Math.max(1,Math.ceil(n/12)));}if(id==="files-prev"||id==="files-next"){const n=listing?.items.filter(x=>x.name.toLowerCase().includes($("file-search").value.toLowerCase())).length||0;disable("files-prev",filePage===0);disable("files-next",filePage+1>=Math.max(1,Math.ceil(n/20)));}}});}
function fact(host,items){if(!host)return;host.replaceChildren();for(const [k,v] of items)host.append(el("dt",k),el("dd",v??"미확인"));}
function buttonNode(text,fn,cls="secondary"){const b=el("button",text,cls);b.type="button";b.addEventListener("click",async()=>{if(b.disabled)return;b.disabled=true;try{await fn();}catch(e){message(e);}finally{b.disabled=false;}});return b;}
function anchor(text,url,cls="button secondary"){const a=el("a",text,cls);a.href=url;return a;}
let health=null,current=null,lastJobs=null,quotaData=null,quotaFailed=false,eventsData=[],eventOffset=0,eventHasMore=false;
let shownPlan=null,shownLeft=null,shownResult=null,offset=0,filterState={q:"",state:"",sort:"created_desc"},tab="overview";
let preparing=false,uploading=false,approvalBusy=false,healthFailed=false;
function controls(){
 const live=health?.live_config_enabled===true&&!healthFailed;
 disable("prepare",!live||preparing);
 disable("upload-button",!live||uploading);
 disable("refresh",!live||actions.has("refresh"));
 disable("resume",!live||actions.has("resume")||!current?.can_continue||!$("continue-consent")?.checked);
 disable("release-hold",actions.has("release-hold")||!current?.hold||!$("hold-consent")?.checked);
 disable("approve",!live||approvalBusy||actions.has("approve")||current?.state!=="WAITING_APPROVAL"||!current?.plan||!$("agy-consent")?.checked||!$("credits-consent")?.checked);
 if($("prepare-status"))set("prepare-status",preparing?"영상 등록 요청 중":healthFailed?"서버 연결 확인 필요":live?"준비 후 실행을 별도로 승인합니다.":"현재 신규 실행 설정이 꺼져 있습니다. 기존 결과는 작업 이력에서 열람하세요.");
}
function renderHealth(){
 set("connection",healthFailed?"연결 확인 필요":health?"API 연결 정상":"연결 확인 중");
 if(!health)return;
 const l=health.limits||{};
 set("health",healthFailed?"설정 재확인 필요":health.live_config_enabled?"실행 설정 허용":"실행 설정 차단");
 fact($("runtime-facts"),[["운영 프로파일",l.runtime_profile||"미확인"],["요청 모델",(l.model_requested||"미확인")+" / "+(l.effort_requested||"미확인")],["추가 크레딧",l.paid_credits_off_attested?"OFF 사용자 확인 기록":"OFF 확인 필요"],["영상 보존",l.media_retention==="export_only"?"검증 후 영상 비보존":l.media_retention==="retain"?"영상 보존":"미확인"],["대기열 한도",l.queue_limit??"미확인"],["동시 Worker","단일 Worker 정책"],["자동 재시도","OFF"],["OCR / ASR","OFF"]]);
 if($("limits")&&typeof l.max_duration_s==="number"){
  const min=Math.floor(l.max_duration_s/60),sec=l.max_duration_s%60;
  set("limits","최대 "+l.max_height+"p · "+min+"분"+(sec?" "+sec+"초":"")+" · 신규 청크 최대 "+l.max_attempts+"개"+(String(l.runtime_profile).startsWith("low_memory")?" · 저메모리 프로파일 · 영상 비보존":"")+" · OCR/ASR OFF");
 }
 if($("acceptance")){set("acceptance","단일 인수 영상: "+(l.acceptance_video_id||""));hide("acceptance",!l.acceptance_video_id);}
 controls();
}
async function readHealth(){return once("health",async()=>{try{health=await request("/health");healthFailed=false;}catch(e){healthFailed=true;message(e);}renderHealth();});}
function renderQuota(){
 if(!$("quota"))return;
 const host=$("quota");host.replaceChildren();
 const q=quotaData;
 if(!q?.snapshot){set("quota-status",quotaFailed?"조회 실패 · 사용량 미확인":"사용량 미확인");host.append(el("p","아직 관측된 할당량이 없습니다.","empty"));return;}
 set("quota-status",(quotaFailed?"조회 실패 · 이전 관측값":q.status==="OBSERVED"?"최근 관측":"업데이트 필요")+" · "+date(q.snapshot.captured_at));
 for(const row of q.snapshot.buckets||[]){
  const card=el("div",undefined,"quota-card");
  const pct=typeof row.remaining_fraction==="number"?row.remaining_fraction*100:null;
  const title=row.group+" · "+(row.window==="weekly"?"주간":"5시간");
  card.append(el("div",title,"quota-label"),el("div",pct===null?"미확인":fixed(pct)+"%","quota-value"));
  if(pct!==null&&pct>=0&&pct<=100){const bar=el("progress");bar.max=100;bar.value=pct;bar.setAttribute("aria-label",title+" 잔여량");card.append(bar);}
  card.append(el("small","초기화: "+date(row.reset_time)),el("small",resetRemaining(row.reset_time)));
  if(pct===0)card.append(el("small","할당량 소진","bad"));
  host.append(card);
 }
}
async function readQuota(){if(!$("quota"))return;return once("quota",async()=>{try{quotaData=await request("/usage");quotaFailed=false;}catch(e){quotaFailed=true;message(e);}renderQuota();});}
function renderJobs(rows){
 const host=$("jobs");if(!host)return;host.replaceChildren();
 if(!rows.length)host.append(el("p","표시할 작업이 없습니다. 검색 조건을 변경하거나 새 영상을 준비하세요.","empty"));
 for(const j of rows){const row=el("div",undefined,"job-row"),left=el("div",undefined,"job-main"),right=el("div",undefined,"job-actions");
  const path="/jobs/"+encodeURIComponent(j.id),ex=j.result?.export;
  left.append(anchor(jobName(j),path,"job-title-link"),el("p",(j.source_kind==="LOCAL_MP4"?"MP4 업로드 · ":"")+stateLabel(j)+" · "+date(j.created_at)),el("p",ex?duration(ex.duration_ms)+" · "+mb(ex.size_bytes):"결과 없음"));
  if(ex&&j.attempts===0&&j.frames===0)left.append(el("p","기존 Export 재사용 · 신규 시도 0회"));
  if(j.error)left.append(el("p",errorNames[j.error]||j.error,"bad"));
  if(j.url)right.append(buttonNode("URL 복사",()=>copy(j.url)));
  right.append(anchor("상세",path));
  if(ex?.integrity_verified)right.append(anchor("ZIP",API+path+"/download"));
  row.append(left,right);host.append(row);
 }
 if(page==="history"){disable("previous",offset===0);disable("next",rows.length<50);set("page-label",Math.floor(offset/50)+1+" 페이지");}
}
async function readJobs(){if(!$("jobs"))return;return once("jobs",async()=>{const params=page==="history"?new URLSearchParams({...filterState,limit:"50",offset:String(offset)}):new URLSearchParams({limit:"5",offset:"0"});try{const recent=await request("/jobs?"+params);let rows=recent;if(page==="dashboard"){const open=await request("/jobs?state=OPEN&limit=100&offset=0&sort=updated_desc");rows=[...open,...recent.filter(r=>!open.some(j=>j.id===r.id))];}if(JSON.stringify(rows)!==JSON.stringify(lastJobs)||page==="history"){lastJobs=rows;renderJobs(rows);}}catch(e){message(e);if(!lastJobs)$("jobs").replaceChildren(el("p","작업 목록을 불러오지 못했습니다. 새로고침하세요.","empty"));}});}
async function resetHistory(){await (inFlight.get("jobs")||Promise.resolve());offset=0;filterState={q:$("search").value.trim(),state:$("state-filter").value,sort:$("sort").value};await readJobs();}
$("history-filter")?.addEventListener("submit",async e=>{e.preventDefault();clearMessage();try{await resetHistory();}catch(x){message(x);}});
action("previous",async()=>{await (inFlight.get("jobs")||Promise.resolve());offset=Math.max(0,offset-50);await readJobs();});
action("next",async()=>{await (inFlight.get("jobs")||Promise.resolve());offset+=50;await readJobs();});
action("paste",async()=>{if(!navigator.clipboard?.readText)throw err("직접 URL을 붙여넣어 주세요.");$("url").value=await navigator.clipboard.readText();});
$("submit")?.addEventListener("submit",async e=>{
 e.preventDefault();if(preparing||!health?.live_config_enabled||healthFailed)return;
 if(!$("consent").checked){message(err("DOWNLOAD_CONSENT_REQUIRED"));return;}
 const url=$("url").value.trim();
 let parsed;try{parsed=new URL(url);}catch{message(err("UNSUPPORTED_URL"));return;}
 if(parsed.protocol!=="https:"||!["youtube.com","www.youtube.com","m.youtube.com","youtu.be"].includes(parsed.hostname)){message(err("UNSUPPORTED_URL"));return;}
 preparing=true;controls();clearMessage();
 try{const j=await request("/jobs",{url,confirm_download:true});location.href="/jobs/"+encodeURIComponent(j.id);}
 catch(x){message(x);}finally{preparing=false;controls();}
});
function sendFile(file){return new Promise((resolve,reject)=>{
 const x=new XMLHttpRequest();x.open("POST",API+"/uploads?title="+encodeURIComponent(file.name.slice(0,300)));
 x.setRequestHeader("Content-Type","application/octet-stream");x.setRequestHeader("X-YTR-Action","1");x.responseType="json";
 x.upload.onprogress=e=>{if(!e.lengthComputable)return;const pct=Math.floor(100*e.loaded/e.total);$("upload-progress").value=pct;set("upload-status",pct<100?"업로드 중 · "+pct+"%":"서버에서 파일을 확인하는 중");};
 x.onerror=x.onabort=()=>reject(err("NETWORK"));
 x.onload=()=>x.status>=200&&x.status<300?resolve(x.response):reject(err(x.response?.detail?.code||("HTTP "+x.status)));
 x.send(file);
});}
$("upload")?.addEventListener("submit",async e=>{
 e.preventDefault();if(uploading||!health?.live_config_enabled||healthFailed)return;
 const file=$("file").files[0];clearMessage();
 if(!file||!$("upload-consent").checked)return;
 const limit=health.limits?.upload_limit_bytes;
 if(typeof limit==="number"&&file.size>limit){message(err("UPLOAD_TOO_LARGE"));return;}
 uploading=true;controls();hide("upload-progress",false);
 try{const j=await sendFile(file);location.href="/jobs/"+encodeURIComponent(j.id);}
 catch(x){message(x);set("upload-status","업로드가 완료되지 않았습니다.");}finally{uploading=false;hide("upload-progress",true);controls();}
});
action("refresh",async()=>{try{await request("/usage/refresh",{});await readQuota();}catch(e){quotaFailed=true;renderQuota();throw e;}});
function renderStepper(j){
 const host=$("stepper");if(!host)return;host.replaceChildren();
 const names=["작업 등록",j.source_kind==="LOCAL_MP4"?"영상 준비":"영상 다운로드 및 준비","AGY 실행 승인","시청각 정보 추출","Export 생성","ZIP 생성 및 무결성 검증"];
 const at={QUEUED_PREPARE:0,PREPARING:1,WAITING_APPROVAL:2,QUEUED_RUN:3,RUNNING_AGY:3,EXPORTING:4,PACKAGING:5}[j.state];
 const observed=new Set(eventsData.map(e=>e.stage));
 for(let i=0;i<names.length;i++){
  let done=typeof at==="number"&&i<at;
  if(typeof at!=="number"){
   done=i===0||i===1&&!!j.plan||i===2&&observed.has("QUEUED_RUN")||i===3&&j.verified_prompt_frames>0||i===4&&!!j.result||i===5&&!!j.result?.export?.integrity_verified;
  }
  // Reuse does not imply a fresh AGY attempt or retirement.
  const li=el("li",undefined,done?"done":i===at?"current":"");
  li.append(el("span",done?"✓":String(i+1),"step-dot"),el("span",names[i]+(done?" · 확인":i===at?" · 현재":"")));
  if(i===at)li.setAttribute("aria-current","step");host.append(li);
 }
}
function chunkProgress(j){
 const total=j.plan?.indices?.length;if(!total)return "계획 없음";
 const states=Object.values(j.chunks||{});
 return "계획 "+total+" · 확보 "+states.filter(s=>s==="CAPTURED").length+" · 전송 후 미확보 "+states.filter(s=>s!=="CAPTURED").length;
}
function chunkRows(j,only){return (j.plan?.chunks||[]).filter(c=>!only||only.includes(c.index)).map(c=>el("div","Chunk "+c.index+" · "+timecode(c.start_ms)+" – "+timecode(c.end_ms)+" · "+mb(c.media_size_bytes),"chunk"));}
function renderContinue(j){
 const left=j.remaining_chunks||[];
 if(!j.can_continue||JSON.stringify(left)!==shownLeft)$("continue-consent").checked=false;
 shownLeft=JSON.stringify(left);
 hide("continue",!j.can_continue);
 set("continue-text",left.length?"아직 전송하지 않은 Chunk "+left.length+"개만 실행합니다. 이미 전송한 Chunk는 다시 보내지 않습니다.":"AGY에 새로 전송하지 않고, 확보한 응답으로 연구 자료만 다시 만듭니다.");
 set("continue-label",left.length?"남은 Chunk 범위, 영상 전송 권한, 추가 유료 크레딧 OFF를 확인했습니다.":"새 전송 없이 연구 자료를 다시 만드는 데 동의합니다.");
 $("continue-chunks").replaceChildren(...chunkRows(j,left));
 if(!j.hold)$("hold-consent").checked=false;
 hide("hold",!j.hold);
}
function renderDetail(j){
 if(!$("detail"))return;
 set("job-title",jobName(j,listing?.title&&listDigest===j.result?.export?.zip_sha256?listing.title:j.title));set("job-meta","등록 "+date(j.created_at)+" · 변경 "+date(j.updated_at));
 set("state",stateLabel(j));set("state-description",j.error?failure(j):j.download_available&&j.attempts===0&&j.frames===0?"기존 Export 재사용 · 신규 시도 0회. 내용 정확도 검토가 필요합니다.":stateHelp[j.state]||"상태를 확인하세요.");
 set("state-error",failure(j));hide("state-error",!j.error);
 fact($("job-facts"),[["신규 프로그램 시도 예약",j.reserved_dispatches??j.attempts??0],["확인된 전송 프레임",j.verified_prompt_frames??j.frames??0],["현재 Chunk",j.current_chunk??"없음"],["Chunk 진행",chunkProgress(j)],["공급자 내부 호출","미확인"]]);
 renderStepper(j);
 if(shownPlan!==j.plan_sha256||j.state!=="WAITING_APPROVAL"){$("agy-consent").checked=false;$("credits-consent").checked=false;}
 shownPlan=j.plan_sha256;
 hide("approval",j.state!=="WAITING_APPROVAL"||!j.plan);
 hide("cancel",!waitingStates.has(j.state));
 if(j.plan){
  const p=j.plan;fact($("plan-facts"),[["영상 길이",duration(p.duration_ms)],["요청 모델",p.model_requested+" / "+p.effort_requested],["신규 시도 한도",p.indices?.length??"미확인"],["추가 크레딧","OFF 필수"],["계획 SHA-256",j.plan_sha256]]);
  $("chunks").replaceChildren(...chunkRows(j));
  set("plan",JSON.stringify({plan_sha256:j.plan_sha256,plan:p},null,2));
 }
 renderContinue(j);
 hide("result",!j.download_available);
 if(j.download_available)renderResult(j);
 controls();
}
function renderEvents(){
 const host=$("events");if(!host)return;host.replaceChildren();
 const retirement=eventsData.find(e=>e.event_code==="MEDIA_RETIRED_EXPORT_PRESERVED"||e.event_code==="MEDIA_RETIREMENT_REVIEW_REQUIRED");
 set("retention",retirement?retirement.event_code==="MEDIA_RETIRED_EXPORT_PRESERVED"?"영상 제거 완료 · Export 보존 (기록)":"영상 제거 검토 필요 (기록)":"영상 보존 결과 미확인 · 기록 없음");
 if(!eventsData.length)host.append(el("li","아직 표시할 이벤트가 없습니다."));
 for(const e of eventsData){const li=el("li",label(e.stage));li.append(el("small",date(e.created_at)+" · "+e.event_code));host.append(li);}
 hide("older-events",!eventHasMore);
 if(current)renderStepper(current);
}
async function readEvents(older=false){if(!detailKey)return;return once("events",async()=>{try{const o=older?eventOffset:0;const rows=await request(prefix+"/events?limit=100&offset="+o);eventsData=older?[...eventsData,...rows.filter(r=>!eventsData.some(e=>e.id===r.id))]:rows;eventOffset=o+rows.length;eventHasMore=rows.length===100;renderEvents();}catch(e){message(e);}});}
action("older-events",()=>readEvents(true));
async function readDetail(){if(!detailKey)return;return once("detail",async()=>{try{const j=await request(prefix);const changed=!current||current.updated_at!==j.updated_at||current.state!==j.state;current=j;renderDetail(j);if(changed||j.state==="REVIEW_REQUIRED"&&!eventsData.length)await readEvents();}catch(e){message(e);}});}
for(const id of ["agy-consent","credits-consent","continue-consent","hold-consent"])$(id)?.addEventListener("change",controls);
action("approve",async()=>{
 if(!current?.plan||current.state!=="WAITING_APPROVAL"||!$("agy-consent").checked||!$("credits-consent").checked||!health?.live_config_enabled||healthFailed)throw err("AGY_CONSENT_REQUIRED");
 const captured={digest:current.plan_sha256,indices:[...current.plan.indices]};
 approvalBusy=true;controls();
 try{
  const latest=await request(prefix);
  if(latest.state!=="WAITING_APPROVAL"||latest.plan_sha256!==captured.digest||JSON.stringify(latest.plan?.indices)!==JSON.stringify(captured.indices)){current=latest;$("agy-consent").checked=false;$("credits-consent").checked=false;renderDetail(latest);throw err("PLAN_CHANGED");}
  if(!confirm("준비된 영상의 AGY 전송을 승인합니다. 신규 시도 "+captured.indices.length+"회 이내이며 자동 재시도하지 않습니다. 계속하시겠습니까?"))return;
  await request(prefix+"/approve",{plan_sha256:captured.digest,chunk_indices:captured.indices,max_new_attempts:captured.indices.length,confirm_agy_execution:true});
  $("agy-consent").checked=false;$("credits-consent").checked=false;await readDetail();
 }finally{approvalBusy=false;controls();}
});
action("resume",async()=>{
 if(!current?.can_continue||!$("continue-consent").checked)throw err("AGY_CONSENT_REQUIRED");
 const left=[...current.remaining_chunks],digest=current.plan_sha256;
 if(!confirm(left.length?"전송하지 않은 Chunk "+left.length+"개의 AGY 전송을 승인합니다. 자동 재시도하지 않습니다. 계속하시겠습니까?":"새 전송 없이 연구 자료를 다시 만듭니다. 계속하시겠습니까?"))return;
 try{await request(prefix+"/continue",{plan_sha256:digest,chunk_indices:left,max_new_attempts:left.length,confirm_agy_execution:true});}
 finally{$("continue-consent").checked=false;await readDetail();}
});
action("release-hold",async()=>{
 if(!$("hold-consent").checked)throw err("HOLD_CONFIRMATION_REQUIRED");
 await request(prefix+"/release-hold",{confirm_no_running_process:true});await readDetail();
});
action("cancel",async()=>{if(!waitingStates.has(current?.state))return;if(confirm("대기 작업을 취소할까요? 자동 복구 또는 재실행하지 않습니다.")){await request(prefix+"/cancel",{});await readDetail();}});
let listing=null,listDigest=null,galleryPage=0,filePage=0,imageObserver=null,imageQueue=[],imageActive=0,imageGeneration=0,modalImage=null;
const texts={speech:{raw:null,lines:[],page:0,target:"transcript"},report:{raw:null,lines:[],page:0,target:"report"},structure:{raw:null,lines:[],page:0,target:"structure-text"}};
function resetResult(){listing=null;listDigest=null;galleryPage=0;filePage=0;imageGeneration++;imageQueue=[];imageObserver?.disconnect();for(const t of Object.values(texts)){t.raw=null;t.lines=[];t.page=0;}for(const t of ["speech","report","structure"])set(texts[t].target,"자료를 불러옵니다.");if($("file-preview")){$("file-preview").hidden=true;$("file-preview").textContent="";}}
function metric(host,k,v){const box=el("div",undefined,"metric");box.append(el("span",k),el("strong",v));host.append(box);}
function renderResult(j){
 const r=j.result,e=r?.export,u=r?.usage;if(!e)return;
 if(shownResult!==e.zip_sha256){shownResult=e.zip_sha256;resetResult();if(tab!=="overview")void loadTab(tab).catch(message);}
 const host=$("metrics");host.replaceChildren();
 for(const [k,v] of [["영상 길이",duration(e.duration_ms)],["음성 미확보",duration(e.speech_missing_ms)],["화면 미관측",duration(e.visual_unobserved_ms)],["Artifact",e.artifact_count+"개"],["PNG",e.image_count+"개"],["ZIP",mb(e.size_bytes)],["무결성 기록",e.integrity_verified?"검증 기록 있음":"미확인"],["프로그램 시도",u?.program_prompt_attempts??"미확인"],["전송 프레임",u?.program_prompt_frames_written??"미확인"]])metric(host,k,v);
 if(typeof e.duration_ms==="number"&&e.duration_ms>0&&typeof e.visual_unobserved_ms==="number"&&e.visual_unobserved_ms>=0&&e.visual_unobserved_ms<=e.duration_ms)metric(host,"화면 관측 범위",fixed(100*(1-e.visual_unobserved_ms/e.duration_ms))+"%");
 $("download").href=API+prefix+"/download";
 const comp=$("usage-comparison");comp.replaceChildren();
 for(const snap of [["실행 전",u?.before],["실행 후",u?.after]])comp.append(el("p",snap[0]+" · "+date(snap[1]?.captured_at),"muted"));
 const keys=new Set();for(const snap of [u?.before,u?.after])for(const b of snap?.buckets||[])keys.add(JSON.stringify([b.group,b.window]));
 if(!keys.size)comp.append(el("p","작업별 공급자 관측값 없음.","empty"));
 for(const k of keys){const [group,window]=JSON.parse(k);const box=el("div",undefined,"quota-comparison");box.append(el("strong",group+" · "+(window==="weekly"?"주간":"5시간")));
  for(const [n,snap] of [["실행 전",u?.before],["실행 후",u?.after]]){const row=snap?.buckets?.find(b=>b.group===group&&b.window===window);box.append(el("p",n+" · "+(row?fixed(row.remaining_fraction*100)+"%":"미확인")));if(row){const bar=el("progress");bar.max=100;bar.value=row.remaining_fraction*100;bar.setAttribute("aria-label",group+" "+window+" "+n);box.append(bar);}}
  const delta=u?.observed_delta?.find(b=>b.group===group&&b.window===window)?.observed_delta_pp;
  box.append(el("p","관측 감소: "+(typeof delta==="number"?fixed(delta)+"%p":"비교 불가")));comp.append(box);}
}
const fileURL=(item,download=false)=>API+prefix+"/artifacts/"+encodeURIComponent(item.artifact_id)+(download?"?download=true":"");
async function ensureListing(){
 if(listing&&listDigest===shownResult)return listing;
 const expected=shownResult;
 return once("listing",async()=>{const data=await request(prefix+"/artifacts");if(expected!==shownResult)throw err("결과가 변경되었습니다. 새로고침하세요.");listing=data;listDigest=expected;if(data.title)set("job-title",jobName(current,data.title));return data;});
}
function splitLines(raw){return raw.split(/\r?\n/).flatMap(line=>line.length>4096?line.match(/[\s\S]{1,4096}/g)||[""]:[line]);}
function showText(kind){
 const t=texts[kind];if(t.raw===null)return;
 const q=$(kind+"-search")?.value.toLocaleLowerCase()||"";
 let rows=t.lines;
 if(kind==="report"&&$("report-section").value!==""){const start=Number($("report-section").value),next=t.heads.find(x=>x>start)??rows.length;rows=rows.slice(start,next);}
 if(q)rows=rows.filter(x=>x.toLocaleLowerCase().includes(q));
 const pages=Math.max(1,Math.ceil(rows.length/100));t.page=Math.min(t.page,pages-1);
 set(t.target,rows.slice(t.page*100,t.page*100+100).join("\n")||(q?"검색 결과 없음":"자료 없음"));
 set(kind+"-count",rows.length+"개 표시 줄 · "+(t.page+1)+"/"+pages+" 페이지");
 disable(kind+"-prev",t.page===0);disable(kind+"-next",t.page+1>=pages);
}
function prepareText(kind,raw,display=raw){const t=texts[kind];t.raw=raw;t.lines=splitLines(display);t.page=0;
 if(kind==="report"){const sel=$("report-section");sel.replaceChildren(new Option("전체 보고서",""));t.heads=[];t.lines.forEach((line,i)=>{if(/^#{1,6}\s/.test(line)){t.heads.push(i);if(sel.options.length<301)sel.append(new Option(line.replace(/^#+\s+/,"").slice(0,120),String(i)));}});}
 showText(kind);
}
async function loadText(kind){const t=texts[kind];if(t.raw!==null){showText(kind);return;}
 await once("text-"+kind,async()=>{const raw=await request(prefix+(kind==="speech"?"/transcript":"/report"),undefined,true);prepareText(kind,raw);});
 if(kind==="speech"){const l=await ensureListing();const item=l.items.find(x=>x.name==="transcript.txt");if(item?.download_supported){$("speech-download").href=fileURL(item,true);hide("speech-download",false);}}
}
for(const kind of Object.keys(texts)){
 $(kind+"-search")?.addEventListener("input",()=>{texts[kind].page=0;showText(kind);});
 action(kind+"-prev",()=>{texts[kind].page=Math.max(0,texts[kind].page-1);showText(kind);});
 action(kind+"-next",()=>{texts[kind].page++;showText(kind);});
 action(kind+"-copy",()=>copy(texts[kind].raw));
}
$("report-section")?.addEventListener("change",()=>{texts.report.page=0;showText("report");});
function pumpImages(){while(imageActive<2&&imageQueue.length){const task=imageQueue.shift();if(task.gen!==imageGeneration||tab!=="visual")continue;imageActive++;
 const img=el("img");img.alt="추출 이미지 "+task.item.name;img.decoding="async";
 const finish=ok=>{imageActive--;if(task.gen===imageGeneration){if(ok){const button=el("button");button.type="button";button.setAttribute("aria-label","이미지 확대 "+task.item.name);button.append(img);button.onclick=()=>{modalImage={img,button};$("image-full").replaceChildren(img);set("image-caption",task.item.name+" · 요청 시각 "+timecode(task.item.requested_time_ms));openDialog("image-dialog");};task.slot.replaceChildren(button);}else task.slot.replaceChildren(el("span","이미지 열람 실패","muted"));}pumpImages();};
 img.onload=()=>finish(true);img.onerror=()=>finish(false);img.src=fileURL(task.item);
 }}
$("image-dialog")?.addEventListener("close",()=>{if(modalImage){modalImage.button.append(modalImage.img);modalImage=null;}});
function renderGallery(){if(!listing)return;const host=$("gallery");host.replaceChildren();imageGeneration++;imageQueue=[];imageObserver?.disconnect();
 const images=listing.items.filter(x=>x.category==="visual").sort((a,b)=>(a.requested_time_ms??Infinity)-(b.requested_time_ms??Infinity)||a.name.localeCompare(b.name));
 const pages=Math.max(1,Math.ceil(images.length/12));galleryPage=Math.min(galleryPage,pages-1);set("gallery-page",(galleryPage+1)+"/"+pages+" · "+images.length+"개");disable("gallery-prev",galleryPage===0);disable("gallery-next",galleryPage+1>=pages);
 if(!images.length)host.append(el("p","등록된 이미지 없음.","empty"));
 const gen=imageGeneration,items=new Map();const schedule=slot=>{const item=items.get(slot);if(gen!==imageGeneration||!item||slot.dataset.queued)return;slot.dataset.queued="1";imageQueue.push({slot,item,gen});pumpImages();};
 if("IntersectionObserver" in window){const observer=new IntersectionObserver(entries=>{for(const e of entries)if(e.isIntersecting){observer.unobserve(e.target);schedule(e.target);}},{rootMargin:"100px"});imageObserver=observer;}
 for(const item of images.slice(galleryPage*12,galleryPage*12+12)){const card=el("div",undefined,"gallery-card"),slot=el("div",undefined,"image-slot");slot.append(el("span",item.preview_supported?"이미지 대기":"개별 열람 한도 초과","muted"));card.append(slot,el("small","요청 "+timecode(item.requested_time_ms)),el("small",item.name));if(item.download_supported)card.append(anchor("PNG 저장",fileURL(item,true)));host.append(card);if(item.preview_supported){items.set(slot,item);if(imageObserver)imageObserver.observe(slot);else schedule(slot);}}
}
action("gallery-prev",()=>{galleryPage=Math.max(0,galleryPage-1);renderGallery();});
action("gallery-next",()=>{galleryPage++;renderGallery();});
const structureNames={"slide.json":"슬라이드","table.json":"표","table_spans.json":"표 셀 병합","chart_labels.json":"차트 라벨","chart_axis_labels.json":"차트 축","chart_series.json":"차트 수치","diagram.json":"다이어그램","code.json":"코드","terminal.json":"터미널","formula.json":"수식","structure.json":"전체 구조"};
let structureGeneration=0;
async function loadStructure(){const selected=$("structure-select").value;const item=listing?.items.find(x=>x.artifact_id===selected);if(!item){set("structure-text","등록된 구조화 자료 없음.");return;}
 const gen=++structureGeneration;set("structure-text","자료 조회 중");
 const raw=await request(prefix+"/artifacts/"+encodeURIComponent(item.artifact_id),undefined,true);if(gen!==structureGeneration)return;
 let display=raw;if(item.name.endsWith(".json")){try{const doc=JSON.parse(raw);if(Array.isArray(doc))display=doc.length?doc.map(r=>typeof r?.start_ms==="number"?timecode(r.start_ms)+" – "+timecode(r.end_ms)+"\n"+JSON.stringify(r.values??r,null,2):JSON.stringify(r,null,2)).join("\n\n"):"추출된 항목 없음";else display=JSON.stringify(doc,null,2);}catch{display=raw;}}
 prepareText("structure",raw,display);
}
$("structure-select")?.addEventListener("change",()=>{texts.structure.raw=null;void loadStructure().catch(message);});
function renderStructure(){const sel=$("structure-select");const currentId=sel.value;sel.replaceChildren();for(const item of listing.items.filter(x=>x.category==="structure"&&x.preview_supported))sel.append(new Option(structureNames[item.name]||item.name,item.artifact_id));if([...sel.options].some(o=>o.value===currentId))sel.value=currentId;return loadStructure();}
function renderFiles(){if(!listing)return;const host=$("files");host.replaceChildren();const q=$("file-search").value.toLowerCase();const rows=listing.items.filter(x=>x.name.toLowerCase().includes(q));const pages=Math.max(1,Math.ceil(rows.length/20));filePage=Math.min(filePage,pages-1);set("files-page",(filePage+1)+"/"+pages+" · "+rows.length+"개");disable("files-prev",filePage===0);disable("files-next",filePage+1>=pages);
 set("file-integrity","Manifest SHA-256: "+listing.manifest_sha256+" · 등록 Artifact "+listing.artifact_count+"개 · 목록 검증 완료");
 for(const item of rows.slice(filePage*20,filePage*20+20)){const row=el("div",undefined,"file-row"),main=el("div",undefined,"file-main"),actions=el("div",undefined,"file-actions");main.append(el("strong",item.name),el("p",mb(item.size_bytes)),el("code",item.sha256));actions.append(buttonNode("해시 복사",()=>copy(item.sha256)));
 if(item.preview_supported&&item.category!=="visual")actions.append(buttonNode("열람",async()=>{const raw=await request(prefix+"/artifacts/"+item.artifact_id,undefined,true);set("file-preview",raw.slice(0,256000)+(raw.length>256000?"\n[미리보기 제한 — 다운로드 사용]":""));hide("file-preview",false);$("file-preview").scrollIntoView({block:"nearest"});}));
 if(item.download_supported)actions.append(anchor("저장",fileURL(item,true)));else actions.append(el("span","ZIP 사용","muted"));row.append(main,actions);host.append(row);}
 if(!rows.length)host.append(el("p","검색 결과 없음.","empty"));
}
$("file-search")?.addEventListener("input",()=>{filePage=0;renderFiles();});
action("files-prev",()=>{filePage=Math.max(0,filePage-1);renderFiles();});
action("files-next",()=>{filePage++;renderFiles();});
action("manifest-copy",()=>copy(listing?.manifest_sha256));
async function loadTab(name){if(!current?.download_available||name==="overview")return;
 if(name==="speech"||name==="report"){await loadText(name);return;}
 await ensureListing();if(tab!==name)return;
 if(name==="visual")renderGallery();else if(name==="files")renderFiles();else if(name==="structure")await renderStructure();
}
async function selectTab(name){tab=name;imageObserver?.disconnect();imageGeneration++;imageQueue=[];
 document.querySelectorAll("[data-tab]").forEach(b=>{const yes=b.dataset.tab===name;b.setAttribute("aria-selected",String(yes));b.tabIndex=yes?0:-1;hide("view-"+b.dataset.tab,!yes);});
 try{await loadTab(name);}catch(e){message(e);}
}
const tabs=[...document.querySelectorAll("[data-tab]")];
tabs.forEach((b,i)=>{b.onclick=()=>selectTab(b.dataset.tab);b.addEventListener("keydown",e=>{let j;if(e.key==="ArrowRight")j=(i+1)%tabs.length;else if(e.key==="ArrowLeft")j=(i+tabs.length-1)%tabs.length;else if(e.key==="Home")j=0;else if(e.key==="End")j=tabs.length-1;else return;e.preventDefault();tabs[j].focus();void selectTab(tabs[j].dataset.tab);});});
const timers=new Map();
function stopPoll(){for(const id of timers.values())clearTimeout(id);timers.clear();}
function schedule(name,delay,fn){if(timers.has(name))clearTimeout(timers.get(name));timers.delete(name);if(document.hidden||delay===null)return;const epoch=pollEpoch;timers.set(name,setTimeout(async()=>{timers.delete(name);if(document.hidden||epoch!==pollEpoch)return;try{await fn();}finally{if(epoch===pollEpoch)schedule(name,delayFor(name),fn);}},delay));}
function delayFor(name){if(name==="quota")return 60000;if(name==="health")return 10000;if(name==="jobs")return page==="dashboard"?10000:null;if(name==="detail")return !current?5000:activeStates.has(current.state)?3000:waitingStates.has(current.state)?5000:null;return null;}
let pollEpoch=0;
async function startPoll(){const epoch=++pollEpoch;stopPoll();if(document.hidden)return;await Promise.all([readHealth(),readQuota(),readJobs(),readDetail()]);if(epoch!==pollEpoch||document.hidden)return;for(const [name,fn] of [["health",readHealth],["quota",readQuota],["jobs",readJobs],["detail",readDetail]]){if(name==="quota"&&!$("quota")||name==="jobs"&&!$("jobs")||name==="detail"&&!detailKey)continue;schedule(name,delayFor(name),fn);}}
action("reload",async()=>{await startPoll();if(detailKey)await readEvents();if(current?.download_available&&tab!=="overview"){listing=null;for(const t of Object.values(texts))t.raw=null;await loadTab(tab);}});
document.addEventListener("visibilitychange",()=>{if(document.hidden){pollEpoch++;stopPoll();}else void startPoll();});
initPrefs();controls();void startPoll();
