const form=document.querySelector("#chat-form");
const input=document.querySelector("#message");
const messages=document.querySelector("#messages");
const statusLine=document.querySelector("#status");
function addMessage(text,kind){const node=document.createElement("div");node.className="bubble "+kind;node.textContent=text;messages.append(node);messages.scrollTop=messages.scrollHeight;}
form.addEventListener("submit",async event=>{event.preventDefault();const message=input.value.trim();if(!message)return;addMessage(message,"user");input.value="";const button=form.querySelector("button");button.disabled=true;statusLine.textContent="در حال دریافت پاسخ...";try{const response=await fetch("/api/v1/chat",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({message})});const data=await response.json();if(!response.ok)throw new Error(data.detail||"API request failed");addMessage(data.response,"assistant");statusLine.textContent="Provider: "+data.provider+" · Model: "+data.model;}catch(error){addMessage("اتصال برقرار نشد. سرور API را اجرا کنید. جزئیات: "+error.message,"assistant");statusLine.textContent="خطا در اتصال";}finally{button.disabled=false;input.focus();}});
if("serviceWorker" in navigator && location.protocol.startsWith("http"))navigator.serviceWorker.register("/sw.js").catch(()=>{});
