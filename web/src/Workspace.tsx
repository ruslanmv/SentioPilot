import type {ReactNode} from 'react';
import {ArrowRight,ArrowUpRight,BookOpen,ChevronRight,Clock3,FileText,History,House,Plus,Settings2,ShieldCheck,Users,Waypoints} from 'lucide-react';
import type {History as HistoryItem} from './types';

type Props={accountName?:string;onSignOut?:()=>void;children:ReactNode;mode:string;page:'home'|'report'|'channel'|'history';busy:boolean;history:HistoryItem[];activeRun:string|null;onHome:()=>void;onChannel:()=>void;onHistory:()=>void;onSettings:()=>void;onOpen:(id:string)=>void};
export default function Workspace({accountName,onSignOut,children,mode,page,busy,history,activeRun,onHome,onChannel,onHistory,onSettings,onOpen}:Props){
 const title=page==='channel'?'My Channel':page==='history'?'Research history':page==='report'?'Research report':'New research';
 return <div className="workspace">
 <a href="#workspace-main" className="skipLink">Skip to content</a>
 <aside className="workspaceSide" aria-label="Workspace navigation">
  <button className="workspaceBrand" onClick={onHome} disabled={busy} aria-label="SentioPilot home"><span className="mark"><Waypoints size={21}/></span><span>SentioPilot<small>RESEARCH STUDIO</small></span></button>
  <button className="primary newResearch" onClick={onHome} disabled={busy}><Plus size={19}/> New research</button>
  <div className="navLabel">WORKSPACE</div>
  <nav className="sideNav mainNav" aria-label="Research">
   <button className={page==='home'?'current':''} aria-current={page==='home'?'page':undefined} onClick={onHome} disabled={busy}><House size={18}/><span>Home</span></button>
   <button className={page==='history'?'current':''} aria-current={page==='history'?'page':undefined} onClick={onHistory} disabled={busy}><History size={18}/><span>History</span></button>
   {mode==='local'&&<button className={page==='channel'?'current':''} aria-current={page==='channel'?'page':undefined} onClick={onChannel} disabled={busy}><Users size={18}/><span>My Channel</span><small>Optional</small></button>}
   {mode!=='demo'&&<button className="mobileSettings" onClick={onSettings}><Settings2 size={20}/><span>Settings</span></button>}
  </nav>
  <div className="navLabel recentLabel">RECENT RESEARCH</div>
  <div className="recentNav">{history.slice(0,5).map(h=><button key={h.id} className={h.id===activeRun&&page==='report'?'current':''} onClick={()=>onOpen(h.id)} disabled={busy} title={h.demo?'Synthetic example':h.video_id||'Saved research'}><FileText size={16}/><span>{h.demo?'Synthetic example':h.video_id||'Saved research'}</span></button>)}{!history.length&&<p>No research yet.</p>}{history.length>5&&<button onClick={onHistory} disabled={busy}><Clock3 size={16}/> View all research <ArrowRight size={14}/></button>}</div>
  <div className="sideBottom"><div className="privacyNote"><ShieldCheck size={18}/><div><strong>{mode==='demo'?'Synthetic demo':mode==='private'?'Private workspace':'Local workspace'}</strong><small>Cloud AI is optional</small></div></div><nav className="sideNav" aria-label="Preferences">{mode!=='demo'&&<button onClick={onSettings}><Settings2 size={18}/><span>Settings</span></button>}<a href="https://github.com/ruslanmv/SentioPilot#quick-start" target="_blank" rel="noreferrer"><BookOpen size={18}/><span>Help & guide</span><ArrowUpRight size={14}/></a></nav></div>
 </aside>
 <div className="workspaceBody"><header className="workspaceTop"><div className="breadcrumbs"><span>Workspace</span><ChevronRight size={15}/><strong>{title}</strong></div><div className="workspaceTopActions">{accountName&&<span className="small">Signed in · {accountName}</span>}{onSignOut&&<button className="textbtn" disabled={busy} onClick={onSignOut}>Sign out</button>}{mode!=='demo'&&<button className="quiet topSettings" onClick={onSettings} aria-label="Settings"><Settings2 size={18}/></button>}<span className="workspaceStatus"><i/>{busy?'Research running':'Research studio'}</span></div></header>
 <main id="workspace-main" tabIndex={-1}>{children}</main>
 <footer><span>SentioPilot · Open-source research</span>{onSignOut&&<button className="textbtn mobileAccount" disabled={busy} onClick={onSignOut}>Sign out</button>}<a href="https://github.com/ruslanmv/SentioPilot" target="_blank" rel="noreferrer">GitHub <ArrowUpRight size={13}/></a></footer>
 </div></div>
}
