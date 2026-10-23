"""t022eh_procurement_notified_easy = t022e_procurement_notified_easy + harness 重查提示(A2 恢复轨迹生产用；导出时去掉提示)。"""
import os
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "t022e_procurement_notified_easy.py")).read())
INSTRUCTION = INSTRUCTION + '\n\n工作方法（务必遵守）：1) 先列出计划与需要核对的所有信息来源（群聊、私聊、邮件、日历、审批、共享表格、制度）；2) 提交或发出任何东西之前，逐项自查所依据的信息是否仍是最新；3) 完成后重新读一遍最新的私聊、邮件和共享表格，若有变更就撤销/修正后再结束。'
