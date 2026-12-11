import re
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
class UserGuides(unittest.TestCase):
    def test_language_versions_have_matching_user_guide_structure(self):
        docs=[(ROOT/name).read_text(encoding='utf-8') for name in ['README.md','README.ko.md']]
        structure=lambda s:(len(re.findall(r'^## ',s,re.M)),len(re.findall(r'^\d+\. ',s,re.M)),len(re.findall(r'^- ',s,re.M)),len(re.findall(r'^\*\*.+\?\*\*$',s,re.M)))
        self.assertEqual(structure(docs[0]),structure(docs[1]))
        for doc in docs:
            self.assertNotIn('docs/maintenance',doc)
            self.assertNotIn('GitHub Actions',doc)
            self.assertNotIn('| ---',doc)

if __name__=='__main__':unittest.main()
