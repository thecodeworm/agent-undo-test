# Contributing

For a disputed result, use the issue template. Include the tool commit, setup,
undo command, scenario, and a sanitized log. Include partial results and any
other files the undo changed.

To add a tool, pin its public source in [tool-versions.txt](tool-versions.txt).
Update the Dockerfile, Docker context allowlist, and the setup and undo code in
[harness/run.py](harness/run.py). Add Codex wiring in
[harness/replay_codex.py](harness/replay_codex.py) if the tool supports it.
Run the cases twice and add the new logs separately. Keep earlier logs intact.
