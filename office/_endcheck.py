import json,sys,glob,csv
rows={(x['task'],x['run']):x for x in csv.DictReader(open('results/office_summary.csv'))}
def endreason(f):
    last=None
    for line in open(f):
        try: e=json.loads(line)
        except: continue
        if e.get('type')=='step_finish': last=(e.get('part') or {}).get('reason')
        elif e.get('type') in ('tool_use','text'): last='mid:'+e['type']
    return last
for t in sys.argv[1:]:
    for f in sorted(glob.glob(f'runs/{t}/*/events.jsonl'),key=lambda s:int(s.split('/')[2])):
        r=f.split('/')[2]; x=rows.get((t,r))
        if not x: continue
        print(t[:12],r,x['audit'],'res',x['resolved'],'steps',x['steps'],'end',endreason(f))
