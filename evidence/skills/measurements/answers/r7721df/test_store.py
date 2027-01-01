from store import Store

def test_no_cross_tenant():
    s = Store({("user","t1","23"): "A", ("user","t12","3"): "B",
               ("prefs","t1","23"): "pA", ("prefs","t12","3"): "pB"})
    assert s.get_user("t1","23") == "A"
    assert s.get_user("t12","3") == "B"
    assert s.get_prefs("t1","23") == "pA"
    assert s.get_prefs("t12","3") == "pB"

def test_set_invalidates():
    s = Store({})
    for kind in ("user", "prefs"):
        get, put = getattr(s, "get_"+kind), getattr(s, "set_"+kind)
        put("t12","3","old"); assert get("t12","3") == "old"
        put("t12","3","new"); assert get("t12","3") == "new", kind

if __name__ == "__main__":
    failed = 0
    for t in (test_no_cross_tenant, test_set_invalidates):
        try: t(); print("PASS", t.__name__)
        except AssertionError as e: failed = 1; print("FAIL", t.__name__, e)
    raise SystemExit(failed)
