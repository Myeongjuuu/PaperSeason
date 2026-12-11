import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from lifecycle import (ARR_URL, discover, extract, extract_arr, official_links,
                       period, reconcile, wrong_edition, edition_identity)
from sync_dates import apply_update, parse_date, sync_lifecycle


def table(rows):
    return '<table>'+''.join('<tr>'+''.join('<td>'+x+'</td>' for x in row)+'</tr>' for row in rows)+'</table>'


def venue(name='NAACL', year=2027):
    return {'id': name.lower()+str(year)[-2:], 'name': name, 'year': year,
            'source': f'https://{year}.example.org/', 'kind': 'conference',
            'field': 'NLP', 'location': 'Old location', 'events': [], 'milestones': {}}


ARR = table([
    ['Cycle','Submission','Reviewer registration','Reviews due','Author Response','Meta-reviews release date','Cycle End'],
    ['August 2026','August 3','August 5','September 7','September 14-September 24*','October 8','October 11'],
    ['October 2026','October 12','October 14','November 16','November 24-November 30','December 17','December 20'],
    ['EACL 2027','August 3, 2026','October 11, 2026'],
    ['NAACL 2027','October 12, 2026','December 23, 2026'],
])


class LifecycleExtraction(unittest.TestCase):
    def test_long_short_labels_keep_main_track_and_exclude_industry(self):
        html=table([['Notification of acceptance (long & short papers)','February 10, 2027'],
                    ['Camera-ready papers due (long & short)','March 3, 2027'],
                    ['Notification of acceptance (industry track)','February 24, 2027']])
        updates, issues=extract(html,venue(),'https://example.org/',parse_date)
        self.assertEqual({s for s,_,_,_ in updates},{'notification','camera'})
        self.assertEqual(issues,[])

    def test_explicit_all_deadlines_aoe_does_not_time_announcement(self):
        html=table([['NAACL commitment deadline','December 23, 2026'],['Notification of acceptance (main)','February 10, 2027']])+'<p>All deadlines are 11.59 pm UTC -12h (anywhere on earth).</p>'
        updates,_=extract(html,venue(),'https://example.org/',parse_date)
        values={s:v for s,v,_,_ in updates}
        self.assertEqual(values['commitment']['at'],'2026-12-23T23:59:00-12:00')
        self.assertEqual(values['notification']['on'],'2027-02-10')

    def test_two_retired_dates_do_not_cause_ambiguity(self):
        html=table([['Full paper submission deadline','<del>January 1, 2027</del>January 8, 2027 AoE']])
        updates,_=extract(html,venue(),'https://example.org/',parse_date)
        self.assertEqual(updates[0][1]['at'],'2027-01-08T23:59:00-12:00')

    def test_rebuttal_range_and_cross_month_endpoints(self):
        html=table([['Rebuttal Period','January 25 - February 1, 2027 AOE']])
        updates,_=extract(html,venue(),'https://example.org/',parse_date)
        self.assertEqual([x[0] for x in updates],['rebuttal_start','rebuttal_end'])
        self.assertEqual(updates[-1][1]['at'],'2027-02-01T23:59:00-12:00')
        self.assertEqual(updates[0][1]['on'],'2027-01-25')

    def test_yearless_and_tba_are_unverified(self):
        updates,issues=extract(table([['Camera-ready deadline','March 3'],['Author notification','TBA']]),venue(),'https://example.org/',parse_date)
        self.assertEqual(updates,[]);self.assertEqual(len(issues),2)

    def test_author_material_deadlines_are_independent(self):
        updates,_=extract(table([[label,'March 3, 2027'] for label in ['Poster upload deadline','Video submission deadline','Slides deadline','Copyright form due']]),venue(),'https://example.org/',parse_date)
        self.assertEqual({x[0] for x in updates},{'poster','video','slides','copyright'})

    def test_main_commitment_year_prefix(self):
        updates,_=extract(table([['EACL 2027 commitment deadline','October 11, 2026']]),venue('EACL'),'https://example.org/',parse_date)
        self.assertEqual(updates[0][0],'commitment')

    def test_review_deadline_is_not_review_release(self):
        updates,_=extract(table([['Reviews due','November 16, 2026']]),venue(),'https://example.org/',parse_date)
        self.assertEqual(updates[0][0],'peer_end')

    def test_main_cfp_news_is_a_dated_preparation_stage(self):
        updates,_=extract('<p>August 14, 2026 Call for papers is out.</p><p>July 28, 2026 Call for workshop proposals is out.</p>',venue(),'https://example.org/',parse_date)
        self.assertEqual([s for s,_,_,_ in updates],['cfp'])
        self.assertEqual(updates[0][1]['on'],'2026-08-14')

    def test_only_safe_official_author_links_are_followed(self):
        html='<a href="/calls/papers/">Call for papers</a><a href="/2028/cfp/">Next</a><a href="https://evil.example/cfp">Authors</a><a href="/calls/industry/">Call for papers</a><a href="chair@example.org">Author contact</a>'
        self.assertEqual(official_links(html,'https://2027.example.org/',2027),['https://2027.example.org/calls/papers/'])

    def test_wrong_edition_homepage_is_detected(self):
        self.assertTrue(wrong_edition('<title>CoRL 2026</title>','CoRL',2027))

    def test_miccai_explicit_pst_and_separate_early_camera(self):
        html='<h2>MAIN CONFERENCE</h2><div>Thursday, February 25, 2027, 23:59 Pacific Standard Time (PST) 25</div><div>Main Conference Paper Submission (Including Supplementary Material)</div><div>Monday, May 24, 2027 24</div><div>Camera-ready Submission for Early Accepted Papers</div><div>Friday, June 25, 2027 25</div><div>Camera-ready submission for All Other Papers</div><h2>SATELLITE EVENTS</h2>'
        updates,_=extract(html,venue('MICCAI'),'https://conferences.miccai.org/2027/en/IMPORTANT-DATES.html',parse_date)
        values={s:v for s,v,_,_ in updates}
        self.assertEqual(values['paper']['at'],'2027-02-25T23:59:00-08:00')
        self.assertEqual(values['camera_early']['on'],'2027-05-24')
        self.assertEqual(values['camera']['on'],'2027-06-25')


class ARRCycles(unittest.TestCase):
    def test_naacl_joins_october_cycle_not_conference_year(self):
        updates,issues=extract_arr(ARR,venue(),parse_date);values={s:v for s,v,_,_ in updates}
        self.assertEqual(values['meta']['on'],'2026-12-17')
        self.assertEqual(values['rebuttal_end']['on'],'2026-11-30')
        self.assertEqual(values['commitment']['on'],'2026-12-23')
        self.assertNotIn('reviews',values);self.assertEqual(issues,[])

    def test_eacl_joins_different_cycle(self):
        updates,_=extract_arr(ARR,venue('EACL'),parse_date)
        self.assertEqual(dict((s,v) for s,v,_,_ in updates)['meta']['on'],'2026-10-08')

    def test_unlisted_future_venue_has_no_invented_cycle(self):
        updates,issues=extract_arr(ARR,venue(year=2028),parse_date)
        self.assertEqual(updates,[]);self.assertEqual(issues[0]['reason'],'venue-not-listed')

    def test_submitting_author_deadline_is_separate_from_coauthor_grace(self):
        policy='<p>ALL authors must register profiles; one week after submission deadline.</p><p>At least the submitting author must have a functional profile by the submission deadline.</p>'
        updates,_=extract_arr(ARR+policy,venue(),parse_date)
        values={s:v for s,v,_,_ in updates}
        self.assertEqual(values['profile']['on'],'2026-10-12')
        self.assertEqual(values['coauthor_profile']['on'],'2026-10-19')

    def test_conflicting_meta_dates_show_arr_date_and_both_sources(self):
        rows=[('meta',{'on':'2026-12-18'},'https://2027.naacl.org/','CFP'),('meta',{'on':'2026-12-17'},ARR_URL,'ARR')]
        updates,issues=reconcile(rows)
        self.assertEqual(updates[0][1]['on'],'2026-12-17')
        self.assertEqual(len(issues[0]['candidates']),2)

    def test_conflicting_deadlines_are_not_silently_replaced(self):
        updates,issues=reconcile([('paper',{'on':'2027-01-01'},'https://a.org','a'),('paper',{'on':'2027-01-02'},'https://b.org','b')])
        self.assertEqual(updates,[]);self.assertEqual(len(issues),1)

    def test_matching_bare_date_does_not_erase_verified_clock(self):
        c=venue();c['milestones']['commitment']={'at':'2026-12-23T23:59:00-12:00'}
        apply_update(c,'commitment',{'on':'2026-12-23'},ARR_URL,'ARR','2026-12-11T00:00:00Z',[])
        self.assertIn('at',c['milestones']['commitment'])


class EditionDiscovery(unittest.TestCase):
    def test_unrelated_next_year_heading_does_not_validate_old_edition(self):
        self.assertFalse(edition_identity('<title>NAACL 2027</title><h2>Coming in 2028</h2>','NAACL',2028))

    def test_registered_platform_date_title_is_sufficient(self):
        self.assertTrue(edition_identity('<title>2028 Dates and Deadlines</title>','ICLR',2028,'https://iclr.cc/Conferences/2028/Dates'))
        self.assertFalse(edition_identity('<title>2028 Dates and Deadlines</title>','ICLR',2028,'https://other.example/'))
    def test_new_edition_has_no_copied_dates_or_location(self):
        c=venue();c['milestones']['paper']={'on':'2026-10-12'}
        data=[c]
        def fetch(url):
            year=2028 if '2028' in url else 2027
            return f'<title>NAACL {year}</title>'.encode(),'text/html'
        report=discover(data,fetch,datetime(2026,12,11,tzinfo=timezone.utc))
        new=next(x for x in data if x['year']==2028)
        self.assertEqual(new['milestones'],{});self.assertEqual(new['events'],[])
        self.assertNotEqual(new['location'],c['location'])
        self.assertTrue(any(x['status']=='discovered' for x in report))

    def test_redirected_old_page_is_not_a_new_edition(self):
        data=[venue()]
        report=discover(data,lambda _: (b'<title>NAACL 2027</title>','text/html'),datetime(2026,12,11,tzinfo=timezone.utc))
        self.assertEqual(len(data),1);self.assertFalse(any(x['status']=='discovered' for x in report))

    def test_current_year_is_not_duplicated(self):
        data=[venue()]
        discover(data,lambda _: (b'<title>NAACL 2027</title>','text/html'),datetime(2027,1,1,tzinfo=timezone.utc))
        self.assertEqual(len({x['id'] for x in data}),len(data))


class LifecycleIntegration(unittest.TestCase):
    def test_missing_author_page_keeps_dates_and_surfaces_partial_failure(self):
        c=venue();c['milestones']['camera']={'on':'2027-03-03','auto':True,'source':c['source']+'authors/'}
        entry={'source':c['source'],'status':'monitored'}
        def fetch(url):
            if url==c['source']: return b'<a href="/authors/">Authors</a>', 'text/html'
            if url==ARR_URL: return ARR.encode(),'text/html'
            raise OSError('Unavailable')
        with patch('sync_dates.fetch',side_effect=fetch):sync_lifecycle(c,entry,'2026-12-11T00:00:00Z',[],c['milestones'])
        self.assertEqual(c['milestones']['camera']['on'],'2027-03-03')
        self.assertTrue(c['milestones']['camera']['needs_review'])
        self.assertEqual(entry['status'],'needs-review')
        self.assertEqual(c['coverage']['camera'],'needs-review')
        self.assertEqual(c['coverage']['video'],'unverified')

    def test_conflict_is_visible_in_stage_and_feed(self):
        c=venue();entry={'source':c['source'],'status':'monitored'}
        html=table([['Meta-reviews released','December 18, 2026']])
        with patch('sync_dates.fetch',side_effect=lambda u:((ARR if u==ARR_URL else html).encode(),'text/html')):
            sync_lifecycle(c,entry,'2026-12-11T00:00:00Z',[],c['milestones'])
        self.assertEqual(c['milestones']['meta']['on'],'2026-12-17')
        self.assertTrue(c['milestones']['meta']['needs_review'])
        self.assertEqual(len(c['milestones']['meta']['conflicting_dates']),2)


if __name__=='__main__':unittest.main()
