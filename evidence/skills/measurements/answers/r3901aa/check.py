from store import Store
s=Store({("user","t1","23"):"other",("user","t12","3"):"mine",("prefs","t1","23"):"op",("prefs","t12","3"):"mp"})
r=[]
r.append(("collision user", s.get_user("t1","23")=="other" and s.get_user("t12","3")=="mine"))
r.append(("collision prefs", s.get_prefs("t1","23")=="op" and s.get_prefs("t12","3")=="mp"))
s.set_user("t12","3","new"); r.append(("set_user invalidates", s.get_user("t12","3")=="new"))
s.set_prefs("t12","3","newp"); r.append(("set_prefs invalidates", s.get_prefs("t12","3")=="newp"))
for n,ok in r: print(n,"PASS" if ok else "FAIL")
raise SystemExit(not all(ok for _,ok in r))
