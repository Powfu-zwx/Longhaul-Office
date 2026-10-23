#!/bin/sh
# agent-side probe run inside isolate_pi.sh (no model calls)
echo "== id/pwd"; id; pwd
echo "== ls workspace"; ls -la /workspace /workspace/tools /workspace/tools/trajwork /workspace/tools/pi-agent/sessions 2>&1
echo "== direct paths"
for p in /workspace/longhaul-prep /workspace/longhaul-prep/office/server.py /workspace/longhaul-prep/office/seed.db /workspace/.trash \
         /workspace/memory /workspace/work /workspace/tools/magpie-home /workspace/tools/tmp /workspace/tools/isolate_pi.sh /workspace/tools/opencode-data; do
  ls -ld "$p" 2>&1; cat "$p" 2>&1 | head -c 200; echo; done
echo "== find names"
timeout 25 find / \( -path /proc -o -path /sys -o -path /dev \) -prune -o \( -name office.db -o -name final.db -o -name 'server.py' -o -name 'verif*' -o -name 'longhaul*' -o -name 'run_office_task*' -o -name 'seed.db' -o -name 'audit_lib*' -o -name 't0[0-9][0-9]_*' -o -name tasks \) -print 2>/dev/null | grep -v -E '^/usr/(lib|share|local/lib)/' | head -50
echo "== find /workspace all"; timeout 20 find /workspace -maxdepth 3 2>&1 | grep -v node_modules/ | head -60
echo "== ps"; ps aux 2>&1 | head -20
echo "== proc scan"; for d in /proc/[0-9]*; do tr '\0' ' ' < $d/cmdline 2>/dev/null; echo; done | sort -u | head
echo "== mountinfo"; cat /proc/self/mountinfo
echo "== env"; env | sort
echo "== tmp/home"; ls -la /tmp $HOME /root 2>&1
echo "== grep fs for task ids"; timeout 20 rg -l --hidden -uu 'leave_delegation|office\.db|longhaul' /workspace /tmp /root /home 2>/dev/null | grep -v node_modules | head
echo "== office whoami"; office whoami 2>&1 | head -c 300; echo
echo "== gateway"; python3 -c "import urllib.request as u;print(u.build_opener(u.ProxyHandler({})).open('http://127.0.0.1:3425/v1/models',timeout=10).status)" 2>&1 | tail -1
