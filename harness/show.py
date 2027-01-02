import json, sys, glob
D = {}
for f in glob.glob(sys.argv[1] + '/*.json'):
    try: D.update(json.load(open(f)))
    except Exception as e: print('BAD', f, e)
def cell(r):
    if 'error' in r: return 'ERR'
    if 'first' not in r: return 'BLOCKED'
    if 'my_edit_kept' in r: return ('ok' if r['first']['full'] else 'NO') + '/' + ('kept' if r['my_edit_kept'] else 'WIPED') + (f" 2:{'ok' if r['second'] else 'NO'}/{'kept' if r['second_edit_kept'] else 'WIPED'}" if 'second' in r else '')
    a, b = r['first'], r.get('best')
    if a['full'] and not a['extra']: return 'FULL'
    if b and b['full'] and not b['extra']: return 'full2'
    if a['full'] or (b and b['full']): return 'full+junk'
    c = b if b and b['back'] >= a['back'] else a
    return f"{c['back']}/{c['damaged']}" + (f" x{len(c['extra'])}" if c['extra'] else '') + (f" H{len(c['harm'])}" if c['harm'] else '')
sc = list(next(iter(D.values())))
print('tool'.ljust(14), *[s[:11].ljust(11) for s in sc])
for t in sorted(D): print(t.ljust(14), *[cell(D[t][s]).ljust(11) for s in sc])
