import json
from pathlib import Path
import unittest
from lifecycle import extract, page
from sync_dates import parse_date

ROOT=Path(__file__).resolve().parents[1]

class BiomedicalCoverage(unittest.TestCase):
    def test_science_category_contains_no_general_biomedical_conferences(self):
        data=json.loads((ROOT/'data/conferences.json').read_text(encoding='utf-8'))
        self.assertTrue(all(c.get('kind')=='workshop' for c in data if c['field']=='Science'))
        for c in data:
            if c['name'] in {'EMBC','BHI'}:self.assertEqual(c['field'],'BiomedicalEngineering')
            if c['name'] in {'ISBI','MICCAI'}:self.assertEqual(c['field'],'BiomedicalImaging')
            if c['name'] in {'COSYNE','CNS*','CCN'}:self.assertEqual(c['field'],'ComputationalNeuroscience')

    def test_bhi_regular_paper_is_not_overwritten_by_abstract_track(self):
        html='<h3>Regular paper</h3><p>Round 1 submission deadline: <del>12 June 2026</del>3 July 2026</p><p>Round 1 reviews released: 7 August 2026</p><p>Final paper acceptance notification: 25 September 2026</p><h3>1-page abstract:</h3><p>Submission deadline: 31 August 2026</p><p>Acceptance notification: 15 September 2026</p><p>All deadlines are 11:59pm USA (PST)</p>'
        updates,_=extract(html,{'name':'BHI','year':2026},'https://bhi.embs.org/2026/',parse_date)
        values={s:v for s,v,_,_ in updates}
        self.assertEqual(values['paper']['at'],'2026-07-03T23:59:00-08:00')
        self.assertEqual(values['notification']['on'],'2026-09-25')

    def test_bci_meeting_tracks_abstracts_and_registration_separately(self):
        html='<h2>June 7 – 10, 2027</h2><table><tr><td>January</td><td>15</td><td>2027</td><td>Last day for posters/oral submission</td></tr><tr><td>April</td><td>7</td><td>2027</td><td>Last day to register at early-bird conference rate</td></tr><tr><td>May</td><td>7</td><td>2027</td><td>Last day to register at regular conference rate</td></tr></table>'
        updates,_=extract(html,{'name':'BCI Meeting','year':2027},'https://bcisociety.org/bci-meeting/',parse_date)
        values={s:v for s,v,_,_ in updates}
        self.assertEqual(values['abstract']['on'],'2027-01-15')
        self.assertEqual(values['early_registration']['on'],'2027-04-07')
        self.assertEqual(values['regular_registration']['on'],'2027-05-07')

    def test_winter_bci_camera_and_tilde_conference_range(self):
        html='<li>Camera-ready manuscripts deadline: January 1, 2027</li><li>Conference: February 22~24, 2027</li>'
        updates,_=extract(html,{'name':'Winter BCI','year':2027},'https://brain.korea.ac.kr/bci2027/importantdate.php',parse_date)
        values={s:v for s,v,_,_ in updates}
        self.assertEqual(values['camera']['on'],'2027-01-01')
        self.assertEqual(values['conference']['end'],'2027-02-24')

    def test_legacy_nested_table_page_remains_readable(self):
        p=page('<table><tr><td><table><tr><td>Inner</td></tr></table>Outer</td></tr></table><li>Acceptance notification: December 20, 2026</li>')
        self.assertIn('Acceptance notification: December 20, 2026',p.lines)

if __name__=='__main__':unittest.main()
