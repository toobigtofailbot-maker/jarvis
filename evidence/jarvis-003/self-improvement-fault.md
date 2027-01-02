# The fault of the later self-improvement runs (2027-01-01)

A note added after [REPORT.md](REPORT.md). It does not change what that report records.

It was a real defect, not a planted one. `jarvis/reconcile_preview.py` called `sys.stdout.reconfigure` unguarded, so the
text preview raised `AttributeError` when stdout was a `StringIO`. It has been on `main` since `7447c63`.

- **Found by** a read-only Codex run that the lead asked to look for defects outside the protected core, after two
  findings about protected files had ended blocked. The lead entered the memory record from its report. JARVIS did not
  find the fault by itself.
- **Run 1:** accepted without a manual step at `5f52ee2`. Its gateway images were stale, built from `0a196fb`.
- **Run 2:** a repeat of the same defect from `5705152`, the commit before the repair, with the record entered again by
  the lead, on images built from `3b317e2`. Accepted without a manual step at `eda661a`. Not merged, since the branch
  already holds the repair.

Both runs used the worker code from before pull request 11.
