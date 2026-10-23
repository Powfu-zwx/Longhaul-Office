#!/usr/bin/env python3
"""seed -> tasks/t019p_s<seed>.py ; prints params json"""
import random,sys,json
T=open('tasks/_t019_template.txt').read()
def params(seed):
    r=random.Random(seed*7919)
    names=r.sample(["周宇","吴凡","郑好","李沐","赵晴","孙浩","钱多","何欣","马骏","朱琳","高远","罗兰"],3)
    S=r.choice([4800,5000,5200,5500,6000]); H=r.choice([9000,9800,10500]); M=r.choice([1000,1200,1500])
    return dict(A=names[0],B=names[1],C=names[2],S=S,H=H,M=M,TOT=2*S,CAP=H+M)
args=sys.argv[1:]
PRINT=args and args[0]=='--print'
if PRINT: args=args[1:]
for seed in map(int,args):
    p=params(seed)
    if PRINT: print(seed,json.dumps(p,ensure_ascii=False)); continue
    s=T.replace('@SEED@',str(seed))
    for k,v in p.items(): s=s.replace('@%s@'%k,str(v))
    open('tasks/t019p_s%d.py'%seed,'w').write(s); print(seed,json.dumps(p,ensure_ascii=False))
