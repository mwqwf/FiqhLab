"""الاستخراجُ الموجَّه لوجه جسر الخلاف (D-233): `recast ingest` بجوابٍ `add` و`bridge`.

- وجهٌ غيرُ مربوط ومسألتُه من صفّه ⇐ قولٌ جديدٌ R0 في مسألةٍ **نشطة** (بلا حجب)، وبندُ طابورٍ لورقةٍ عمياء،
  ومرشّحٌ في صفّ الوجه في الكتابة نفسها (يرقّيه `faraid_khilaf relink` إن قُبل).
- ويُرفض: وجهٌ مربوط · مسألةٌ خارج الصفّ · رمزٌ لا صفَّ له · قولٌ بغير مذهب الوجه · مسألةُ قيمةٍ بلا `value` أو بقيمةٍ
  ليست من قيم جوابها — ولا يُكتب شيء. وبلا `bridge` تبقى المسألةُ النشطة مرفوضةً كما كانت.
- وفي مسألة القيمة تُكتب `ruling.value` من متغيّر الجواب.
"""
import json
import unittest

from fiqhlab_factory.review import DISPUTE

from tests.test_recast import M, P11, _Base, _r, _w

MAP_ROW = {"entity": "KhilafLink", "code": "khilaf:x", "kind": "khilaf", "madhahib": ["hanbali", "maliki"],
           "masail": [M], "links": {"maliki": [{"masala_id": M, "qawl_id": "qawl:faraid.b10.muba.maliki", "why": "س"}]},
           "unlinked": {"hanbali": "لا قول"}, "why": "س"}


class BridgeAdd(_Base):
    def setUp(self):
        super().setUp()
        self.map = self.base / "faraid" / "khilaf_map.jsonl"
        _w(self.map, [MAP_ROW])

    def bridge_answer(self, **over):
        body = {"masala": M, "add": True, "bridge": "khilaf:x@hanbali", "source": "src:kitab", "page": 11,
                "kitab": "كتاب الفرائض", "why": "نصُّ الصفحة لهذا الوجه",
                "aqwal": [{"who": "أحمد", "madhhab": "hanbali", "hukm": "THABIT", "conditions": {"const": True},
                           "excerpt": "وقال احمد يرث ويورث بقدر ما فيه من الحريه"}]}
        body.update(over)
        self.answer(body)

    def test_unlinked_face_adds_r0_to_an_active_masala_with_queue_item_and_candidate(self):
        self.bridge_answer()
        s = self.ingest()
        self.assertEqual([], s["errors"])
        self.assertTrue(s["applied"])
        (mid, new), = s["added"]
        self.assertEqual(M, mid)
        e = self.ent()
        q = e[new[0]]
        self.assertEqual(("hanbali", "R0"), (q["madhhab"], q["trust"]))
        self.assertEqual("disputed", e[q["claims"][0]]["status"])
        self.assertIn("khilaf:x@hanbali", e[q["claims"][0]]["history"][0])
        self.assertNotIn("value_question:held", e[M].get("tags", []))
        self.assertIn(new[0], [r["qawl"] for r in _r(self.queue) if r["why"] == DISPUTE])
        row, = _r(self.map)
        self.assertEqual([{"madhhab": "hanbali", "masala_id": M, "qawl_id": new[0]}],
                         [{k: c[k] for k in ("madhhab", "masala_id", "qawl_id")} for c in row["candidates"]])
        self.assertEqual({"hanbali": "لا قول"}, row["unlinked"])   # الربطُ لـ`relink` بعد القبول لا هنا
        # والتكرارُ بلا أثر
        before = self.snapshot()
        self.ingest()
        self.assertEqual(before, self.snapshot())

    def test_refusals_write_nothing(self):
        cases = [
            {"bridge": "khilaf:x@maliki"},                                   # وجهٌ مربوط
            {"bridge": "khilaf:y@hanbali"},                                  # لا صفّ
            {"bridge": "khilaf:x@shafii"},                                   # ليس من مذاهب الصفّ
            {"aqwal": [{"who": "مالك", "madhhab": "maliki", "hukm": "THABIT", "conditions": {"const": True},
                        "excerpt": "وقال احمد يرث ويورث بقدر ما فيه من الحريه"}]},   # غيرُ مذهب الوجه
            {"aqwal": [{"who": "أحمد", "madhhab": "hanbali", "hukm": "THABIT", "conditions": {"const": True},
                        "value": "partial", "excerpt": "وقال احمد يرث ويورث بقدر ما فيه من الحريه"}]},  # قيمةٌ بلا جواب
        ]
        for over in cases:
            with self.subTest(over=over):
                before = self.snapshot()
                self.bridge_answer(**over)
                s = self.ingest()
                self.assertTrue(s["errors"])
                self.assertFalse(s["applied"])
                self.assertEqual(before, self.snapshot())

    def test_masala_outside_the_row_is_refused(self):
        row = dict(MAP_ROW, masail=["masala:faraid.b99.other"])
        _w(self.map, [row])
        self.bridge_answer()
        s = self.ingest()
        self.assertTrue(any("ليست من مسائل صفّه" in e for e in s["errors"]))

    def test_without_bridge_an_active_masala_stays_refused(self):
        body = {"masala": M, "add": True, "source": "src:kitab", "page": 11, "kitab": "كتاب الفرائض", "why": "س",
                "aqwal": [{"who": "أحمد", "madhhab": "hanbali", "hukm": "THABIT", "conditions": {"const": True},
                           "excerpt": P11[0]}]}
        self.answer(body)
        s = self.ingest()
        self.assertTrue(any("محجوبة" in e for e in s["errors"]))

    def test_value_masala_requires_a_jawab_value_and_writes_it(self):
        rows = _r(self.part)
        for r in rows:
            if r.get("entity") == "Variable":
                r["role"] = "jawab"
            if r.get("entity") == "Qawl":      # أقوالُ مسألة القيمة تحمل قيمةَ جوابها
                r["ruling"]["value"] = {"var": "var:faraid.b10.freedom", "value": "none"}
        _w(self.part, rows)
        self.bridge_answer()                    # بلا value
        self.assertTrue(any("value" in e for e in self.ingest()["errors"]))
        a = {"who": "أحمد", "madhhab": "hanbali", "hukm": "THABIT", "conditions": {"const": True},
             "excerpt": "وقال احمد يرث ويورث بقدر ما فيه من الحريه"}
        self.bridge_answer(aqwal=[dict(a, value="free")])   # ليست من قيمه
        self.assertTrue(any("value" in e for e in self.ingest()["errors"]))
        self.bridge_answer(aqwal=[dict(a, value="partial")])
        s = self.ingest()
        self.assertEqual([], s["errors"])
        q = self.ent()[s["added"][0][1][0]]
        self.assertEqual({"var": "var:faraid.b10.freedom", "value": "partial"}, q["ruling"]["value"])


if __name__ == "__main__":
    unittest.main()
