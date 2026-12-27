// Opt-in human QA reporter. No game state writes, server calls, or game frame hooks.
const DB = "templu-human-qa-v1";
const STORE = "tickets";
const root = document.createElement("div");
root.id = "templu-qa-root";
const ui = root.attachShadow({mode:"open"});
ui.innerHTML = `
<style>
:host{all:initial;position:fixed;inset:0;z-index:2147483647;pointer-events:none;font:14px/1.45 system-ui,sans-serif;color:#ece8df}
*{box-sizing:border-box} [hidden]{display:none!important} button,input,textarea,select{font:inherit}
button{cursor:pointer;color:inherit;background:#292b32;border:1px solid #565967;border-radius:7px;padding:8px 12px}
button:focus-visible,input:focus-visible,textarea:focus-visible,select:focus-visible{outline:2px solid #e2b365;outline-offset:2px}
button:disabled{opacity:.45;cursor:default} #launch{pointer-events:auto;position:absolute;bottom:max(12px,env(safe-area-inset-bottom));right:12px;background:#1a2029;box-shadow:0 2px 12px #0008}
#panel{pointer-events:auto;position:absolute;inset:8px;max-width:1000px;margin:auto;max-height:calc(100% - 16px);overflow:auto;background:#161920;border:1px solid #464958;border-radius:13px;padding:16px;box-shadow:0 10px 50px #000b}
header,.actions,.row{display:flex;gap:8px;align-items:center;flex-wrap:wrap} header{justify-content:space-between;margin-bottom:12px}h2,h3,p{margin:0}h2{font-size:20px}h3{font-size:15px}p{color:#b9bcc8} .status{min-height:20px;color:#edbf80}
#preview{position:relative;width:fit-content;max-width:100%;margin:12px auto;line-height:0;touch-action:manipulation}
#image{display:block;max-width:100%;max-height:42vh;width:auto;height:auto;cursor:crosshair;border-radius:4px}
.pin{position:absolute;transform:translate(-50%,-50%);border-radius:50%;height:20px;width:20px;background:#f15a45;border:2px solid white;color:white;font:700 10px/16px system-ui;text-align:center;pointer-events:none;box-shadow:0 1px 5px black}
.pin.draft{background:#f6c555;color:#171717}
form{display:grid;gap:8px;margin:10px 0}label{display:block;color:#d5d4d0}textarea,select{width:100%;background:#20242d;border:1px solid #565967;border-radius:6px;color:inherit;padding:8px}textarea{min-height:70px;resize:vertical} .primary{background:#c99b58;color:#161616;font-weight:700;border-color:#e5b66d}
#file{max-width:100%;color:#c6c9d1}#queue{display:grid;gap:8px;margin-top:10px}article{display:grid;grid-template-columns:86px 1fr;gap:10px;border-top:1px solid #363944;padding-top:8px}article img{display:block;width:86px;max-height:66px;object-fit:contain;border-radius:4px} article p{white-space:pre-wrap;overflow-wrap:anywhere} .meta{font-size:12px;color:#a4a9b7}#backdrop{pointer-events:auto;position:absolute;inset:0;background:#0009}
@media(max-width:480px){#panel{padding:10px}button{padding:7px 9px}#image{max-height:35vh}}
</style>
<button id="launch" type="button">Report a problem</button>
<div id="backdrop" hidden></div>
<section id="panel" role="dialog" aria-modal="true" aria-labelledby="qa-title" hidden>
<header><h2 id="qa-title">Templu QA</h2><button id="close" type="button">Back to game</button></header>
<div class="actions"><button id="capture" type="button">Capture game tab</button><label>or upload screenshot <input id="file" type="file" accept="image/png,image/jpeg,image/webp"></label></div>
<p id="help">Capture the current Templu tab, or paste/upload a screenshot. Click the exact problem on the frozen image, add a note, then save the ticket. Only the selected screenshot is stored locally.</p>
<p id="status" class="status" role="status"></p>
<div id="preview" hidden><img id="image" alt="Frozen gameplay screenshot; select where the problem occurred"></div>
<form id="form" hidden>
<p id="coords" aria-live="polite">Select a point on the screenshot.</p>
<label>Problem<textarea id="note" required maxlength="4000" placeholder="What happened? What should have happened?"></textarea></label>
<div class="row"><label>Category<select id="category"><option>Visual / clipping</option><option>Navigation / collision</option><option>Interaction / puzzle</option><option>Narrative / clarity</option><option>Performance</option><option>Other</option></select></label><label>Severity<select id="severity"><option>Minor</option><option selected>Major</option><option>Blocker</option></select></label></div>
<div class="actions"><button class="primary" id="save" type="submit" disabled>Save QA ticket</button><button id="reset" type="button">New screenshot</button></div>
</form>
<header><h3 id="count">QA queue</h3><div class="actions"><button id="export" type="button">Export JSON</button><button id="copy" type="button">Copy list</button></div></header>
<div id="queue"></div>
</section>`;
document.body.append(root);
const $ = id => ui.getElementById(id);
let snapshot = null, point = null, tickets = [], db, currentContext, saving = false, busyCapture = false, previousFocus = null;
const status = text => {$("status").textContent = text};
function context(){
  const frame = document.querySelector("#room iframe.on");
  let save = {};
  try { save = JSON.parse(localStorage.getItem("nyandor-game") || "{}")?.now || {}; } catch {}
  return {room:save.place || frame?.title || "unknown", room_title:frame?.title || "", door:save.door || "", world:Number.isInteger(save.w)?save.w:null, viewport:{width:innerWidth,height:innerHeight,dpr:devicePixelRatio}, url:location.pathname, recorded_at:new Date().toISOString()};
}
function openDB(){
  return new Promise((resolve,reject)=>{
    const req = indexedDB.open(DB,1);
    req.onupgradeneeded = () => req.result.createObjectStore(STORE,{keyPath:"id",autoIncrement:true});
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}
function readTickets(){
  return new Promise((resolve,reject)=>{
    const req = db.transaction(STORE).objectStore(STORE).getAll();
    req.onsuccess=()=>resolve(req.result); req.onerror=()=>reject(req.error);
  });
}
function addTicket(ticket){
  return new Promise((resolve,reject)=>{
    const tx=db.transaction(STORE,"readwrite"), req=tx.objectStore(STORE).add(ticket);
    tx.oncomplete=()=>resolve(req.result);
    tx.onabort=tx.onerror=()=>reject(tx.error || req.error || new Error("Storage write failed"));
  });
}
const ready = (async()=>{try {db=await openDB();tickets=await readTickets();renderQueue();}catch(e){status("Local QA storage unavailable: "+e.message);$("save").disabled=true;}})();
const label = id => "QA-"+String(id).padStart(3,"0");
function setOpen(open){
  $("panel").hidden=!open;$("backdrop").hidden=!open;$("launch").hidden=open;
  if(open){previousFocus=document.activeElement;$("close").focus();}
  else{try{const frame=document.querySelector("#room iframe.on");if(frame)frame.contentWindow.focus();else previousFocus?.focus();}catch{}}
}
function clearImage(){snapshot=null;point=null;$("image").removeAttribute("src");$("preview").hidden=true;$("form").hidden=true;$("note").value="";drawPins();}
function imageFrom(src){
  return new Promise((resolve,reject)=>{const i=new Image();i.onload=()=>resolve(i);i.onerror=()=>reject(new Error("Could not read screenshot"));i.src=src;});
}
async function setScreenshot(blob,source,ctx){
  if(!blob || !blob.type.startsWith("image/")) throw new Error("Select a screenshot image.");
  const url=URL.createObjectURL(blob);
  try{
    const img=await imageFrom(url);
    const scale=Math.min(1,1600/Math.max(img.naturalWidth,img.naturalHeight));
    const c=document.createElement("canvas");c.width=Math.max(1,Math.round(img.naturalWidth*scale));c.height=Math.max(1,Math.round(img.naturalHeight*scale));
    c.getContext("2d").drawImage(img,0,0,c.width,c.height);
    snapshot={data:c.toDataURL("image/jpeg",.88),width:c.width,height:c.height,source,context:ctx,key:crypto.randomUUID?.() || String(Date.now())+"-"+Math.random()};
    point=null;$("image").src=snapshot.data;$("preview").hidden=false;$("form").hidden=false;$("note").value="";drawPins();status("Screenshot ready. Select the location.");
  }finally{URL.revokeObjectURL(url);}
}
async function capture(){
  if(busyCapture)return;
  if(!navigator.mediaDevices?.getDisplayMedia){status("Tab capture unavailable here; paste or upload a screenshot.");return;}
  busyCapture=true; $("capture").disabled=true; const ctx=context(); let stream, video;
  $("panel").hidden=true;$("backdrop").hidden=true;$("launch").hidden=true;
  try{
    stream=await navigator.mediaDevices.getDisplayMedia({video:{displaySurface:"browser"},audio:false,preferCurrentTab:true,selfBrowserSurface:"include"});
    const track=stream.getVideoTracks()[0];
    if(track.getSettings().displaySurface && track.getSettings().displaySurface!=="browser")throw new Error("Select the Templu browser tab, not a window or screen.");
    video=document.createElement("video");video.muted=true;video.srcObject=stream;await video.play();
    await new Promise(resolve=>{let timer=setTimeout(resolve,500);if(video.requestVideoFrameCallback)video.requestVideoFrameCallback(()=>{clearTimeout(timer);resolve();});});
    const c=document.createElement("canvas");c.width=video.videoWidth;c.height=video.videoHeight;if(!c.width||!c.height)throw new Error("No video frame captured.");
    c.getContext("2d").drawImage(video,0,0);const blob=await new Promise(resolve=>c.toBlob(resolve,"image/png"));await setScreenshot(blob,"tab-capture",ctx);
  }catch(e){status("Capture unavailable: "+(e.message||e.name)+". Upload or paste a screenshot instead.");}
  finally{stream?.getTracks().forEach(t=>t.stop());if(video)video.srcObject=null;busyCapture=false;$("capture").disabled=false;setOpen(true);}
}
function drawPins(){
  $("preview").querySelectorAll(".pin").forEach(p=>p.remove());
  const draw=(p,txt,draft)=>{const span=document.createElement("span");span.className="pin"+(draft?" draft":"");span.style.left=(p.x*100)+"%";span.style.top=(p.y*100)+"%";span.textContent=txt;$("preview").append(span);};
  if(snapshot)for(const t of tickets.filter(t=>t.snapshot_key===snapshot.key))draw(t.point,String(t.id),false);
  if(point)draw(point,"+",true);
  $("coords").textContent=point?"Marked "+Math.round(point.x*100)+"%, "+Math.round(point.y*100)+"%":"Select a point on the screenshot.";
  $("save").disabled=!point||!db||saving;
}
function renderQueue(){
  $("count").textContent="QA queue ("+tickets.length+")";$("queue").replaceChildren();
  for(const t of [...tickets].reverse()){
    const a=document.createElement("article"), im=document.createElement("img"), body=document.createElement("div"), title=document.createElement("strong"),meta=document.createElement("p"),note=document.createElement("p");
    im.src=t.screenshot.data;im.alt=label(t.id)+" screenshot";title.textContent=label(t.id)+" · "+t.category+" · "+t.severity;meta.className="meta";meta.textContent=(t.context.room_title||t.context.room)+" · "+Math.round(t.point.x*100)+"%, "+Math.round(t.point.y*100)+"% · "+t.status;note.textContent=t.note;
    body.append(title,meta,note);a.append(im,body);$("queue").append(a);
  }
  $("export").disabled=$("copy").disabled=tickets.length===0;
}
$("launch").onclick=()=>{currentContext=context();setOpen(true);};
$("close").onclick=()=>setOpen(false);
$("capture").onclick=capture;
$("reset").onclick=()=>{clearImage();currentContext=context();status("Capture, paste or upload a new screenshot.");};
$("file").onchange=async e=>{const input=e.currentTarget,f=input.files?.[0];input.value="";if(f)try{await setScreenshot(f,"uploaded",currentContext||context());}catch(err){status(err.message);}};
$("image").onclick=e=>{if(!snapshot)return;const r=e.currentTarget.getBoundingClientRect();point={x:Math.max(0,Math.min(1,(e.clientX-r.left)/r.width)),y:Math.max(0,Math.min(1,(e.clientY-r.top)/r.height))};drawPins();$("note").focus();};
$("form").onsubmit=async e=>{
  e.preventDefault();if(saving||!snapshot||!point)return;const note=$("note").value.trim();if(!note){status("Describe the problem.");return;}
  saving=true;drawPins();
  try{
    await ready;if(!db)throw new Error("Local database unavailable");
    const ticket={status:"open",note,category:$("category").value,severity:$("severity").value,context:snapshot.context,point:{...point,pixel_x:Math.round(point.x*(snapshot.width-1)),pixel_y:Math.round(point.y*(snapshot.height-1))},snapshot_key:snapshot.key,screenshot:{data:snapshot.data,width:snapshot.width,height:snapshot.height,source:snapshot.source},created_at:new Date().toISOString()};
    const id=await addTicket(ticket);tickets=await readTickets();renderQueue();point=null;$("note").value="";status(label(id)+" saved. Mark another location or return to the game.");
  }catch(err){status("Ticket was not saved: "+err.message);}
  finally{saving=false;drawPins();}
};
$("export").onclick=async()=>{await ready;const payload={schema:"templu.qa.v1",exported_at:new Date().toISOString(),tickets:tickets.map(t=>({...t,ticket_id:label(t.id)}))};const url=URL.createObjectURL(new Blob([JSON.stringify(payload,null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=url;a.download="templu-qa-"+new Date().toISOString().slice(0,10)+".json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
$("copy").onclick=async()=>{const text=tickets.map(t=>label(t.id)+" ["+t.severity+" / "+t.category+"] "+(t.context.room_title||t.context.room)+" @ "+Math.round(t.point.x*100)+"%, "+Math.round(t.point.y*100)+"% — "+t.note).join("\n");try{await navigator.clipboard.writeText(text);status("QA list copied.");}catch{status("Clipboard unavailable. Use Export JSON.");}};
addEventListener("paste",async e=>{if($("panel").hidden)return;const img=[...e.clipboardData.items].find(i=>i.type.startsWith("image/"));if(img){e.preventDefault();try{await setScreenshot(img.getAsFile(),"pasted",currentContext||context());}catch(err){status(err.message);}}});
ui.addEventListener("keydown",e=>{if(e.key==="Escape"){e.stopPropagation();setOpen(false);}});
renderQueue();
