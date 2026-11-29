import unittest
from osrm import disk as K
from osrm.validators import ValidationError

REQ = [98, 183, 37, 122, 14, 124, 65, 67]


class DiskTests(unittest.TestCase):
    def test_textbook_totals(self):
        t = {n: r["total"] for n, r in K.run_all(REQ, 53, 200, "right").items()}
        self.assertEqual(t, {"FCFS": 640, "SSTF": 236, "SCAN": 331, "C-SCAN": 382, "LOOK": 299, "C-LOOK": 322})

    def test_left_direction(self):
        self.assertEqual(K.schedule("SCAN", REQ, 53, 200, "left")["total"], 53 + 183)
        self.assertEqual(K.schedule("LOOK", REQ, 53, 200, "left")["total"], 39 + 169)

    def test_boundary_head_and_requests_at_edges(self):
        r = K.run_all([0, 199], 0, 200)
        self.assertEqual(r["FCFS"]["total"], 199)
        self.assertEqual(r["LOOK"]["total"], 199)

    def test_single_request_and_duplicates(self):
        for name in ("FCFS", "SSTF", "LOOK", "C-LOOK"):      # head already on the only request
            self.assertEqual(K.schedule(name, [10], 10, 50)["total"], 0)
        self.assertEqual(K.schedule("FCFS", [5, 5, 5], 5, 10)["total"], 0)

    def test_every_request_is_served(self):
        for r in K.run_all(REQ, 53, 200).values():
            for q in REQ:
                self.assertIn(q, r["path"])

    def test_invalid_inputs(self):
        for args in (([], 5, 100, "right"), ([5], 100, 100, "right"), ([500], 5, 100, "right"),
                     ([5], -1, 100, "right"), ([5], 5, 1, "right"), ([5], 5, 100, "up"), (["x"], 5, 100, "left")):
            with self.subTest(args=args), self.assertRaises(ValidationError):
                K.schedule("FCFS", *args)

    def test_unknown_algorithm(self):
        with self.assertRaises(ValidationError):
            K.schedule("ELEVATOR", [1], 0, 10)


if __name__ == "__main__":
    unittest.main()
