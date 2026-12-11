import unittest
from schedule_states import build_schedule
from lifecycle import extract,period,single
from sync_dates import parse_date

class PublicationStates(unittest.TestCase):
    def venue(self,name='EMBC',records=None):return {'id':'fixture','name':name,'year':2027,'source':'https://example.org/','milestones':records or {}}
    def test_published_biomedical_journey_does_not_inherit_arr_tasks(self):
        c=self.venue(records={'paper':{'on':'2027-01-24'},'notification':{'on':'2027-04-16'},'conference':{'date':'2027-07-12'}})
        view=build_schedule(c,{'status':'synced'},'2026-12-11')
        self.assertEqual(set(view['stages']),{'paper','notification','conference'})
        self.assertNotIn('commitment',view['stages']);self.assertNotIn('profile',view['stages'])
    def test_tba_is_publication_pending_and_not_a_collector_failure(self):
        c=self.venue(records={'paper':{'on':'2027-01-24'}})
        entry={'status':'synced','issues':[{'stage':'camera','reason':'unannounced','source':c['source']}]}
        self.assertEqual(build_schedule(c,entry)['stages']['camera']['state'],'not_announced')
    def test_unreachable_source_does_not_claim_a_date_is_unannounced(self):
        view=build_schedule(self.venue(),{'status':'error','pages':[{'status':'error','message':'HTTP 403'}]})
        self.assertEqual(view['state'],'official_reference')
        self.assertTrue(all(s['state']=='official_reference' for s in view['stages'].values()))
    def test_pending_abstract_venue_does_not_require_full_paper(self):
        view=build_schedule(self.venue('SfN'),{'publication':'awaiting_schedule'})
        self.assertIn('abstract',view['stages']);self.assertNotIn('paper',view['stages']);self.assertNotIn('camera',view['stages'])
    def test_review_committee_dates_are_tagged_separately(self):
        view=build_schedule(self.venue('ICLR',{'paper':{'on':'2026-09-25'},'meta_end':{'on':'2026-12-01'}}),{'status':'synced'})
        self.assertEqual(view['stages']['meta_end']['audience'],'committee')
    def test_expired_edition_does_not_show_perpetually_pending_phases(self):
        view=build_schedule(self.venue(records={'conference':{'date':'2026-01-01','end':'2026-01-02'}}),{'status':'synced'},'2026-12-11')
        self.assertEqual(set(view['stages']),{'conference'})
    def test_source_difference_is_preserved(self):
        r={'on':'2026-12-17','conflicting_dates':[{'date':'2026-12-18','source':'https://a.org/'},{'date':'2026-12-17','source':'https://b.org/'}]}
        view=build_schedule(self.venue('NAACL',{'meta':r}),{'status':'needs-review'})
        self.assertEqual(view['stages']['meta']['state'],'source_difference')
    def test_month_precision_is_a_published_value(self):
        view=build_schedule(self.venue('OHBM',{'abstract':{'on':'2026-12-14'},'notification':{'month':'2027-02'}}),{'status':'synced'})
        self.assertEqual(view['stages']['notification']['state'],'published')
    def test_closed_submissions_do_not_become_unannounced_due_to_missing_deadline(self):
        view=build_schedule(self.venue('COSYNE',{'conference':{'date':'2027-03-11'}}),{'publication':'submission_closed','status':'synced'})
        self.assertEqual(view['state'],'submission_closed')
        self.assertEqual(view['stages']['abstract']['state'],'submission_closed')
    def test_explanatory_prose_is_not_a_date_error(self):
        html='<li>Supplementary material submission: Authors may optionally submit additional material.</li>'
        self.assertEqual(extract(html,self.venue('CVPR'),'https://example.org/',parse_date),([],[]))
    def test_full_date_range_and_equivalent_timezones(self):
        self.assertEqual(period('May 3, 2027 - May 6, 2027',parse_date)[1]['on'],'2027-05-06')
        self.assertEqual(single('January 23, 2026 AoE (Jan 24, 2026, 12 Noon UTC-0).',parse_date)['at'],'2026-01-23T23:59:00-12:00')

if __name__=='__main__':unittest.main()
