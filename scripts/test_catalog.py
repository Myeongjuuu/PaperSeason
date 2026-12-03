import unittest
from sync_catalog import extract
class WorkshopCatalog(unittest.TestCase):
 def test_names_do_not_link_different_editions(self):
  html='<h5><a href="https://example.org/">A workshop with a new name</a></h5>'
  a=extract({'parent':'ACL','year':2026,'parser':'acl','source':'https://example.org/list'},html)
  b=extract({'parent':'ACL','year':2027,'parser':'acl','source':'https://example.org/list'},html)
  self.assertNotEqual(a[0]['id'],b[0]['id'])
 def test_cvpr_reads_workshop_name_and_site_not_contact_email(self):
  html='<table><tr><td><strong>Visual research workshop</strong><a href="https://example.org/cfp">Project Page</a></td><td>VRW</td><td><a href="mailto:person@example.org">Contact</a></td></tr></table>'
  rows=extract({'parent':'CVPR','year':2026,'parser':'cvpr','source':'https://cvpr.thecvf.com/'},html)
  self.assertEqual(rows[0]['title'],'Visual research workshop');self.assertEqual(rows[0]['url'],'https://example.org/cfp')
 def test_duplicate_list_entries_do_not_duplicate_workshops(self):
  rows=extract({'parent':'NeurIPS','year':2026,'parser':'neurips','source':'https://example.org/'},'Accepted workshops<ol><li><a href="https://example.org/cfp">A named workshop</a></li><li><a href="https://example.org/cfp">A named workshop</a></li></ol>')
  self.assertEqual(len(rows),1)
 def test_unrecognized_directory_does_not_fabricate_names(self):
  self.assertEqual(extract({'parent':'ICLR','year':2027,'parser':'iclr','source':'https://example.org/'},'<h1>Coming soon</h1>'),[])
