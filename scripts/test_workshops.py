import unittest
from sync_dates import parse_date,apply_update
from workshop_adapters import extract_workshop,WORKSHOPS

class WorkshopSources(unittest.TestCase):
 def extract(self,cid,html,page=0):return extract_workshop(cid,html,WORKSHOPS[cid]['pages'][page],parse_date)
 def test_completed_ccai_dates_keep_explicit_extension(self):
  rows=self.extract('ccai26','<li><s>Abstract submission deadline: August 22, 2026, extended to August 29, 2026, 23:59 AoE</s></li>')
  self.assertEqual(rows[0][1]['at'],'2026-08-29T23:59:00-12:00')
 def test_robot_retired_deadline_is_not_selected(self):
  rows=self.extract('robotlearning26','<li>Submission Deadline: <del>August 26, 2026</del> September 2, 2026 (11:59 PM AoE)</li>')
  self.assertEqual(rows[0][1]['at'],'2026-09-02T23:59:00-12:00')
 def test_workshop_day_is_local_date_not_submission_or_parent_date(self):
  rows=self.extract('opt26','<li>Workshop date: December 11, 2026</li>')
  self.assertEqual(rows[0][1],{'date':'2026-12-11','end':'2026-12-11','zone':'Australia/Sydney'})
 def test_meeting_change_updates_calendar_and_history(self):
  c={'id':'workshop','events':[{'stage':'conference','date':'2026-12-11','end':'2026-12-11'}],'milestones':{'conference':{'date':'2026-12-11'}}};changes=[]
  apply_update(c,'conference',{'date':'2026-12-12','end':'2026-12-12','zone':'Australia/Sydney'},'https://example.org','fixture','2026-12-03',changes)
  self.assertEqual(c['events'][0]['date'],'2026-12-12');self.assertEqual(changes[0]['kind'],'extended')
 def test_mutable_site_cannot_silently_roll_into_new_year(self):
  self.assertEqual(self.extract('opt26','<li>Workshop date: December 11, 2027</li>'),[])
 def test_ai4mat_uncertain_day_not_used_but_schedule_page_is(self):
  self.assertEqual(self.extract('ai4mat26','<li>Workshop Date &amp; Location: December 11th or December 12th, 2026</li>'),[])
  rows=self.extract('ai4mat26','<p>The workshop is scheduled to be on December 12, 2026 during NeurIPS 2026.</p>',1)
  self.assertEqual(rows[0][1]['date'],'2026-12-12')
 def test_brainbody_bare_notification_never_gets_invented_time(self):
  rows=self.extract('brainbody26','<li>Accept/Reject Notification September 29, 2026</li>')
  self.assertEqual(rows[0][1]['on'],'2026-09-29');self.assertNotIn('at',rows[0][1])
