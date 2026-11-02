"""D-308 (M5.9): `sabab_link` يقترح لجملة السبب/الحافّة غير المربوطة مسألةً من الحزمة — حتميّاً، ولا يكتب ربطاً.

المحروس: الاقتراحُ يُطابق المسألةَ التي يقولها لفظُ الجملة، ولا اقتراحَ لجملةٍ لا يدلّ لفظُها على مسألة، والمربوطُ
لا يُمسّ، وملفُّ المرشّحين الأصل لا يتغيّر، والاستثناءُ لا يُربط بطرفه نفسه، والأداةُ حتميّة.
"""
import json

from fiqhlab_factory import sabab_link as sl

from tests.test_corroborate_sheet import P, Base, write

GHARAR = "وسبب الخلاف في بيع الغرر هل الغرر اليسير معفو عنه في البيع"
MUTE = "وسبب اختلافهم تعارض الاثار الواردة"


def row(excerpt, page=3, **kw):
    return {"source_id": "src:a", "page": page, "path": ["كتاب"], "excerpt": excerpt, "masala_id": None,
            "scope": "unlinked", "suggested_type": "taarud_adilla", "signals": [], "pack": P, **kw}


class ProposeTest(Base):
    def propose(self, rows, kind="sabab"):
        f = self.base / "qa" / "cands.jsonl"
        write(f, rows)
        before = f.read_bytes()
        out, rep = sl.propose(P, kind, root=self.base, candidates=f, store=self.store)
        self.assertEqual(before, f.read_bytes())   # الأصلُ لا يُمسّ
        return out, rep

    def test_links_the_masala_its_words_name(self):
        out, rep = self.propose([row(GHARAR)])
        self.assertEqual(f"masala:{P}.a2", out[0]["masala_id"])
        self.assertEqual("masala", out[0]["scope"])
        self.assertEqual(sl.LINKER, out[0]["link"]["by"])
        self.assertGreaterEqual(out[0]["link"]["score"], sl.MARGIN * out[0]["link"]["runner_up"])

    def test_far_page_falls_back_to_the_whole_pack_and_ambiguity_is_no_link(self):
        # بلا جوارٍ في المصدر: مسائلُ الحزمة كلُّها، ومنها مسألةُ الكتاب الآخر — ومسألتا الغرر متقاربتان فلا ربط
        out, rep = self.propose([row(GHARAR, page=40)])
        self.assertEqual({f"masala:{P}.a2", f"masala:{P}.b2"}, {m for _, m in rep[0]["top"][:2]})
        self.assertIsNone(out[0]["masala_id"])

    def test_mute_sentence_gets_no_link(self):
        out, rep = self.propose([row(MUTE)])
        self.assertIsNone(out[0]["masala_id"])
        self.assertEqual("unlinked", out[0]["scope"])
        self.assertIsNone(rep[0]["proposed"])

    def test_linked_and_other_pack_rows_untouched(self):
        linked = row(GHARAR, masala_id=f"masala:{P}.a1", scope="masala")
        other = row(GHARAR, pack="zz")
        out, rep = self.propose([linked, other])
        self.assertEqual([linked, other], out)
        self.assertEqual([], rep)

    def test_exception_never_linked_to_its_own_target(self):
        r = {k: v for k, v in row(GHARAR).items() if k not in ("suggested_type", "signals")}
        out, _ = self.propose([{**r, "kind": "exception", "target": f"masala:{P}.a2"}], kind="edge")
        self.assertIsNone(out[0]["masala_id"])

    def test_deterministic(self):
        a, _ = self.propose([row(GHARAR), row(MUTE)])
        b, _ = self.propose([row(GHARAR), row(MUTE)])
        self.assertEqual(json.dumps(a, ensure_ascii=False), json.dumps(b, ensure_ascii=False))


if __name__ == "__main__":
    import unittest
    unittest.main()
