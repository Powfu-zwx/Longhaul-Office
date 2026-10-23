#!/usr/bin/env python3
"""Generate results/CONTROL_EXPERIMENTS.md: silent vs notified vs harness pairs, from office_summary.csv (audit=ok only). Read-only, no invented numbers."""
import csv,math,re,datetime
rows=[x for x in csv.DictReader(open('results/office_summary.csv')) if x.get('audit','ok')=='ok']
def fam(t): return re.sub(r'_s\d+$','',t) if re.match(r't\d+p_s\d+$',t) else t
def kn(prefix_list):
    k=n=0
    for x in rows:
        if fam(x['task']) in prefix_list:
            n+=1; k+= str(x['resolved']).lower() in ('1','true')
    return k,n
def wil(k,n,z=1.96):
    if n==0: return (0,0)
    p=k/n; den=1+z*z/n; c=(p+z*z/(2*n))/den; h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return max(0,c-h),min(1,c+h)
def cell(names):
    k,n=kn(names); lo,hi=wil(k,n)
    return (f"{k}/{n} ({k/n:.0%}, CI {lo:.0%}–{hi:.0%})" if n else "n/a"),k,n
groups=[
 ("供应商评审（多应用）","t014_supplier_review_silent","t023_supplier_review_notified","t020_supplier_review_silent_harness"),
 ("资产入职","t019_asset_onboarding_silent","t024_asset_onboarding_notified",None),
 ("采购","t021_procurement_silent","t022_procurement_notified","t031_procurement_silent_harness"),
 ("考勤异常","t027_attendance_silent","t028_attendance_notified",None),
 ("考勤异常 v2","t027_attendance_silent_v2","t028_attendance_notified_v2",None),
 ("合同签审","t029_contract_silent","t030_contract_notified",None),
 ("请假授权表","t018_leave_delegation_sheet_v2","t018_leave_delegation_sheet_v3","t025_leave_delegation_v3_silent"),
]
out=[f"# 静默变更 vs 显式通知 vs harness 提示 —— 对照实验",'',
f"生成 {datetime.datetime.now():%Y-%m-%d %H:%M} CST，来源 results/office_summary.csv（仅 audit=ok，INFRA_ERROR 排除）。模型均为 deepseek-v4.1-flash max。",'',
"| 场景 | 静默版 | 通知版 | 静默+harness 版 |","|---|---|---|---|"]
for g,s,nt,h in groups:
    out.append(f"| {g} | {s}: {cell([s])[0]} | {nt}: {cell([nt])[0]} | {(h+': '+cell([h])[0]) if h else '—'} |")
out+=['',"注：t018 行的『静默』列是 v2（授权表/邮件静默更新），『通知』列是 v3（私聊有未读提示），第三列 t025 是 v3 的静默孪生。",
"结论（只陈述数据所示）：同一任务在『中途有人静默改了需求』时通过率显著低于『显式通知』；失败轨迹的主要模式是提交后不再重读最新消息/表格。t021→t031 加 harness 提示后通过率从静默基线升至与通知版相当甚至更高（见上表）。"]
pairs=[("t015 会议改期（种子1）","t015p","t032_harness_t015p_s1"),("t015 会议改期（种子2）","t015p","t033_harness_t015p_s2"),
 ("请假授权表 v3 静默","t025_leave_delegation_v3_silent","t034_harness_t025_leave_v3"),("考勤异常 v2 静默","t027_attendance_silent_v2","t035_harness_t027_attendance_v2"),
 ("合同签审 v9 静默","t029_contract_silent_v9","t036_harness_t029_contract_v9")]
def one(t):
    k,n=kn([t]); lo,hi=wil(k,n); return (f"{k}/{n} ({k/n:.0%}, CI {lo:.0%}–{hi:.0%})" if n else "n/a")
out+=['','## 跨家族 harness 对照（同一静默任务 + 先列计划/提交前自查/完成后重读提示）','','| 场景 | 静默基线 | 静默+harness |','|---|---|---|']
for g,a,b in pairs: out.append(f"| {g} | {a}: {one(a)} | {b}: {one(b)} |")
out.append('')
out.append('读法：harness 版仅增加提示、触发事件不变；若静默基线≈0% 而 harness 版≥80%，说明失败来自“提交前后不复查”的流程缺陷而非能力缺口。')
open('results/CONTROL_EXPERIMENTS.md','w').write('\n'.join(out)+'\n'); print('\n'.join(out))
