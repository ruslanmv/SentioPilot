export type Statement={text:string;evidence_ids:string[]};
export type Chapter={title:string;role?:string;status:string;summary:string;paragraphs:Statement[];actions:Statement[];caveat:string};
export type Evidence={id:string;text:string;group:string;kind:string;reason:string;score:number};
export type Cluster={id:string;count:number;share:number;terms:string[];insight:{title:string;insight:string;direction:string};evidence:(Evidence&{similar:{id:string;text?:string;similarity:number}[]})[]};
export type Report={meta:{demo:boolean;video_id:string|null;warnings:string[];profile:string};research:{question:string;total:number;clusters:Cluster[];points:{id:string;cluster:string;x:number;y:number}[];backend:string;coverage:unknown};extended:{chapters:Chapter[];editor:Chapter;evidence:Evidence[];evidence_pool_size:number;limitations:string[]}};
export type Job={status:'running'|'complete'|'error';stage:string;detail:string;metrics:{comments?:number;clusters?:number;agents_done?:number;agents_total?:number}};
export type Settings={youtube_key:string;use_ai:boolean;policy_reviewed:boolean;allow_model_processing:boolean;model:string;profile:string;backend:string;max_comments:number|null};
export type History={id:string;demo:boolean;video_id:string|null};
let accessKey="";
export function setAccessKey(key:string){accessKey=key;}
export async function downloadReport(run:string,format:"md"|"json"="md"){const r=await fetch("/api/runs/"+run+"/download?format="+format,{headers:{"X-Sentio-Access":accessKey}});if(!r.ok)throw new Error("Report download failed.");const url=URL.createObjectURL(await r.blob());const a=document.createElement("a");a.href=url;a.download="sentiopilot-report."+format;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
export async function api<T>(path:string,body?:unknown):Promise<T>{const r=await fetch('/api/'+path,{method:body===undefined?"GET":"POST",headers:{'Content-Type':'application/json','X-SentioPilot':'local','X-Sentio-Access':accessKey},body:body===undefined?undefined:JSON.stringify(body)});if(!r.ok){const e=await r.json().catch(()=>({detail:'Local API unavailable'}));throw new Error(typeof e.detail==='string'?e.detail:'Check the request settings.');}return r.json();}
