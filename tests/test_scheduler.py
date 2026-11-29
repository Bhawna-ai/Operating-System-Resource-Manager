import unittest
from osrm import scheduler as S
from osrm.validators import ValidationError

RAW = [{"pid": "P1", "arrival": 0, "burst": 5}, {"pid": "P2", "arrival": 1, "burst": 3},
       {"pid": "P3", "arrival": 2, "burst": 8}, {"pid": "P4", "arrival": 3, "burst": 6}]


class SchedulerTests(unittest.TestCase):
    def setUp(self):
        self.procs = S.make_processes(RAW)

    def test_fcfs_known_values(self):                      # valid input
        r = S.build_result("FCFS", self.procs, S.fcfs(self.procs))
        self.assertAlmostEqual(r["avg_waiting"], 5.75)
        self.assertEqual(r["makespan"], 22)

    def test_sjf_known_values(self):
        r = S.build_result("SJF", self.procs, S.sjf(self.procs))
        self.assertAlmostEqual(r["avg_waiting"], 5.25)

    def test_srtf_never_worse_than_sjf(self):
        sj = S.build_result("SJF", self.procs, S.sjf(self.procs))
        sr = S.build_result("SRTF", self.procs, S.srtf(self.procs))
        self.assertLessEqual(sr["avg_waiting"], sj["avg_waiting"])

    def test_round_robin_conserves_burst(self):
        for q in (1, 2, 3, 100):
            g = S.round_robin(self.procs, q)
            for p in self.procs:
                self.assertEqual(sum(e - s for pid, s, e in g if pid == p.pid), p.burst)

    def test_rr_huge_quantum_equals_fcfs(self):
        self.assertEqual(S.round_robin(self.procs, 1000), S.fcfs(self.procs))

    def test_boundary_single_process(self):
        p = S.make_processes([{"pid": "X", "arrival": 0, "burst": 1}])
        r = S.build_result("FCFS", p, S.fcfs(p))
        self.assertEqual((r["avg_waiting"], r["cpu_utilization"]), (0, 100.0))

    def test_boundary_idle_gap_at_start_and_middle(self):
        p = S.make_processes([{"pid": "A", "arrival": 5, "burst": 2}, {"pid": "B", "arrival": 20, "burst": 1}])
        for fn in (S.fcfs, S.sjf, S.srtf, S.priority):
            g = fn(p)
            self.assertEqual(g[0][0], "IDLE")
            self.assertEqual(g[-1][2], 21)
        self.assertEqual(S.round_robin(p, 2)[0][0], "IDLE")

    def test_invalid_inputs(self):
        bad = [[], "abc", [{"pid": "A", "arrival": 0, "burst": 0}],
               [{"pid": "A", "arrival": -1, "burst": 2}],
               [{"pid": "A", "arrival": 0, "burst": 2}, {"pid": "A", "arrival": 1, "burst": 2}],
               [{"pid": "", "arrival": 0, "burst": 2}],
               [{"pid": "A", "arrival": "x", "burst": 2}],
               [{"pid": "A", "arrival": 0, "burst": 2.5}]]
        for raw in bad:
            with self.subTest(raw=raw), self.assertRaises(ValidationError):
                S.make_processes(raw)

    def test_invalid_quantum(self):
        for q in (0, -3, "abc", None, 1.5):
            with self.subTest(q=q), self.assertRaises(ValidationError):
                S.round_robin(self.procs, q)


if __name__ == "__main__":
    unittest.main()
