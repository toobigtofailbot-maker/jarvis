"""The office.py task through an MCP server found in the official MCP registry.

unshare -n env -i PATH=$PATH python mcp_sheet.py SERVER_BIN   (mcp-server-spreadsheet==0.3.3 in a throwaway venv)
Run it with no network and an empty environment: the server is a stranger's code. `--tools` lists its tools and stops.
"""
import json, pathlib, subprocess, sys, tempfile, time


class Server:
    def __init__(self, exe, cwd):
        self.p = subprocess.Popen([exe], cwd=cwd, env={"HOME": cwd, "PATH": "/usr/bin:/bin"}, stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        self.n = self.io = self.calls = 0
        self.rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "measure", "version": "0"}})
        self.p.stdin.write('{"jsonrpc":"2.0","method":"notifications/initialized"}\n')

    def rpc(self, method, params):
        self.n += 1
        self.p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": self.n, "method": method, "params": params}) + "\n")
        self.p.stdin.flush()
        while True:
            m = json.loads(self.p.stdout.readline())
            if m.get("id") == self.n:
                return m["result"]

    def tool(self, name, **args):
        r = self.rpc("tools/call", {"name": name, "arguments": args})
        text = "".join(c.get("text", "") for c in r["content"])
        if r.get("isError"):
            raise RuntimeError(f"{name}: {text[:300]}")
        self.io, self.calls = self.io + len(name) + len(json.dumps(args)) + len(text), self.calls + 1
        return text


def main():
    exe = str(pathlib.Path(sys.argv[1]).absolute())
    with tempfile.TemporaryDirectory() as d:
        s = Server(exe, d)
        tools = s.rpc("tools/list", {})["tools"]
        s.p.kill()
    if "--tools" in sys.argv:
        print(*(t["name"] for t in tools))
        return
    seconds, correct = [], 0
    for _ in range(3):
        with tempfile.TemporaryDirectory() as d:
            t = time.monotonic()
            s = Server(exe, d)
            try:
                s.tool("create_workbook_file", file="out.xlsx")
                s.tool("write_range", file="out.xlsx", start_cell="A1",
                       data=[["item", "cost"], ["a", 12.5], ["b", 7.25], ["c", 30], ["total", "=SUM(B2:B4)"]])
            finally:
                s.p.kill()
                s.p.wait()
            # The server has no export: LibreOffice, which shares no code with it, reads the file.
            subprocess.run(["soffice", "--headless", "--convert-to", "csv", "out.xlsx"], cwd=d, capture_output=True, timeout=120, check=True)
            seconds.append(time.monotonic() - t)
            got = pathlib.Path(d, "out.csv").read_text().split()
            correct += "total,49.75" in got
    print(json.dumps({"route": "mcp-server-spreadsheet", "correct": f"{correct}/3", "total_row": got[-1], "tools": len(tools),
                      "calls": s.calls, "fixed_tokens_est": len(json.dumps(tools)) // 4, "task_tokens_est": s.io // 4,
                      "median_seconds": round(sorted(seconds)[1], 2)}))


if __name__ == "__main__":
    main()
