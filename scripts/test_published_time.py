import unittest
from sync_dates import parse_date, apply_update
from lifecycle import extract

class PublishedTimes(unittest.TestCase):
    def test_explicit_aoe_clock_is_not_replaced_with_end_of_day(self):
        self.assertEqual(parse_date('January 22, 2027 5:00 PM AoE')['at'],'2027-01-22T17:00:00-12:00')

    def test_numeric_offset_and_twelve_hour_clock(self):
        self.assertEqual(parse_date('January 22, 2027 11:30 PM UTC-8')['at'],'2027-01-22T23:30:00-08:00')

    def test_published_cet_clock(self):
        self.assertEqual(parse_date('March 5, 2027 11:00 PM CET')['at'],'2027-03-05T23:00:00+01:00')

    def test_named_pacific_timezone_observes_dst(self):
        self.assertEqual(parse_date('July 5, 2027 17:00 Pacific Time')['at'],'2027-07-05T17:00:00-07:00')
        self.assertEqual(parse_date('January 5, 2027 17:00 Pacific Time')['at'],'2027-01-05T17:00:00-08:00')

    def test_clock_without_zone_is_preserved_but_not_guessed(self):
        value=parse_date('January 22, 2027 17:00')
        self.assertEqual(value['local_time'],'17:00');self.assertNotIn('at',value)

    def test_invalid_clock_is_rejected(self):
        self.assertIsNone(parse_date('January 22, 2027 25:00 UTC'))

    def test_new_clock_without_zone_does_not_keep_a_different_old_clock(self):
        c={'id':'fixture','events':[],'milestones':{'paper':{'at':'2027-01-22T23:59:00-12:00'}}}
        apply_update(c,'paper',parse_date('January 22, 2027 17:00'),'https://example.org/','Published clock without zone','2026-12-11T00:00:00Z',[])
        self.assertEqual(c['milestones']['paper']['local_time'],'17:00')
        self.assertNotIn('at',c['milestones']['paper'])

    def test_announced_notification_time_is_preserved(self):
        updates,_=extract('<table><tr><td>Author notification</td><td>January 22, 2027 5 pm UTC</td></tr></table>',{'name':'AAAI','year':2027},'https://example.org/',parse_date)
        self.assertEqual(updates[0][1]['at'],'2027-01-22T17:00:00+00:00')
