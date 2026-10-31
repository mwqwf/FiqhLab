"""تصحيحُ القراءة المؤكَّد وحاشيةُ العدوي مصدراً مستقلاً (D-271).

كلُّ اختبارٍ يصف خطراً: تصحيحٌ لا ينطبق فيُكتب نصفُه، أو يرجع الخطأُ بإعادة الإدخال، أو تبقى دعوى حيّةً على لفظٍ
خاطئ أو على حاشيةٍ منسوبةٍ إلى الشارح، أو يدخل مخزنَ الحاشية ما ليس منها، أو تُعدّ الحاشيةُ شاهداً ثانياً للشرح.
"""
import json
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory import hashiya, readings
from fiqhlab_factory.claims import Corpus
from fiqhlab_factory.trust import compute_rank, excerpt_hash

KITAB = ["كتاب الفرائض"]
MATN = "(ش) يعني أن الملاعن لا يرث ولا يورث على المشهور"
ADAWI = "(قوله على المشهور) ومقابله ان الارث يثبت بالعدل الواحد مع اليمين"


def _write(path: Path, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def seg(text, page=218, leaf=217, origin="author"):
    return {"path": list(KITAB), "page": page, "leaf": leaf, "origin": origin, "text": text}


def locus(lid, excerpt, source="src:al-kharshi", page=218):
    return {"entity": "Locus", "id": lid, "source_id": source, "path": list(KITAB), "page": page,
            "excerpt": excerpt, "excerpt_hash": excerpt_hash(excerpt)}


def claim(cid, lid, status="active"):
    return {"entity": "Claim", "id": cid, "kind": "attribution", "subject_ref": "qawl:q", "statement": "s",
            "locus_ids": [lid], "trust": "R1", "status": status}


class Tmp(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.store = self.root / "store"
        self.base = self.root / "claims"
        self.spec = self.root / "spec.jsonl"


class Readings(Tmp):
    ROW = {"store": "al-kharshi", "leaf": 217, "page": 218, "from": "ولا شهب", "to": "ولأشهب", "n": 2,
           "why": "اختبار", "verified": "صورة", "loci": {"loc:a": "ولأشهب يعجل القسم"}}

    def test_fix_applies_all_or_nothing_and_is_idempotent(self):
        segs = [seg("ولا شهب يعجل القسم"), seg("(قوله ولا شهب يعجل)", origin="modern_addition"), seg("ولا شهب", leaf=9)]
        got = readings.fix_segments("al-kharshi", segs, [self.ROW])
        self.assertEqual(["ولأشهب يعجل القسم", "(قوله ولأشهب يعجل)", "ولا شهب"], [s["text"] for s in got],
                         "صُحّح غيرُ ورقته، أو فات المتنَ أو لمّةَ الحاشية")
        self.assertEqual(got, readings.fix_segments("al-kharshi", got, [self.ROW]), "التطبيقُ الثاني غيّر شيئاً")
        self.assertEqual("ولا شهب يعجل القسم", segs[0]["text"], "عُدّلت المقاطعُ الأصليّة في مكانها")
        with self.assertRaises(ValueError):   # العددُ لا يطابق: لا يُكتب نصفُ تصحيح
            readings.fix_segments("al-kharshi", segs[:1], [self.ROW])

    def test_check_sees_regression_and_live_claims_on_the_misread_locus(self):
        _write(self.spec, [self.ROW])
        _write(self.store / "al-kharshi.jsonl", [seg("ولأشهب يعجل القسم")])
        _write(self.base / "f.jsonl", [locus("loc:a", "ولا شهب يعجل القسم"), claim("claim:a", "loc:a", "retired")])
        self.assertEqual([], readings.check(self.spec, self.store, self.base))
        _write(self.base / "f.jsonl", [locus("loc:a", "ولا شهب يعجل القسم"), claim("claim:a", "loc:a")])
        self.assertTrue(readings.check(self.spec, self.store, self.base), "دعوى حيّة على لفظٍ خاطئ مرّت")
        _write(self.store / "al-kharshi.jsonl", [seg("ولا شهب يعجل القسم")])
        self.assertTrue(any("عاد" in e for e in readings.check(self.spec, self.store, self.base)),
                        "إعادةُ الإدخال أرجعت الخطأ ولم يرَه الحارس")

    def test_successor_keeps_the_qawl_and_names_its_parent(self):
        k = dict(claim("claim:a", "loc:a"), verifier={"agree": True})
        nk = readings.successor_claim(k, ["loc:b"], "2026-10-31", "سبب", statement="أشهب: JAIZ")
        self.assertEqual(("qawl:q", "R0", "active", "أشهب: JAIZ"),
                         (nk["subject_ref"], nk["trust"], nk["status"], nk["statement"]))
        self.assertEqual({"agree": True}, nk["verifier"])
        self.assertIn("وُلدت من claim:a", nk["history"][0])
        self.assertIn("«s» ⇐ «أشهب: JAIZ»", nk["history"][0], "تغيّرت الجملةُ بلا أثرٍ في التاريخ")


class Hashiya(Tmp):
    def rows(self):
        return [{"locus": "loc:h1", "page": 218, "leaf": 217, "excerpt": "ومقابله ان الارث يثبت", "region": "hashiya",
                 "dalail": "91"},
                {"locus": "loc:h2", "page": 218, "leaf": 217, "excerpt": "ان الارث يثبت بالعدل الواحد مع اليمين",
                 "region": "hashiya", "dalail": "91"},
                {"locus": "loc:h3", "page": 218, "leaf": 217, "excerpt": "ومقابله ان الارث", "region": "hashiya",
                 "dalail": "91"},
                {"locus": "loc:m", "page": 218, "leaf": 217, "excerpt": "يعني أن الملاعن لا يرث", "region": "matn",
                 "dalail": "91"}]

    def setUp(self):
        super().setUp()
        _write(self.store / "al-kharshi.jsonl", [seg(MATN + "\n" + ADAWI)])
        _write(self.spec, self.rows())

    def test_store_holds_only_witnessed_hashiya_spans_in_our_own_reading(self):
        got = hashiya.derive(self.store, self.spec)
        self.assertEqual(["ومقابله ان الارث يثبت", "ان الارث يثبت بالعدل الواحد مع اليمين"], [s["text"] for s in got],
                         "دخل مخزنَ الحاشية متنٌ، أو لم يُدمج المحتوى في أطوله")
        self.assertEqual({("author", 218, 217)}, {(s["origin"], s["page"], s["leaf"]) for s in got})
        rows = self.rows()
        rows[0]["excerpt"] = "مقتطف ليس في الصفحة أبدا"
        _write(self.spec, rows)
        with self.assertRaises(ValueError):
            hashiya.derive(self.store, self.spec)

    def test_check_guards_drift_and_live_claims_still_on_the_sharh(self):
        _write(self.base / "f.jsonl", [locus("loc:h1", "ومقابله ان الارث يثبت"), claim("claim:a", "loc:h1", "retired"),
                                       locus("loc:m", "يعني أن الملاعن لا يرث"), claim("claim:m", "loc:m")])
        self.assertTrue(hashiya.check(self.store, self.spec, self.base), "مخزنٌ غائبٌ مرّ على الحارس")
        hashiya.build(self.store, self.spec)
        self.assertEqual([], hashiya.check(self.store, self.spec, self.base), "دعوى المتن الحيّة عُدّت حاشية")
        _write(self.base / "f.jsonl", [locus("loc:h1", "ومقابله ان الارث يثبت"), claim("claim:a", "loc:h1")])
        self.assertTrue(hashiya.check(self.store, self.spec, self.base), "حاشيةٌ منسوبةٌ إلى الخرشي مرّت حيّة")
        f = self.store / "hashiyat-al-adawi.jsonl"
        f.write_text(f.read_text(encoding="utf-8").replace("اليمين", "الشاهدين"), encoding="utf-8")
        self.assertTrue(any("اشتقاق" in e for e in hashiya.check(self.store, self.spec, self.base)))


class FamilyRule(unittest.TestCase):
    """⛔ الحاشيةُ والشرحُ الذي تشرحه مؤلّفٌ واحد في عدّ R2 (D-271)."""

    def test_adawi_does_not_corroborate_kharshi(self):
        c = Corpus()

        def put(t, e):
            c.entities[e["id"]], c.types[e["id"]] = e, t
        for sid, author in (("src:al-kharshi", "الخرشي"), ("src:hashiyat-al-adawi", "العدوي")):
            put("Source", {"id": sid, "title": sid, "author": author, "madhhab": "maliki", "role": ["comparative"],
                           "edition": "ط", "text_origin": "author", "license": "public-domain", "shippable_text": True})
        ids = []
        for i, sid in enumerate(("src:al-kharshi", "src:hashiyat-al-adawi")):
            put("Locus", {"id": f"loc:{i}", "source_id": sid, "path": KITAB, "page": 5, "excerpt": "x" * 9,
                          "excerpt_hash": excerpt_hash("x" * 9)})
            put("Claim", {"id": f"claim:{i}", "kind": "attribution", "subject_ref": "qawl:q", "statement": "s",
                          "locus_ids": [f"loc:{i}"], "trust": "R1", "status": "active",
                          "verifier": {"models": ["v"], "agree": True}})
            ids.append(f"claim:{i}")
        q = {"id": "qawl:q", "madhhab": "hanafi", "claims": ids, "trust": "R0"}
        put("Qawl", q)
        self.assertEqual("R1", compute_rank(c, q, {"loc:0": None, "loc:1": None}),
                         "الحاشيةُ مع الشرح الذي تشرحه رفعت القولَ إلى R2 — شرحٌ عُدّ شاهداً ثانياً")


if __name__ == "__main__":
    unittest.main()
