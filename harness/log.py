import json,sys
d=json.load(open(sys.argv[1])); t=next(iter(d))
for s in sys.argv[2].split(','):
    r=d[t][s]
    f=lambda v:{k:(f'{len(x)}:{x[:12]}' if isinstance(x,list) else x) for k,x in v.items()} if isinstance(v,dict) else v
    print('=====',t,s,{k:f(v) for k,v in r.items() if k!='log'}); print('\n'.join(x[:200]+(' ... '+x[-600:] if len(x)>800 else x[200:]) for x in r['log'][-int(sys.argv[3]):]))
