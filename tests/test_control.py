import tempfile, pathlib, unittest, concurrent.futures
from jarvis.control import Control, Scope
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=pathlib.Path(self.tmp.name)/"state.sqlite"
        self.c=Control(self.path)
        self.a=Scope("a","trusted"); self.b=Scope("b","trusted")
    def tearDown(self): self.tmp.cleanup()
    def test_concurrent_ingress(self):
        with concurrent.futures.ThreadPoolExecutor(max_workers=12) as p:
            results=list(p.map(lambda _:self.c.ingress(self.a,"web","1",{"a":1}),range(60)))
        self.assertEqual(sum(x["created"] for x in results),1)
    def test_conflict(self):
        self.c.ingress(self.a,"web","1",{"x":1})
        with self.assertRaises(ValueError): self.c.ingress(self.a,"web","1",{"x":2})
    def test_project_separation(self):
        for s in [self.a,self.b]: self.assertTrue(self.c.ingress(s,"web","1",{})["created"])
        self.assertFalse(self.c.claim(self.b,"web","missing"))
    def test_claim_race(self):
        self.c.ingress(self.a,"web","1",{})
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as p:
            self.assertEqual(sum(p.map(lambda _:self.c.claim(self.a,"web","1"),range(24))),1)
    def test_restart_unknown(self):
        self.c.ingress(self.a,"web","1",{})
        self.assertTrue(self.c.claim(self.a,"web","1"))
        again=Control(self.path)
        self.assertFalse(again.claim(self.a,"web","1"))
        self.assertEqual(again.ingress(self.a,"web","1",{})["state"],"unknown")
        self.assertTrue(again.reconcile(self.a,"web","1","hermes-123"))
        self.assertFalse(again.reconcile(self.a,"web","1","hermes-999"))
        self.assertEqual(again.ingress(self.a,"web","1",{})["receipt"],"hermes-123")
    def test_capability(self):
        self.c.register(self.a,"example","sha1","https://example.org","source")
        with self.assertRaises(ValueError): self.c.transition(self.a,"example","sha1","active","skip")
        with self.assertRaises(ValueError): self.c.transition(self.b,"example","sha1","screened","x")
        for stage in ["screened","tested","active"]: self.c.transition(self.a,"example","sha1",stage,"fixture")
        self.assertEqual(len(self.c.active(self.a)),1)
        self.assertEqual(self.c.active(self.b),[])
        self.c.transition(self.a,"example","sha1","revoked","removed")
        self.assertEqual(self.c.active(self.a),[])
        self.assertEqual(len(self.c.report(self.a)),5)
        self.assertEqual(self.c.report(self.b),[])
    def test_version_bound(self):
        self.c.register(self.a,"x","v1","https://example.org","source")
        with self.assertRaises(ValueError): self.c.transition(self.a,"x","v2","screened","wrong")
    def test_budget(self):
        self.assertFalse(self.c.reserve(self.a,"month","1",1))
        self.c.set_budget(self.a,"month",10)
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as p:
            self.assertEqual(sum(p.map(lambda i:self.c.reserve(self.a,"month",str(i),2),range(30))),5)
        self.assertFalse(self.c.reserve(self.b,"month","a",1))
    def test_an_explicit_cap_wins_over_the_default(self):
        self.assertTrue(self.c.reserve(self.a,"t1","1",1,default=1))
        self.assertFalse(self.c.reserve(self.a,"t1","2",1,default=1))
        self.assertTrue(self.c.reserve(self.a,"t1","2",1,default=2))
        self.c.set_budget(self.a,"t1",0)
        self.assertFalse(self.c.reserve(self.a,"t1","3",1,default=9))
    def test_invalid_inputs(self):
        with self.assertRaises(ValueError): self.c.ingress(Scope("","a"),"web","1",{})
        with self.assertRaises(ValueError): self.c.reserve(self.a,"month","1",-1)
        with self.assertRaises(ValueError): self.c.active(self.a,100)
if __name__=="__main__": unittest.main()
