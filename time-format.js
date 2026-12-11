(function(root,factory){
  const api=factory();
  if(typeof module==='object'&&module.exports)module.exports=api;
  else root.PaperTime=api;
})(typeof window==='object'?window:globalThis,function(){
  'use strict';
  function original(r){
    if(!r.at)return '';
    const wall=r.at.slice(0,16).replace('T',' '),offset=r.at.endsWith('Z')?'+00:00':r.at.slice(-6),raw=String(r.original||'');
    const label=/\bAoE\b|Anywhere on Earth/i.test(raw)&&offset==='-12:00'?'AoE':raw.match(/\b(?:PST|PDT|EST|EDT|CET|CEST|KST)\b/)?.[0]||raw.match(/\b(?:America|Asia|Europe|Pacific|Australia|Africa|Atlantic|Indian)\/[\w+-]+(?:\/[\w+-]+)?/)?.[0];
    return `${wall} ${label?label+' (':''}UTC${offset}${label?')':''}`;
  }
  function converted(r,zone){
    return new Intl.DateTimeFormat('sv-SE',{timeZone:zone,year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false}).format(new Date(r.at))+(zone==='Asia/Seoul'?' KST':' UTC');
  }
  function format(r,{lang='en',zone='original'}={}){
    if(r.month){const [y,m]=r.month.split('-').map(Number);return new Intl.DateTimeFormat(lang==='ko'?'ko-KR':'en-US',{year:'numeric',month:'long',timeZone:'UTC'}).format(new Date(Date.UTC(y,m-1,1)))+' · '+(lang==='ko'?'일자 미발표':'day to be announced');}
    if(!r.at){
      const day=r.on||r.date;if(!day)return lang==='ko'?'일정 발표 대기':'Date to be announced';
      const range=r.end&&r.end!==day?' – '+r.end:'';
      if(r.local_time)return `${day}${range} ${r.local_time} · ${lang==='ko'?'시간대 미공개':'timezone not announced'}`;
      return `${day}${range} · ${r.on||r.dateOnly?(lang==='ko'?'시각 미공개':'time not announced'):(lang==='ko'?'현지 날짜':'local dates')}`;
    }
    const parts=[original(r)],offset=r.at.endsWith('Z')?'+00:00':r.at.slice(-6);
    if((lang==='ko'||zone==='Asia/Seoul')&&offset!=='+09:00')parts.push(converted(r,'Asia/Seoul'));
    if(zone==='UTC'&&offset!=='+00:00')parts.push(converted(r,'UTC'));
    return parts.join(' · ');
  }
  return {original,format};
});
