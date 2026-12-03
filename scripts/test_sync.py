import json
from pathlib import Path
import unittest
from sync_dates import parse_date, Rows, STAGES, apply_update, fetch
from unittest.mock import patch,MagicMock
from urllib.error import URLError,HTTPError
from official_adapters import extract_custom

ROOT=Path(__file__).resolve().parents[1]
class DateSafety(unittest.TestCase):
    def test_aoe_has_explicit_offset(self):
        self.assertEqual(parse_date("Jan 22 '27 (Anywhere on Earth)")['at'],'2027-01-22T23:59:00-12:00')
    def test_bare_notification_has_no_invented_time(self):
        self.assertEqual(parse_date("Dec 16 '26"),{'on':'2026-12-16','original':'2026-12-16 · 시각 미공개'})
    def test_ranges_are_not_misread_as_single_dates(self):
        for text in ["January 25 - February 1, 2027 AOE","Jan 25 '27 - Feb 01 '27","Aug 3–10, 2026","TBA"]:
            self.assertIsNone(parse_date(text),text)
    def test_invalid_calendar_day_rejected(self):
        self.assertIsNone(parse_date("Feb 30 '27"))
    def test_missing_year_not_guessed(self):
        self.assertIsNone(parse_date('January 22'))
    def test_real_source_leading_spacer_column(self):
        p=Rows();p.feed("<table><tr><td></td><td>Full Paper Submission Deadline</td><td>Jan 22 '27 (Anywhere on Earth)</td></tr></table>")
        self.assertEqual(p.rows[0][1],'Full Paper Submission Deadline')
        self.assertEqual(parse_date(p.rows[0][2])['at'],'2027-01-22T23:59:00-12:00')
    def test_all_requested_management_stages_exist(self):
        self.assertTrue({'abstract','paper','supplement','reviews','rebuttal_start','rebuttal_end','discussion_end','meta','commitment','notification','camera','registration','poster','conference'}.issubset({s[0] for s in STAGES}))
    def test_repository_data_is_consistent(self):
        data=json.loads((ROOT/'data/conferences.json').read_text(encoding='utf-8'))
        self.assertEqual(len({c['id'] for c in data}),len(data))
        self.assertNotIn('COLT',{c['name'] for c in data})
        for c in data:
            self.assertTrue(c['source'].startswith('https://'))
            for r in c.get('milestones',{}).values():
                if r.get('at'): self.assertRegex(r['at'],r'(Z|[+-]\d\d:\d\d)$')
                if r.get('on'): self.assertNotIn('at',r)
                if r.get('end'): self.assertGreaterEqual(r['end'],r['date'])

class ScheduleChanges(unittest.TestCase):
    def venue(self,value):
        return {'id':'fixture','events':[{'stage':'paper',**value}],'milestones':{'paper':value.copy()}}
    def update(self,c,value,history):
        apply_update(c,'paper',value,'https://example.org','Fixture only','2026-12-03T08:00:00Z',history)
    def test_extension_updates_calendar_and_history_once(self):
        c=self.venue({'at':'2027-01-01T23:59:00-12:00'});h=[]
        self.update(c,{'at':'2027-01-08T23:59:00-12:00'},h)
        self.assertEqual(h[0]['kind'],'extended');self.assertEqual(c['events'][0]['at'],'2027-01-08T23:59:00-12:00')
        self.update(c,{'at':'2027-01-08T23:59:00-12:00'},h)
        self.assertEqual(len(h),1);self.assertIn('previous',c['milestones']['paper'])
    def test_earlier_deadline_is_recorded(self):
        c=self.venue({'on':'2027-02-02'});h=[]
        self.update(c,{'on':'2027-02-01'},h)
        self.assertEqual(h[0]['kind'],'advanced');self.assertTrue(c['events'][0]['dateOnly'])
    def test_equivalent_offset_is_not_a_revision(self):
        c=self.venue({'at':'2027-01-01T23:59:00-12:00'});h=[]
        self.update(c,{'at':'2027-01-02T11:59:00+00:00'},h);self.assertEqual(h,[])
    def test_published_time_is_not_false_extension(self):
        c=self.venue({'on':'2027-01-01'});h=[]
        self.update(c,{'at':'2027-01-01T23:59:00-12:00'},h);self.assertEqual(h,[])
    def test_retired_table_date_is_ignored(self):
        p=Rows();p.feed("<tr><td>Paper Deadline</td><td><del>Jan 1 '27</del>Jan 8 '27 AoE</td></tr>")
        self.assertEqual(parse_date(p.rows[0][1])['at'],'2027-01-08T23:59:00-12:00')
    def test_interspeech_paper_update_has_own_stage(self):
        rows=extract_custom('interspeech27','<p><del>09 Feb 2027</del>16 Feb 2027 Paper update deadline</p>',parse_date)
        self.assertEqual(rows[0][0],'paper_update');self.assertEqual(rows[0][1]['on'],'2027-02-16')
    def test_embc_does_not_mix_tracks(self):
        rows=extract_custom('embc27','Full Contributed Papers 24 Jan 2027 Submission Deadline 1 Page Research Poster Papers 22 Feb 2027 Submission Deadline',parse_date)
        self.assertEqual(len(rows),1);self.assertEqual(rows[0][1]['at'],'2027-01-24T23:59:00-12:00')

class SourceRetry(unittest.TestCase):
    def test_transient_network_failure_is_retried(self):
        response=MagicMock();response.__enter__.return_value.read.return_value=b'official schedule';response.__enter__.return_value.headers={'Content-Type':'text/html'}
        with patch('sync_dates.urlopen',side_effect=[URLError('timeout'),response]) as request,patch('sync_dates.time.sleep'):
            self.assertEqual(fetch('https://example.org')[0],b'official schedule');self.assertEqual(request.call_count,2)
    def test_access_denied_is_not_retried(self):
        with patch('sync_dates.urlopen',side_effect=HTTPError('https://example.org',403,'denied',{},None)) as request,patch('sync_dates.time.sleep'):
            with self.assertRaises(HTTPError):fetch('https://example.org')
            self.assertEqual(request.call_count,1)

if __name__=='__main__': unittest.main()
