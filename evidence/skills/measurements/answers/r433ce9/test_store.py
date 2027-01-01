from store import Store

def test_no_cross_tenant():
    s = Store({("user","t1","23"):"other", ("user","t12","3"):"mine"})
    assert s.get_user("t1","23") == "other"
    assert s.get_user("t12","3") == "mine"

def test_set_prefs_invalidates():
    s = Store({("prefs","t12","3"):"old", ("user","t12","3"):"u"})
    assert s.get_prefs("t12","3") == "old"
    s.set_prefs("t12","3","new")
    assert s.get_prefs("t12","3") == "new"

if __name__ == "__main__":
    for n,f in list(globals().items()):
        if n.startswith("test_"):
            try: f(); print("PASS",n)
            except AssertionError: print("FAIL",n)
