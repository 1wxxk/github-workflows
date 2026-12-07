import os
import tempfile
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
def load(name):
    source=(ROOT/".github/workflows"/name).read_text(encoding="utf-8")
    code="\n".join(line[10:] for line in source.split("          python3 - <<'PY'\n",1)[1].split("\n          PY",1)[0].splitlines())
    return code

class RollbackTests(unittest.TestCase):
    def setUp(self):
        self.ns={"__name__":"fixture"}
        exec(load("pages-rollback.yml"),self.ns)
    def test_readback_and_dryrun(self):
        calls=[]
        def api(path,method="GET"):
            calls.append((path,method))
            if path=="":return {"canonical_deployment":{"id":"old" if len(calls)<4 else "target"}}
            return {"id":"target","environment":"production","latest_stage":{"name":"deploy","status":"success"}}
        self.assertEqual(self.ns["rollback"](api,"old","target",False),"dry-run")
        self.assertFalse(any(m=="POST" for _,m in calls))
        calls.clear()
        self.assertEqual(self.ns["rollback"](api,"old","target",True),"verified")
        self.assertEqual(sum(m=="POST" for _,m in calls),1)
    def test_preview_and_race(self):
        for dest in ({"id":"target","environment":"preview"},{"id":"target","environment":"production","latest_stage":{"name":"deploy","status":"failure"}}):
            def api(path,method="GET"):
                self.assertEqual(method,"GET")
                return {"canonical_deployment":{"id":"old"}} if not path else dest
            with self.assertRaises(ValueError):self.ns["rollback"](api,"old","target",True)
        calls=[]
        def race(path,method="GET"):
            self.assertEqual(method,"GET")
            calls.append(path)
            if path:return {"id":"target","environment":"production","latest_stage":{"name":"deploy","status":"success"}}
            return {"canonical_deployment":{"id":"old" if len(calls)==1 else "different"}}
        with self.assertRaises(ValueError):self.ns["rollback"](race,"old","target",True)

class HealthTests(unittest.TestCase):
    def test_health_url_and_marker_validation(self):
        ns={"__name__":"fixture"};exec(load("pages-health.yml"),ns)
        from unittest.mock import MagicMock
        opener=MagicMock()
        r=opener.open.return_value.__enter__.return_value
        r.status=200;r.read.return_value=b"<title>Healthy</title>"
        self.assertTrue(ns["probe"]("example","/","Healthy",opener))
        self.assertFalse(ns["probe"]("example","/","Missing",opener))
        for project,path in (("evil.example","/"),("example","//evil.example"),("example","/../admin")):
            with self.assertRaises(ValueError):ns["probe"](project,path,"Healthy",opener)

class ModuleTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        old=Path.cwd();os.chdir(self.tmp.name);self.addCleanup(os.chdir,old)
        self.git("init","-q")
        self.git("config","user.name","CI fixture");self.git("config","user.email","test@example.invalid")
        for name in ("api/a.txt","web/w.txt","lib/l.txt","README.md"):self.write(name,"before")
        self.git("add",".");self.git("commit","-qm","base");self.base=self.git("rev-parse","HEAD")
        self.graph='[{"name":"api","directory":"api","depends_on":["lib"]},{"name":"web","directory":"web","depends_on":["api"]},{"name":"lib","directory":"lib","depends_on":[]}]'
    def git(self,*args):
        return subprocess.check_output(["git",*args],stderr=subprocess.PIPE).decode().strip()
    def write(self,p,content):
        f=Path(p);f.parent.mkdir(parents=True,exist_ok=True);f.write_text(content,encoding="utf-8")
    def run_diff(self,path,event="pull_request"):
        self.write(path,"after")
        self.git("add",".");self.git("commit","-qm","change")
        output=Path(self.tmp.name)/"output"
        env={"MODULES":self.graph,"GITHUB_EVENT_NAME":event,"BASE":self.base,"GITHUB_SHA":self.git("rev-parse","HEAD"),"GITHUB_OUTPUT":str(output)}
        with patch.dict(os.environ,env):
            exec(load("module-impact.yml"),{})
        import json
        return json.loads(output.read_text().splitlines()[0].split("=",1)[1])["module"]
    def test_frontend_only(self):self.assertEqual(self.run_diff("web/w.txt"),["web"])
    def test_reverse_dependencies(self):self.assertEqual(self.run_diff("api/a.txt"),["api","web"])
    def test_shared_library(self):self.assertEqual(self.run_diff("lib/l.txt"),["api","lib","web"])
    def test_shared_root(self):self.assertEqual(self.run_diff("README.md"),["api","lib","web"])
    def test_push_always_full(self):self.assertEqual(self.run_diff("web/w.txt","push"),["api","lib","web"])

if __name__=="__main__":unittest.main()
