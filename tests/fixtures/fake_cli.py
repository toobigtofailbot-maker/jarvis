"""Speaks the Codex or Claude event protocol. Behaviour is chosen by the prompt. No model involved."""
import json, os, pathlib, subprocess, sys, time

style, args = sys.argv[1], sys.argv[2:]
if args == ["--version"]:
    print("fake 1.0")
elif args[:2] == ["login", "status"]:
    print("Logged in using an API key" if "apikey" in style else "Logged in using ChatGPT")
elif args[:2] == ["auth", "status"]:
    print(json.dumps({"loggedIn": True, "authMethod": "claude.ai"}))
elif args[:1] == ["sandbox"]:       # "leaky" allows everything, "broken" nothing, otherwise only "secret" is denied
    denied = "broken" in style or "leaky" not in style and args[-1].endswith("secret")
    sys.exit(1 if denied else 0)
else:
    prompt = sys.stdin.read()
    sid = next((args[args.index(k) + 1] for k in ("--resume",) if k in args), None) or \
        (args[-2] if "resume" in args else "0000aaaa-1111-2222-3333-444455556666")

    def out(o):
        print(json.dumps(o), flush=True)
    out({"type": "thread.started", "thread_id": sid} if style == "codex" else {"type": "system", "session_id": sid})
    if "HANG" in prompt:
        child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
        pathlib.Path("child.pid").write_text(str(child.pid))
        time.sleep(60)
    if "SPAWN" in prompt:
        child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"], stdin=subprocess.DEVNULL,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        pathlib.Path("child.pid").write_text(str(child.pid))
    if "DIE" in prompt:
        print('{"type": "turn.comp', end="", flush=True)
        os._exit(9)
    error = "You've hit your usage limit." if "LIMIT" in prompt else "boom" if "FAIL" in prompt else None
    leaked = sorted(k for k in os.environ if "KEY" in k or "TOKEN" in k)
    final = json.dumps({"leaked": leaked, "argv": args}) if "ENV" in prompt else "not json" if "PROSE" in prompt else '{"ok": true}'
    if "WRITE" in prompt:
        pathlib.Path("made.txt").write_text("made\n")
    if style == "codex":
        out({"type": "item.completed", "item": {"type": "agent_message", "text": final}})
        out({"type": "turn.failed", "error": {"message": error}} if error else
            {"type": "turn.completed", "usage": {"input_tokens": 5, "output_tokens": 2}})
    else:
        out({"type": "result", "subtype": error or "success", "is_error": bool(error), "result": final,
             "session_id": sid, "usage": {"input_tokens": 5, "output_tokens": 2}})
    sys.exit(1 if error else 0)
