const authPanel=document.querySelector("#auth-panel");
const workspace=document.querySelector("#workspace");
const authStatus=document.querySelector("#auth-status");
const accountEmail=document.querySelector("#account-email");
const conversationList=document.querySelector("#conversation-list");
const messages=document.querySelector("#messages");
const chatForm=document.querySelector("#chat-form");
const messageInput=document.querySelector("#message");
const statusLine=document.querySelector("#status");
let activeConversationId=null;

async function api(path,options={}){
  const response=await fetch(path,{credentials:"same-origin",...options,headers:{"Content-Type":"application/json",...(options.headers||{})}});
  const data=response.status===204?{}:await response.json().catch(()=>({}));
  if(!response.ok)throw new Error(data.detail||"درخواست انجام نشد.");
  return data;
}
function showWorkspace(user){
  authPanel.hidden=true;workspace.hidden=false;accountEmail.textContent=user.email;
  loadConversations();loadDocuments();loadMemories();
}
function showAuth(){workspace.hidden=true;authPanel.hidden=false;}
function addMessage(text,kind){
  const node=document.createElement("div");node.className="bubble "+kind;node.textContent=text;messages.append(node);messages.scrollTop=messages.scrollHeight;
}
function clearMessages(){messages.replaceChildren();}
async function loadConversations(){
  try{
    const rows=await api("/api/v1/conversations");
    conversationList.replaceChildren();
    rows.forEach(row=>{
      const wrap=document.createElement("div");wrap.className="conversation-entry";
      const open=document.createElement("button");open.type="button";open.className="conversation-open";open.textContent=row.title||"گفتگوی جدید";
      open.addEventListener("click",()=>openConversation(row.id));
      const remove=document.createElement("button");remove.type="button";remove.className="delete-chat";remove.textContent="×";remove.setAttribute("aria-label","حذف گفتگو");
      remove.addEventListener("click",()=>deleteConversation(row.id));
      wrap.append(open,remove);conversationList.append(wrap);
    });
  }catch(error){statusLine.textContent=error.message;}
}


async function loadMemories(){
  const target=document.querySelector("#memory-list");
  try{
    const [settings,rows]=await Promise.all([api("/api/v1/settings"),api("/api/v1/memories")]);
    document.querySelector("#memory-enabled").checked=settings.memory_enabled;
    target.replaceChildren();
    rows.forEach(item=>{
      const row=document.createElement("div");row.className="memory-entry";
      const text=document.createElement("span");text.textContent=item.content;
      const remove=document.createElement("button");remove.type="button";remove.className="delete-chat";remove.textContent="×";remove.setAttribute("aria-label","حذف حافظه");
      remove.addEventListener("click",async()=>{
        try{await api("/api/v1/memories/"+item.id,{method:"DELETE"});await loadMemories();}
        catch(error){statusLine.textContent=error.message;}
      });
      row.append(text,remove);target.append(row);
    });
  }catch(error){statusLine.textContent=error.message;}
}
document.querySelector("#memory-enabled").addEventListener("change",async event=>{
  try{
    const data=await api("/api/v1/settings/memory",{method:"PATCH",body:JSON.stringify({enabled:event.target.checked})});
    event.target.checked=data.memory_enabled;
    statusLine.textContent=data.memory_enabled?"حافظه شخصی در پاسخ‌ها فعال شد.":"استفاده از حافظه شخصی غیرفعال شد.";
  }catch(error){event.target.checked=!event.target.checked;statusLine.textContent=error.message;}
});
document.querySelector("#memory-form").addEventListener("submit",async event=>{
  event.preventDefault();const input=document.querySelector("#memory-content");const content=input.value.trim();if(!content)return;
  try{await api("/api/v1/memories",{method:"POST",body:JSON.stringify({content})});input.value="";await loadMemories();}
  catch(error){statusLine.textContent=error.message;}
});

async function loadDocuments(){
  const target=document.querySelector("#documents-list");
  try{
    const rows=await api("/api/v1/documents");target.replaceChildren();
    rows.forEach(item=>{
      const row=document.createElement("div");row.className="document-entry";
      const label=document.createElement("label");label.className="document-choice";
      const check=document.createElement("input");check.type="checkbox";check.value=item.id;
      const name=document.createElement("span");name.textContent=item.filename;
      label.append(check,name);
      const remove=document.createElement("button");remove.type="button";remove.className="delete-chat";remove.textContent="×";remove.setAttribute("aria-label","حذف فایل");
      remove.addEventListener("click",async()=>{
        try{await api("/api/v1/documents/"+item.id,{method:"DELETE"});await loadDocuments();}
        catch(error){statusLine.textContent=error.message;}
      });
      row.append(label,remove);target.append(row);
    });
  }catch(error){document.querySelector("#document-status").textContent=error.message;}
}
document.querySelector("#document-upload").addEventListener("change",async event=>{
  const file=event.target.files[0];if(!file)return;
  const status=document.querySelector("#document-status");status.textContent="در حال استخراج متن فایل...";
  try{
    const formData=new FormData();formData.append("file",file);
    const response=await fetch("/api/v1/documents",{method:"POST",credentials:"same-origin",body:formData});
    const data=await response.json().catch(()=>({}));
    if(!response.ok)throw new Error(data.detail||"بارگذاری فایل ناموفق بود.");
    status.textContent="فایل آماده است؛ متن استخراج‌شده: "+data.characters_extracted+" نویسه.";
    await loadDocuments();
  }catch(error){status.textContent=error.message;}
  finally{event.target.value="";}
});

async function openConversation(id){
  try{
    const data=await api("/api/v1/conversations/"+id);activeConversationId=id;clearMessages();
    data.messages.forEach(item=>addMessage(item.content,item.role==="user"?"user":"assistant"));
    statusLine.textContent="گفتگو بارگذاری شد.";
  }catch(error){statusLine.textContent=error.message;}
}
async function deleteConversation(id){
  if(!confirm("این گفتگو و پیام‌های آن برای همیشه حذف شود؟"))return;
  try{
    await api("/api/v1/conversations/"+id,{method:"DELETE"});
    if(activeConversationId===id){activeConversationId=null;clearMessages();}
    await loadConversations();
  }catch(error){statusLine.textContent=error.message;}
}
async function authenticate(form,endpoint,statusElement){
  const values=Object.fromEntries(new FormData(form).entries());
  statusElement.textContent="در حال انجام...";
  try{
    const user=await api(endpoint,{method:"POST",body:JSON.stringify(values)});
    showWorkspace(user);
    statusLine.textContent="با موفقیت وارد شدید.";
    form.reset();
  }catch(error){statusElement.textContent=error.message;}
}
document.querySelector("#login-form").addEventListener("submit",event=>{
  event.preventDefault();authenticate(event.currentTarget,"/api/v1/auth/login",authStatus);
});
document.querySelector("#register-form").addEventListener("submit",event=>{
  event.preventDefault();authenticate(event.currentTarget,"/api/v1/auth/register",authStatus);
});

document.querySelector("#export-account").addEventListener("click",async()=>{
  try{
    const data=await api("/api/v1/account/export");
    const blob=new Blob([JSON.stringify(data,null,2)],{type:"application/json"});
    const url=URL.createObjectURL(blob);const link=document.createElement("a");
    link.href=url;link.download="simurgh-account-export.json";link.click();URL.revokeObjectURL(url);
    statusLine.textContent="نسخه‌ای از اطلاعات حساب دریافت شد.";
  }catch(error){statusLine.textContent=error.message;}
});
document.querySelector("#delete-account").addEventListener("click",async()=>{
  if(!confirm("حذف حساب، گفتگوها و فایل‌های ذخیره‌شده برگشت‌پذیر نیست. ادامه می‌دهید؟"))return;
  const password=prompt("برای تأیید حذف حساب، رمز عبور را وارد کنید:");if(password===null||!password)return;
  try{
    await api("/api/v1/account",{method:"DELETE",body:JSON.stringify({password})});
    activeConversationId=null;showAuth();authStatus.textContent="حساب و داده‌های وابسته حذف شدند.";
  }catch(error){statusLine.textContent=error.message;}
});

document.querySelector("#logout-button").addEventListener("click",async()=>{
  try{await api("/api/v1/auth/logout",{method:"POST"});activeConversationId=null;showAuth();authStatus.textContent="از حساب خارج شدید.";}
  catch(error){statusLine.textContent=error.message;}
});
document.querySelector("#new-chat").addEventListener("click",()=>{
  activeConversationId=null;clearMessages();messages.innerHTML='<p class="hint">پیام خود را بنویسید تا گفتگو آغاز شود.</p>';messageInput.focus();
});

function speakReply(text){
  if(!document.querySelector("#speak-replies").checked||!("speechSynthesis" in window))return;
  window.speechSynthesis.cancel();
  const utterance=new SpeechSynthesisUtterance(text);
  utterance.lang=/[\u0600-\u06FF]/.test(text)?"fa-IR":"en-US";
  window.speechSynthesis.speak(utterance);
}
const Recognition=window.SpeechRecognition||window.webkitSpeechRecognition;
const voiceButton=document.querySelector("#voice-input");
if(Recognition){
  const recognition=new Recognition();recognition.lang="fa-IR";recognition.interimResults=false;recognition.continuous=false;
  recognition.onstart=()=>{voiceButton.textContent="■";statusLine.textContent="در حال شنیدن گفتار...";};
  recognition.onresult=event=>{
    const transcript=event.results[0][0].transcript;
    messageInput.value=(messageInput.value+" "+transcript).trim();messageInput.focus();
    statusLine.textContent="گفتار به متن تبدیل شد؛ برای ارسال دکمه ارسال را بزنید.";
  };
  recognition.onerror=event=>{statusLine.textContent="خطای تشخیص گفتار: "+event.error;};
  recognition.onend=()=>{voiceButton.textContent="🎙";};
  voiceButton.addEventListener("click",()=>{
    try{if(voiceButton.textContent==="■")recognition.stop();else recognition.start();}
    catch(error){statusLine.textContent="میکروفن در دسترس نیست یا مجوز لازم است.";}
  });
}else{
  voiceButton.disabled=true;voiceButton.title="تشخیص گفتار در این مرورگر پشتیبانی نمی‌شود.";
}


async function streamChat(payload,onDelta){
  const response=await fetch("/api/v1/chat/stream",{
    method:"POST",credentials:"same-origin",
    headers:{"Content-Type":"application/json"},
    body:JSON.stringify(payload)
  });
  if(!response.ok){
    const error=await response.json().catch(()=>({}));
    throw new Error(error.detail||"دریافت پاسخ ناموفق بود.");
  }
  if(!response.body)throw new Error("مرورگر از دریافت زنده پاسخ پشتیبانی نمی‌کند.");
  const reader=response.body.getReader();const decoder=new TextDecoder();
  let buffer="";let completed=null;
  const consume=frame=>{
    const line=frame.split("\n").find(item=>item.startsWith("data:"));
    if(!line)return;
    const event=JSON.parse(line.slice(5).trim());
    if(event.type==="delta")onDelta(event.text);
    else if(event.type==="done")completed=event;
    else if(event.type==="error")throw new Error(event.detail||"خطا در تولید پاسخ.");
  };
  while(true){
    const {value,done}=await reader.read();
    if(done)break;
    buffer+=decoder.decode(value,{stream:true}).replace(/\r\n/g,"\n");
    let boundary;
    while((boundary=buffer.indexOf("\n\n"))!==-1){
      const frame=buffer.slice(0,boundary);buffer=buffer.slice(boundary+2);
      consume(frame);
    }
  }
  buffer+=decoder.decode();
  if(buffer.trim())consume(buffer);
  if(!completed)throw new Error("اتصال پیش از تکمیل پاسخ قطع شد.");
  return completed;
}

chatForm.addEventListener("submit",async event=>{
  event.preventDefault();const message=messageInput.value.trim();if(!message)return;
  addMessage(message,"user");messageInput.value="";const button=chatForm.querySelector('button[type="submit"]');button.disabled=true;statusLine.textContent="در حال دریافت پاسخ...";
  try{
    const selectedDocumentIds=[...document.querySelectorAll("#documents-list input:checked")].map(node=>Number(node.value));
    const imageFiles=[...document.querySelector("#image-upload").files];
    let data;let streamed=false;
    if(imageFiles.length){
      const formData=new FormData();formData.append("message",message);
      if(activeConversationId!==null)formData.append("conversation_id",String(activeConversationId));
      formData.append("document_ids",JSON.stringify(selectedDocumentIds));
      imageFiles.forEach(file=>formData.append("images",file));
      const response=await fetch("/api/v1/chat/images",{method:"POST",credentials:"same-origin",body:formData});
      data=await response.json().catch(()=>({}));
      if(!response.ok)throw new Error(data.detail||"تحلیل تصویر ناموفق بود.");
    }else{
      const liveNode=document.createElement("div");liveNode.className="bubble assistant";messages.append(liveNode);
      data=await streamChat({message,conversation_id:activeConversationId,document_ids:selectedDocumentIds},chunk=>{liveNode.textContent+=chunk;messages.scrollTop=messages.scrollHeight;});
      streamed=true;
    }
    activeConversationId=data.conversation_id;if(!streamed)addMessage(data.response,"assistant");speakReply(data.response);
    document.querySelector("#image-upload").value="";
    statusLine.textContent="Provider: "+data.provider+" · Model: "+data.model;
    await loadConversations();
  }catch(error){addMessage(error.message,"assistant");statusLine.textContent="خطا";}
  finally{button.disabled=false;messageInput.focus();}
});
(async()=>{
  try{const user=await api("/api/v1/auth/me");showWorkspace(user);}
  catch{showAuth();}
})();
if("serviceWorker" in navigator && location.protocol.startsWith("http"))navigator.serviceWorker.register("/sw.js").catch(()=>{});
