"""Local-only Marketing Command Center dashboard. Python standard library."""
from __future__ import annotations
import argparse, csv, datetime as dt, io, json, os, re, secrets, subprocess, threading, time, uuid, webbrowser
from decimal import Decimal, InvalidOperation
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit, urlunsplit, urlencode, parse_qsl
from router import (ROOT, BRANDS, TASKS, PROMO, ACTIVE_MODELS, InstanceLock, Store, LocalRuntime,
                    Rejected, PRIVATE, config, routes, run_job, now, validate_output, validate_brief, critique_ok, review_prompt, metric_values, available_ram)

START=dt.date.today()
PRIMARY=tuple(BRANDS)[:4]
METRICS={key:{"impressions":("Impressions",1000),"clicks":("Clicks",50),"leads":("Leads",10),"orders":("Orders",5),"revenue":("Revenue",100)} for key in PRIMARY}
METRICS["community"]={"contributors":("Active contributors",10),"members":("Members",100)}
GOALS=dict(zip(BRANDS,("leads","clicks","orders","impressions","contributors")))
DEFAULT_CAMPAIGNS=[(b+"-pilot",b,label[0]+" pilot",channel,objective,cta,START.isoformat(),(START+dt.timedelta(days=29)).isoformat())
 for (b,label),channel,objective,cta in zip(BRANDS.items(),
 ("Newsletter","Website","Catalog","Blog","Forum"),
 ("Introduce a service","Explain a new feature","Show a sample","Share a guide","Invite feedback"),
 ("Request a demo","Try the feature","View collection","Read guide","Join discussion"))]
THEMES=["Confirm source facts","Draft an introduction","Review Spanish copy","Check asset rights","Prepare tracking links","Record aggregate results","Review next steps"]
def uid(): return uuid.uuid4().hex[:12]
def clean(v,limit=300,required=True):
    if not isinstance(v,str): raise Rejected("Expected text")
    x=v.strip()
    if (required and not x) or len(x)>limit or PRIVATE.search(x): raise Rejected("Missing, lengthy, or potentially identifying text. Use public/synthetic facts only.")
    return x
def brand(v):
    if v not in BRANDS: raise Rejected("Unknown division")
    return v
def date(v):
    try: return dt.date.fromisoformat(v).isoformat()
    except (ValueError,TypeError): raise Rejected("Expected ISO date YYYY-MM-DD")
def url(v):
    x=clean(v,700,False)
    if not x: return ""
    if PRIVATE.search(unquote(x)): raise Rejected("Remove sensitive URL parameters")
    p=urlsplit(x)
    if p.scheme!="https" or not p.hostname or p.username is not None or p.password is not None or chr(92) in x or any(k.lower() in {"token","key","api_key","password","signature","access_token","sig","apikey","x-amz-signature","auth","code","client_secret"} for k,v in parse_qsl(p.query)) or any(ch.isspace() for ch in x): raise Rejected("Use a public HTTPS URL without credentials")
    return x
def value(metric,v):
    try: n=Decimal(str(v))
    except InvalidOperation: raise Rejected("Invalid numeric value")
    if not n.is_finite() or n<0 or n>10**12: raise Rejected("Use a nonnegative finite value up to one trillion")
    if metric!="revenue" and n!=n.to_integral_value(): raise Rejected("Counts must be whole numbers")
    if metric=="revenue" and n!=n.quantize(Decimal(".01")): raise Rejected("Revenue must have at most two decimal places")
    return str(n.quantize(Decimal(".01")) if metric=="revenue" else n.to_integral_value())
def as_float(v): return float(Decimal(v))
class Data:
    def __init__(self,folder):
        self.folder=Path(folder); self.folder.mkdir(parents=True,exist_ok=True)
        self.store=Store(self.folder/"community.sqlite3")
        with self.store.db() as c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS campaigns(id TEXT PRIMARY KEY,brand TEXT NOT NULL,name TEXT NOT NULL,channel TEXT NOT NULL,objective TEXT NOT NULL,cta TEXT NOT NULL,start TEXT NOT NULL,end TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY,brand TEXT NOT NULL,day TEXT NOT NULL,title TEXT NOT NULL,done INTEGER NOT NULL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS measurements(id TEXT PRIMARY KEY,brand TEXT NOT NULL,metric TEXT NOT NULL,start TEXT NOT NULL,end TEXT NOT NULL,channel TEXT NOT NULL,language TEXT NOT NULL,value TEXT NOT NULL,source TEXT NOT NULL,created TEXT NOT NULL,UNIQUE(brand,metric,start,end,channel,language));
            CREATE TABLE IF NOT EXISTS assets(id TEXT PRIMARY KEY,brand TEXT NOT NULL,title TEXT NOT NULL,url TEXT NOT NULL,rights TEXT NOT NULL,source TEXT NOT NULL,created TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS job_context(job TEXT PRIMARY KEY REFERENCES jobs(id),source TEXT NOT NULL,campaign TEXT REFERENCES campaigns(id),revision TEXT,reviewer TEXT);
            CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY,action TEXT NOT NULL,detail TEXT NOT NULL,created TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT NOT NULL);
            """)
            if not c.execute("SELECT 1 FROM settings WHERE key='seeded'").fetchone():
                c.executemany("INSERT INTO campaigns VALUES(?,?,?,?,?,?,?,?)",DEFAULT_CAMPAIGNS)
                for i in range(60):
                    day=(START+dt.timedelta(days=i//2)).isoformat()
                    b=list(BRANDS)[i%5]
                    c.execute("INSERT INTO tasks(id,brand,day,title) VALUES(?,?,?,?)",(uid(),b,day,THEMES[i%7]))
                c.execute("INSERT INTO settings VALUES('seeded','yes')")
    def rows(self,table):
        if table not in {"campaigns","tasks","measurements","assets","events","job_context","exports"}: raise Rejected("Invalid table")
        with self.store.db() as c: return [dict(x) for x in c.execute(f"SELECT * FROM {table}")]
    def event(self,c,action,detail): c.execute("INSERT INTO events VALUES(?,?,?,?)",(uid(),action,detail,now()))
    def campaign(self,d):
        b=brand(d["brand"]); a=date(d["start"]); z=date(d["end"])
        if a>z: raise Rejected("End before start")
        with self.store.db() as c:
            c.execute("INSERT INTO campaigns VALUES(?,?,?,?,?,?,?,?)",(uid(),b,clean(d["name"]),clean(d["channel"],100),clean(d["objective"],500),clean(d["cta"]),a,z))
            self.event(c,"campaign_added",b)
    def task(self,d):
        b=brand(d["brand"])
        with self.store.db() as c: c.execute("INSERT INTO tasks(id,brand,day,title) VALUES(?,?,?,?)",(uid(),b,date(d["day"]),clean(d["title"],300)))
    def task_done(self,d):
        if type(d["done"]) is not bool: raise Rejected("Invalid completion status")
        with self.store.db() as c:
            if c.execute("UPDATE tasks SET done=? WHERE id=?",(int(d["done"]),d["id"])).rowcount!=1: raise Rejected("Unknown task")
    def measurement(self,d,c=None):
        if c is None:
            with self.store.db() as conn: return self.measurement(d,conn)
        b=brand(d["brand"]); m=d["metric"]
        if m not in METRICS[b]: raise Rejected("Metric not defined for this division")
        a,z=date(d["start"]),date(d["end"]); ch=clean(d["channel"],60).casefold(); lang=d["language"]
        if a>z or lang not in ("all","en","es","unknown"): raise Rejected("Invalid period/language")
        if b=="community" and a!=z: raise Rejected("Community statistics are dated snapshots, not additive periods")
        n=value(m,d["value"]); source=clean(d["source"],300)
        # Reject overlaps even across duplicate imports in same transaction.
        if c.execute("SELECT 1 FROM measurements WHERE brand=? AND metric=? AND channel=? AND language=? AND NOT(end<? OR start>?)",(b,m,ch,lang,a,z)).fetchone(): raise Rejected("Duplicate or overlapping measurement for this brand, metric, channel and language")
        c.execute("INSERT INTO measurements VALUES(?,?,?,?,?,?,?,?,?,?)",(uid(),b,m,a,z,ch,lang,n,source,now()))
    def import_metrics(self,content):
        if not isinstance(content,str) or len(content.encode("utf8"))>200000: raise Rejected("CSV too large")
        reader=csv.DictReader(io.StringIO(content.lstrip(chr(65279))))
        if len(reader.fieldnames or [])!=8: raise Rejected("Expected eight CSV columns")
        rows=list(reader)
        keys={"brand","metric","start","end","channel","language","value","source"}
        if not rows or len(rows)>1000 or any(set(x)!=keys for x in rows): raise Rejected("CSV must use the eight documented columns; max 1000 rows")
        with self.store.db() as c:
            for row in rows: self.measurement(row,c)
            self.event(c,"csv_import",str(len(rows)))
        return len(rows)
    def asset(self,d):
        b=brand(d["brand"]); rights=clean(d["rights"],320)
        with self.store.db() as c: c.execute("INSERT INTO assets VALUES(?,?,?,?,?,?,?)",(uid(),b,clean(d["title"]),url(d.get("url","")),rights,clean(d["source"]),now()))
    def queue(self,d):
        b=brand(d["brand"]); t=d["task"]; brief=validate_brief(d["brief"]); source=clean(d["source"],500)
        campaign=d.get("campaign") or None
        if t not in TASKS: raise Rejected("Unknown task")
        route=routes(b,t,False,d.get("override") or None)
        if t=="kpi": metric_values(brief)
        ident=uid(); stamp=now()
        with self.store.db() as c:
            if campaign and not c.execute("SELECT 1 FROM campaigns WHERE id=? AND brand=?",(campaign,b)).fetchone(): raise Rejected("Campaign belongs to another division or does not exist")
            c.execute("INSERT INTO jobs(id,brand,task,brief,premium,override,status,created,updated) VALUES(?,?,?,?,?,?,?,?,?)",(ident,b,t,brief,0,d.get("override") or None,"queued",stamp,stamp))
            c.execute("INSERT INTO job_context VALUES(?,?,?,?,?)",(ident,source,campaign,None,None))
            self.event(c,"job_queued",ident)
        return ident
    def revise(self,d):
        old=self.store.get(d["id"])
        if old["status"] not in ("needs_edit","manual_review","pending_approval","approved") or not old["draft"] or old["task"]=="kpi": raise Rejected("Only existing non-KPI drafts can be edited")
        raw=json.dumps(d["draft"],ensure_ascii=False); validate_output(old["task"],raw,old["brand"],old["brief"])
        ident=uid(); stamp=now(); reviewer="review" if "review" in config()["models"] else "check"
        with self.store.db() as c:
            ctx=c.execute("SELECT * FROM job_context WHERE job=?",(old["id"],)).fetchone()
            c.execute("INSERT INTO jobs(id,brand,task,brief,premium,override,status,created,updated) VALUES(?,?,?,?,?,?,?,?,?)",(ident,old["brand"],old["task"],old["brief"],0,None,"queued",stamp,stamp))
            c.execute("INSERT INTO job_context VALUES(?,?,?,?,?)",(ident,ctx["source"] if ctx else "Manual source review",ctx["campaign"] if ctx else None,raw,reviewer))
            self.event(c,"revision_queued",ident)
        return ident
    def run(self,runtime,job,stop):
        with self.store.db() as c: ctx=c.execute("SELECT * FROM job_context WHERE job=?",(job["id"],)).fetchone()
        # Earlier builds appended evidence notes to the brief. Keep those out of inference.
        if ctx and job["task"]!="kpi":
            job=dict(job,brief=job["brief"].removesuffix("\nPublic source / facts for human verification: "+ctx["source"]))
        if not ctx or not ctx["revision"]: return run_job(self.store,runtime,job,stop)
        reviewer=ctx["reviewer"]; draft=json.loads(ctx["revision"]); start=time.monotonic()
        if reviewer=="check":
            validate_output(job["task"],ctx["revision"],job["brand"],job["brief"])
            self.store.attempt(job["id"],reviewer,"structure only","pass",0)
            self.store.finish(job["id"],"pending_approval","human-edited",draft,{"pass":True,"issues":[]})
            return
        try:
            ok,issues=critique_ok(runtime.complete(reviewer,review_prompt(job["brand"],job["task"],job["brief"],draft)))
            self.store.attempt(job["id"],reviewer,"revision critique","pass" if ok else "flagged",time.monotonic()-start,"; ".join(issues))
            self.store.finish(job["id"],"pending_approval" if ok else "needs_edit","human-edited",draft,{"model":reviewer,"pass":ok,"issues":issues})
        except Exception as e:
            self.store.attempt(job["id"],reviewer,"revision critique","failed",time.monotonic()-start,"Review failed")
            self.store.finish(job["id"],"manual_review","human-edited",draft,{"model":reviewer,"pass":False,"issues":["Review unavailable"]},"Review failed")
    def summary(self):
        rows=self.rows("measurements"); result={}
        # Only all-channel/all-language records contribute to overview; no overlapping segments.
        for b,defs in METRICS.items():
            vals={}
            for key,(label,goal) in defs.items():
                series=[r for r in rows if r["brand"]==b and r["metric"]==key and r["channel"]=="all" and r["language"]=="all"]
                if b=="community":
                    last=max(series,key=lambda r:r["end"]) if series else None
                    v=as_float(last["value"]) if last else None; period=last["end"] if last else None
                else:
                    last=None; series=[r for r in series if r["start"]>=(dt.date.today()-dt.timedelta(days=29)).isoformat() and r["end"]<=dt.date.today().isoformat()]
                    v=sum(as_float(r["value"]) for r in series) if series else None
                    period="; ".join(f'{r["start"]} to {r["end"]}' for r in sorted(series,key=lambda x:x["start"])) if series else None
                vals[key]={"label":label,"goal":goal,"value":v,"period":period,"record_count":len(series)}
            # Rates require matching periods, not mixed or partial observations.
            ratio={}
            pair=("clicks","impressions") if b in PRIMARY else None
            if pair:
                n,d=map(vals.get,pair)
                if n["value"] is not None and d["value"] not in (None,0) and n["period"]==d["period"]: ratio={"label":f"{n['label']} / {d['label']}","value":round(100*n["value"]/d["value"],2)}
            result[b]={"metrics":vals,"goal_metric":GOALS[b],"ratio":ratio}
        return result
    def backup(self):
        folder=self.folder/"backups";folder.mkdir(exist_ok=True)
        target=folder/(dt.datetime.now().strftime("%Y%m%d-%H%M%S")+"-"+uid()+".sqlite3")
        import sqlite3
        from contextlib import closing
        # sqlite3.Connection.__exit__ commits/rolls back, but does not close.
        # Explicit close is required before Windows can rename/delete the backup.
        with self.store.db() as src, closing(sqlite3.connect(target)) as dst:
            src.backup(dst)
        return target.name
def safe_csv(rows):
    buf=io.StringIO(); fields=["brand","metric","start","end","channel","language","value","source"]; w=csv.DictWriter(buf,fieldnames=fields,extrasaction="ignore");w.writeheader()
    for row in rows:
        cleanrow={k:("'"+str(row[k]) if str(row[k]).lstrip().startswith(("=","+","-","@")) else str(row[k])) for k in fields};w.writerow(cleanrow)
    return buf.getvalue()
def utm(d):
    x=url(d["url"])
    if not x: raise Rejected("URL required")
    p=urlsplit(x); keep=[(k,v) for k,v in parse_qsl(p.query,keep_blank_values=True) if not k.startswith("utm_")]
    tags={}
    for key in ("source","medium","campaign","content"):
        tags["utm_"+key]=clean(d[key],80)
    return urlunsplit((p.scheme,p.netloc,p.path,urlencode(keep+list(tags.items())),p.fragment))
class Worker:
    def __init__(self,data): self.data=data;self.stop=threading.Event();self.thread=None;self.runtime=None;self.lock=threading.Lock();self.error=None
    def state(self): return {"running":bool(self.thread and self.thread.is_alive()),"model":self.runtime.model if self.runtime else None,"error":self.error}
    def start(self):
        with self.lock:
            if self.thread and self.thread.is_alive(): raise Rejected("Queue already running")
            # Do not interfere with unrelated generation. KPI-only jobs can work without executable.
            if os.name=="nt" and "writer" in config()["models"] and any(j["status"]=="queued" and j["task"]!="kpi" for j in self.data.store.list()):
                p=subprocess.run(["tasklist","/FO","CSV","/NH","/FI","IMAGENAME eq llama-server.exe"],capture_output=True,text=True,errors="replace",timeout=15,check=True)
                if any(x.lower().startswith('"llama-server.exe"') for x in p.stdout.splitlines()): raise Rejected("Another llama-server is running. Close its generation session normally first.")
            self.stop.clear();self.error=None;self.runtime=LocalRuntime(config(),self.data.folder/"logs",self.stop)
            def work():
                try:
                    while not self.stop.is_set():
                        j=self.data.store.next(self.runtime.model)
                        if not j: break
                        try: self.data.run(self.runtime,j,self.stop)
                        except Exception as e:
                            self.data.store.finish(j["id"],"manual_review",error="Worker stopped or unavailable");self.error="Worker stopped or unavailable"
                finally: self.runtime.close()
            self.thread=threading.Thread(target=work,name="mcc-worker",daemon=True);self.thread.start()
    def halt(self):
        self.stop.set()
        if self.runtime: threading.Thread(target=self.runtime.close,daemon=True).start()
class Server(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self,data,port=0):
        self.data=data;self.worker=Worker(data);self.token=secrets.token_urlsafe(32)
        super().__init__(("127.0.0.1",port),Handler)
        self.origin=f"http://127.0.0.1:{self.server_port}"
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def setup(self):
        super().setup()
        self.connection.settimeout(15)
    def reply(self,status,payload,ctype="application/json; charset=utf-8"):
        if isinstance(payload,(dict,list)): payload=json.dumps(payload,ensure_ascii=False).encode()
        elif isinstance(payload,str): payload=payload.encode()
        self.send_response(status);self.send_header("Content-Type",ctype);self.send_header("Content-Length",str(len(payload))); self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff");self.send_header("Referrer-Policy","no-referrer");self.send_header("Content-Security-Policy","default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; base-uri 'none'; frame-ancestors 'none'; form-action 'self'");self.send_header("X-Frame-Options","DENY");self.end_headers();self.wfile.write(payload)
    def allowed(self,api=True,post=False):
        if self.headers.get("Host")!=self.server.origin.split("//",1)[1]: return False
        token=self.headers.get("X-MCC-Token","")
        if api and (not token.isascii() or not secrets.compare_digest(token,self.server.token)): return False
        if post and self.headers.get("Origin")!=self.server.origin: return False
        return True
    def do_GET(self):
        try:
            if self.path in ("/","/style.css","/app.js"):
                if not self.allowed(False): return self.reply(403,{"error":"Invalid host"})
                file={"/":"index.html","/style.css":"style.css","/app.js":"app.js"}[self.path]
                typ={"index.html":"text/html; charset=utf-8","style.css":"text/css; charset=utf-8","app.js":"application/javascript; charset=utf-8"}[file]
                return self.reply(200,(ROOT/"web"/file).read_bytes(),typ)
            if not self.allowed(): return self.reply(403,{"error":"Open the dashboard using its launcher."})
            d=self.server.data
            if self.path=="/api/state":
                jobs=d.store.list()
                return self.reply(200,{"brands":{k:v[0] for k,v in BRANDS.items()},"metrics_def":METRICS,"summary":d.summary(),"jobs":jobs,"campaigns":d.rows("campaigns"),"tasks":d.rows("tasks"),"measurements":d.rows("measurements"),"assets":d.rows("assets"),"contexts":d.rows("job_context"),"exports":[{"job":x["job"],"created":x["created"]} for x in d.rows("exports")],"worker":self.server.worker.state(),"today":dt.date.today().isoformat(),"routes":{b:{t:routes(b,t) for t in TASKS} for b in BRANDS},"models":{k:{x:v[x] for x in ("name","status")} for k,v in config()["models"].items()}})
            if self.path.startswith("/api/job/"):
                ident=self.path.split("/")[-1]; j=d.store.get(ident); return self.reply(200,{"job":j,"attempts":d.store.attempts(ident),"calculated_metrics":metric_values(j["brief"]) if j["task"]=="kpi" else None})
            if self.path=="/api/csv": return self.reply(200,safe_csv(d.rows("measurements")),"text/csv; charset=utf-8")
            return self.reply(404,{"error":"Not found"})
        except Exception as e: return self.reply(400,{"error":str(e)[:300] if isinstance(e,Rejected) else "Check the request format and local files."})
    def do_POST(self):
        if not self.allowed(True,True): return self.reply(403,{"error":"Invalid local session"})
        try:
            size=int(self.headers.get("Content-Length","0"))
            if not 1<=size<=250000 or self.headers.get("Content-Type","").split(";")[0]!="application/json": raise Rejected("Invalid request")
            x=json.loads(self.rfile.read(size)); d=self.server.data; w=self.server.worker
            if not isinstance(x,dict): raise Rejected("Expected object")
            actions={"/api/campaign":lambda:d.campaign(x),"/api/task":lambda:d.task(x),"/api/task-done":lambda:d.task_done(x),"/api/metric":lambda:d.measurement(x),"/api/import":lambda:d.import_metrics(x["csv"]),"/api/asset":lambda:d.asset(x),"/api/queue":lambda:d.queue(x),"/api/revise":lambda:d.revise(x),"/api/approve":lambda:d.store.approve(x["id"],x.get("attested") is True),"/api/requeue":lambda:d.store.requeue(x["id"]),"/api/export":lambda:d.store.export(x["id"],d.folder/"approved").name,"/api/start":w.start,"/api/stop":w.halt,"/api/backup":d.backup,"/api/utm":lambda:utm(x)}
            if self.path not in actions: return self.reply(404,{"error":"Not found"})
            result=actions[self.path]();return self.reply(200,{"ok":True,"result":result})
        except Exception as e: return self.reply(400,{"error":str(e)[:300] if isinstance(e,Rejected) else "Check the request format and local files."})
def main():
    p=argparse.ArgumentParser();p.add_argument("--no-browser",action="store_true");p.add_argument("--port",type=int,default=0);a=p.parse_args()
    with InstanceLock(ROOT/"community-data"/"dashboard.lock"):
        d=Data(ROOT/"community-data");d.store.recover();server=Server(d,a.port)
        link=server.origin+"/#"+server.token
        print("Marketing Command Center Community | Local only\nKeep this window open. Ctrl+C closes the dashboard and its own AI worker.\nOpen: "+link,flush=True)
        if not a.no_browser: webbrowser.open(link)
        try: server.serve_forever()
        except KeyboardInterrupt: pass
        finally:
            server.worker.halt()
            if server.worker.thread: server.worker.thread.join(timeout=15)
            server.server_close()
if __name__=="__main__": main()
