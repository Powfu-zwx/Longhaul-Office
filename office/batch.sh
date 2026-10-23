#!/bin/bash
cd "$(dirname "$0")"; [ -f ../env.sh ] && source ../env.sh
for n in $(seq $2 $3); do python3 run_office_task.py $1 --run $n >> ../logs/office_$1.log 2>&1; done
