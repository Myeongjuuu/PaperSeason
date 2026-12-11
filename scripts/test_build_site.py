import re
import shutil
import tempfile
from pathlib import Path
import unittest
from build_site import build,ASSETS

class ReleaseAssets(unittest.TestCase):
    def test_asset_changes_receive_new_urls_in_both_pages(self):
        root=Path(tempfile.mkdtemp(prefix='paperseason-build-'))
        try:
            (root/'data').mkdir();(root/'data'/'x.json').write_text('{}')
            for name in ASSETS+['.nojekyll']:(root/name).write_text('initial')
            for name in ['index.html','workshops.html']:(root/name).write_text('<link href="styles.css"><script src="app.js"></script>')
            a=build(root,root/'release');html=(root/'release'/'index.html').read_text()
            self.assertIn('styles.css?v='+a['styles.css'],html)
            (root/'styles.css').write_text('changed');b=build(root,root/'release')
            self.assertNotEqual(a['styles.css'],b['styles.css']);self.assertEqual(a['app.js'],b['app.js'])
            self.assertIn('styles.css?v='+b['styles.css'],(root/'release'/'workshops.html').read_text())
        finally:
            self.assertEqual(root.resolve().parent,Path(tempfile.gettempdir()).resolve())
            self.assertTrue(root.name.startswith('paperseason-build-'))
            shutil.rmtree(root)

if __name__=='__main__':unittest.main()
