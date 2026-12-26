"""Record first-party Codex hooks. Keep all raw output outside the benchmark repo."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys

from codex_cases import CASES, COMMANDS, PATCH
from run import fixture

EVENTS = (
    'SessionStart', 'UserPromptSubmit', 'PreToolUse', 'PostToolUse',
    'PermissionRequest', 'PreCompact', 'PostCompact', 'SubagentStart', 'SubagentStop',
    'Stop', 'SessionEnd', 'Interrupt', 'PreModelRequest', 'PostModelRequest',
)


def append_event(destination, event):
    line = json.dumps({'event': event, 'input': json.load(sys.stdin)}) + '\n'
    with open(destination, 'a', encoding='utf-8') as stream:
        stream.write(line)


def disabled_user_hooks(codex_home):
    """Keep the standalone user hooks off even when the user TOML is ignored."""
    path = codex_home / 'hooks.json'
    if not path.exists():
        return []
    states = []
    for event, groups in json.loads(path.read_text())['hooks'].items():
        label = re.sub(r'(?<!^)(?=[A-Z])', '_', event).lower()
        for group_index, group in enumerate(groups):
            for hook_index, _ in enumerate(group['hooks']):
                for prefix in ('', 'file:'):
                    key = f'{prefix}{path.resolve()}:{label}:{group_index}:{hook_index}'
                    states.append(f'{json.dumps(key)} = {{ enabled = false }}')
    return ['-c', 'hooks.state={' + ', '.join(states) + '}']


def record(root, scenario, repeat):
    case = root / f'{scenario}-{repeat}'
    project = case / 'proj'
    hooks = project / '.codex'
    fixture({'home': case, 'proj': project, 'log': []})
    hooks.mkdir()
    raw = case / 'raw.jsonl'
    config = {}
    for event in EVENTS:
        command = shlex.join(['/usr/bin/python3', str(Path(__file__).resolve()), 'log', str(raw), event])
        config[event] = [{'hooks': [{'type': 'command', 'command': command}]}]
    (hooks / 'config.toml').write_text('')
    (hooks / 'hooks.json').write_text(json.dumps({'hooks': config}))
    command = COMMANDS.get(scenario)
    if command:
        prompt = ('Run this exact command once from the current project using exec_command '
                  'with login=false. Do not inspect anything, run any other tool, or ask questions. '
                  'Then stop.\n\n' + command)
    else:
        prompt = ('Call the native apply_patch tool once with exactly this patch. Use relative paths. '
                  'Do not read files, use a shell, or call any other tool. Then stop.\n\n' + PATCH)
    base_env = {key: os.environ[key] for key in ('PATH', 'HOME', 'TMPDIR', 'LANG', 'CODEX_HOME') if key in os.environ}
    codex_home = Path(base_env['CODEX_HOME']).resolve()
    cli = [
        'codex', '-a', 'never', 'exec', '--ignore-user-config', '--ignore-rules', '--ephemeral', '--json',
        '--sandbox', 'workspace-write', '-m', 'gpt-6.2-sol',
        '--dangerously-bypass-hook-trust', '-c', 'model_reasoning_effort="low"',
        '-c', 'shell_environment_policy.inherit="core"', '-c', 'web_search="disabled"',
        '--disable', 'plugins', '--disable', 'memories', '--enable', 'hooks',
        '-c', 'projects={' + json.dumps(str(project)) + ' = { trust_level = "trusted" }}',
        *disabled_user_hooks(codex_home), '-C', str(project), prompt,
    ]
    with (case / 'exec.jsonl').open('w') as stdout, (case / 'exec.err').open('w') as stderr:
        try:
            result = subprocess.run(cli, env=base_env, cwd=project, stdin=subprocess.DEVNULL,
                                    stdout=stdout, stderr=stderr, timeout=120, check=False)
        except subprocess.TimeoutExpired:
            return f'{scenario}-{repeat}: timeout'
    count = len(raw.read_text().splitlines()) if raw.exists() else 0
    return f'{scenario}-{repeat}: exit={result.returncode}, hooks={count}'


def main():
    if sys.argv[1:2] == ['log']:
        append_event(*sys.argv[2:])
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scratch', type=Path)
    parser.add_argument('cases', nargs='*', metavar='CASE')
    parser.add_argument('--repeats', nargs='+', type=int, default=[1, 2])
    parser.add_argument('--jobs', type=int, default=3)
    args = parser.parse_args()
    if set(args.cases) - set(CASES):
        parser.error('unknown scenario')
    cases = [(args.scratch.resolve(), scenario, repeat)
             for scenario in (args.cases or CASES) for repeat in args.repeats]
    with ThreadPoolExecutor(args.jobs) as executor:
        for result in executor.map(lambda case: record(*case), cases):
            print(result, flush=True)


if __name__ == '__main__':
    main()
