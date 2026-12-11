import unittest
from unittest.mock import MagicMock,patch
from pdf_dates import extract_pdf_dates
from sync_dates import parse_date
from lifecycle import official_links

class OfficialPDFDates(unittest.TestCase):
    def test_published_deadline_with_comma_and_est_is_retained(self):
        reader=MagicMock();reader.pages=[MagicMock()];reader.pages[0].extract_text.return_value='OHBM 2027 Abstract Submission Instructions Deadline: Monday, December 14, 2026, at 11:59 p.m. EST, USA.'
        with patch('pdf_dates.PdfReader',return_value=reader):
            values=extract_pdf_dates(b'fixture',{'name':'OHBM','year':2027},'https://example.org/abstract.pdf',parse_date)
        self.assertEqual(values[0][1]['at'],'2026-12-14T23:59:00-05:00')
    def test_wrong_edition_pdf_is_not_reused(self):
        reader=MagicMock();reader.pages=[MagicMock()];reader.pages[0].extract_text.return_value='OHBM 2026 Abstract Submission Guidelines Deadline: Monday, December 14, 2025 at 11:59 p.m. EST'
        with patch('pdf_dates.PdfReader',return_value=reader):
            self.assertEqual(extract_pdf_dates(b'fixture',{'name':'OHBM','year':2027},'https://example.org/abstract.pdf',parse_date),[])
    def test_current_pdf_revision_can_be_discovered_from_official_content_page(self):
        html='<a href="https://www.humanbrainmapping.org/files/2027-Toronto/OHBM_2027_Abstract_Submission_Guidelines_FINAL_docx_(2).pdf">Guidelines</a><a href="/files/2027-Toronto/OHBM_2027_Session_Activity_Submission.pdf">Sessions</a>'
        urls=official_links(html,'https://humanbrainmapping.org/2027CallforContent/',2027,venue_name='OHBM')
        self.assertEqual(len(urls),1);self.assertIn('docx_(2).pdf',urls[0])

if __name__=='__main__':unittest.main()
