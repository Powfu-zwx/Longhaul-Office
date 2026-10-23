import json,sys,re
for f in sys.argv[1:]:
    out=[]
    for line in open(f):
        try: e=json.loads(line)
        except: continue
        p=e.get('part') or {}
        if p.get('tool')=='bash':
            c=p.get('state',{}).get('input',{}).get('command','')
            for m in re.finditer(r'office\s+([a-z_]+)([^\n|;&]*)',c):
                t=m.group(1); a=m.group(2)
                if t=='appr_submit': t+='('+('请假' if '请假' in a else 'x')+')'
                if t=='appr_act': t+='('+('A' if 'approve' in a else 'R' if 'reject' in a else '?')+')'
                if t=='im_read': t+='#'+(re.findall(r'\d+',a) or ['?'])[0]
                out.append(t)
    print(f.split('/')[-2], ' '.join(out))
