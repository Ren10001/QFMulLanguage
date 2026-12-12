'use strict';
(function(root){
 const chars=s=>Array.from(String(s??'').normalize('NFKC')).filter(c=>/[\p{L}\p{N}]/u.test(c));
 function grade(reference,heard,threshold=5,mode='strict',sounds={}){
  const a=chars(reference),b=chars(heard),n=a.length,m=b.length;
  if(!n||n>4000||m>8000)throw new Error('本次范围须为1—4000字，识别稿最多8000字；长文请分段背诵。');
  if(!Number.isFinite(threshold)||threshold<0||threshold>30)throw new Error('允许错误率须在0%—30%之间。');
  if(!['strict','sound'].includes(mode))throw new Error('未知核对模式');
  const equal=(x,y)=>x===y||(mode==='sound'&&sounds[x]?.some(p=>sounds[y]?.includes(p)));
  const width=m+1,trace=new Uint8Array((n+1)*width);let prev=new Uint16Array(width),curr=new Uint16Array(width);
  for(let j=0;j<=m;j++){prev[j]=j;if(j)trace[j]=3;}
  for(let i=1;i<=n;i++){
   curr[0]=i;trace[i*width]=2;
   for(let j=1;j<=m;j++){
    const same=equal(a[i-1],b[j-1]);let v=prev[j-1]+(same?0:1),op=same?0:1;
    if(prev[j]+1<v){v=prev[j]+1;op=2;}if(curr[j-1]+1<v){v=curr[j-1]+1;op=3;}
    curr[j]=v;trace[i*width+j]=op;
   }
   [prev,curr]=[curr,prev];
  }
  let i=n,j=m,S=0,D=0,I=0,H=0;const operations=[];
  while(i||j){const op=trace[i*width+j];if(op===0||op===1){const same=a[i-1]===b[j-1];if(op===1)S++;else if(!same)H++;operations.push({type:op===1?'S':same?'=':'~',expected:a[i-1],actual:b[j-1],position:i});i--;j--;}else if(op===2){D++;operations.push({type:'D',expected:a[i-1],actual:'',position:i});i--;}else{I++;operations.push({type:'I',expected:'',actual:b[j-1],position:i+1});j--;}}
  const errors=S+D+I,rate=errors/n*100;
  return {referenceLength:n,heardLength:m,substitutions:S,deletions:D,insertions:I,homophones:H,errors,rate,threshold,mode,pass:m>0&&errors*100<=threshold*n+1e-9,operations:operations.reverse()};
 }
 function signature(s){let h=2166136261;for(const c of Array.from(s)){h^=c.codePointAt(0);h=Math.imul(h,16777619);}return (h>>>0).toString(16);}
 function initial(){return {version:1,selected:'rc002',settings:{threshold:5,mode:'strict',voice:true},ranges:{},history:[]};}
 function validate(state,ids){
  const obj=x=>x&&typeof x==='object'&&!Array.isArray(x);
  if(!obj(state)||state.version!==1||!obj(state.settings)||!Number.isFinite(state.settings.threshold)||state.settings.threshold<0||state.settings.threshold>30||!['strict','sound'].includes(state.settings.mode)||typeof state.settings.voice!=='boolean'||!obj(state.ranges)||!Array.isArray(state.history)||state.history.length>300)throw new Error('备份结构或设置不符合要求');
  if(!ids.includes(state.selected))throw new Error('备份中的篇目无效');
  for(const [id,r]of Object.entries(state.ranges)){if(!ids.includes(id)||!obj(r)||typeof r.text!=='string'||!chars(r.text).length||chars(r.text).length>4000||typeof r.confirmed!=='boolean'||typeof r.label!=='string'||r.label.length>200)throw new Error('备份中的背诵范围无效');}
  for(const r of state.history){
   if(!obj(r)||typeof r.id!=='string'||!ids.includes(r.itemId)||!['voice','reviewed','manual'].includes(r.kind)||typeof r.reference!=='string'||typeof r.raw!=='string'||typeof r.transcript!=='string'||!Number.isFinite(r.threshold)||r.threshold<0||r.threshold>30||!['strict','sound'].includes(r.mode)||!Number.isFinite(Date.parse(r.date))||r.raw.length>30000||r.transcript.length>30000||r.reference.length>30000)throw new Error('备份中的成绩记录无效');
  }
  return state;
 }
 const api={chars,grade,signature,initial,validate};root.RecitationEngine=api;if(typeof module!=='undefined'&&module.exports)module.exports=api;
})(typeof window!=='undefined'?window:globalThis);
