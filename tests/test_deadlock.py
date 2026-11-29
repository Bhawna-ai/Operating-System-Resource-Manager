import copy
import unittest
from osrm import deadlock as D
from osrm.validators import ValidationError

STATE = {"available": [3, 3, 2],
         "max": [[7, 5, 3], [3, 2, 2], [9, 0, 2], [2, 2, 2], [4, 3, 3]],
         "allocation": [[0, 1, 0], [2, 0, 0], [3, 0, 2], [2, 1, 1], [0, 0, 2]]}


class DeadlockTests(unittest.TestCase):
    def test_safe_sequence(self):
        a = D.analyse_state(STATE)
        self.assertTrue(a["safe"])
        self.assertEqual(a["sequence"], [1, 3, 4, 0, 2])

    def test_request_granted_then_unsafe_denied(self):
        s = copy.deepcopy(STATE)
        self.assertTrue(D.request_resources(s, 1, [1, 0, 2])[0])
        self.assertEqual(s["available"], [2, 3, 0])
        ok, why = D.request_resources(s, 0, [0, 2, 0])
        self.assertFalse(ok); self.assertIn("UNSAFE", why)

    def test_denied_request_leaves_state_unchanged(self):
        s = copy.deepcopy(STATE)
        D.request_resources(s, 4, [3, 3, 0])
        self.assertEqual(s, STATE)

    def test_request_exceeds_claim(self):
        ok, why = D.request_resources(copy.deepcopy(STATE), 1, [9, 9, 9])
        self.assertFalse(ok); self.assertIn("maximum", why)

    def test_unsafe_initial_state(self):
        s = copy.deepcopy(STATE); s["available"] = [0, 0, 0]
        self.assertFalse(D.analyse_state(s)["safe"])

    def test_detection(self):
        d = {"available": [0, 0, 0], "allocation": [[0, 1, 0], [2, 0, 0], [3, 0, 3], [2, 1, 1], [0, 0, 2]],
             "request": [[0, 0, 0], [2, 0, 2], [0, 0, 1], [1, 0, 0], [0, 0, 2]]}
        self.assertEqual(D.detect_deadlock(d), [1, 2, 3, 4])
        d["request"][2] = [0, 0, 0]
        self.assertEqual(D.detect_deadlock(d), [])

    def test_invalid_inputs(self):
        bad_state = copy.deepcopy(STATE); bad_state["allocation"][0] = [9, 9, 9]
        for bad in (bad_state, {}, {"available": [1], "max": [[1, 1]], "allocation": [[0, 0]]},
                    {"available": [-1, 0, 0], "max": [[1, 1, 1]], "allocation": [[0, 0, 0]]}):
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                D.analyse_state(bad)

    def test_invalid_request_arguments(self):
        for pid, req in ((99, [0, 0, 0]), (-1, [0, 0, 0]), (0, [1, 1]), (0, [-1, 0, 0])):
            with self.subTest(pid=pid, req=req), self.assertRaises(ValidationError):
                D.request_resources(copy.deepcopy(STATE), pid, req)


if __name__ == "__main__":
    unittest.main()
