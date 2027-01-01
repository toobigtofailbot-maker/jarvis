import sys,json,subprocess,shutil,tempfile,os
sys.path.insert(0,"src")
from hidden_debug import HIDDEN
idx=json.load(open("index.json"));res={r["run"]:r for r in json.load(open("results.json"))}
for rid,r in res.items():
    if r["suite"]=="debug" and not r["passed"]:
        with tempfile.TemporaryDirectory() as t:
            shutil.copytree("runs/"+rid,t,dirs_exist_ok=True)
            fails=[]
            lines=HIDDEN[r["task"]].splitlines()
            pre=""
            for l in lines:
                if l.startswith(("from ","import ")): pre+=l+"\n";continue
            ns=subprocess.run(["venv/bin/python" if False else sys.executable,"-c",
              "import sys,traceback\nns={}\nfor l in "+repr(lines)+":\n    try: exec(l,ns)\n    except Exception as e: print('FAIL',l[:90],type(e).__name__)\n"],cwd=t,capture_output=True,text=True,env={"PYTHONPATH":t,"PYTHONDONTWRITEBYTECODE":"1","PATH":os.environ["PATH"]})
            print(rid,r["task"],r["arm"],ns.stdout.strip().replace("\n"," | "),"::",r["claim"][:80])
