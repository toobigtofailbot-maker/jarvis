---
name: review-boundaries
description: Trace untrusted data and authority through a JARVIS change. For the checker role when a task mentions untrusted text, secrets or permissions.
---
1. **Mark the sources.** Which inputs can someone else write? Titles, summaries, exported files and remote responses all count.
2. **Follow each to every exit**: stdout, stderr, files, exceptions and tracebacks, state that a later run reads back. Error paths leak most often.
3. **Check the filter at the exit**, not only at the entrance: control characters, terminal escapes including the C1 range (0x80 to 0x9f), forged extra lines, long tokens, text cut in the middle of a secret before it was redacted.
4. **Check authority.** The change must not read tokens or `.state`, open a network connection, start a process, write outside the paths its task names, or widen a protected list, unless the task says so.
5. **Probe one hostile input per exit** and report what came out.
