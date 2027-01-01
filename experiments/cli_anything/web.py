"""The same small task (three costs, read the total) through each way of reaching a local web app.

python web.py DIR   where DIR holds node_modules with @playwright/cli@0.1.27 and @playwright/mcp@0.0.88.
Counts the characters a model would read and write, not real model tokens: tokens are estimated as chars/4.
"""
import http.server, json, os, pathlib, re, subprocess, sys, threading, time, urllib.request

PAGE = b"""<!doctype html><title>Costs</title><h1>Costs</h1>
<label>A <input id=a></label><label>B <input id=b></label><label>C <input id=c></label>
<button onclick="fetch('/api/total',{method:'POST',body:JSON.stringify([+a.value,+b.value,+c.value])}).then(r=>r.json()).then(j=>out.textContent='Total '+j.total)">Add</button>
<p id=out></p>"""
CHROME, WANT = "/opt/pw-browsers/chromium", "49.75"


class App(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self): self.send(PAGE, "text/html")

    def do_POST(self):
        costs = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.send(json.dumps({"total": sum(costs)}).encode(), "application/json")

    def send(self, body, kind):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def api(url):
    body = "[12.5,7.25,30]"
    out = urllib.request.urlopen(url + "api/total", body.encode(), timeout=10).read().decode()
    return {"fixed": len("POST /api/total takes a JSON list of numbers and returns {total}"), "io": len(body) + len(out), "calls": 1, "ok": WANT in out}


def cli(url, root):
    exe = str(root / "node_modules/.bin/playwright-cli")
    env = {**os.environ, "PLAYWRIGHT_MCP_EXECUTABLE_PATH": CHROME, "PLAYWRIGHT_MCP_HEADLESS": "true",
           "PLAYWRIGHT_MCP_SANDBOX": "false"}  # this container runs as root; the only page opened is ours on loopback
    skill = (root / "node_modules/playwright-core/lib/tools/skills/playwright-cli/SKILL.md").read_text()
    io = calls = 0

    def run(*args):
        nonlocal io, calls
        r = subprocess.run([exe, *args], cwd=root, env=env, capture_output=True, text=True, timeout=60, check=True)
        seen = r.stdout
        # The snapshot is written to a file; the model pays for it only when it opens it, which it must to learn the refs.
        for path in re.findall(r"\((\.playwright-cli/[^)]+\.yml)\)", r.stdout) if args[0] in ("open", "snapshot") else []:
            seen += (root / path).read_text()
        io, calls = io + len(" ".join(args)) + len(seen), calls + 1
        return seen

    try:
        snap = run("open", url)
        refs = re.findall(r"(?:textbox|button) .*?\[ref=(\w+)\]", snap)
        for ref, value in zip(refs[:3], ("12.5", "7.25", "30"), strict=True):
            run("fill", ref, value)
        run("click", refs[3])
        out = run("eval", "() => document.querySelector('#out').textContent")
    finally:
        subprocess.run([exe, "close"], cwd=root, env=env, capture_output=True, timeout=60)
    return {"fixed": len(skill), "io": io, "calls": calls, "ok": WANT in out}


def mcp(url, root):
    p = subprocess.Popen([str(root / "node_modules/.bin/playwright-mcp"), "--headless", "--isolated", "--no-sandbox", "--executable-path", CHROME],
                         cwd=root, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    n = io = calls = 0

    def rpc(method, params):
        nonlocal n
        n += 1
        p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": n, "method": method, "params": params}) + "\n")
        p.stdin.flush()
        while True:
            m = json.loads(p.stdout.readline())
            if m.get("id") == n:
                return m["result"]

    def tool(name, **args):
        nonlocal io, calls
        text = "".join(c.get("text", "") for c in rpc("tools/call", {"name": name, "arguments": args})["content"])
        io, calls = io + len(name) + len(json.dumps(args)) + len(text), calls + 1
        return text

    try:
        rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "measure", "version": "0"}})
        p.stdin.write('{"jsonrpc":"2.0","method":"notifications/initialized"}\n')
        schemas = json.dumps(rpc("tools/list", {})["tools"])
        snap = tool("browser_navigate", url=url)
        if "[ref=" not in snap:
            snap = tool("browser_snapshot")
        refs = re.findall(r"(?:textbox|button) .*?\[ref=(\w+)\]", snap)
        for ref, value in zip(refs[:3], ("12.5", "7.25", "30"), strict=True):
            tool("browser_type", target=ref, element="cost", text=value)
        tool("browser_click", target=refs[3], element="Add")
        out = tool("browser_evaluate", function="() => document.querySelector('#out').textContent")
    finally:
        p.kill()
        p.wait()
    return {"fixed": len(schemas), "io": io, "calls": calls, "ok": WANT in out}


SCRIPT = """const {chromium}=require(process.argv[1]);(async()=>{const b=await chromium.launch({executablePath:'%s'});
const p=await b.newPage();await p.goto(process.argv[2]);
for(const [i,v] of [['#a','12.5'],['#b','7.25'],['#c','30']])await p.fill(i,v);
await p.click('button');await p.waitForFunction(()=>out.textContent);console.log(await p.textContent('#out'));await b.close()})()""" % CHROME


def script(url, root):
    r = subprocess.run(["node", "-e", SCRIPT, str(root / "node_modules/playwright"), url], capture_output=True, text=True, timeout=60, check=True)
    return {"fixed": 0, "io": len(SCRIPT) + len(r.stdout), "calls": 1, "ok": WANT in r.stdout}


def main():
    root = pathlib.Path(sys.argv[1]).resolve()
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), App)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/"
    for name, route in (("http-api", api), ("playwright-script", lambda u: script(u, root)),
                        ("playwright-cli", lambda u: cli(u, root)), ("playwright-mcp", lambda u: mcp(u, root))):
        runs, seconds = [], []
        for _ in range(3):
            t = time.monotonic()
            runs.append(route(url))
            seconds.append(time.monotonic() - t)
        r = runs[-1]
        print(json.dumps({"route": name, "correct": f"{sum(x['ok'] for x in runs)}/3", "calls": r["calls"],
                          "fixed_tokens_est": r["fixed"] // 4, "task_tokens_est": r["io"] // 4,
                          "median_seconds": round(sorted(seconds)[1], 2)}))
    server.shutdown()


if __name__ == "__main__":
    main()
