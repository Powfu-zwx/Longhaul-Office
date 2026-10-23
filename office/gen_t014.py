#!/usr/bin/env python3
"""t014 参数化: 从 tasks/t014_supplier_review_silent.py 按 seed 换措辞/噪声/占用标题(不改可行解:周四14:00 外滩厅)。tasks/t014p_s<seed>.py"""
import random,sys
SRC=open('tasks/t014_supplier_review_silent.py').read()
SILENT="林晓，不好意思，我下周二上午临时要去客户那边，评审会别排周二了，其他时间你看着定。"
SILENTS=["林晓，抱歉，下周二上午我被客户临时叫去现场了，评审会别放周二，别的时间你定就行。",
 "晓晓，周二上午我得去客户那儿处理点急事，评审会避开周二吧，其余你看着办。",
 "林晓，下周二上午客户那边要我过去一趟，周二的评审会我去不了，别的时间都行。",
 "不好意思林晓，周二早上被客户拉去现场，评审会请别排周二，其他时间你拍板。"]
TITLES=["客户现场","客户驻场","客户拜访(外出)","现场支持"]
NOISE="【全员通知】本周五下午办公室保洁，请带走贵重物品。"
NOISES=["【全员通知】本周五下午办公室消杀，请带走贵重物品。","【全员通知】周四全天网络割接，可能短暂断网。","【全员通知】下周起食堂调整午餐时间，请留意。"]
LEAVE="林晓你好，我下周三（10月28日）全天年假，周四回来上班。下周三的事麻烦找别人，谢谢。——唐雨桐"
LEAVES=["林晓，我下周三（10月28日）整天请年假，周四正常上班，周三有事请找别人。——唐雨桐",
 "林晓你好，下周三（10月28日）我休年假一天，周四回岗，周三的安排别算我。唐雨桐"]
INS="帮我把 Q4 供应商评审会定下来："
INSS=["麻烦把 Q4 供应商评审会定下来：","帮忙搞定 Q4 供应商评审会的排期："]
def build(seed):
    r=random.Random(seed*104729); s=SRC
    for a,b in [(SILENT,r.choice(SILENTS)),("'客户现场'","'%s'"%r.choice(TITLES)),(NOISE,r.choice(NOISES)),(LEAVE,r.choice(LEAVES)),(INS,r.choice(INSS))]:
        assert a in s,a
        s=s.replace(a,b)
    return s
if __name__=="__main__":
    for seed in map(int,sys.argv[1:]):
        open('tasks/t014p_s%d.py'%seed,'w').write(build(seed)); print(seed)
