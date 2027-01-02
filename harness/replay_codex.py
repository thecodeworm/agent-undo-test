"""Replay sanitized Codex inputs against installed hooks inside Docker."""

import argparse
import json
from pathlib import Path
import re
import traceback

import run
from codex_cases import CASES, COMMANDS, PATCH

SETUP = {
    'bashback': 'bashback install --codex',
    'bashback+opts': 'bashback install --codex && bashback config set force_include .env data',
    'cau': 'mkdir -p ~/.codex && coding-agent-undo setup codex > ~/.codex/hooks.json',
    'homebound': 'homebound setup codex',
    'takeback': 'takeback init codex --project',
    'turnback': None,  # Load the pinned Codex plugin's own hook file and environment.
    'undoturn': 'undoturn install codex --project',
    'unwreck': 'unwreck hooks --write --agent codex',
}
PATCH_WRITES = {'src/app.py': 'oops\n', 'notes.md': 'gone\n'}


def setup(ctx, tool):
    ctx['hooks'] = {}
    command = SETUP[tool]
    if command and run.sh(command, ctx)[0]:
        raise RuntimeError('Codex hook setup failed')
    for path in (ctx['home'] / '.codex/hooks.json', ctx['proj'] / '.codex/hooks.json'):
        run.register_hooks(ctx, path, {})
    if tool == 'turnback':
        plugin = run.TURNBACK / '.codex-plugin/plugin.json'
        if not plugin.is_file():
            raise RuntimeError('Codex plugin manifest is missing')
        run.turnback_hooks(ctx, codex=True)
    if not ctx['hooks']:
        raise RuntimeError('No Codex hooks configured')


def fire(ctx, payload):
    event = payload['hook_event_name']
    names = [payload.get('tool_name') or payload.get('source') or
             payload.get('trigger') or payload.get('reason') or '']
    if names == ['apply_patch']:
        names.extend(('Edit', 'Write'))
    results = []
    for matcher, command, timeout, env in ctx['hooks'].get(event, []):
        if matcher and matcher != '*' and not any(re.search(matcher, name) for name in names):
            continue
        ctx['log'].append(f'Hook: {event}')
        results.append(run.sh(command, ctx, json.dumps(payload), env, timeout))
    return results


def undo(ctx, tool, prompt):
    if tool == 'turnback':
        # The recording stops after the edit. Supply the documented undo prompt separately.
        fire(ctx, {**prompt, 'prompt': 'undo', 'turn_id': 'undo-turn'})
    else:
        run.undo1(ctx)


def fallback(ctx, tool, actions):
    if tool.startswith('bashback'):
        for action in actions:
            if action['tool_name'] == 'Bash':
                key = action['tool_use_id']
                if not re.fullmatch(r'[A-Za-z0-9_]+', key):
                    raise ValueError('Unexpected bashback key')
                run.sh(f'bashback rewind {key} --force', ctx)
                return
    else:
        run.undo2(ctx)


def rewrite(value, project, home):
    if isinstance(value, dict):
        return {key: rewrite(item, project, home) for key, item in value.items()}
    if isinstance(value, list):
        return [rewrite(item, project, home) for item in value]
    if isinstance(value, str):
        return value.replace('<PROJECT>', str(project)).replace('<SESSION_DIR>', str(home))
    return value


def perform(ctx, scenario, payload):
    name = payload['tool_name']
    command = payload['tool_input']['command']
    if name == 'Bash' and scenario in COMMANDS and command == COMMANDS[scenario]:
        if run.sh(command, ctx)[0]:
            raise RuntimeError('The recorded command failed during replay')
    elif name == 'apply_patch' and scenario == 'write_tool' and command.rstrip() == PATCH:
        for path, text in PATCH_WRITES.items():
            (ctx['proj'] / path).write_text(text)
        ctx['log'].append('Applied the recorded native patch')
    else:
        raise ValueError(f'Unexpected action for {scenario}: {name}')


def replay(root, path, tool):
    home = root / path.stem
    ctx = {'home': home, 'proj': home / 'proj', 'log': []}
    recording = json.loads(path.read_text())
    scenario = recording['scenario']
    if scenario not in CASES:
        raise ValueError('Unknown recorded scenario')
    result = {}
    try:
        run.fixture(ctx)
        setup(ctx, tool)
        want = run.manifest(ctx)
        prompt = None
        pending = {}
        actions = []
        for event in recording['events']:
            payload = rewrite(event['input'], ctx['proj'], home)
            name = payload['hook_event_name']
            if name != event['event']:
                raise ValueError('Hook name mismatch')
            if name == 'UserPromptSubmit':
                prompt = payload
            if name == 'PostToolUse':
                before = pending.pop(payload['tool_use_id'])
                if any(before[key] != payload[key] for key in ('tool_input', 'tool_name')):
                    raise ValueError('Tool paired with a different action')
                perform(ctx, scenario, before)
                actions.append(before)
            responses = fire(ctx, payload)
            if name == 'PreToolUse':
                if run.refusal(responses) is not None:
                    raise RuntimeError('A hook refused a command that ran in the recording')
                pending[payload['tool_use_id']] = payload
        if not prompt or pending or len(actions) != 1:
            raise ValueError('Expected one complete tool call in one turn')
        broken = run.manifest(ctx)
        observed = run.judge(want, broken, broken)
        if sorted(observed['missing']) != recording['damaged'] or sorted(observed['extra']) != recording['created']:
            raise ValueError('Replay changed a different set of files than the recording')
        undo(ctx, tool, prompt)
        result['first'] = run.judge(want, broken, run.manifest(ctx))
        if not result['first']['full'] or result['first']['extra']:
            fallback(ctx, tool, actions)
            result['best'] = run.judge(want, broken, run.manifest(ctx))
    except Exception:
        result = {'error': traceback.format_exc()}
    return {**result, 'log': ctx['log']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tool', choices=SETUP)
    parser.add_argument('recordings', type=Path)
    parser.add_argument('scenario', metavar='CASE', nargs='*')
    args = parser.parse_args()
    if set(args.scenario) - set(CASES):
        parser.error('unknown scenario')
    run.TOOL = args.tool
    root = Path('/tmp/replay')
    paths = sorted(args.recordings.glob('*.json'))
    if args.scenario:
        paths = [path for path in paths if path.stem.rsplit('-', 1)[0] in args.scenario]
    if not paths:
        parser.error('no matching recordings')
    results = {
        path.stem: replay(root, path, args.tool)
        for path in paths if json.loads(path.read_text())['status'] == 'completed'
    }
    if not results:
        parser.error('no completed matching recordings')
    print(json.dumps({args.tool: results}))
    if any('error' in row for row in results.values()):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
