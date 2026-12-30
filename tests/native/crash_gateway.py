"""Real gateway that SIGKILLs itself at one point. Test-only: production has no fault hooks."""
import os, signal, sys
from jarvis import gateway as g
from jarvis.hermes_bridge import Hermes

point, state, principals, port = sys.argv[1:]
real = Hermes.create


def create(self, *a, **k):
    if point == "before":
        os.kill(os.getpid(), signal.SIGKILL)
    task = real(self, *a, **k)
    os.kill(os.getpid(), signal.SIGKILL)      # native commit done, receipt not recorded
    return task


Hermes.create = create
g.serve(g.Gateway(state, g.load_principals(principals)), "127.0.0.1", int(port)).serve_forever()
