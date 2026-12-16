import {useEffect,useRef,useState} from 'react';
import {ArrowUp,BookOpen,MessageCircle,Search,Sparkles,X} from 'lucide-react';
import {api,type Report,type Evidence} from './types';

type Answer={text:string;refs:Evidence[]};
type Exchange={question:string;answer:Answer};
const stop=new Set('a an and are as at be by can could do does for from how i in is it me my of on or please report research show tell that the their this to was were what when where which who why will with would you your comments comment evidence find about'.split(' '));
function terms(value:string){return [...new Set((value.toLowerCase().match(/[\p{L}\p{N}]+/gu)||[]).filter(t=>t.length>2&&!stop.has(t)))];}
export function localAnswer(report:Report,question:string):Answer{
 const q=question.trim().toLowerCase(), evidence=report.extended.evidence;
 const byId=new Map(evidence.map(e=>[e.id,e]));
 if(/^(what are |show |summarize )?(the )?(main |key |top )?themes[?.!]*$/.test(q)||q==='what are the main themes?'){
  const clusters=[...report.research.clusters].sort((a,b)=>b.count-a.count).slice(0,5);
  return {text:clusters.length?'Largest themes in this collected sample:\n'+clusters.map(c=>c.insight.title+' — '+c.count+' comments ('+(c.share*100).toFixed(1)+'%)').join('\n')+'\nThese are descriptive clusters, not population estimates.':'No themes were found.',refs:[...new Set(clusters.flatMap(c=>c.evidence.map(e=>e.id)))].map(id=>byId.get(id)).filter((e):e is Evidence=>Boolean(e)).slice(0,4)};
 }
 if(/^(what are (the )?)?(research )?limitations[?.!]*$/.test(q)||q==='what are the limitations?'){
  return {text:report.extended.limitations.join('\n')||'Review the Methods tab for the research limitations.',refs:[]};
 }
 if(/^(show |what are (the )?)?(recommended |suggested )?(next steps|actions)[?.!]*$/.test(q)){
  const actions=report.extended.editor.actions.slice(0,5);
  return {text:actions.length?'Existing report recommendations (review before acting):\n'+actions.map(a=>a.text).join('\n'):'No recommendations were recorded.',refs:[...new Set(actions.flatMap(a=>a.evidence_ids))].map(id=>byId.get(id)).filter((e):e is Evidence=>Boolean(e)).slice(0,4)};
 }
 const words=terms(q);
 const ranked=evidence.map(e=>({e,score:words.reduce((n,w)=>n+(terms(e.text+' '+e.group+' '+e.reason).includes(w)?1:0),0)})).filter(x=>x.score>0).sort((a,b)=>b.score-a.score).slice(0,5);
 if(!ranked.length)return {text:'No matching terms were found in the selected evidence library. Try a specific topic or keyword, or choose one of the suggested questions. This does not mean the topic is absent from the full comment collection.',refs:[]};
 return {text:'Found '+ranked.length+' matching evidence records (up to five, ranked by shared keywords). Read the excerpts below in context. This is a local evidence search, not an AI-generated interpretation.',refs:ranked.map(x=>x.e)};
}

export default function EvidenceAssistant({run,open,compact,onClose,onEvidence}:{run:string;open:boolean;compact:boolean;onClose:()=>void;onEvidence:(id:string)=>void}){
 const [question,setQuestion]=useState(''),[messages,setMessages]=useState<Exchange[]>([]),[busy,setBusy]=useState(false),[error,setError]=useState('');
 const body=useRef<HTMLDivElement>(null), panel=useRef<HTMLElement>(null),close=useRef<HTMLButtonElement>(null);
 const onCloseRef=useRef(onClose);onCloseRef.current=onClose;
 useEffect(()=>{if(open&&body.current&&messages.length)body.current.scrollTop=body.current.scrollHeight},[messages,open]);
 useEffect(()=>{if(!open||!compact)return;const previous=document.body.style.overflow;document.body.style.overflow='hidden';close.current?.focus({preventScroll:true});const handle=(event:KeyboardEvent)=>{if(event.key==='Escape'){onCloseRef.current();return}if(event.key==='Tab'){const nodes=Array.from(panel.current?.querySelectorAll<HTMLElement>('button:not(:disabled), input:not(:disabled)')||[]).filter(el=>el.getClientRects().length>0);if(!nodes.length)return;const first=nodes[0],last=nodes[nodes.length-1];if(event.shiftKey&&document.activeElement===first){event.preventDefault();last.focus()}else if(!event.shiftKey&&document.activeElement===last){event.preventDefault();first.focus()}}};document.addEventListener('keydown',handle);return()=>{document.body.style.overflow=previous;document.removeEventListener('keydown',handle)}},[open,compact]);
 async function ask(raw:string){const q=raw.trim();if(!q||busy)return;setBusy(true);setError('');try{const report=await api<Report>('runs/'+run+'/report');const answer=localAnswer(report,q);setMessages(m=>[...m,{question:q,answer}].slice(-20));setQuestion('')}catch(e){setMessages([]);setError((e as Error).message)}finally{setBusy(false)}}
 return <section ref={panel} hidden={!open} className="assistantPanel" role={compact&&open?'dialog':undefined} aria-modal={compact&&open?true:undefined} aria-label="Ask your report"><div className="assistantHeader"><span className="assistantMark"><Sparkles size={18}/></span><div><strong>Ask your report</strong><small>Local evidence assistant</small></div>{messages.length>0&&<button className="icon" aria-label="Clear conversation" disabled={busy} onClick={()=>{setMessages([]);setError('')}}><X size={16}/></button>}<button ref={close} className="icon assistantClose" onClick={onClose} aria-label="Close assistant"><X size={20}/></button></div>
 <div ref={body} className="assistantBody" aria-live="polite">
 {!messages.length&&<><div className="assistantWelcome"><MessageCircle size={23}/><h3>Start with a question.</h3><p>Explore themes, search selected comments, or revisit the report's recommendations.</p></div><div className="suggestedQuestions">{['What are the main themes?','What are the limitations?','Show next steps'].map(q=><button key={q} disabled={busy} onClick={()=>void ask(q)}>{q}<ArrowUp size={13}/></button>)}</div></>}
 {messages.map((m,i)=><div className="assistantExchange" key={i}><div className="userBubble">{m.question}</div><div className="answerBubble"><small><BookOpen size={13}/> From this report</small><p>{m.answer.text}</p>{m.answer.refs.map(e=><button className="evidenceLink" key={e.id} onClick={()=>onEvidence(e.id)}><span>{e.text.slice(0,155)}{e.text.length>155?'…':''}</span><small>View evidence · {e.id}</small></button>)}</div></div>)}
 {busy&&<p className="small" role="status">Searching your report…</p>}{error&&<p className="notice error" role="alert">{error}</p>} 
 </div><form className="assistantComposer" onSubmit={e=>{e.preventDefault();void ask(question)}}><Search size={16}/><input aria-label="Ask your report" enterKeyHint="send" placeholder="Ask about your research…" value={question} maxLength={500} onChange={e=>setQuestion(e.target.value)}/><button className="primary" aria-label="Send question" disabled={!question.trim()||busy}><ArrowUp size={17}/></button></form><p className="assistantFoot">No cloud requests. Searches selected evidence, not all comments. No generated AI answers.</p></section>
}
