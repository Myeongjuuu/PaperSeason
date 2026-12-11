const test=require('node:test');
const assert=require('node:assert/strict');
const time=require('../time-format.js');
const aoe={at:'2026-12-23T23:59:00-12:00',original:'2026-12-23 23:59 AoE'};
test('English keeps the published timezone and date',()=>{
  assert.equal(time.format(aoe), '2026-12-23 23:59 AoE (UTC-12:00)');
});
test('Korean adds KST including next-day rollover',()=>{
  assert.equal(time.format(aoe,{lang:'ko'}),'2026-12-23 23:59 AoE (UTC-12:00) · 2026-12-24 20:59 KST');
});
test('choosing KST keeps the original timestamp first',()=>{
  assert.equal(time.format(aoe,{lang:'en',zone:'Asia/Seoul'}),'2026-12-23 23:59 AoE (UTC-12:00) · 2026-12-24 20:59 KST');
});
test('UTC selection includes the source timezone',()=>{
  assert.equal(time.format(aoe,{zone:'UTC'}),'2026-12-23 23:59 AoE (UTC-12:00) · 2026-12-24 11:59 UTC');
});
test('a date-only source never acquires an invented clock',()=>{
  assert.equal(time.format({on:'2026-12-17',original:'2026-12-17 23:59 AoE · 시각 미공개'},{lang:'ko'}),'2026-12-17 · 시각 미공개');
});
test('a known clock without a timezone stays visible without conversion',()=>{
  assert.equal(time.format({on:'2027-01-01',local_time:'17:00'},{lang:'ko'}),'2027-01-01 17:00 · 시간대 미공개');
});
test('already-Korean source timestamps are not duplicated',()=>{
  assert.equal(time.format({at:'2027-01-01T17:00:00+09:00',original:'2027-01-01 17:00 KST'},{lang:'ko'}),'2027-01-01 17:00 KST (UTC+09:00)');
});
