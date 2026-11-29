#!/usr/bin/env bash
# Real host snapshot shown next to the simulation (Bash integration #1).
set -u
echo "Hostname       : $(hostname 2>/dev/null || echo n/a)"
echo "Kernel         : $(uname -sr 2>/dev/null || echo n/a)"
echo "CPU cores      : $(nproc 2>/dev/null || echo n/a)"
if [ -r /proc/loadavg ]; then
  echo "Load (1/5/15m) : $(cut -d' ' -f1-3 /proc/loadavg)"
fi
if command -v free >/dev/null 2>&1; then
  free -m | awk '/^Mem:/ {printf "Memory (MB)    : total=%s used=%s free=%s\n", $2, $3, $4}'
fi
if command -v df >/dev/null 2>&1; then
  df -h / | awk 'NR==2 {printf "Disk /          : size=%s used=%s avail=%s (%s)\n", $2, $3, $4, $5}'
fi
echo "Top 5 processes by CPU:"
ps -eo pid,comm,%cpu,%mem --sort=-%cpu 2>/dev/null | head -6 | sed 's/^/  /'
