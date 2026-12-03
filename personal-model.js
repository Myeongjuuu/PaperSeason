/* Personal records have no network or account dependency. */
(function(root){
'use strict';
const statuses=['draft','submitted','rebuttal','accepted','rejected','withdrawn','complete'];
function normalize(input,venues){
 if(!input||input.version!==1||!Array.isArray(input.cycles)||input.cycles.length>200)throw new Error('Invalid backup');
 const ids=new Set(),allowed=new Set(venues.map(c=>c.id));
 const cycles=input.cycles.map(c=>{
  if(!c||typeof c.id!=='string'||!c.id||ids.has(c.id)||!allowed.has(c.venue)||!statuses.includes(c.status)||typeof c.title!=='string'||!c.title.trim())throw new Error('Invalid cycle');
  ids.add(c.id);
  const tasks=Array.isArray(c.tasks)?c.tasks:[];
  if(tasks.length>100||tasks.some(t=>!t||typeof t.id!=='string'||typeof t.text!=='string'))throw new Error('Invalid task');
  if(new Set(tasks.map(t=>t.id)).size!==tasks.length)throw new Error('Duplicate tasks');
  return {id:c.id,venue:c.venue,title:c.title.trim().slice(0,160),status:c.status,notes:typeof c.notes==='string'?c.notes.slice(0,8000):'',done:[...new Set(Array.isArray(c.done)?c.done.filter(x=>typeof x==='string'):[])].slice(0,100),tasks:tasks.map(t=>({id:t.id,text:t.text.slice(0,300),done:!!t.done})),archived:!!c.archived};
 });
 return {version:1,cycles};
}
function merge(current,incoming){const byId=new Map(current.map(c=>[c.id,c]));for(const c of incoming)if(!byId.has(c.id))byId.set(c.id,c);return [...byId.values()];}
function officialStages(venue){return Object.entries(venue.milestones||{}).filter(([,r])=>r.at||r.on||r.date).map(([id,r])=>({id,...r})).sort((a,b)=>String(a.at||a.on||a.date).localeCompare(b.at||b.on||b.date));}
const api={statuses,normalize,merge,officialStages};
if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.PaperSeasonPersonal=api;
})(typeof window==='undefined'?{}:window);
