import csv, datetime as dt, http.client, io, json, os, sqlite3, tempfile, threading, unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit
from dashboard import Data, Server, Worker, utm, safe_csv, Rejected
from router import TASKS, fields, metric_values, validate_brief, routes

class Community(unittest.TestCase):
    def setUp(self):
        env=patch.dict(os.environ,{"MCC_CE_SERVER":""})
        env.start()
        self.addCleanup(env.stop)
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder=Path(temp.name)
        self.d=Data(self.folder)
        self.s=self.d.store
        self.today=dt.date.today().isoformat()
        self.row=dict(brand="services",start=self.today,end=self.today,channel="all",language="all",metric="clicks",value=4,source="Sample")
        self.q=dict(brand="services",task="summary",brief="Sample collection",source="Example")
    def run_next(self):
        self.d.run(None,self.s.next(),threading.Event())
    def test_first_launch(self):
        self.assertEqual(len(self.d.rows("campaigns")),5)
        self.assertEqual(len(Data(self.folder).rows("tasks")),60)
        self.assertFalse(self.d.rows("measurements"))
    def test_tasks(self):
        self.d.task(dict(brand="product",title="Check",day=self.today))
        r=self.d.rows("tasks")[-1]
        self.d.task_done(dict(id=r["id"],done=True))
        self.assertTrue(Data(self.folder).rows("tasks")[-1]["done"])
    def test_asset(self):
        self.d.asset(dict(brand="shop",title="Sample",rights="Owned",source="Sketch"))
        self.assertEqual(len(self.d.rows("assets")),1)
    def test_utm(self):
        url=utm(dict(url="https://example.invalid/?utm_source=x&keep=y",source="news",medium="print",campaign="test",content="one"))
        self.assertIn("keep=y&utm_source=news",url)
        tagged=utm(dict(url="https://example.invalid/guide?keep=yes&utm_source=old#start",source="news",medium="print",campaign="test",content="one"))
        parsed=urlsplit(tagged)
        params=parse_qs(parsed.query)
        self.assertEqual(parsed.scheme,"https")
        self.assertEqual(params["utm_source"],["news"])
        self.assertEqual(tagged.count("utm_source="),1)
        self.assertEqual(params["keep"],["yes"])
        self.assertEqual(parsed.fragment,"start")
    def test_secret(self):
        for v in ("password=example","person@example.invalid","token: abc"):
            self.assertRaises(Rejected,validate_brief,v)
    def test_brand_link(self):
        self.assertRaises(Rejected,self.d.queue,dict(self.q,campaign="shop-pilot"))
    def test_overlap(self):
        self.d.measurement(self.row)
        self.assertRaises(Rejected,self.d.measurement,dict(self.row,channel="ALL"))
    def test_segments(self):
        self.d.measurement(dict(self.row,language="es"))
        self.assertIsNone(self.d.summary()["services"]["metrics"]["clicks"]["value"])
    def test_ratio(self):
        self.d.measurement(self.row)
        self.d.measurement(dict(self.row,metric="impressions",value=80))
        self.assertEqual(self.d.summary()["services"]["ratio"]["value"],5)
    def test_snapshot(self):
        for date,n in [("2020-01-01",7),("2020-01-02",0)]:
            self.d.measurement(dict(self.row,brand="community",start=date,end=date,metric="members",value=n))
        self.assertEqual(self.d.summary()["community"]["metrics"]["members"]["value"],0)
    def test_import(self):
        self.assertRaises(Rejected,self.d.import_metrics,safe_csv([self.row,self.row]))
        self.assertFalse(self.d.rows("measurements"))
        self.assertEqual(self.d.import_metrics(safe_csv([self.row])),1)
        self.assertIn("'=1",safe_csv([dict(self.row,source="=1")]))
    def test_backup(self):
        p=self.folder/"backups"/self.d.backup()
        new=p.rename(p.with_suffix(".copy"))
        c=sqlite3.connect(new)
        try:self.assertEqual(c.execute("pragma integrity_check").fetchone()[0],"ok")
        finally:c.close()
    def test_worker(self):
        j=self.d.queue(dict(self.q,task="kpi",brief='{"impressions":800,"clicks":40,"leads":0}'))
        w=Worker(self.d)
        w.start()
        w.thread.join(4)
        self.assertEqual(self.s.get(j)["status"],"pending_approval")
        self.assertRaises(Rejected,self.s.approve,j,False)
        self.s.approve(j,True)
        f=self.s.export(j,self.folder/"approved")
        self.assertEqual(json.loads(f.read_text())["calculated_metrics"]["ctr_percent"],5)
    def test_zero(self):
        self.assertIsNone(metric_values('{"impressions":0,"clicks":0,"leads":0}')["ctr_percent"])
    def test_manual(self):
        for task in TASKS:
            if task=="kpi": continue
            j=self.d.queue(dict(self.q,task=task))
            self.run_next()
            self.assertEqual(self.s.get(j)["status"],"needs_edit")
            self.assertRaises(Rejected,self.s.approve,j,True)
            draft={key:"Sample "+key for key in fields(task)}
            rev=self.d.revise(dict(id=j,draft=draft))
            self.run_next()
            self.assertRaises(Rejected,self.s.export,rev,self.folder)
            self.s.approve(rev,True)
            self.assertTrue(self.s.export(rev,self.folder).is_file())
            newer=self.d.revise(dict(id=rev,draft=draft))
            self.assertFalse(self.s.get(newer)["approved_at"])
            self.run_next()
    def test_route(self):
        self.assertRaises(Rejected,routes,"services","code",False,"remote")
    def test_recover(self):
        j=self.d.queue(self.q)
        self.s.next()
        self.s.recover()
        self.assertEqual(self.s.get(j)["status"],"needs_edit")
    def test_http(self):
        server=Server(self.d)
        t=threading.Thread(target=server.serve_forever,daemon=True)
        t.start()
        try:
            def call(method,path,**headers):
                c=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=3)
                c.request(method,path,"{}",headers)
                r=c.getresponse()
                r.read()
                c.close()
                return r.status
            h={"X-MCC-Token":server.token,"Content-Type":"application/json"}
            self.assertEqual(call("GET","/api/state"),403)
            self.assertEqual(call("GET","/api/state",**h),200)
            self.assertEqual(call("GET","/",Host="invalid"),403)
            self.assertEqual(call("POST","/api/backup",Origin="null",**h),403)
            self.assertEqual(call("POST","/api/backup",Origin=server.origin,**h),200)
            self.assertEqual(call("GET","/community-data/community.sqlite3",**h),404)
        finally:server.shutdown();server.server_close()
    def test_source_note_isolation(self):
        marker="Evidence marker"
        j=self.d.queue(dict(self.q,source=marker))
        self.assertNotIn(marker,self.s.get(j)["brief"])
        self.assertEqual(self.d.rows("job_context")[0]["source"],marker)
        self.run_next()
        self.assertNotIn(marker,self.s.get(j)["draft"])

    def test_legacy_notes(self):
        j=self.d.queue(self.q)
        with self.s.db() as c:
            c.execute("UPDATE jobs SET brief=? WHERE id=?",("Sample collection\nPublic source / facts for human verification: Example",j))
        self.run_next()
        self.assertNotIn("Example",self.s.get(j)["draft"])

    def test_picker_is_atomic(self):
        from choose_models import apply_selection
        before=dict(os.environ)
        with self.assertRaises(Rejected):
            apply_selection(dict(SERVER="invalid",WRITER="one",REVIEW=""))
        self.assertEqual(dict(os.environ),before)

    def test_picker_rejects_same_file(self):
        from choose_models import apply_selection
        exe=self.folder/("llama-server.exe" if os.name=="nt" else "llama-server")
        model=self.folder/"sample.gguf"
        exe.touch()
        model.touch()
        with self.assertRaisesRegex(Rejected,"different model"):
            apply_selection(dict(SERVER=str(exe),WRITER=str(model),REVIEW=str(model)))

    def test_local_selection_only(self):
        from router import config
        for server in ("//example.invalid/share/llama-server.exe","relative/llama-server.exe"):
            self.assertRaises(Rejected,config,dict(MCC_CE_SERVER=server,MCC_CE_WRITER="a",MCC_CE_REVIEW="b"))

    def test_sensitive_url(self):
        from dashboard import url
        for suffix in ("?key=sample","?access%5ftoken=sample","?note=hello%40example.invalid","?X-Amz-Signature=sample"):
            self.assertRaises(Rejected,url,"https://example.invalid/"+suffix)

    def test_credential_markers(self):
        for text in ("Bearer example","client_secret: example","api-key=sample","access_token=sample"):
            self.assertRaises(Rejected,validate_brief,text)

    def test_critique_schema(self):
        from router import critique_ok
        self.assertRaises(Rejected,critique_ok,'{"pass":true,"issues":[],"other":1}')
        self.assertFalse(critique_ok('{"pass":true,"issues":["Check facts"]}')[0])

    def test_csv_extra_column(self):
        raw=safe_csv([self.row]).replace("brand,metric","brand,brand,metric")
        self.assertRaises(Rejected,self.d.import_metrics,raw)

    def test_approval_requires_boolean(self):
        j=self.d.queue(dict(self.q,task="kpi",brief='{"impressions":1,"clicks":0,"leads":0}'))
        self.run_next()
        self.assertRaises(Rejected,self.s.approve,j,"yes")
        self.assertRaises(Rejected,self.s.export,j,self.folder/"approved")

    def test_export_metadata(self):
        j=self.d.queue(dict(self.q,task="kpi",brief='{"impressions":1,"clicks":0,"leads":0}'))
        self.run_next()
        self.s.approve(j,True)
        path=self.s.export(j,self.folder/"approved")
        self.assertEqual(self.d.rows("exports")[0]["path"],path.name)
        self.assertNotIn(str(self.folder),path.read_text(encoding="utf8"))

    def test_unsupported_claims(self):
        from router import validate_output
        for claim in ("free sample","premium paper","muestra gratis","alta calidad","50% off"):
            raw=json.dumps(dict(en="See the paper",es="Mira el papel",cta_en="View sample",cta_es=claim))
            self.assertRaises(Rejected,validate_output,"seo",raw,"shop","View paper sample")

    def test_bad_draft_cannot_advance(self):
        from unittest.mock import Mock
        j=self.d.queue(dict(self.q,task="social"))
        mock=Mock()
        mock.complete.return_value=json.dumps(dict(en="Free sample",es="Muestra gratis",cta_en="View",cta_es="Ver"))
        with patch("router.routes",return_value=["writer"]):
            self.d.run(mock,self.s.next(),threading.Event())
        self.assertEqual(self.s.get(j)["status"],"needs_edit")
        self.assertRaises(Rejected,self.s.approve,j,True)
        self.assertRaises(Rejected,self.s.export,j,self.folder)
if __name__=="__main__": unittest.main()
