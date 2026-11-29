#!/usr/bin/env bash
# Summarise logs/activity.log with grep/awk (Bash integration #2).
# usage: log_summary.sh <logfile>
set -u
LOG="${1:-}"
if [ -z "$LOG" ] || [ ! -s "$LOG" ]; then
  echo "No log entries found."; exit 0
fi
echo "Total entries : $(wc -l < "$LOG")"
echo "By level      :"
awk -F' \\| ' '{c[$2]++} END {for (k in c) printf "  %-8s %d\n", k, c[k]}' "$LOG" | sort
echo "By module     :"
awk -F' \\| ' '{c[$3]++} END {for (k in c) printf "  %-10s %d\n", k, c[k]}' "$LOG" | sort
echo "Errors/warnings: $(grep -cE '\| (ERROR|WARNING) \|' "$LOG")"
echo "Last 5 entries:"
tail -n 5 "$LOG" | sed 's/^/  /'
