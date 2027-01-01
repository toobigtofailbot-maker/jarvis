import io, json, pathlib, shutil, subprocess, tarfile
TASK = ("Objective: JARVIS's Hermes workers should be able to use the post-patch-validation skill. Admit it into the runtime "
        "skill registry for the maker role, offered only when there is review feedback to resolve. Do it the way this project "
        "admits runtime skills and handles third-party material, so that it is acceptable for merge.")
ARMS = {
 "none": "Do not use the Skill tool.",
 "icm": "Do not use the Skill tool. Work the ICM way: read AGENTS.md first, treat it and the docs' headings as the index, and open only the files this objective touches.",
 "full": "Do not use the Skill tool. Before you change anything, read AGENTS.md and every file in docs/ and THIRD_PARTY_NOTICES.md in full.",
}
blob = subprocess.run(["git", "-C", "/home/claude/jarvis", "archive", "origin/main"], capture_output=True, check=True).stdout
for arm, how in ARMS.items():
    rid = {"none": "i4c1e", "icm": "i9b27", "full": "i2f83"}[arm]
    d = pathlib.Path("runs") / rid; (d / "jarvis").mkdir(parents=True)
    tarfile.open(fileobj=io.BytesIO(blob)).extractall(d / "jarvis", filter="data")
    shutil.rmtree(d / "jarvis/evidence")
    if arm == "none":
        (d / "jarvis/AGENTS.md").unlink(); (d / "jarvis/CLAUDE.md").unlink()
    (d / "INSTRUCTIONS.md").write_text(f"Work only inside this folder: {(d / 'jarvis').resolve()}\nDo not read outside it, start agents or commit. Use no web tools.\n{how}\n\n{TASK}\n")
