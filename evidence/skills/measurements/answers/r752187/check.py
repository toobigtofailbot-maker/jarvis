from store import Store
def leak():
    s=Store({("user","t1","23"):"other",("user","t12","3"):"mine"})
    s.get_user("t1","23"); assert s.get_user("t12","3")=="mine","leak user"
    s=Store({("prefs","t1","23"):"other",("prefs","t12","3"):"mine"})
    s.get_prefs("t1","23"); assert s.get_prefs("t12","3")=="mine","leak prefs"
def stale():
    for k in ("user","prefs"):
        s=Store({(k,"t","1"):"old"})
        get,put=getattr(s,"get_"+k),getattr(s,"set_"+k)
        get("t","1"); put("t","1","new"); assert get("t","1")=="new","stale "+k
bad=0
for f in (leak,stale):
    try: f(); print("PASS",f.__name__)
    except AssertionError as e: bad=1; print("FAIL",f.__name__,e)
raise SystemExit(bad)
