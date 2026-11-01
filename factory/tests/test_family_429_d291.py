"""D-291: استراحةُ 429 في ورقة التحقّق — الحدُّ الدقيقيّ لا يقف بالشوط، واليوميُّ يُميت النموذج وحده."""
import unittest
from unittest import mock

from fiqhlab_factory import family_verify as fv
from fiqhlab_factory.llm import Exhausted

ITEM = {k: "x" for k in ("title", "question", "who", "hukm", "value", "conditions", "excerpt", "objection", "context")}


class Flaky:
    def __init__(self, fails, msg="نفدت — m: HTTP 429 {}"):
        self.fails, self.msg, self.calls = fails, msg, 0

    def ask(self, prompt, tag=""):
        self.calls += 1
        if self.calls <= self.fails:
            raise Exhausted(self.msg)
        return {"verdict": "reject", "why": "w"}, "gemini-3.6-flash"


class Pause429(unittest.TestCase):
    def setUp(self):
        p = mock.patch.object(fv.time, "sleep")
        self.sleep = p.start()
        self.addCleanup(p.stop)

    def test_minute_limit_is_a_pause_not_the_end(self):
        c = Flaky(fails=3)
        out = fv.ask_sheet(c, [dict(ITEM, id="c001"), dict(ITEM, id="c002")])
        self.assertEqual(set(out), {"c001", "c002"})
        self.assertEqual(self.sleep.call_count, 3)

    def test_without_429_the_run_stops(self):
        c = Flaky(fails=1, msg="نفدت — m: HTTP 403 {}")
        self.assertEqual(fv.ask_sheet(c, [dict(ITEM, id="c001")]), {})
        self.sleep.assert_not_called()

    def test_tries_are_bounded(self):
        c = Flaky(fails=99)
        self.assertEqual(fv.ask_sheet(c, [dict(ITEM, id="c001")]), {})
        self.assertEqual(c.calls, fv.PAUSE_TRIES + 1)


if __name__ == "__main__":
    unittest.main()
