# OSRM - Project Report

## 1. Problem
Operating systems must share CPU, memory, devices and storage among competing processes. This
project builds one application that simulates the main resource-management decisions, runs the
competing algorithms on identical datasets and reports the measurable trade-offs.

## 2. Modules and workflow
`main.py` -> loads one JSON dataset -> `validators` check it -> a module (scheduler, memory, deadlock,
disk) computes results -> `analysis` formats tables/CSV/charts -> `logger` records every action ->
`bashbridge` adds real host data and log analysis through Bash scripts.

## 3. Data structures
| Need | Structure |
|---|---|
| Process | frozen dataclass `(pid, arrival, burst, priority)` |
| Schedule | Gantt list of `(pid, start, end)`; metrics derived from it |
| Ready queue (RR) | `collections.deque` |
| Frames | ordered list (FIFO order / LRU recency order) |
| Banker state | `available[]`, `max[][]`, `allocation[][]`, derived `need[][]` |
| Disk | sorted lower/upper lists; head path list |

Implementation plan followed: validators -> scheduler -> memory -> deadlock -> disk -> reporting ->
analysis -> menu -> Bash scripts -> tests -> documentation.

## 4. Metrics
Waiting = turnaround - burst; turnaround = finish - arrival; response = first run - arrival;
CPU utilisation = busy time / makespan; throughput = processes / makespan; page-fault rate = faults / references;
disk cost = total cylinders moved.

## 5. Results (sample dataset, `outputs/analysis_report.txt`)

**CPU scheduling** (6 processes, RR quantum 3)

| Algorithm | Avg wait | Avg turnaround | Avg response |
|---|---|---|---|
| FCFS | 13.17 | 18.83 | 13.17 |
| SJF | 10.00 | 15.67 | 10.00 |
| SRTF | **8.50** | **14.17** | **5.67** |
| Priority | 12.67 | 18.33 | 12.67 |
| RR (q=3) | 17.83 | 23.50 | **5.67** |

Convoy workload (one 24-unit job ahead of three short jobs): FCFS wait 18.75, SJF 18.25, Priority 18.75,
RR 5.00, SRTF 3.25. Idle-gap workload: CPU utilisation 50% for all algorithms (makespan includes idle time).

**Page replacement** (20 references, 3 frames): FIFO 15 faults (75%), LRU 12 (60%), OPT 9 (45%).
Faults vs frames (FIFO/LRU/OPT): 1 frame 20/20/20; 2 frames 15/17/13; 4 frames 10/8/8; 6 frames 6/6/6.
Belady check on `1 2 3 4 1 2 5 1 2 3 4 5`: FIFO faults rise from 9 to 10 when frames go 3 -> 4.

**Contiguous allocation** (holes 100/500/200/300/600, requests 212/417/112/426/90): best-fit served all
requests; first-fit and worst-fit each failed on 426 even though 869 units were free (largest hole 300 / 276):
external fragmentation.

**Deadlock**: initial state safe, sequence `P1,P3,P4,P0,P2`. Request P1 [1,0,2] granted; P4 [3,3,0] denied (not
available); P0 [0,2,0] denied (would be unsafe). Detection dataset: P1-P4 deadlocked.

**Disk** (head 53, 200 cylinders, moving right): FCFS 640, SSTF **236**, SCAN 331, C-SCAN 382, LOOK 299, C-LOOK 322.

## 6. Technical observations
1. SRTF minimises average waiting and response but needs burst-time knowledge and can starve long jobs (the longest job, P3, finishes last under SJF, SRTF and RR).
2. RR gives the best response (tied with SRTF) but the worst average waiting on this workload because the long jobs are repeatedly interrupted; its value shows in the convoy case where it beats FCFS/SJF by about 3.7x.
3. FCFS suffers the convoy effect; SJF barely helps there because the long job arrives first and is non-preemptive.
4. LRU tracks OPT closely as frames grow; FIFO is worse and can behave anomalously (Belady).
5. Best-fit left the most small holes (largest hole 174) yet succeeded here; first/worst fit consumed the big holes and failed on the largest request. Results depend on request order, so this is evidence, not a universal rule.
6. Banker's algorithm refuses a request that is merely unsafe, trading utilisation for a guarantee against deadlock.
7. SSTF wins on movement but can starve far requests; LOOK/C-LOOK avoid SCAN/C-SCAN's travel to the disk edge, and C-variants give more uniform wait at extra movement.

## 7. Testing and reliability
39 automated tests (valid, invalid, boundary) all pass (`outputs/test_results.txt`). Invalid values are rejected with
specific messages and re-prompted (`outputs/invalid_input_trace.txt`); malformed files return exit code 2; Bash failures
raise `BashIntegrationError`; the menu catches unexpected errors and EOF. All activity (inputs, decisions, warnings, errors)
goes to `logs/activity.log` and is summarised by `scripts/log_summary.sh`.

## 8. Limitations and future work
No context-switch cost, I/O bursts, multilevel queues or paging with dirty bits; Priority has no ageing; disk model ignores
rotational latency. Possible extensions: CLOCK/second-chance, MLFQ, a combined "process lifecycle" simulation that couples
scheduler, memory and I/O, and a web dashboard.
