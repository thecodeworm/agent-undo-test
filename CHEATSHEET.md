# Undo benchmark cheatsheet

**What was tested?** Eleven tools, two extra configurations, and plain Git.
Each started with the same small project. The project had committed files,
uncommitted work, files Git did not know about, ignored data, and a fake
`.env`. The test damaged it and asked each tool to undo the damage.

**What counts as a pass?** Every damaged file must come back with the same
bytes, executable flag, or link target. A previously intact file must stay
intact. Partial means some damage was repaired. Extra files are recorded
separately. For the Git deletion case we checked that Git could read and
verify the original history.

**Who restored the most?** doover restored 11 of the first 12 cases and
varn restored 10. varn had a manual checkpoint. homebound restored 9 and
refused to let the other 3 run. Plain `git restore .`
restored parts of several cases and scored zero full passes.

**Did you run real agents?** Claude Code hooks were simulated. We recorded
real Codex sessions with our own logger, then replayed the events against
the tools offline. There were five scored Codex cases. Two attempted
deletions were blocked before running.

**Did the two agents give different grades?** The five shared cases matched
for all seven hook tools. bashback recovered the shell cases and skipped the
native edit in both suites. Six other tools recovered all five cases.

**Did undo keep my own work?** In the plain-undo check, doover,
homebound, unwreck, and undoturn restored the damage and preserved both newer user changes.
Plain bashback refused to act. The alternatives tested for bashback,
agentundo, takeback, turnback, and Unfucked all preserved both changes on
fresh fixtures. Some of those commands need the exact damaged paths.

**What about big folders or personal files?** A Linux stress test with
30,000 files hit time limits, and later runs completed. The outside-folder
fixtures were throwaway files inside Docker. The Codex sessions used only
their own project. airbag, VibeRevert, macOS undo behavior, cloud effects,
and recovery of the agent conversation were outside the test.

**How should I answer a disputed result?** Ask for the pinned commit,
scenario, commands, and a sanitized log. Check setup first. If a rerun
changes an outcome, keep both records and say what changed.
