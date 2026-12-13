const fileInput=document.getElementById('video'), start=document.getElementById('start');
const title=document.getElementById('file-title'), sub=document.getElementById('file-sub');
const progress=document.getElementById('progress'), result=document.getElementById('result'), errorBox=document.getElementById('error');
fileInput.addEventListener('change',()=>{
  const f=fileInput.files[0]; result.classList.add('hidden'); errorBox.classList.add('hidden');
  if(!f){start.disabled=true;return}
  title.textContent=f.name; sub.textContent=(f.size/1024/1024).toFixed(1)+' MB · Ready to process'; start.disabled=false;
});
start.addEventListener('click',async()=>{
  const f=fileInput.files[0]; if(!f)return;
  start.disabled=true; progress.classList.remove('hidden'); result.classList.add('hidden'); errorBox.classList.add('hidden');
  const data=new FormData(); data.append('video',f); data.append('target',document.getElementById('target').value);
  try{
    const res=await fetch('/api/translate',{method:'POST',body:data});
    const body=await res.json(); if(!res.ok)throw new Error(body.error||'Translation failed');
    result.innerHTML=`<b>✓ Translation complete</b><p>${body.message} · ${body.segments} subtitle segments</p><a class="download" href="${body.subtitle_url}">↓ Download SRT Subtitle</a>`;
    result.classList.remove('hidden');
  }catch(e){errorBox.textContent=e.message;errorBox.classList.remove('hidden')}
  finally{progress.classList.add('hidden');start.disabled=false}
});
