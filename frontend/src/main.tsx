import React, { useEffect, useMemo, useState } from 'react';
import { createRoot } from 'react-dom/client';
import './styles-next.css';
import {makeWorkspace} from './Workspace';

type Profile = {occupation?: string | null; monthly_income?: number | string | null; income_currency?: string | null; source?: string; simulated?: boolean};
type Account = {account_id: string; label?: string; profile?: Profile | null};
type Transaction = {transaction_id: string; timestamp: string; from_account: string; to_account: string; amount: number | string; currency: string; description?: string};
type Case = {case_id: string; alert_id: string; dataset_id: string; data_version: string; subject_account_id: string; accounts: Account[]; transactions: Transaction[]; reviewed_at: string; window_start: string; window_end: string; missing_fields: string[]; simulated_context: unknown; source: unknown; title?: string; alert_reason?: string};
type Evidence = {evidence_id: string; case_id: string; kind: string; producer: string; source_refs: string[]; parameters: unknown; finding: unknown; status: string};
type Finding = {role: string; summary: string; supporting_evidence_ids: string[]; opposing_evidence_ids: string[]; missing_information: string[]; alternative_explanations: string[]; claims?: unknown};
type Decision = {recommendation: 'CLOSE'|'MONITOR'|'FURTHER_REVIEW'|'SEND_TO_COMPLIANCE_REVIEW'; rationale: string; supporting_evidence_ids: string[]; opposing_evidence_ids: string[]; missing_information: string[]; alternative_explanations: string[]; policy_refs: string[]};
type Critique = {issues: string[]; unsupported_claims: string[]; overlooked_alternatives: string[]; requires_revision: boolean};
type Run = {run_id: string; case_id: string; variant: string; provider: string; ablation?: string|null; status: 'RUNNING'|'SUCCEEDED'|'FAILED'; created_at: string; completed_at?: string; error?: unknown; decision?: Decision|null; evidence: Evidence[]; findings: Finding[]; critique?: Critique|null; revision_count?: number; audit: {step: string; timestamp: string; details: unknown}[]; usage: {calls: number; input_tokens: number; output_tokens: number; cost_usd?: number|string|null}; duration_ms?: number; versions?: unknown};
type Policy = {policy_id?: string; source_id?: string; id?: string; title: string; section?: string; text?: string; content?: string; jurisdiction?: string; version?: string; url?: string; source_url?: string; kind?: string};
type Config = {providers: {id: string; label: string; available: boolean; reason?: string}[]; model: string};

const labels = { CLOSE: 'Kapatılabilir', MONITOR: 'İzlemeye al', FURTHER_REVIEW: 'Ek inceleme / bilgi gerekli', SEND_TO_COMPLIANCE_REVIEW: 'Uyum değerlendirmesine gönder' };
const date = (v?: string) => v ? new Intl.DateTimeFormat('tr-TR', {dateStyle:'medium', timeStyle:'short'}).format(new Date(v)) : '—';
const money = (n: number, currency: string) => currency === 'XXX' ? `${new Intl.NumberFormat('tr-TR').format(n)} nominal birim` : new Intl.NumberFormat('tr-TR', {style:'currency', currency, maximumFractionDigits:2}).format(n);
const asText = (value: unknown): string => typeof value === 'string' ? value : JSON.stringify(value, null, 2) ?? '—';
const getPolicyId = (p: Policy) => p.policy_id || p.source_id || p.id || '';
async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, { ...init, headers: {'Content-Type':'application/json', ...init?.headers} });
  if (!response.ok) { const value = await response.json().catch(() => ({})); throw new Error(typeof value.detail === 'string' ? value.detail : `İstek tamamlanamadı (${response.status}): ${asText(value.detail ?? value)}`); }
  return response.json();
}
function Icon({name, size=20}: {name: string; size?: number}) {
  const paths: Record<string, React.ReactNode> = {
    shield: <><path d="M12 3 3.5 6v6c0 5 8.5 9 8.5 9s8.5-4 8.5-9V6L12 3Z"/><path d="m8 12 3 3 5-6"/></>,
    cases: <><rect x="3" y="5" width="18" height="16" rx="3"/><path d="M8 5V3h8v2M3 10h18M8 14h3m-3 3h7"/></>,
    arrow: <><path d="M5 12h14m-5-5 5 5-5 5"/></>, search:<><circle cx="10" cy="10" r="6"/><path d="m15 15 5 5"/></>,
    play:<path d="m8 4 12 8-12 8V4Z"/>, graph:<><circle cx="5" cy="6" r="2"/><circle cx="19" cy="6" r="2"/><circle cx="12" cy="19" r="2"/><path d="M7 6h10M6 8l5 9m7-9-5 9"/></>,
    clock:<><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></>, check:<path d="m5 12 4 4L19 6"/>, info:<><circle cx="12" cy="12" r="9"/><path d="M12 11v6m0-11v1"/></>,
    down:<path d="m6 9 6 6 6-6"/>, close:<path d="m6 6 12 12M18 6 6 18"/>, book:<><path d="M12 5v16M3 4c4-1 6 0 9 2 3-2 5-3 9-2v15c-4-1-6 0-9 2-3-2-5-3-9-2V4Z"/></>,
    activity:<><path d="M2 12h5l3-8 4 16 3-8h5"/></>, back:<path d="m14 5-7 7 7 7"/>, download:<><path d="M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5"/></>, alert:<><path d="m12 3 10 18H2L12 3Z"/><path d="M12 9v5m0 2v1"/></>
  };
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{paths[name] ?? paths.info}</svg>;
}
function Badge({value}: {value: string}) { return <span className={`badge ${value.toLowerCase()}`}><span/>{labels[value as keyof typeof labels] ?? ({SUCCEEDED:'Tamamlandı', RUNNING:'Çalışıyor', FAILED:'Başarısız'}[value] || value)}</span>; }
function Empty({title, text}: {title: string; text: string}) { return <div className="empty"><div className="empty-icon"><Icon name="cases" size={30}/></div><h3>{title}</h3><p>{text}</p></div>; }
function RefLinks({ids, onSelect, kind='evidence'}: {ids?: string[]; onSelect: (id: string, kind: string) => void; kind?: string}) { return <span className="refs">{(ids ?? []).map(id=><button key={id} onClick={()=>onSelect(id, kind)}>{id}</button>)}</span>; }

function Stat({label,value,caption,icon}: {label:string;value:string;caption:string;icon:string}) {return <div className="stat-card panel"><div className="stat-top"><span>{label}</span><span className="stat-icon"><Icon name={icon} size={19}/></span></div><strong className="stat-value">{value}</strong><small>{caption}</small></div>;}
function TextList({title,values}: {title:string;values?:string[]}) {return values?.length?<div className="finding-group"><h4>{title}</h4><ul>{values.map((v,i)=><li key={i}>{v}</li>)}</ul></div>:null;}
function getRetrievedPolicyIds(run: Run | null): string[] { return [...new Set((run?.evidence??[]).filter(e=>e.kind==='policy').flatMap(e=>e.source_refs))]; }
function CritiqueView({critique,revisionCount}: {critique:Critique;revisionCount:number}) {
  const empty = !critique.issues.length&&!critique.unsupported_claims.length&&!critique.overlooked_alternatives.length;
  return <div className="panel finding-card critique-card"><div className="finding-top"><span className="role-number"><Icon name="shield" size={15}/></span><h3>Critic · Gerekçe denetimi</h3><span className="subtle-chip">{critique.requires_revision?'Düzeltme istendi':'Denetim tamamlandı'}</span></div><p className="finding-summary">Desteksiz iddialar, çelişkiler ve gözden kaçan meşru açıklamalar denetlendi. Uygulanan düzeltme turu: <strong>{revisionCount} / 1</strong>.</p><TextList title="İşaretlenen sorunlar" values={critique.issues}/><TextList title="Desteksiz iddialar" values={critique.unsupported_claims}/><TextList title="Gözden kaçan alternatifler / hipotezler" values={critique.overlooked_alternatives}/>{empty&&<p className="critique-clear"><Icon name="check" size={14}/> Bu denetimde sorun işaretlenmedi. Bu durum kararın doğruluğunu garanti etmez.</p>}</div>;
}
function roleName(role:string) {return ({transaction:'İşlem analizi',transaction_analysis:'İşlem analizi',kyc:'Müşteri profili',customer_profile:'Müşteri profili',network:'Hesap ağı analizi',graph:'Hesap ağı analizi',regulation:'Politika ve kaynaklar',policy:'Politika ve kaynaklar',investigator:'Investigator · Birleştirilmiş değerlendirme',investigator_revision:'Investigator · Düzeltilmiş değerlendirme',critic:'Critic · Gerekçe denetimi',decision:'Compliance · Karar önerisi',single_agent:'Tek ajan değerlendirmesi'}[role.toLowerCase()]||role);}
function Graph({caseData}: {caseData:Case}) {
  const [active,setActive]=useState<string|null>(null);
  const subject=caseData.subject_account_id,others=caseData.accounts.filter(a=>a.account_id!==subject);
  const positions=new Map<string,{x:number;y:number}>([[subject,{x:350,y:178}]]);
  others.forEach((a,i)=>{const angle=others.length===1?0:(i/others.length)*Math.PI*2-Math.PI/2;positions.set(a.account_id,{x:350+Math.cos(angle)*230,y:178+Math.sin(angle)*120});});
  const edges=new Map<string,{from:string;to:string;count:number;currencies:Set<string>}>();
  caseData.transactions.forEach(t=>{const key=`${t.from_account}|${t.to_account}`;const edge=edges.get(key);if(edge){edge.count++;edge.currencies.add(t.currency);}else edges.set(key,{from:t.from_account,to:t.to_account,count:1,currencies:new Set([t.currency])});});
  return <div className="graph-wrap"><svg className="graph-svg" viewBox="0 0 700 360" role="img" aria-label={`İncelenen ${subject} hesabının ${caseData.accounts.length} hesap arasındaki yönlü transfer ağı`}><defs><pattern id="grid" width="20" height="20" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".8" fill="#1d3049"/></pattern><marker id="arrow" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#496789"/></marker></defs><rect width="700" height="360" fill="url(#grid)"/>{[...edges].map(([key,e])=>{const a=positions.get(e.from),b=positions.get(e.to);if(!a||!b)return null;const dx=b.x-a.x,dy=b.y-a.y,len=Math.hypot(dx,dy)||1,sx=a.x+dx/len*29,sy=a.y+dy/len*29,ex=b.x-dx/len*34,ey=b.y-dy/len*34;if(e.from===e.to)return <g key={key}><path d={`M ${a.x-19} ${a.y-20} C ${a.x-85} ${a.y-95}, ${a.x+85} ${a.y-95}, ${a.x+20} ${a.y-24}`} fill="none" stroke="#496789" strokeWidth="1.5" markerEnd="url(#arrow)"/><text x={a.x} y={a.y-68} textAnchor="middle" fontSize="9" fill="#9cb7db">{e.count} öz transfer</text><title>{e.from} → {e.to}: {e.count} işlem</title></g>;return <g key={key} className={active&&e.from!==active&&e.to!==active?'graph-dim':''}><path d={`M ${sx} ${sy} Q ${(sx+ex)/2-dy/len*16} ${(sy+ey)/2+dx/len*16} ${ex} ${ey}`} stroke="#496789" strokeWidth="1.5" fill="none" markerEnd="url(#arrow)"/><rect x={(a.x+b.x)/2-26} y={(a.y+b.y)/2-8} width="52" height="17" rx="5" fill="#101e31"/><text x={(a.x+b.x)/2} y={(a.y+b.y)/2+4} textAnchor="middle" fontSize="9" fill="#9cb7db">{e.count} işlem</text><title>{e.from} → {e.to} · {e.count} işlem · {[...e.currencies].join(', ')}</title></g>;})}{caseData.accounts.map(a=>{const p=positions.get(a.account_id);if(!p)return null;const isSubject=a.account_id===subject;return <g key={a.account_id} tabIndex={0} role="button" aria-label={`${a.account_id}${isSubject?', incelenen hesap':''}`} onMouseEnter={()=>setActive(a.account_id)} onMouseLeave={()=>setActive(null)} onFocus={()=>setActive(a.account_id)} onBlur={()=>setActive(null)}>{isSubject&&<circle cx={p.x} cy={p.y} r="42" fill="#142e50"/>}<circle cx={p.x} cy={p.y} r={isSubject?28:24} fill={isSubject?'#268bff':'#14283f'} stroke={isSubject?'#268bff':'#335677'} strokeWidth="1.5"/><g transform={`translate(${p.x-10},${p.y-10})`} stroke={isSubject?'#14283f':'#91b8e9'} fill="none" strokeWidth="1.5"><path d="m10 1-9 5h18l-9-5ZM3 8v7m7-7v7m7-7v7M1 18h18"/></g><text x={p.x} y={p.y+44} fontSize="10" fontWeight="600" fill={isSubject?'#268bff':'#afc6e5'} textAnchor="middle">{a.account_id}</text>{isSubject&&<text x={p.x} y={p.y+58} fontSize="8.5" fill="#8ca6c9" textAnchor="middle">İNCELENEN HESAP</text>}<title>{a.label||a.account_id}</title></g>;})}</svg></div>;
}
function Inspector({id,run,policies,caseData,onSelect}: {id:string;run:Run|null;policies:Policy[];caseData:Case|null;onSelect:(id:string,kind:string)=>void}) {
  const e=run?.evidence?.find(e=>e.evidence_id===id),p=((run?.evidence.find(e=>e.kind==='policy'&&e.source_refs.includes(id))?.finding as Policy|undefined)??policies.find(p=>getPolicyId(p)===id)),t=caseData?.transactions.find(t=>t.transaction_id===id),a=caseData?.accounts.find(a=>a.account_id===id);
  if(e)return <><span className="subtle-chip">{e.kind} · {e.status}</span><h3>{e.producer}</h3><h4>Hesaplanan bulgu</h4><pre>{asText(e.finding)}</pre><h4>Kaynak referansları</h4><RefLinks ids={e.source_refs} onSelect={onSelect} kind="source"/><h4>Araç parametreleri</h4><pre>{asText(e.parameters)}</pre></>;
  if(p)return <><span className="subtle-chip">{p.kind||'Kontrollü kaynak'}</span><h3>{p.title}</h3><p className="muted">{p.section} · {p.jurisdiction} · {p.version}</p><div className="policy-text">{p.text||p.content||'Kaynak metni API yanıtında bulunmuyor.'}</div>{(p.url||p.source_url)&&<a className="external-link" href={p.url||p.source_url} target="_blank" rel="noreferrer">Asıl kaynağı aç ↗</a>}</>;
  if(t)return <><h3>Kaynak işlem kaydı</h3><pre>{JSON.stringify(t,null,2)}</pre></>;
  if(a)return <><h3>Kaynak hesap kaydı</h3><pre>{JSON.stringify(a,null,2)}</pre></>;
  return <Empty title="Kaynak ayrıntısı bulunamadı" text="Bu referans için mevcut vaka veya run kaydında görüntülenebilir veri yok."/>;
}
const App = makeWorkspace({api, Icon, Badge, Graph, Inspector, CritiqueView, RefLinks, date, money, asText, roleName});
createRoot(document.getElementById('root')!).render(<React.StrictMode><App/></React.StrictMode>);
