cd "$(dirname "$0")"
awk -F, '$1~/^t02[78]_att/ {tot[$1]++; if($4=="ok" && $7>=15){n[$1]++; s[$1]+=$3}} END{for(k in tot) printf "%s valid=%d pass=%d (rows %d)\n",k,n[k],s[k],tot[k]}' results/office_summary.csv | sort
ps -eo args | grep -c "[r]un_office_lane.py t02[78]_att"
