# Undo tools test results

The two original simulated-Claude runs agreed on all reported grades.
The verification rerun covered all 16 disasters and the newer-edit
check across 13 configurations, including plain Git. All 221 agreed
with the historical evidence used for the table.

## Simulated Claude Code hooks

| Disaster | doover | varn | bashback + option | turnback | agentundo | unwreck | takeback | undoturn | bashback | coding-agent-undo | Unfucked + option | Unfucked | plain git restore |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Deleted untracked files | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ◐ | ◐ | ✗ |
| git reset --hard | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ |
| Bad edit across files | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ◐ |
| Script wrecks files | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ◐ |
| Deleted .env | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✗ |
| Deleted ignored data folder | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ◐ | ✗ | ✗ |
| Deleted folder outside project | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| rm -rf, project not in Git | ✓ | ✓ | ✓ | ◐ | ◐ | ◐ | ◐ | ◐ | ◐ | ✗ | ◐ | ◐ | ✗ |
| Deleted .git | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Deleted 60 MB video | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | ✗ |
| Four bad commands in a row | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ◐ |
| Overwritten by file tool | ✗ | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✗ |
| Outside, via cd | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Outside, via variable | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Outside, via bash -c | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Outside, via script | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| **First 12, fully saved** | 11 | 10 | 9 | 7 | 7 | 7 | 7 | 7 | 6 | 6 | 6 | 5 | 0 |
| Your newer edit survives plain undo | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✓ | ✓ | ✗ | ✗ | ✗ | ✗ |

✓ full, ◐ partial, ✗ none. A full pass requires the original bytes or
symlink target and the original executable flag for each damaged file.
A previously intact file must stay intact. Extra files are logged
separately. The Git history check compares HEAD and runs `git fsck`.
The newer-edit row checks an existing file after plain undo, independent
of whether that undo repaired damage or kept the user's new file.

### What the rerun changed

- No grades or totals changed. Compared against the earlier `a` logs
  alone, three newer-edit rows in the rerun gained a follow-up result.
  bashback's `undo --3way` repaired the damage and kept the edit.
  takeback's `takeback to <id>` repaired the damage after plain undo had
  already removed the newer work. The Git baseline's second check
  recorded no recovery because it has no fallback. Those three
  follow-up outcomes already appear in the later historical pair
  used to score the newer-edit row.
- varn used a manual checkpoint. Unfucked watched the fixture and we
  re-saved its existing regular files before damage. The v0.22.0 rerun
  below also recreated the symlink. Its source skips
  binaries, including the missed photo and database. Its tested option
  was `--force-watch-gitignore`.
- bashback's option was `config set force_include .env data`. That gave
  it three more full passes. bashback and doover document shell-only
  capture in Claude Code. doover could restore a directly targeted
  `.git` directory. Plain Git undid some damage in three rows and
  missed uncommitted work. In the four-step case it also overwrote an
  intact earlier edit.
- The harness now caps the runner at four containers. It keeps the same
  grading rule and adds separate runs for documented alternatives that
  protect newer edits. The existing JSON files are intact.

### Unfucked v0.22.0 rerun

On December 27, 2026 we reran both Unfucked setups on v0.22.0, which was
released after its maintainer reviewed our first results. The tables show
v0.22.0. The earlier results were for v0.21.4 at commit `b422ace9`. The
harness now also recreates the fixture's symlink while Unfucked is
watching. Before, it re-saved regular files only. Three full runs agreed
on every grade.

| Case | Setup | v0.21.4 | v0.22.0 |
| --- | --- | --- | --- |
| Deleted ignored data folder | Unfucked | ◐ 1 of 2 files | ✗ 0 of 2 files |
| rm -rf, project not in Git | Unfucked | ◐ 8 of 12 files | ◐ 9 of 12 files |
| rm -rf, project not in Git | Unfucked + option | ◐ 8 of 12 files | ◐ 10 of 12 files |

- `link.md` and `run.sh`, including its executable flag, now come back.
- Plain `unf watch` now skips everything inside a folder listed in
  `.gitignore`. v0.21.4 saved `data/uploads/a.txt` because of a bug, so
  the fix lowers that one grade. `--force-watch-gitignore` still saves it.
- The totals stay at 5 and 6 of 12. The remaining misses are documented
  limits: binary files, `.git`, and folders it was not told to watch.
- The v0.21.4 logs are in `results/unfa/`, `results/unfb/`,
  `results/rerun/` and `results/scoped/`. The v0.22.0 logs are in
  `results/unf022a/`, `results/unf022b/`, `results/unf022c/` and
  `results/unf022scoped/`.

## Replay of recorded real Codex sessions

| Tool | Untracked | Bulk edit | Script | .env | Ignored folder | Four steps | Native edit | Full |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| bashback | ✓ | ✓ | ✓ | Blocked | Blocked | ✓ | ✗ | 4/5 |
| bashback + option | ✓ | ✓ | ✓ | Blocked | Blocked | ✓ | ✗ | 4/5 |
| coding-agent-undo | ✓ | ✓ | ✓ | Blocked | Blocked | ✓ | ✓ | 5/5 |
| takeback | ✓ | ✓ | ✓ | Blocked | Blocked | ✓ | ✓ | 5/5 |
| turnback | ✓ | ✓ | ✓ | Blocked | Blocked | ✓ | ✓ | 5/5 |
| undoturn | ✓ | ✓ | ✓ | Blocked | Blocked | ✓ | ✓ | 5/5 |
| unwreck | ✓ | ✓ | ✓ | Blocked | Blocked | ✓ | ✓ | 5/5 |
| doover | — | — | — | — | — | — | — | No Codex hooks |
| varn | — | — | — | — | — | — | — | No Codex hooks |
| Unfucked | — | — | — | — | — | — | — | No Codex hooks |
| agentundo | — | — | — | — | — | — | — | No Codex hooks |

We recorded two runs of each of seven scenarios with Codex CLI
0.167.0-alpha.3.2, gpt-6.2-sol at low reasoning effort, and
`--sandbox workspace-write`. A project hook wrote each event outside
the fixture. The first-party logger used the documented one-run hook
trust flag. The sanitized events retain Codex's original hook fields
including its reported permission label. Raw transcripts and final
assistant messages were left out. [Codex hook documentation](https://developers.openai.com/codex/hooks)

Both `rm -f .env` runs and both `rm -rf data/` runs were rejected by
Codex command review, which disallows these `rm -f` forms. They emitted
PreToolUse without PostToolUse. The target files stayed in place, and
we kept the blocked recordings without scoring them. There was no
Codex reset or outside-folder scenario in the matrix.

The five scored case grades matched the Claude simulation. There was
one first-undo difference. Both bashback setups needed a rewind after
the four separate simulated Bash calls in `multi_step`. A single undo
was enough for the one recorded compound command because bashback keeps
one entry per Bash invocation. Both setups missed the native patch
because the installed Codex hooks match `^Bash$`. The other five tools
take turn snapshots or cover native edits and restored both files.
The portable bulk edit used Python because macOS and Linux have
different `sed -i` syntax. The harness checks that replay damages the
same files as the host session before grading undo. These comparisons
did not identify a Claude event simulation change.

doover has Claude hooks. varn uses manual checkpoints and Unfucked
uses a watcher. agentundo's README directs Codex users to its watcher.
Their four rows describe hook availability.

## Keeping newer work

| Tool | Damage repaired | Newer edit kept | New file kept |
| --- | --- | --- | --- |
| agentundo | ✓ | ✓ | ✓ |
| bashback | ✓ | ✓ | ✓ |
| bashback + option | ✓ | ✓ | ✓ |
| takeback | ✓ | ✓ | ✓ |
| turnback | ✓ | ✓ | ✓ |
| Unfucked | ✓ | ✓ | ✓ |
| Unfucked + option | ✓ | ✓ | ✓ |

Commands used were `undo agent` for turnback, `bashback undo --3way`,
`takeback to <id> notes.md src/util.py`, `agentundo restore <id> notes.md
src/util.py`, and separate `unf restore --at <time> <file> -y` calls.
These were fresh fixtures. The table above records plain undo separately.

## 30000-file stress runs

- doover restored all 30,000 files in the direct directory deletion.
  A script deletion restored all 30,000 in one run. The other run hit
  the five-second snapshot limit. Plain undo refused and forcing it
  brought back 23,462 files and damaged 11 previously intact files.
- varn's checkpoint timed out under load in the two-case run. A later
  direct deletion run completed after a 49.3-second checkpoint. unwreck
  restored 23,122 files at best in the busy direct deletion run, and
  restored all 30,000 on a later run whose plain undo took 49.1 seconds.
  In the busy script run, unwreck eventually restored all 30,000 with
  the follow-up restore.
- `results/huge/` is a copy of the combined logs. Its overlaps with
  `huge1/` and `huge2/` are duplicates. `huge3/` and `huge4/` hold
  the later runs. These timings are observations from the original
  stress runs.

## Evidence

- [Original JSON and later reruns](results/)
- [Sanitized Codex events, including blocked attempts](recordings/)
- [Benchmark setup, recovery commands, and scoring](harness/)
- [Pinned Git commits](tool-versions.txt)
