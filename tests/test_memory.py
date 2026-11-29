import unittest
from osrm import memory as M
from osrm.validators import ValidationError

REFS = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1]
BELADY = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]


class MemoryTests(unittest.TestCase):
    def test_textbook_fault_counts(self):
        self.assertEqual(M.fifo(REFS, 3)["faults"], 15)
        self.assertEqual(M.lru(REFS, 3)["faults"], 12)
        self.assertEqual(M.optimal(REFS, 3)["faults"], 9)

    def test_belady_anomaly_detected(self):
        self.assertEqual(M.fifo(BELADY, 3)["faults"], 9)
        self.assertEqual(M.fifo(BELADY, 4)["faults"], 10)
        self.assertTrue(M.belady_anomaly(M.fault_curve(BELADY, 5)))

    def test_optimal_is_lower_bound(self):
        for n in range(1, 8):
            r = M.run_replacement(REFS, n)
            self.assertLessEqual(r["OPT"]["faults"], r["LRU"]["faults"])
            self.assertLessEqual(r["OPT"]["faults"], r["FIFO"]["faults"])

    def test_boundary_one_frame_and_many_frames(self):
        self.assertEqual(M.lru([1, 1, 1], 1)["faults"], 1)
        self.assertEqual(M.fifo(REFS, 64)["faults"], len(set(REFS)))   # only compulsory misses

    def test_invalid_inputs(self):
        for refs, frames in (([], 3), ([1, -2], 3), (["a"], 3), ([1, 2], 0), ([1, 2], 65), ([1], "x")):
            with self.subTest(refs=refs, frames=frames), self.assertRaises(ValidationError):
                M.fifo(refs, frames)

    def test_allocation_strategies(self):
        parts, reqs = [100, 500, 200, 300, 600], [212, 417, 112, 426]
        self.assertEqual(M.allocate("best", parts, reqs)["failed"], 0)
        self.assertEqual(M.allocate("first", parts, reqs)["failed"], 1)
        self.assertEqual(M.allocate("worst", parts, reqs)["failed"], 1)

    def test_allocation_too_large_request(self):
        a = M.allocate("first", [10], [50])
        self.assertTrue(a["rows"][0]["failed"])
        self.assertFalse(a["rows"][0]["external_frag"])

    def test_allocation_invalid(self):
        for args in (("bogus", [10], [5]), ("first", [], [5]), ("first", [0], [5]), ("first", [10], [-1])):
            with self.subTest(args=args), self.assertRaises(ValidationError):
                M.allocate(*args)


if __name__ == "__main__":
    unittest.main()
