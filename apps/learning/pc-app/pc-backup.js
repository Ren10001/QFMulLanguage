'use strict';
(function(root){
  const MAX_BYTES=2*1024*1024;
  function envelope(state){return {format:'cn.study.yuwen.daily',version:1,exportedAt:new Date().toISOString(),data:state};}
  function parse(raw,validator){
    if(new TextEncoder().encode(raw).length>MAX_BYTES)throw new Error('备份超过2MB，请使用较小的备份文件。');
    const backup=JSON.parse(raw);
    validator(backup);
    return backup;
  }
  const api={envelope,parse,maxBytes:MAX_BYTES};
  root.PCStudyBackup=api;
  if(typeof module!=='undefined'&&module.exports)module.exports=api;
  if(typeof document==='undefined')return;
  function status(text){document.getElementById('export-status').textContent=text;}
  // Replace the old text-download button to avoid firing two download handlers.
  const oldDownload=document.getElementById('download');
  const download=oldDownload.cloneNode(true);oldDownload.replaceWith(download);
  download.textContent='导出JSON备份';
  download.addEventListener('click',()=>{
    const text=JSON.stringify(envelope(data));
    if(new TextEncoder().encode(text).length>MAX_BYTES){status('备份超过手机端2MB恢复上限。请先复制文字记录，并保留当前电脑数据。');return;}
    const url=URL.createObjectURL(new Blob([text],{type:'application/json;charset=utf-8'}));
    const a=document.createElement('a');a.href=url;a.download='语文训练备份-'+chinaDate()+'.json';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
    status('已发起JSON下载，可用于电脑版或安卓App恢复；请保留下载的文件。');
  });
  const restore=document.getElementById('restore');restore.hidden=false;restore.textContent='恢复JSON备份';
  const input=document.createElement('input');input.type='file';input.accept='.json,application/json';input.hidden=true;input.setAttribute('aria-label','选择语文训练JSON备份');document.body.append(input);
  restore.addEventListener('click',()=>input.click());
  input.addEventListener('change',async()=>{
    const file=input.files?.[0];if(!file)return;
    try{
      if(file.size>MAX_BYTES)throw new Error('备份超过2MB恢复上限。');
      const raw=await file.text();parse(raw,validateBackup);
      if(!window.confirm('恢复将替换当前电脑里的训练与背诵记录。建议先导出当前记录；确认恢复这个备份吗？')){status('已取消恢复，原记录保留。');return;}
      window.receiveStudyBackup(raw);
    }catch(error){status('未恢复：'+(error instanceof SyntaxError?'文件不是有效JSON备份。':error.message||'文件读取失败。')+' 原记录保留。');}
    finally{input.value='';}
  });
})(typeof window!=='undefined'?window:globalThis);
