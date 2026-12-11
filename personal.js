(() => {
'use strict';
const root=document.querySelector('#research'),workshops=document.body.dataset.page==='workshops',venues=window.CONFERENCES.filter(c=>(c.kind==='workshop')===workshops),stages=Object.fromEntries(window.STAGES.map(s=>[s.id,s]));
const model={officialStages:v=>Object.entries(v.milestones||{}).filter(([,r])=>r.at||r.on||r.date).map(([id,r])=>({id,...r})).sort((a,b)=>String(a.at||a.on||a.date).localeCompare(b.at||b.on||b.date))};
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let lang=document.documentElement.lang,zone='Asia/Seoul',saved=[];
const bi=(a,b)=>lang==='ko'?a:b,venue=id=>venues.find(c=>c.id===id),scoped=ids=>Array.isArray(ids)?ids.filter(id=>venue(id)):[];
try{saved=scoped(JSON.parse(localStorage.getItem('paper-season-stars')||'[]'));}catch{}
function field(c){return (window.PAPER_FIELDS[c.field]||[c.field,c.field])[lang==='ko'?0:1];}
function stageName(id,c){if(id==='conference'&&venue(c?.venue)?.kind==='workshop')return bi('워크숍 개최','Workshop');return lang==='ko'?(stages[id]?.label||id):(window.PAPER_STAGE_EN[id]||id);}
function officialDate(r){if(r.at){if(zone==='original')return String(r.original||r.at).replace('시각 미공개',bi('시각 미공개','time not announced'));return new Intl.DateTimeFormat('sv-SE',{timeZone:zone,year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false}).format(new Date(r.at))+(zone==='UTC'?' UTC':' KST');}return (r.on||r.date)+(r.end&&r.end!==(r.on||r.date)?' – '+r.end:'')+' · '+(r.on?bi('시각 미공개','time not announced'):bi('현지 날짜','local dates'));}
function frame(){root.innerHTML=`<div class="research-heading"><div><h2 id="research-title">${workshops?bi('관심 워크숍의 준비 순서','Prepare for your saved workshops'):bi('관심 학회의 준비 순서','Prepare for your saved conferences')}</h2><p>${bi('관심 항목을 고르면 주요 마감과 준비 순서를 바로 확인할 수 있습니다.','Choose saved venues to see their key deadlines and preparation order.')}</p></div><a href="#process">${bi('공식 과정 살펴보기','Explore official stages')}</a></div><details class="saved-settings" id="saved-settings" ${saved.length?'':'open'}><summary><span>${workshops?bi('관심 워크숍 선택','Choose saved workshops'):bi('관심 학회 선택','Choose saved conferences')}</span><strong id="saved-count"></strong></summary><div id="saved-grid" class="saved-grid"></div></details><div id="saved-chips" class="saved-chips"></div><div id="saved-plans" class="saved-plans"></div><p class="plan-storage-note">${bi('관심 설정은 이 브라우저에 저장됩니다. 제출 요건은 공식 안내를 확인하세요.','Saved venues stay in this browser. Check official instructions for submission requirements.')}</p>`;drawSaved();}
function drawSaved(){root.querySelector('#saved-count').textContent=saved.length;root.querySelector('#saved-grid').innerHTML=venues.map(c=>`<label><input type="checkbox" data-personal-star="${c.id}" ${saved.includes(c.id)?'checked':''}><span><strong>${esc(c.name)} ${c.year}</strong><small>${esc(field(c))}${workshops?' · '+esc(c.parent):''}</small></span></label>`).join('');root.querySelector('#saved-chips').innerHTML=saved.map(id=>venue(id)).map(c=>`<span>★ ${esc(c.name)} ${c.year}</span>`).join('');drawPlans();}
const preparation={
 coauthor_profile:['공저자의 프로필·ORCID 등록을 유예 마감 전까지 완료하세요. 제출 저자 프로필은 논문 제출 때 필요합니다.','Complete coauthor profiles and ORCID before the grace deadline. The submitting author needs a working profile at submission.'],
 meta:['메타리뷰와 최종 평가를 확인하고 커밋·재투고를 준비하세요.','Read meta-reviews and prepare commitment or resubmission.'],
 reviewer_registration:['지정 리뷰 기여자의 자격과 등록 상태를 확인하세요.','Check the designated review contributor’s eligibility and registration.'],
 reviewer_profile:['모든 저자의 리뷰어 등록 상태를 확인하세요.','Check reviewer registration for all authors.'],
 checklist:['공식 윤리·Responsible NLP 체크리스트를 제출하세요.','Submit the official ethics / Responsible NLP checklist.'],
 copyright:['출판·저작권 동의와 저자 정보를 확인하세요.','Check the publication agreement and author details.'],
 slides:['학회 규격에 맞춰 발표 슬라이드를 제출하세요.','Submit presentation slides in the required format.'],
 video:['발표 영상 규격과 업로드 안내를 확인하세요.','Check presentation video specifications and upload instructions.'],
 profile:['계정·프로필과 공저자 정보를 미리 확인하세요.','Check account, profile and coauthor details early.'],
 abstract:['제목·초록·저자 정보를 정리하고 등록하세요.','Prepare and register the title, abstract and author details.'],
 paper:['본문 PDF, 익명성, 페이지 수와 제출 형식을 점검하세요.','Check the paper PDF, anonymity, page limit and submission format.'],
 supplement:['추가 실험과 부록·코드 등 제출 자료를 정리하세요.','Organize supplementary experiments, appendices and supporting files.'],
 paper_update:['수정 가능한 범위와 최종 업로드 파일을 확인하세요.','Check allowed changes and the final uploaded version.'],
 reviews:['리뷰를 읽고 쟁점과 보완할 근거를 정리하세요.','Read the reviews and organize issues and supporting evidence.'],
 rebuttal_start:['질문별 답변과 필요한 실험 근거를 준비하세요.','Prepare responses and evidence for each reviewer question.'],
 rebuttal_end:['답변 분량·형식을 확인하고 최종 제출하세요.','Check response length and format, then submit the final response.'],
 notification:['채택 결과와 후속 제출·등록 안내를 확인하세요.','Check the decision and follow-up submission and registration instructions.'],
 commitment:['리뷰된 논문의 커밋 자격과 제출 대상을 확인하세요.','Check eligibility and the target venue for your reviewed paper.'],
 camera:['수정 원고, 저자 정보와 출판용 최종 파일을 준비하세요.','Prepare revisions, author details and final publication files.'],
 registration:['저자 등록 요건과 참가 일정을 확인하세요.','Check author registration requirements and attendance plans.'],
 poster:['포스터·영상·슬라이드 등 요구되는 발표 자료를 준비하세요.','Prepare the presentation materials requested by your venue.'],
 conference:['발표 순서와 현지·온라인 참가 일정을 확인하세요.','Check the presentation schedule and attendance arrangements.']
};
function drawPlans(){
 const el=root.querySelector('#saved-plans');if(!el)return;
 el.innerHTML=saved.map(id=>venue(id)).filter(Boolean).map(v=>{
  const rs=model.officialStages(v),upcoming=rs.find(r=>r.at?Date.parse(r.at)>Date.now():(r.end||r.on||r.date)>=new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Seoul'}).format(new Date())),hint=upcoming?(preparation[upcoming.id]||['공식 안내에 맞춰 다음 단계의 자료를 준비하세요.','Prepare the next stage according to the official instructions.'])[lang==='ko'?0:1]:bi('공식 일정과 다음 회차 공지를 확인하세요.','Check the official schedule and announcements for the next edition.');
  const name=r=>stageName(r.id,{venue:v.id}),past=r=>r.at?Date.parse(r.at)<Date.now():(r.end||r.on||r.date)<new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Seoul'}).format(new Date());
  return `<article class="saved-plan"><div class="saved-plan-heading"><div><h3>${esc(v.name)} <small>${v.year}</small></h3><p>${esc(field(v))}${v.kind==='workshop'?' · '+bi('워크숍','Workshop')+' @ '+esc(v.parent):''}</p></div><a href="${esc(v.source)}" target="_blank" rel="noopener noreferrer">${bi('공식 안내','Official details')}</a></div><div class="plan-key-dates">${['paper','notification','camera'].map(id=>{const r=rs.find(x=>x.id===id);return `<div class="plan-key-date ${id} ${r&&past(r)?'elapsed':''}"><span>${id==='paper'?bi('본논문 마감','Full paper deadline'):id==='notification'?bi('채택 결과 발표','Acceptance notification'):bi('최종 논문 제출','Camera-ready deadline')}</span><strong>${r?esc(officialDate(r)):bi('날짜 확인 필요','Date to be verified')}</strong>${r?.previous?`<small>${bi('변경 전','Previously')} <del>${esc(r.previous)}</del></small>`:''}</div>`;}).join('')}</div><p class="plan-storage-note">${bi('미확인 단계도 투고 과정에서 확인하세요. 날짜가 없다고 면제되는 것은 아닙니다.','Check unverified stages in the submission journey; a missing date does not make a requirement optional.')}</p><div class="plan-next"><strong>${upcoming?bi('다음 준비','Prepare next')+' · '+esc(name(upcoming)):bi('다음 일정 확인','Check next dates')}</strong><p>${esc(hint)}</p></div><details class="plan-sequence" open><summary>${bi('준비 순서와 전체 일정','Preparation order and all dates')} <small>${rs.length} ${bi('개 확인된 단계','verified stages')}</small></summary><ol>${rs.map(r=>`<li class="${past(r)?'elapsed':''} ${r.id===upcoming?.id?'next-stage':''}"><strong>${esc(name(r))}</strong><time>${esc(officialDate(r))}</time>${r.needs_review?`<p class="review-flag">${bi('공식 출처·날짜 확인 필요','Verify official sources and dates')}</p>`:''}<p>${esc((preparation[r.id]||['학회 안내에 맞춰 자료와 진행 상황을 확인하세요.','Check the required materials and progress in the official instructions.'])[lang==='ko'?0:1])}</p><a href="${esc(r.source||v.source)}" target="_blank" rel="noopener noreferrer">${bi('출처','Source')}</a></li>`).join('')}</ol>${!rs.length?`<p>${bi('수록된 공식 날짜를 확인하고 있습니다.','Official dates are being checked.')}</p>`:''}</details></article>`;
 }).join('');
}

root.addEventListener('change',e=>{if(e.target.dataset.personalStar)document.dispatchEvent(new CustomEvent('paper-season:star',{detail:e.target.dataset.personalStar}));});
document.addEventListener('paper-season:render',e=>{const change=lang!==e.detail.lang||zone!==e.detail.zone;lang=e.detail.lang;zone=e.detail.zone;saved=scoped(e.detail.saved);if(change)frame();else drawSaved();});
frame();
})();
