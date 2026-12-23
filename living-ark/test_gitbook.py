import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("ark_gitbook", Path(__file__).with_name("ark_gitbook.py"))
ark = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ark)


class GitBookTests(unittest.TestCase):
    def test_hierarchy(self):
        pages = [{"id":"p1","title":"Front","type":"document","path":"front","pages":[
            {"id":"p2","title":"Child","type":"document","path":"front/child","pages":[]}]}]
        result=ark.flatten(pages)
        self.assertEqual([p["parent"] for p in result],[None,"p1"])

    def test_incremental_snapshot(self):
        calls=[]
        revision={"id":"rev1","pages":[{"id":"p1","title":"Front","type":"document","path":"front","pages":[]}]}
        def fake(path, token, transport=None):
            calls.append(path)
            if path.endswith("/content"):return revision
            if path.endswith("/content/page/p1"):return {"id":"p1","markdown":"# Front"}
            self.fail(path)
        original=ark.request
        ark.request=fake
        try:
            with tempfile.TemporaryDirectory() as d:
                root=Path(d)
                first=ark.snapshot(root,"org1","space1","fixture")
                self.assertEqual(first["status"],"OK")
                self.assertFalse(first["unchanged"])
                second=ark.snapshot(root,"org1","space1","fixture")
                self.assertTrue(second["unchanged"])
                self.assertEqual(calls.count("/spaces/space1/content/page/p1"),1)
                base=root/"GitBook"/"org1"/"space1"/"revisions"/"rev1"
                self.assertTrue((base/"revision.json").is_file())
                self.assertTrue((base/"documents"/"p1.json").is_file())
                self.assertEqual(json.loads((base/"manifest.json").read_text())["page_count"],1)
        finally:ark.request=original

    def test_changed_revision_does_not_commit(self):
        calls=[0]
        def fake(path,token,transport=None):
            if path.endswith("/content"):
                calls[0]+=1
                return {"id":"rev1" if calls[0]==1 else "rev2","pages":[]}
            self.fail(path)
        original=ark.request
        ark.request=fake
        try:
            with tempfile.TemporaryDirectory() as d:
                root=Path(d)
                with self.assertRaisesRegex(RuntimeError,"revision changed"):
                    ark.snapshot(root,"org1","space1","fixture")
                self.assertFalse((root/"GitBook"/"org1"/"space1"/"revisions"/"rev1").exists())
        finally:ark.request=original

    def test_source_validation(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                ark.snapshot(Path(d),"../bad","space","token")


if __name__=="__main__":unittest.main()
