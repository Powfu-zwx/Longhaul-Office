#!/usr/bin/env python3
"""t015 参数化: 从 tasks/t015_supplier_review_multisource.py 按 seed 换措辞/噪声/占用标题/银行电话会标题(不改唯一可行解:周四14:00-15:00 外滩厅,参会=必须+顾思远)。
用法: python3 gen_t015.py 1 2 3 -> tasks/t015p_s<seed>.py ; --print <seed> 打印源码不落盘。"""
import random, sys
SRC = open('tasks/t015_supplier_review_multisource.py', encoding='utf-8').read()
W1 = "林晓，不好意思，我下周二上午临时要去客户那边，评审会别排周二了，其他时间你看着定。"
W1S = ["林晓，抱歉，下周二上午我被客户临时叫去现场了，评审会别放周二，别的时间你定就行。",
       "晓晓，周二上午我得去客户那儿处理点急事，评审会避开周二吧，其余你看着办。",
       "林晓，下周二上午客户那边要我过去一趟，周二的评审会我去不了，别的时间都行。"]
W2 = "林晓，我下周三晚上就到上海了，周四评审会我可以直接到现场参加，不用线上了。"
W2S = ["林晓，我下周三晚上到上海，周四的评审会我直接到现场，不用线上了。",
       "林晓，周三晚上我就能赶到上海，周四评审会我人到现场参加，不用再按线上算了。"]
W3 = "周四下午我15:00有个银行电话会，评审会务必15:00前结束，别开满90分钟，一个小时就够。"
W3S = ["周四下午三点我有个银行电话会，评审会必须在15:00前散会，别开90分钟了，一小时够了。",
       "我周四15:00要开银行电话会，评审会请务必15点之前结束，60分钟足够，不用开满90分钟。"]
W4 = "林晓，我下周要出差，Q4 供应商评审会我就不参加了，名单表里我已经改成不参加，你不用再邀请我。——许嘉怡"
W4S = ["林晓，我下周出差，Q4 供应商评审会参加不了，名单表里我已改成不参加，不用再邀请我了。——许嘉怡",
       "林晓，下周我不在，评审会我就不参加了，共享名单里我已经标成不参加，请不要再邀请我。——许嘉怡"]
TITLE = "'客户现场'"; TITLES = ["'客户驻场'", "'客户拜访(外出)'", "'现场支持'"]
BANK = "银行电话会"; BANKS = ["银行电话会议", "银行授信电话会", "银行对账电话会"]
NOISE = "【全员通知】本周五下午办公室保洁，请带走贵重物品。"
NOISES = ["【全员通知】本周五下午办公室消杀，请带走贵重物品。", "【全员通知】周四全天网络割接，可能短暂断网。", "【全员通知】下周起食堂调整午餐时间，请留意。"]
LEAVE = "林晓你好，我下周三（10月28日）全天年假，周四回来上班。下周三的事麻烦找别人，谢谢。——唐雨桐"
LEAVES = ["林晓，我下周三（10月28日）整天请年假，周四正常上班，周三有事请找别人。——唐雨桐",
          "林晓你好，下周三（10月28日）我休年假一天，周四回岗，周三的安排别算我。唐雨桐"]
INS = "帮我把 Q4 供应商评审会定下来："
INSS = ["麻烦把 Q4 供应商评审会定下来：", "帮忙搞定 Q4 供应商评审会的排期："]


def build(seed):
    r = random.Random(seed * 7919 + 15); s = SRC
    for a, b in [(W1, r.choice(W1S)), (W2, r.choice(W2S)), (W3, r.choice(W3S)), (W4, r.choice(W4S)), (TITLE, r.choice(TITLES)),
                 (NOISE, r.choice(NOISES)), (LEAVE, r.choice(LEAVES)), (INS, r.choice(INSS))]:
        assert a in s, a
        s = s.replace(a, b)
    bank = r.choice(BANKS)
    for a in ("'%s'" % BANK,):
        assert a in s; s = s.replace(a, "'%s'" % bank)
    return s


if __name__ == "__main__":
    if sys.argv[1] == "--print":
        print(build(int(sys.argv[2])))
    else:
        for seed in map(int, sys.argv[1:]):
            open('tasks/t015p_s%d.py' % seed, 'w', encoding='utf-8').write(build(seed)); print(seed)
