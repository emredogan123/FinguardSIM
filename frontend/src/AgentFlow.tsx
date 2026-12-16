import React from 'react';

const names:Record<string,string>={transaction:'İşlem',kyc:'KYC',network:'Ağ',policy:'Kaynaklar',investigator:'Investigator',critic:'Critic',recommendation:'Öneri',single_agent:'Tek ajan'};

export function AgentFlow({run}:{run:any}){
 if(!run)return null;
 if(run.versions?.graph_version!=='seven-agent-3.0')return <p className="muted">Bu çalıştırma önceki mimariye ait. Kayıtları vaka geçmişinde inceleyebilirsiniz.</p>;
 if(run.variant==='B0')return <p className="notice">Kural tabanı · LLM ajanı çalıştırılmaz.</p>;
 const roles=run.variant==='B1'?['single_agent']:['transaction','kyc','network','policy','investigator','critic','recommendation'];
 const started=new Set(run.audit.filter((a:any)=>a.step==='graph_node').map((a:any)=>a.details.node));
 const done=new Set(run.findings.map((f:any)=>f.role));
 if(run.critique)done.add('critic');
 if(run.decision)done.add(run.variant==='B1'?'single_agent':'recommendation');
 const status=(role:string)=>{
  if((role==='network'&&run.ablation==='no_graph')||(role==='policy'&&run.ablation==='no_rag')||(role==='critic'&&run.variant==='B2'))return 'Bu koşulda yok';
  if(done.has(role))return 'Tamamlandı';
  if(started.has(role))return run.status==='FAILED'?'Başarısız':'Çalışıyor';
  return run.status==='FAILED'?'Çalıştırılmadı':'Bekliyor';
 };
 return <details className="settings agent-flow"><summary>Ajanların çalışma durumu<span>{run.provider==='demo'?'Kontrollü demo':`${run.usage.calls} model çağrısı`} · {run.variant}</span></summary><div className="agent-stages">{roles.map((role:string)=><div key={role} className={done.has(role)?'agent-done':''}><b>{names[role]}</b><small>{status(role)}</small></div>)}</div><p className="muted">İşlem, KYC, ağ ve kaynak uzmanları paralel; ardından Investigator, Critic ve öneri. {run.revision_count??0} / 1 düzeltme. Son karar insandadır.</p></details>;
}
