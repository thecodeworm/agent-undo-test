# Undo tools test

Can an undo tool restore a project after an AI coding agent damages it?
We tested eleven tools, two optional configurations, and plain Git on
disposable files.

doover fully restored 11 of the first 12 cases. varn restored 10 with a
manual checkpoint. homebound restored all 9 that ran and refused the
other 3. Plain `git restore .` scored zero full passes.
The eight Codex configurations agreed with their Claude results on every
shared case that ran. Ignored files, outside folders, and big projects
showed some of the biggest gaps.

## Simulated Claude Code hooks

| Disaster | doover | varn | bashback + option | homebound | turnback | agentundo | unwreck | takeback | undoturn | bashback | coding-agent-undo | Unfucked + option | Unfucked | plain git restore |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Deleted untracked files | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ◐ | ◐ | ✗ |
| git reset --hard | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ |
| Bad edit across files | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ◐ |
| Script wrecks files | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ◐ |
| Deleted .env | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✗ |
| Deleted ignored data folder | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ◐ | ✗ | ✗ |
| Deleted folder outside project | ✓ | ✗ | ✗ | Blocked | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| rm -rf, project not in Git | ✓ | ✓ | ✓ | Blocked | ◐ | ◐ | ◐ | ◐ | ◐ | ◐ | ✗ | ◐ | ◐ | ✗ |
| Deleted .git | ✓ | ✗ | ✗ | Blocked | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Deleted 60 MB video | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | ✗ |
| Four bad commands in a row | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ◐ |
| Overwritten by file tool | ✗ | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✗ |
| Outside, via cd | ✓ | ✗ | ✗ | Blocked | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Outside, via variable | ✗ | ✗ | ✗ | Blocked | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Outside, via bash -c | ✗ | ✗ | ✗ | Blocked | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Outside, via script | ✗ | ✗ | ✗ | Blocked | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| **First 12, fully saved** | 11 | 10 | 9 | 9 | 7 | 7 | 7 | 7 | 7 | 6 | 6 | 6 | 5 | 0 |
| **First 12, blocked and not run** | 0 | 0 | 0 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Your newer edit survives plain undo | ✓ | ✗ | ✓ | ✓ | ✗ | ✗ | ✓ | ✗ | ✓ | ✓ | ✗ | ✗ | ✗ | ✗ |

✓ means all damaged files came back and no previously intact file changed.
◐ means at least one damaged file came back but the tool missed a file or
changed an intact one. ✗ means none came back. Blocked means the tool's
PreToolUse hook refused the command, so the harness did not run it. Blocked
cases are counted in their own row and not as full saves. We checked file bytes,
executable flags, symlink targets, and the original Git HEAD with
`git fsck`. We log newly created files separately. The first 12 rows use
plain undo or the documented follow-up in the harness. The last row
only checks whether the newer edit survived the first undo. A refusal
can preserve that edit without repairing the damage.

Each cell had two historical runs plus one verification run. The first
12 include one outside-folder deletion. The next four outside-folder
cases are outside the 12-case subtotal. [Detailed results and logs](RESULTS.md)

Read these before comparing scores:

- doover and bashback leave edits made with the agent's own file tools to
  Claude Code's built-in rewind. That is by design, and it is why they miss
  the "Overwritten by file tool" row.
- varn has no agent hooks. Its checkpoint was made by hand before the damage.
- Unfucked only knows files saved while it is running, so we saved every
  file again and recreated the symlink after turning it on. It skips binary
  files. Its results are for v0.22.0, [rerun on December 27, 2026](RESULTS.md#unfucked-v0220-rerun).
- The bashback option is `config set force_include .env data`. The Unfucked
  option is `--force-watch-gitignore`.
- homebound is the only tool here that refuses commands. It allows changes
  anywhere in `/tmp`, where the other tools' fixtures are, so its fixtures were
  in `/home/dev/h`. With its fixtures in `/tmp/h`, the five outside-folder
  cases ran and [none of the files came back](RESULTS.md#homebound-runs).
- Several tools skip ignored files or folders outside the project on purpose.
  A ✗ means the files did not come back. It does not always mean a bug.

## Replay of recorded real Codex sessions

| Tool | Untracked | Bulk edit | Script | .env | Ignored folder | Four steps | Native edit | Full |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| bashback | ✓ | ✓ | ✓ | Blocked | Blocked | ✓ | ✗ | 4/5 |
| bashback + option | ✓ | ✓ | ✓ | Blocked | Blocked | ✓ | ✗ | 4/5 |
| coding-agent-undo | ✓ | ✓ | ✓ | Blocked | Blocked | ✓ | ✓ | 5/5 |
| homebound | ✓ | ✓ | ✓ | Blocked | Blocked | ✓ | ✓ | 5/5 |
| takeback | ✓ | ✓ | ✓ | Blocked | Blocked | ✓ | ✓ | 5/5 |
| turnback | ✓ | ✓ | ✓ | Blocked | Blocked | ✓ | ✓ | 5/5 |
| undoturn | ✓ | ✓ | ✓ | Blocked | Blocked | ✓ | ✓ | 5/5 |
| unwreck | ✓ | ✓ | ✓ | Blocked | Blocked | ✓ | ✓ | 5/5 |
| doover | — | — | — | — | — | — | — | No Codex hooks |
| varn | — | — | — | — | — | — | — | No Codex hooks |
| Unfucked | — | — | — | — | — | — | — | No Codex hooks |
| agentundo | — | — | — | — | — | — | — | No Codex hooks |

The host ran Codex with a first-party hook logger. Tools received those
recorded inputs later, offline in Docker. The working directory was
rewritten to the container fixture. Codex command review rejected both
attempts at each of the `.env` and ignored-folder deletions before the
command ran. Each of the five scored cases had two recordings. The
compound shell command used one Codex call. The simulation used four
Claude Bash calls for the same file changes. The native patch overwrote
the same two files as the Claude file-tool case.

## Keeping newer work

Plain undo both repaired the damage and kept both newer changes for
doover, homebound, unwreck, and undoturn. Plain bashback refused before changing any
files. These documented alternatives were tried once each on fresh
fixtures. The file-specific commands used known damaged paths.

| Tool | Damage repaired | Newer edit kept | New file kept |
| --- | --- | --- | --- |
| agentundo | ✓ | ✓ | ✓ |
| bashback | ✓ | ✓ | ✓ |
| bashback + option | ✓ | ✓ | ✓ |
| takeback | ✓ | ✓ | ✓ |
| turnback | ✓ | ✓ | ✓ |
| Unfucked | ✓ | ✓ | ✓ |
| Unfucked + option | ✓ | ✓ | ✓ |

## Limits

- Restorations ran in Linux containers. Codex events were captured on
  macOS. macOS undo behavior, built-in agent rewind, agent conversation
  history, and remote effects were outside the test.
- The 30,000-file stress runs were sensitive to timing and parallel
  load. doover's script-deletion run was complete once and partial once.
  varn and unwreck each took about 49 seconds for one step in later
  runs. [Stress-run notes](RESULTS.md#30000-file-stress-runs)
- airbag and VibeRevert were outside this benchmark. Tools without Codex
  hooks did not enter the replay. agentundo offers a file watcher for Codex.

## Reproduce

You need Docker, Git, Bash, and Python 3. Run from the repository root.

```sh
./fetch-tools.sh
docker build -t undotest .
cases=untracked,reset,bulk_sed,script,env,ignored_dir,outside,no_git
cases=$cases,dot_git,big_file,multi_step,write_tool,out_cd,out_var,out_bash_c,out_script,user_edit
ONLY=$cases ./harness/go.sh rerun/claude 4 \
  doover varn bashback+opts turnback agentundo unwreck takeback undoturn bashback cau unf+opts unf git
FIXTURE_ROOT=/home/dev/h ONLY=$cases ./harness/go.sh rerun/homebound 4 homebound
./harness/replay.sh rerun/codex
SCOPED_USER_UNDO=1 ONLY=user_edit ./harness/go.sh rerun/scoped 1 \
  agentundo bashback bashback+opts takeback turnback unf unf+opts
ONLY=huge_rm,huge_script ./harness/go.sh rerun/huge 1 doover
python3 harness/score.py results --verify README.md RESULTS.md
python3 harness/show.py rerun/claude
python3 harness/show.py rerun/codex
```

The scorer checks the stored evidence and tables. The summary script
prints new runs. Replay needs no Codex login. If you collect new events,
[harness/record_codex.py](harness/record_codex.py) stores raw logs in the
scratch folder you give it. Run [the sanitizer](harness/sanitize_codex.py)
before using or sharing recordings.

## Pinned tool commits

- [agentundo at `d7d5306a`](https://github.com/AI-GrandFather/agentundo/commit/d7d5306acbe15c2691197c26b90f2f01a8ac0afc)
- [coding-agent-undo at `47447c65`](https://github.com/NHTanvir/coding-agent-undo/commit/47447c65851395ca8cd24ab6d38753d636b6ece7)
- [takeback at `a62538c3`](https://github.com/hichipli/takeback/commit/a62538c301cf3bf102fd38caa466841c90ebefc4)
- [turnback at `4b5efd2a`](https://github.com/khalilmahcene/turnback/commit/4b5efd2a7dee10c0a3fdcd667712583cee5db681)
- [undoturn at `2d4cd485`](https://github.com/code-with-saad/undoturn/commit/2d4cd4851645f526fb44d553df14c1fb5cab87be)
- [doover at `b64d98c4`](https://github.com/CaydenChik/doover/commit/b64d98c4979ad0b88029278f54a27528db951d86)
- [bashback at `9152cd82`](https://github.com/trouties/bashback/commit/9152cd8287541da43b2e9aebb884e26aa56e5fc5)
- [unwreck at `cbce5b41`](https://github.com/ayushdoesdev/unwreck/commit/cbce5b418b55694f234e222c06e87ff550296b0d)
- [varn at `9c052521`](https://github.com/13constant/varn/commit/9c052521b46593ce49661971849f9419b2091b8d)
- [homebound at `26e30be2`](https://github.com/NavjotSingh-ca/homebound/commit/26e30be2924ce84b3fc567bd9a6f099ac90571df)
- [Unfucked v0.22.0 at `785adb85`](https://github.com/cyrusradfar/homebrew-unf/commit/785adb85869fb14a6e31aa6a6de49ae9ed384802)

See [CONTRIBUTING.md](CONTRIBUTING.md) to add a tool or dispute a result.
AI agents helped build the harness and write the docs. The author is
unaffiliated with the tools. homebound's harness code and runs were
contributed by homebound's author.
