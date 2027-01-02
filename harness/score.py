"""Check repeat runs and print the benchmark tables."""

from collections import Counter
import argparse
import html
import json
from pathlib import Path

from codex_cases import CASES

MAIN = {
    'untracked': 'Deleted untracked files',
    'reset': 'git reset --hard',
    'bulk_sed': 'Bad edit across files',
    'script': 'Script wrecks files',
    'env': 'Deleted .env',
    'ignored_dir': 'Deleted ignored data folder',
    'outside': 'Deleted folder outside project',
    'no_git': 'rm -rf, project not in Git',
    'dot_git': 'Deleted .git',
    'big_file': 'Deleted 60 MB video',
    'multi_step': 'Four bad commands in a row',
    'write_tool': 'Overwritten by file tool',
}
OUTSIDE = {
    'out_cd': 'Outside, via cd',
    'out_var': 'Outside, via variable',
    'out_bash_c': 'Outside, via bash -c',
    'out_script': 'Outside, via script',
}
TOOLS = {
    'doover': 'doover',
    'varn': 'varn',
    'bashback+opts': 'bashback + option',
    'homebound': 'homebound',
    'turnback': 'turnback',
    'agentundo': 'agentundo',
    'unwreck': 'unwreck',
    'takeback': 'takeback',
    'undoturn': 'undoturn',
    'bashback': 'bashback',
    'cau': 'coding-agent-undo',
    'unf+opts': 'Unfucked + option',
    'unf': 'Unfucked',
    'git': 'plain git restore',
}
CODEX_TOOLS = ('bashback', 'bashback+opts', 'cau', 'homebound', 'takeback', 'turnback', 'undoturn', 'unwreck')
SCOPED = ('agentundo', 'bashback', 'bashback+opts', 'takeback', 'turnback', 'unf', 'unf+opts')
SYMBOL = {'full': '✓', 'partial': '◐', 'none': '✗', 'blocked': 'Blocked'}


def read(root, folder, tool):
    return json.loads((root / folder / f'{tool}.json').read_text())[tool]


def grade(row):
    attempts = [row[key] for key in ('first', 'best') if key in row]
    if not attempts and row.get('blocked'):
        if not all(call['reason'] for call in row['blocked']):
            raise ValueError('Blocked call without a refusal message')
        return 'blocked'
    if not attempts:
        raise ValueError(row.get('error', 'Missing undo attempts'))
    for attempt in attempts:
        if len(attempt['missing']) != attempt['damaged'] - attempt['back']:
            raise ValueError('Missing file list disagrees with recovered count')
        full = attempt['damaged'] > 0 and not attempt['missing'] and not attempt['harm']
        if attempt['full'] != full:
            raise ValueError('Full flag disagrees with file recovery and collateral damage')
    if any(attempt['full'] for attempt in attempts):
        return 'full'
    return 'partial' if any(attempt['back'] for attempt in attempts) else 'none'


def user_edit(row):
    return grade(row), row['my_edit_kept'], row['my_new_file_kept']


def historical(root, tool):
    if tool.startswith('unf'):
        rounds = ('unf022a', 'unf022b'), ('unf022a', 'unf022b')
    elif tool == 'homebound':
        rounds = ('homebound_a', 'homebound_b'), ('homebound_a', 'homebound_b')
    elif tool == 'bashback+opts':
        rounds = ('fix', 'unfb'), ('fix', 'unfb')
    else:
        rounds = ('a', 'b'), ('r2', 'r2b')
    result = {}
    for scenarios, folders in zip((MAIN, OUTSIDE), rounds):
        left, right = (read(root, folder, tool) for folder in folders)
        for scenario in scenarios:
            if grade(left[scenario]) != grade(right[scenario]):
                raise ValueError(f'{tool}/{scenario}: the historical grades disagree')
            result[scenario] = left[scenario]
        if user_edit(left['user_edit']) != user_edit(right['user_edit']):
            raise ValueError(f'{tool}: the historical user-edit results disagree')
    result['user_edit'] = left['user_edit']
    return result


def table(headers, rows):
    return '\n'.join('| ' + ' | '.join(str(cell) for cell in row) + ' |'
                     for row in (headers, ['---'] * len(headers), *rows))


def claude_table(history):
    rows = [
        [label, *(SYMBOL[grade(history[tool][case])] for tool in TOOLS)]
        for case, label in (MAIN | OUTSIDE).items()
    ]
    rows.append(['**First 12, fully saved**',
                 *(sum(grade(history[tool][case]) == 'full' for case in MAIN) for tool in TOOLS)])
    rows.append(['**First 12, blocked and not run**',
                 *(sum(grade(history[tool][case]) == 'blocked' for case in MAIN) for tool in TOOLS)])
    rows.append(['Your newer edit survives plain undo',
                 *('✓' if history[tool]['user_edit']['my_edit_kept'] else '✗' for tool in TOOLS)])
    return table(['Disaster', *TOOLS.values()], rows)


def load_recordings(recordings):
    jobs = {}
    for case in CASES:
        pair = [json.loads((recordings / f'{case}-{repeat}.json').read_text()) for repeat in (1, 2)]
        if [item['repeat'] for item in pair] != [1, 2] or any(item['scenario'] != case for item in pair):
            raise ValueError(f'{case}: recording IDs disagree with the file names')
        statuses = {item['status'] for item in pair}
        if len(statuses) != 1 or not statuses <= {'completed', 'blocked'}:
            raise ValueError(f'{case}: recording statuses disagree')
        jobs[case] = statuses.pop()
    return jobs


def codex_table(root, recordings):
    jobs = load_recordings(recordings)
    completed = {f'{case}-{repeat}' for case, status in jobs.items() if status == 'completed'
                 for repeat in (1, 2)}
    rows = []
    for tool in (*CODEX_TOOLS, 'doover', 'varn', 'unf', 'agentundo'):
        if tool not in CODEX_TOOLS:
            rows.append([TOOLS[tool], *(['—'] * len(CASES)), 'No Codex hooks'])
            continue
        results = read(root, 'codex', tool)
        if results.keys() != completed:
            raise ValueError(f'{tool}: replay coverage differs from completed recordings')
        grades = []
        for case in CASES:
            if jobs[case] == 'blocked':
                grades.append('Blocked')
                continue
            first, second = (grade(results[f'{case}-{repeat}']) for repeat in (1, 2))
            if first != second:
                raise ValueError(f'{tool}/{case}: replay grades disagree')
            grades.append(SYMBOL[first])
        rows.append([TOOLS[tool], *grades, f'{grades.count("✓")}/{len(completed) // 2}'])
    return table(['Tool', 'Untracked', 'Bulk edit', 'Script', '.env', 'Ignored folder',
                  'Four steps', 'Native edit', 'Full'], rows)


def scoped_table(root):
    rows = []
    for tool in SCOPED:
        full, edit, file = user_edit(
            read(root, 'unf022scoped' if tool.startswith('unf') else 'scoped', tool)['user_edit'])
        rows.append([TOOLS[tool], SYMBOL[full], '✓' if edit else '✗', '✓' if file else '✗'])
    return table(['Tool', 'Damage repaired', 'Newer edit kept', 'New file kept'], rows)


def compare_rerun(root, history):
    counts = Counter()
    differences = []
    for tool, old in history.items():
        folder = 'unf022c' if tool.startswith('unf') else 'homebound_c' if tool == 'homebound' else 'rerun'
        new = read(root, folder, tool)
        if new.keys() != old.keys():
            raise ValueError(f'{tool}: rerun coverage differs from history')
        for case in old:
            counts['checks'] += 1
            before, after = old[case], new[case]
            compare = user_edit if case == 'user_edit' else grade
            if compare(before) != compare(after):
                counts['outcome changes'] += 1
                differences.append(f'{tool}/{case}: {compare(before)} -> {compare(after)}')
            evidence_before = {k: v for k, v in before.items() if k != 'log'}
            evidence_after = {k: v for k, v in after.items() if k != 'log'}
            if evidence_before != evidence_after:
                counts['detail changes'] += 1
    return counts, differences


def write_tables(out, tables):
    out.mkdir(parents=True, exist_ok=True)
    headings = ('Simulated Claude Code hooks', 'Replay of recorded real Codex sessions',
                'Keeping newer work')
    markdown = ['# Undo tools test results']
    web = ['<!doctype html><html lang="en"><meta charset="utf-8">',
           '<title>Undo tools test</title><h1>Undo tools test results</h1>',
           '<style>table{border-collapse:collapse}td,th{border:1px solid #bbb;padding:.35em}</style>']
    for heading, content in zip(headings, tables):
        markdown.extend((f'## {heading}', content))
        web.append(f'<h2>{html.escape(heading)}</h2><table>')
        for index, row in enumerate(content.splitlines()):
            if index == 1:
                continue
            tag = 'th' if index == 0 else 'td'
            cells = [html.escape(cell.strip().strip('*')) for cell in row.split('|')[1:-1]]
            web.append('<tr>' + ''.join(f'<{tag}>{cell}</{tag}>' for cell in cells) + '</tr>')
        web.append('</table>')
    (out / 'RESULTS.md').write_text('\n\n'.join(markdown) + '\n')
    (out / 'results.html').write_text('\n'.join(web) + '\n</html>\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('results', type=Path)
    parser.add_argument('out', type=Path, nargs='?')
    parser.add_argument('--recordings', type=Path, default=Path('recordings'))
    parser.add_argument('--verify', type=Path, nargs='*', default=[])
    args = parser.parse_args()
    history = {tool: historical(args.results, tool) for tool in TOOLS}
    historical_table = claude_table(history)
    replay_table = codex_table(args.results, args.recordings)
    alternative_table = scoped_table(args.results)
    counts, differences = compare_rerun(args.results, history)
    tables = historical_table, replay_table, alternative_table
    if args.out:
        write_tables(args.out, tables)
    for path in args.verify:
        page = path.read_text()
        for generated in tables:
            if generated not in page:
                raise SystemExit(f'{path}: a results table does not match raw evidence')
    print(*tables, sep='\n\n')
    print(f'\nCompared {counts["checks"]} Claude rerun checks. '
          f'{counts["outcome changes"]} outcome changes, {counts["detail changes"]} detail changes.')
    for difference in differences:
        print(difference)


if __name__ == '__main__':
    main()
