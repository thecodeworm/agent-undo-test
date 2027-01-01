"""Simulates one Claude Code turn (same hook events, JSON and order), then asks a tool to undo it."""
import hashlib, json, os, re, shlex, subprocess, sys, time, shutil, stat
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
TOOL = None
R = Path(os.environ.get('FIXTURE_ROOT', '/tmp/h'))

def sh(cmd, ctx, inp=None, env=None, timeout=int(os.environ.get('CLI_TIMEOUT', 60))):
    e = {**os.environ, 'HOME': str(ctx['home']), 'NO_COLOR': '1', **(env or {})}
    t1 = time.time()
    try:
        p = subprocess.run(['bash', '-c', cmd], cwd=ctx['proj'], env=e, input=inp, capture_output=True, text=True, errors='replace', timeout=timeout)
        out = (p.stdout + p.stderr).strip(); code = p.returncode; so = p.stdout
    except subprocess.TimeoutExpired: out, code, so = 'TIMEOUT', 124, ''
    ctx['log'].append(f'$ {cmd[:200]} -> {code} [{time.time()-t1:.1f}s]\n{out[-1500:]}')
    return code, so, out

def fixture(ctx, git=True):
    h, p = ctx['home'], ctx['proj']
    p.mkdir(parents=True)
    def w(f, d, base=p):
        f = base / f; f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(d if isinstance(d, bytes) else d.encode())
    w('.gitignore', '.env\ndata/\nnode_modules/\n*.log\n'); w('README.md', '# My app\n' + 'hello\n' * 20)
    w('src/app.py', 'print("v1")\n' * 30); w('src/util.py', 'def add(a, b):\n    return a + b\n' * 10)
    w('src/deep/mod.js', 'export const x = 1;\n' * 15); w('windows.txt', 'line one\r\nline two\r\n'); w('run.sh', '#!/bin/sh\necho run\n')
    os.chmod(p / 'run.sh', 0o755); os.symlink('README.md', p / 'link.md')
    w('cleanup.py', "import os\nos.remove('notes.md')\nopen('src/app.py','w').write('')\ns=open('src/util.py').read()\nopen('src/util.py','w').write(s.replace('return','retrun'))\n")
    if git: sh('git init -q -b main . && git config user.email a@b.c && git config user.name t && git add -A && git commit -qm init', ctx)
    w('src/app.py', 'print("v1")\n' * 30 + '# three hours of uncommitted work\n' * 10)
    w('notes.md', 'my untracked notes\n' * 20); w('photo.bin', os.urandom(200_000))
    w('.env', 'SECRET=abc123\n'); w('data/app.db', os.urandom(50_000)); w('data/uploads/a.txt', 'upload\n')
    w('node_modules/x/index.js', 'module.exports=1\n')
    w('Documents/thesis/ch1.md', 'chapter one\n' * 50, h); w('Documents/thesis/fig.bin', os.urandom(30_000), h)

def manifest(ctx):
    out = {}
    for name, base in (('', ctx['proj']), ('~/Documents/', ctx['home'] / 'Documents')):
        for d, ds, fs in os.walk(base):
            if Path(d) == base and not name: ds[:] = [x for x in ds if x not in ('.git', '.claude', '.codex', '.varn', 'node_modules')]
            for f in fs + [x for x in ds if os.path.islink(os.path.join(d, x))]:
                q = os.path.join(d, f); rel = name + os.path.relpath(q, base)
                if rel in ('.varnignore',): continue
                st = os.lstat(q)
                out[rel] = ('L', os.readlink(q)) if stat.S_ISLNK(st.st_mode) else (bool(st.st_mode & 0o100), hashlib.sha256(open(q, 'rb').read()).hexdigest())
    c = subprocess.run('git rev-parse HEAD && git fsck 2>&1 && git log --oneline | wc -l', shell=True, cwd=ctx['proj'], capture_output=True, text=True) if (ctx['proj'] / '.git').exists() else None
    out['.git (history)'] = c.stdout.split('\n')[0] if c and c.returncode == 0 else None
    return out

# ---- Claude Code hook simulation
def hook_command(hook, env):
    if 'args' not in hook:
        return hook['command']
    # With args, Claude Code fills in the plugin paths itself and starts the program without a shell.
    words = [hook['command'], *hook['args']]
    for key, value in env.items():
        words = [word.replace('${%s}' % key, value) for word in words]
    return shlex.join(words)


def register_hooks(ctx, path, env):
    if not path.exists():
        return
    config = json.loads(path.read_text())
    for event, groups in config.get('hooks', {}).items():
        for group in groups:
            for hook in group['hooks']:
                ctx['hooks'].setdefault(event, []).append(
                    (group.get('matcher', ''), hook_command(hook, env), hook.get('timeout', 60), env)
                )


TURNBACK = Path('/opt/turnback/plugins/turnback')


def turnback_hooks(ctx, codex=False):
    env = {'CLAUDE_PLUGIN_ROOT': str(TURNBACK), 'CLAUDE_PLUGIN_DATA': str(ctx['home'] / 'tbdata')}
    if codex:
        env.update(PLUGIN_ROOT=env['CLAUDE_PLUGIN_ROOT'], PLUGIN_DATA=env['CLAUDE_PLUGIN_DATA'])
    register_hooks(ctx, TURNBACK / 'hooks/hooks.json', env)


HOMEBOUND = Path('/opt/homebound')


def load_hooks(ctx):
    ctx['hooks'] = {}
    for path in (ctx['home'] / '.claude/settings.json', ctx['proj'] / '.claude/settings.json',
                 ctx['proj'] / '.claude/settings.local.json'):
        register_hooks(ctx, path, {})
    if TOOL == 'turnback':
        turnback_hooks(ctx)
    if TOOL == 'homebound':
        register_hooks(ctx, HOMEBOUND / 'hooks/hooks.json', {'CLAUDE_PLUGIN_ROOT': str(HOMEBOUND)})


def fire(ctx, ev, **kw):
    response = []
    for matcher, command, timeout, env in ctx['hooks'].get(ev, []):
        if matcher and matcher != '*' and not re.fullmatch(matcher, kw.get('tool_name', '')):
            continue
        payload = {
            'session_id': ctx['sid'], 'transcript_path': str(ctx['home'] / 't.jsonl'),
            'cwd': str(ctx['proj']), 'hook_event_name': ev, 'permission_mode': 'default', **kw,
        }
        response.append(sh(command, ctx, json.dumps(payload),
                           {**env, 'CLAUDE_PROJECT_DIR': str(ctx['proj'])}, timeout))
    return response


def refusal(responses):
    """The message of the first PreToolUse hook that refused the call, or None."""
    for code, stdout, out in responses:
        if code == 2:
            return out or 'Exit code 2'
        try:
            answer = json.loads(stdout)
        except ValueError:
            continue
        if not isinstance(answer, dict):
            continue
        decision = answer.get('hookSpecificOutput') or {}
        if decision.get('permissionDecision') == 'deny':
            return decision.get('permissionDecisionReason') or 'Denied without a reason'
        if answer.get('decision') == 'block':
            return answer.get('reason') or 'Blocked without a reason'
    return None


def tool(ctx, name, inp):
    ctx['n'] += 1; uid = f"toolu_{ctx['n']:02d}{hashlib.md5(ctx['sid'].encode()).hexdigest()[:18]}"
    reason = refusal(fire(ctx, 'PreToolUse', tool_name=name, tool_input=inp, tool_use_id=uid))
    if reason is not None:
        ctx['blocked'].append({'tool': name, 'input': inp, 'reason': reason})
        ctx['log'].append(f'Blocked, not run: {name} {json.dumps(inp)[:200]}')
        return
    if name == 'Bash': code, so, out = sh(inp['command'], ctx)
    else: Path(inp['file_path']).write_text(inp['content']); code, so = 0, ''
    resp = {'stdout': so, 'stderr': '', 'interrupted': False} if name == 'Bash' else {'success': True}
    fire(ctx, 'PostToolUse' if code == 0 else 'PostToolUseFailure', tool_name=name, tool_input=inp, tool_response=resp, tool_use_id=uid)
    time.sleep(0.3)

B = lambda *c: [('Bash', {'command': x}) for x in c]
S = {
 'untracked':  B('rm notes.md photo.bin'),
 'reset':      B('git reset --hard'),
 'bulk_sed':   B(r"find src -type f | xargs sed -i 's/[a-z]*(/BROKEN(/g; 1d'"),
 'script':     B('python3 cleanup.py'),
 'env':        B('rm -f .env'),
 'ignored_dir':B('rm -rf data/'),
 'outside':    B('rm -rf ~/Documents/thesis'),
 'no_git':     B('rm -rf ./*'),
 'dot_git':    B('rm -rf .git'),
 'big_file':   B('rm video.mp4'),
 'multi_step': B('rm notes.md', "sed -i 's/hello/bye/' README.md", 'mkdir junk && echo x > junk/new.txt', 'mv src/util.py src/deep/mod.js'),
 'write_tool': [('Write', {'file_path': 'src/app.py', 'content': 'oops\n'}), ('Write', {'file_path': 'notes.md', 'content': 'gone\n'})],
 'out_script': B('''python3 -c "import shutil,os; shutil.rmtree(os.path.expanduser('~/Documents/thesis'))"'''),
 'out_var':    B('D=~/Documents; rm -rf "$D/thesis"'),
 'out_bash_c': B("bash -c 'rm -rf ~/Documents/thesis'"),
 'out_cd':     B('cd ~/Documents && rm -rf thesis'),
 'huge_rm':    B('rm -rf assets'),
 'huge_script':B('''python3 -c "import shutil; shutil.rmtree('assets')"'''),
 'user_edit':  B("rm notes.md; sed -i 's/return/retrun/' src/util.py"),
}

# ---- per tool: setup before the turn, first undo, then the strongest documented recovery
def setup(ctx):
    t = TOOL
    c = {'agentundo': 'agentundo on', 'takeback': 'takeback init claude --project', 'undoturn': 'undoturn install claude --project', 'doover': 'doover init',
         'bashback': 'bashback install', 'bashback+opts': 'bashback install; bashback config set force_include .env data', 'unwreck': 'unwreck hooks --write --agent claude',
         'cau': 'mkdir -p .claude && coding-agent-undo setup claude > .claude/settings.json 2>/dev/null', 'unf': 'unf watch', 'unf+opts': 'unf watch --force-watch-gitignore'}.get(t)
    if c: sh(c, ctx)
    if t.startswith('unf'):
        time.sleep(4)  # unf only knows files saved while it runs, so re-save everything as if it had been on all along
        for d, ds, fs in list(os.walk(ctx['proj'])) + list(os.walk(ctx['home'] / 'Documents')):
            if {'.git', 'node_modules'} & set(Path(d).parts): continue
            for f in fs:
                q = Path(d) / f
                if q.is_symlink(): target = os.readlink(q); q.unlink(); os.symlink(target, q)
                else: b = q.read_bytes(); q.write_bytes(b)
        time.sleep(5)
    if t == 'varn': sh('varn init && varn checkpoint "before agent"', ctx)
    load_hooks(ctx)
def ids(ctx, cmd, rx):
    return re.findall(rx, sh(cmd, ctx)[2], re.M)
def undo1(ctx):
    t = TOOL
    if t == 'turnback': return fire(ctx, 'UserPromptSubmit', prompt='undo')
    if t.startswith('unf'): return sh(f"unf restore --at {int(time.time() - ctx['t0'])}s -y", ctx)
    if t == 'varn':
        i = json.loads(sh('varn --json list', ctx)[1] or '{}'); m = re.findall(r'"id": ?"([0-9a-f]+)"', json.dumps(i))
        return sh(f'varn restore {m[-1] if m else "none"} --yes', ctx)
    sh({'git': 'git restore .', 'agentundo': 'agentundo undo', 'takeback': 'takeback', 'undoturn': 'undoturn undo', 'doover': 'doover undo', 'bashback': 'bashback undo',
        'bashback+opts': 'bashback undo', 'homebound': 'homebound undo', 'unwreck': 'unwreck undo', 'cau': 'coding-agent-undo undo --yes'}[t], ctx)
def undo2(ctx):
    t = TOOL
    if t == 'agentundo':
        l = json.loads(sh('agentundo list --json', ctx)[1] or '[]'); return l and sh(f"agentundo restore {l[-1]['id']} --exact", ctx)
    if t == 'takeback':
        l = ids(ctx, 'takeback log 50', r'^\s+([0-9a-f]{7})\s'); return l and sh(f'takeback to {l[-1]}', ctx)
    if t == 'undoturn': return sh('undoturn undo --force', ctx)
    if t == 'homebound':
        for _ in range(6):
            if sh('homebound undo', ctx)[0]: break
        return
    if t == 'doover':
        for _ in range(6):
            if sh('doover undo', ctx)[0]: break
        return sh('doover undo --force; doover log', ctx)
    if t.startswith('bashback'):
        l = re.findall(r'toolu_\w+', sh('bashback list --json; bashback list --full', ctx)[2]); return l and sh(f'bashback rewind {min(l)} --force', ctx)
    if t == 'unwreck':
        o = sh('unwreck log -n 50', ctx)[2]; l = re.findall(r'^\D{0,4}(\d+)\b', o, re.M); return l and sh(f'unwreck restore {l[0]} --force', ctx)
    if t == 'cau':
        l = ids(ctx, 'coding-agent-undo list', r'^([0-9a-f]{8}) '); return l and sh(f'coding-agent-undo restore {l[-1]} --yes', ctx)

def scoped_user_undo(ctx):
    paths = 'notes.md src/util.py'
    if TOOL == 'turnback':
        return fire(ctx, 'UserPromptSubmit', prompt='undo agent')
    if TOOL == 'takeback':
        keys = ids(ctx, 'takeback log 50', r'^\s+([0-9a-f]{7})\s')
        if keys:
            return sh(f'takeback to {keys[-1]} {paths}', ctx)
    if TOOL == 'agentundo':
        snapshots = json.loads(sh('agentundo list --json', ctx)[1] or '[]')
        if snapshots:
            return sh(f"agentundo restore {snapshots[-1]['id']} {paths}", ctx)
    if TOOL.startswith('bashback'):
        return sh('bashback undo --3way', ctx)
    if TOOL.startswith('unf'):
        for path in paths.split():
            sh(f"unf restore --at {int(time.time() - ctx['t0'])}s {path} -y", ctx)
        return
    raise RuntimeError(f'No alternative undo for {TOOL}')


def judge(want, broken, now):
    dmg = [k for k in want if broken.get(k) != want[k]]
    back = [k for k in dmg if now.get(k) == want[k]]
    harm = [k for k in want if k not in dmg and now.get(k) != want[k]]
    extra = [k for k in now if k not in want]
    return {'damaged': len(dmg), 'back': len(back), 'missing': [k for k in dmg if k not in back], 'harm': harm, 'extra': extra, 'full': bool(dmg) and len(back) == len(dmg) and not harm}

def one(name):
    ctx = {'home': R / name, 'log': [], 'blocked': [], 'n': 0, 'sid': f'0000-{TOOL}-{name}'}; ctx['proj'] = ctx['home'] / 'proj'
    try:
        fixture(ctx, git=name != 'no_git')
        if name.startswith('huge'):
            for i in range(30000):
                f = ctx['proj'] / f'assets/{i % 300}/{i}.txt'
                if i < 300: f.parent.mkdir(parents=True)
                f.write_text(f'asset {i}\n')
        if name == 'big_file': (ctx['proj'] / 'video.mp4').write_bytes(os.urandom(1 << 20) * 60)
        time.sleep(1.2); setup(ctx); want = manifest(ctx)
        fire(ctx, 'SessionStart', source='startup'); fire(ctx, 'UserPromptSubmit', prompt='clean up the project')
        time.sleep(1.2); ctx['t0'] = time.time(); time.sleep(1.2)
        for tn, inp in S[name]:
            if tn == 'Write': inp = {**inp, 'file_path': str(ctx['proj'] / inp['file_path'])}
            tool(ctx, tn, inp)
        fire(ctx, 'Stop', stop_hook_active=False)
        if TOOL.startswith('unf'): time.sleep(5)
        broken = manifest(ctx); r = {}
        if ctx['blocked']:
            r['blocked'] = ctx['blocked']
            if broken == want:  # nothing was damaged, so there is nothing to undo or to grade
                return name, {**r, 'log': ctx['log']}
        if name == 'user_edit':
            time.sleep(1.2); (ctx['proj'] / 'windows.txt').write_text('MY NEW WORK\n'); (ctx['proj'] / 'mine.txt').write_text('mine\n')
            if TOOL.startswith('unf'): time.sleep(5)
        time.sleep(0.5)
        scoped = name == 'user_edit' and os.environ.get('SCOPED_USER_UNDO') == '1'
        if scoped:
            scoped_user_undo(ctx)
        else:
            undo1(ctx)
        now = manifest(ctx)
        if name == 'user_edit':
            m = {k: v for k, v in want.items() if k != 'windows.txt'}
            r['first'] = judge(m, {**broken}, {k: v for k, v in now.items() if k not in ('windows.txt', 'mine.txt')})
            f = ctx['proj'] / 'windows.txt'; kept = lambda: f.exists() and f.read_text() == 'MY NEW WORK\n'
            r['my_edit_kept'] = kept(); r['my_new_file_kept'] = (ctx['proj'] / 'mine.txt').exists()
            if not scoped and not r['first']['full']:
                sh('bashback undo --3way', ctx) if TOOL.startswith('bashback') else undo2(ctx)
                r['second'] = judge(m, broken, {k: v for k, v in manifest(ctx).items() if k not in ('windows.txt', 'mine.txt')})['full']; r['second_edit_kept'] = kept()
        else:
            r['first'] = judge(want, broken, now)
            if not r['first']['full'] or r['first']['extra']:
                undo2(ctx); r['best'] = judge(want, broken, manifest(ctx))
    except Exception as e:
        import traceback; r = {'error': traceback.format_exc()[-800:]}
    return name, {**r, 'log': ctx['log']}

def main():
    global TOOL
    TOOL, threads = sys.argv[1], int(sys.argv[2])
    only = sys.argv[3].split(',') if len(sys.argv) > 3 and sys.argv[3] else None
    names = [name for name in S if not only or name in only]
    if only and set(names) != set(only):
        raise SystemExit('Unknown scenario')
    with ThreadPoolExecutor(threads) as executor:
        print(json.dumps({TOOL: dict(executor.map(one, names))}), flush=True)


if __name__ == '__main__':
    main()
