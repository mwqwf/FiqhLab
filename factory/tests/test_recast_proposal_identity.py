"""هويةُ كاتب المقترح من الاستدعاء، وقيمةُ مرشّح الزكاة مستقلة عن جواب المسألة.

التجاربُ على مدوّنة ومخزن وطابور مؤقّتة فقط، بلا استيرادٍ حقيقي ولا عميل نموذج.
"""
import copy
import json
import unittest
from unittest import mock

from fiqhlab_factory import adjudicate, curate, extract, recast, trust, zakat_khilaf
from fiqhlab_factory.claims import Corpus, load
from tests import test_recast as fixture


class ExtractorFamilyTest(unittest.TestCase):
    def rows(self, model):
        return extract.claim_rows(
            qid="qawl:zakat.test.maliki", mid="masala:zakat.test", madhhab="maliki", holder="مالك",
            hukm="THABIT", cond={"const": True}, excerpt="وقال مالك في هذه المسالة قولا", page=1,
            seg={"path": ["كتاب الزكاة"], "text": "وقال مالك في هذه المسالة قولا"}, source_id="src:test",
            model=model, run="اختبار", vmodel="", verdict=None)

    def test_known_gpt_and_claude_keep_their_own_families(self):
        for model, family in (("openai:gpt-session", "gpt"), ("openai:gpt-5", "gpt"),
                              ("file:claude-session", "claude"), ("anthropic:claude-agent", "claude")):
            with self.subTest(model=model):
                claim = self.rows(model)[1]
                self.assertEqual(model, claim["extractor"]["model"])
                self.assertEqual(family, claim["extractor_family"])
                self.assertEqual(("R0", "disputed"), (claim["trust"], claim["status"]))

    def test_gemini_and_other_legacy_rows_stay_untagged(self):
        keys = ["entity", "id", "kind", "subject_ref", "statement", "locus_ids", "extractor", "verifier",
                "trust", "status"]
        for model in ("gemini-3.6-flash", "gemma-4-31b-it", "groq:openai/gpt-oss-120b", "m"):
            with self.subTest(model=model):
                self.assertEqual(keys, list(self.rows(model)[1]))
                self.assertIsNone(extract.extractor_family(model))

    def test_identity_does_not_change_locus_claim_or_qawl_ids(self):
        a, b = self.rows("anthropic:claude-agent"), self.rows("openai:gpt-session")
        self.assertEqual([r["id"] for r in a], [r["id"] for r in b])
        self.assertEqual(a[0], b[0])
        self.assertEqual(a[2], b[2])

    def test_gpt_same_family_cap_is_not_evaded(self):
        claim = self.rows("openai:gpt-session")[1]
        claim["verifier"] = {"models": ["arbiter:openai:gpt-5"], "agree": True}
        self.assertTrue(trust.same_family_only([claim]))
        claim["verifier"]["models"].append("arbiter:anthropic:claude-agent")
        self.assertFalse(trust.same_family_only([claim]))

    def test_two_verified_gpt_witnesses_stay_r1_until_an_independent_verifier(self):
        c = Corpus()
        qid, mid = "qawl:zakat.test.maliki", "masala:zakat.test"
        excerpt = "وقال مالك في هذه المسالة قولا"
        segment = {"path": ["كتاب الزكاة"], "page": 1, "origin": "author", "text": excerpt}
        claims, ok = [], {}
        for i in range(2):
            sid = f"src:witness{i}"
            c.entities[sid], c.types[sid] = {"id": sid, "author": f"مؤلف مستقل {i}", "role": ["comparative"]}, "Source"
            locus, claim, qawl = extract.claim_rows(
                qid=qid, mid=mid, madhhab="maliki", holder="مالك", hukm="THABIT", cond={"const": True},
                excerpt=excerpt, page=1, seg=segment, source_id=sid, model="openai:gpt-session", run="اختبار",
                vmodel="openai:gpt-5", verdict={"agree": True})[:3]
            for row in (locus, claim):
                c.entities[row["id"]], c.types[row["id"]] = row, row["entity"]
            self.assertEqual(("gpt", "active", True),
                             (claim["extractor_family"], claim["status"], claim["verifier"]["agree"]))
            claims.append(claim)
            ok[locus["id"]] = trust.verify_locus(locus, [segment])
            self.assertIsNone(ok[locus["id"]])
        qawl["claims"] = [claim["id"] for claim in claims]
        c.entities[qid], c.types[qid] = qawl, "Qawl"
        self.assertEqual("R2", trust._rank_before_cap(c, qawl, ok)[0])
        self.assertEqual("R1", trust.compute_rank(c, qawl, ok))
        self.assertEqual(2, len(trust.family_capped(c, qawl, ok)))
        claims[1]["verifier"]["models"].append("gemma-4-31b-it")
        self.assertEqual("R2", trust.compute_rank(c, qawl, ok))
        self.assertEqual([], trust.family_capped(c, qawl, ok))
        # الطريقُ التاريخي غير الموسوم يبقى عند R2 بمحقّق مستقل لكلّ دعوى.
        for claim in claims:
            claim.pop("extractor_family")
            claim["extractor"]["model"] = "gemini-3.6-flash"
            claim["verifier"]["models"] = ["gemma-4-31b-it"]
        self.assertEqual("R2", trust.compute_rank(c, qawl, ok))


class ProposalIdentityTest(fixture._Base):
    def ingest_as(self, model=recast.WRITER, **opts):
        return recast.ingest("faraid", self.answers, self.paths, stamp="2026-11-03", proposal_model=model, **opts)

    def test_explicit_gpt_records_every_new_attribution_without_relabelling_old(self):
        old = copy.deepcopy(self.ent())
        self.split_answer()
        result = self.ingest_as("openai:gpt-session")
        self.assertTrue(result["applied"])
        self.assertEqual([], result["errors"])
        new_ids = result["recast"][0][1]
        self.assertEqual(["qawl:faraid.b10.muba.shafii.6", "qawl:faraid.b10.muba.shafii.7"], new_ids)
        entities = self.ent()
        for qid in new_ids:
            qawl = entities[qid]
            claim = entities[qawl["claims"][0]]
            self.assertEqual("R0", qawl["trust"])
            self.assertEqual(("R0", "disputed", "gpt"),
                             (claim["trust"], claim["status"], claim["extractor_family"]))
            self.assertEqual("openai:gpt-session", claim["extractor"]["model"])
            self.assertEqual({"models": [], "agree": False}, claim["verifier"])
            self.assertIn("openai:gpt-session", claim["history"][0])
        for cid, claim in old.items():
            if claim.get("entity") == "Claim":
                self.assertEqual(claim["extractor"], entities[cid]["extractor"])
                self.assertEqual(claim.get("extractor_family"), entities[cid].get("extractor_family"))
        self.assertEqual("retired", entities[old[fixture.STUCK]["claims"][0]]["status"])
        self.assertEqual("openai:gpt-session", fixture._r(self.paths.log)[0]["by"])
        self.assertTrue(all(r["model"] == "openai:gpt-session" for r in fixture._r(self.queue)
                            if r.get("qawl") in new_ids))
        self.assertEqual([], load(self.base).errors)
        self.assertEqual([], recast._guard_errors(self.paths))

    def test_default_claude_and_replay_with_another_writer_do_not_relabel(self):
        self.split_answer()
        result = self.ingest()
        entities = self.ent()
        for qid in result["recast"][0][1]:
            claim = entities[entities[qid]["claims"][0]]
            self.assertEqual(recast.WRITER, claim["extractor"]["model"])
            self.assertEqual("claude", claim["extractor_family"])
        before = self.snapshot()
        replay = self.ingest_as("openai:gpt-session")
        self.assertEqual([fixture.STUCK], replay["skipped"])
        self.assertFalse(replay["applied"])
        self.assertEqual(before, self.snapshot())

    def test_proposal_json_cannot_forge_model_family_verifier_or_rank(self):
        self.split_answer()
        path = self.answers / "out_a.json"
        answer = json.loads(path.read_text(encoding="utf-8"))
        forged = {"proposal_model": "anthropic:claude-agent", "model": "anthropic:claude-agent",
                  "by": "anthropic:claude-agent",
                  "extractor": {"model": "anthropic:claude-agent"}, "extractor_family": "claude",
                  "trust": "R4", "status": "active", "verifier": {"models": ["human:مزوّر"], "agree": True}}
        answer.update(forged)
        for qawl in answer["aqwal"]:
            qawl.update(forged)
        self.answer(answer)
        result = self.ingest_as("openai:gpt-session")
        entities = self.ent()
        for qid in result["recast"][0][1]:
            claim = entities[entities[qid]["claims"][0]]
            self.assertEqual(("openai:gpt-session", "gpt", "R0", "disputed"),
                             (claim["extractor"]["model"], claim["extractor_family"], claim["trust"], claim["status"]))
            self.assertEqual({"models": [], "agree": False}, claim["verifier"])

    def test_unknown_or_malformed_explicit_writer_is_rejected_without_writes(self):
        self.split_answer()
        before = self.snapshot()
        for model in ("", "unknown", "openai:gpt session", "gemini-3.6-flash", None):
            with self.subTest(model=model), self.assertRaises(ValueError):
                self.ingest_as(model)
        self.assertEqual(before, self.snapshot())

    def test_cli_forwards_explicit_identity_and_rejects_missing_argument(self):
        result = {"applied": False, "errors": []}
        with mock.patch.object(recast, "ingest", return_value=result) as ingest:
            self.assertEqual(0, recast.main(["ingest", "zakat", "--dir", str(self.answers),
                                            "--proposal-model", "openai:gpt-session", "--dry-run"]))
            self.assertEqual("openai:gpt-session", ingest.call_args.kwargs["proposal_model"])
            ingest.reset_mock()
            for tail in (["--proposal-model"], ["--proposal-model", "--dry-run"]):
                self.assertEqual(2, recast.main(["ingest", "zakat", "--dir", str(self.answers), *tail]))
            ingest.assert_not_called()

    def test_gpt_claim_still_requires_three_individually_calibrated_judges(self):
        self.split_answer()
        qid = self.ingest_as("openai:gpt-session")["recast"][0][1][0]
        key = {"r1": {"qawl": qid, "kind": "real"},
               **{f"f{i}": {"qawl": f"qawl:faraid.f{i}", "kind": "holder"} for i in range(20)}}
        key_path = self.tmp / "gpt.key.json"
        key_path.write_text(json.dumps({"items": key}), encoding="utf-8")
        sheet = self.tmp / "gpt_sheet"
        sheet.mkdir()
        good = [{"id": cid, "verdict": "accept" if cid == "r1" else "reject", "why": "اختبار"} for cid in key]
        (sheet / "verdicts_single.json").write_text(json.dumps(good), encoding="utf-8")

        def report(dry_run=True):
            with mock.patch.object(adjudicate, "ROOT", self.tmp), mock.patch.object(adjudicate, "QUEUE", self.queue):
                return adjudicate.ingest_sheet("faraid", sheet, key_path, model="openai:gpt-session", dry_run=dry_run)

        def refuse_without_applying():
            before = self.snapshot()
            with mock.patch.object(adjudicate, "_apply") as apply:
                result = report(dry_run=False)
            apply.assert_not_called()
            self.assertFalse(result["calibration"]["pass"])
            self.assertFalse(result["applied"])
            self.assertEqual(before, self.snapshot())
            self.assertEqual("R0", self.ent()[qid]["trust"])
            self.assertEqual("disputed", self.ent()[self.ent()[qid]["claims"][0]]["status"])
            return result

        refuse_without_applying()
        for name in "AB":
            (sheet / f"judge_{name}_01.json").write_text(json.dumps(good), encoding="utf-8")
        refuse_without_applying()
        bad = [dict(item, verdict="accept") for item in good]
        (sheet / "judge_C_01.json").write_text(json.dumps(bad), encoding="utf-8")
        failed = refuse_without_applying()
        self.assertFalse(failed["panel"]["judges"]["C"]["pass"])
        (sheet / "judge_C_01.json").write_text(json.dumps(good), encoding="utf-8")
        self.assertTrue(report()["calibration"]["pass"])
        self.assertEqual("R0", self.ent()[qid]["trust"])

    def test_faraid_bridge_candidate_keeps_legacy_shape_without_zakat_engine(self):
        map_path = self.base / "faraid" / "khilaf_map.jsonl"
        fixture._w(map_path, [{"entity": "KhilafLink", "code": "khilaf:test", "kind": "khilaf",
                              "madhahib": ["hanbali"], "masail": [fixture.M], "links": {},
                              "unlinked": {"hanbali": "لا ربط"}}])
        self.answer({"masala": fixture.M, "add": True, "bridge": "khilaf:test@hanbali", "source": "src:kitab",
                     "page": 11, "kitab": fixture.KITAB, "why": "اختبار مسار المواريث القديم",
                     "aqwal": [{"who": "أحمد", "madhhab": "hanbali", "hukm": "THABIT",
                                "conditions": {"const": True}, "excerpt": fixture.P11[0]}]})
        with mock.patch.object(zakat_khilaf, "engine", side_effect=AssertionError("ليس مسار الزكاة")):
            result = self.ingest()
        self.assertTrue(result["applied"])
        candidate = fixture._r(map_path)[0]["candidates"][0]
        self.assertEqual({"madhhab", "masala_id", "qawl_id", "why"}, set(candidate))
        self.assertNotIn("value", self.ent()[candidate["qawl_id"]]["ruling"])


class ZakatCandidateValueTest(fixture._Base):
    def setUp(self):
        super().setUp()
        self.real_engine_paths = (zakat_khilaf.AWJUH_KT, zakat_khilaf.TABLE_KT)
        # نقلُ المثبّت المؤقّت إلى حزمة زكاة مصطنعة، دون قراءة مدوّنة المشروع أو تغييرها.
        for path in self.tmp.rglob("*"):
            if path.is_file():
                path.write_text(path.read_text(encoding="utf-8").replace("faraid", "zakat")
                                .replace("كتاب الفرائض", "كتاب الزكاة"), encoding="utf-8")
        (self.base / "faraid").rename(self.base / "zakat")
        self.part = self.base / "zakat" / "p10.jsonl"
        self.mid = fixture.M.replace("faraid", "zakat")
        self.vid = "var:zakat.b10.freedom"
        rows = fixture._r(self.part)
        for row in rows:
            if row.get("entity") == "Variable":
                row["role"] = "jawab"
            if row.get("entity") == "Qawl":
                row["ruling"]["value"] = {"var": self.vid, "value": "none"}
                row["ruling"]["hukm"] = "THABIT"
        fixture._w(self.part, rows)
        self.map = self.base / "zakat" / "khilaf_map.jsonl"
        self.row = {"entity": "KhilafLink", "code": "zakat.huliy", "kind": "khilaf",
                    "madhahib": list(zakat_khilaf.MADHAHIB), "masail": [self.mid], "links": {},
                    "unlinked": {m: "مرشّح لم يُحكّم" for m in zakat_khilaf.MADHAHIB}}
        fixture._w(self.map, [self.row])
        # مصدرُ Kotlin مصطنعٌ يمرّ بالمحلّل الحقيقي، لا جدولٌ مُخمَّن في مسار الإنتاج.
        self.awjuh = self.tmp / "Awjuh.kt"
        self.table = self.tmp / "MadhahibGhayrMarbuta.kt"
        self.awjuh.write_text('val HULIY = Wajh("zakat.huliy", listOf("TAJIB", "LA_TAJIB"))\n'
                             'val NISAB_NAQD = Wajh("zakat.nisab_naqd", listOf("DHAHAB", "FIDDA", "ANFA"))\n',
                             encoding="utf-8")
        self.table.write_text('Awjuh.HULIY.key to row("TAJIB", "LA_TAJIB", "LA_TAJIB", "LA_TAJIB"),\n'
                             'Awjuh.NISAB_NAQD.key to row("ANFA", null, null, "ANFA"),\n', encoding="utf-8")
        for name, path in (("AWJUH_KT", self.awjuh), ("TABLE_KT", self.table)):
            patcher = mock.patch.object(zakat_khilaf, name, path)
            patcher.start()
            self.addCleanup(patcher.stop)

    def body(self):
        return {"masala": self.mid, "add": True, "bridge": "zakat.huliy@hanbali", "source": "src:kitab",
                "page": 11, "kitab": "كتاب الزكاة", "why": "اختبار مقابلة صريحة للمرشّح",
                "aqwal": [{"who": "أحمد", "madhhab": "hanbali", "hukm": "THABIT",
                           "conditions": {"const": True}, "excerpt": fixture.P11[0],
                           "value": "partial", "bridge_value": "LA_TAJIB"}]}

    def snapshot(self):
        return {str(p.relative_to(self.tmp)): p.read_bytes() for p in self.tmp.rglob("*")
                if p.is_file() and self.answers not in p.parents}

    def ingest_body(self, body, **opts):
        self.answer(body)
        return recast.ingest("zakat", self.answers, self.paths, stamp="2026-11-03",
                             proposal_model="openai:gpt-session", **opts)

    def assert_refused_without_write(self, body, needle):
        before = self.snapshot()
        with mock.patch.object(recast, "_write", side_effect=AssertionError("يجب رفضه قبل الكتابة")) as write:
            result = self.ingest_body(body)
        write.assert_not_called()
        self.assertFalse(result["applied"])
        self.assertIn(needle, " | ".join(result["errors"]))
        self.assertEqual(before, self.snapshot())

    def test_explicit_mapping_persists_candidate_only_and_keeps_internal_answer(self):
        before = copy.deepcopy(self.ent())
        result = self.ingest_body(self.body())
        self.assertTrue(result["applied"])
        self.assertEqual([], result["errors"])
        qid = result["added"][0][1][0]
        entities = self.ent()
        qawl = entities[qid]
        self.assertEqual({"var": self.vid, "value": "partial"}, qawl["ruling"]["value"])
        self.assertEqual("R0", qawl["trust"])
        claim = entities[qawl["claims"][0]]
        self.assertEqual(("gpt", "openai:gpt-session", "disputed"),
                         (claim["extractor_family"], claim["extractor"]["model"], claim["status"]))
        self.assertEqual({"models": [], "agree": False}, claim["verifier"])
        row, = fixture._r(self.map)
        self.assertEqual({}, row["links"])
        self.assertEqual(self.row["unlinked"], row["unlinked"])
        self.assertEqual("LA_TAJIB", row["candidates"][0]["value"])
        self.assertEqual(qid, row["candidates"][0]["qawl_id"])
        self.assertEqual("openai:gpt-session", fixture._r(self.paths.log)[0]["by"])
        for old_id, old in before.items():
            self.assertEqual(old, entities[old_id])
        c = load(self.base)
        self.assertEqual([], c.errors)
        self.assertEqual([], recast._guard_errors(self.paths))
        self.assertIn(qid, (self.base / "ids.lock").read_text(encoding="utf-8").split())
        values, table = zakat_khilaf.engine()
        checked = zakat_khilaf.check([row], c, {row["code"]: values[row["code"]]},
                                    {row["code"]: table[row["code"]]})
        self.assertEqual([], checked["errors"])
        snapshot = self.snapshot()
        self.assertFalse(self.ingest_body(self.body())["applied"])
        self.assertEqual(snapshot, self.snapshot())

    def test_missing_mapping_is_not_inferred_from_internal_value(self):
        body = self.body()
        del body["aqwal"][0]["bridge_value"]
        self.assert_refused_without_write(body, "bridge_value")

    def test_mapping_outside_face_values_is_refused(self):
        body = self.body()
        body["aqwal"][0]["bridge_value"] = "partial"
        self.assert_refused_without_write(body, "ليست من قيم الوجه")

    def test_mapping_that_disagrees_with_madhhab_is_refused(self):
        body = self.body()
        body["aqwal"][0]["bridge_value"] = "TAJIB"
        self.assert_refused_without_write(body, "المحرّك يحسب LA_TAJIB")

    def test_null_engine_value_is_refused(self):
        fixture._w(self.map, [dict(self.row, code="zakat.nisab_naqd")])
        body = self.body()
        body["bridge"] = "zakat.nisab_naqd@maliki"
        body["aqwal"][0].update(madhhab="maliki", bridge_value="ANFA")
        self.assert_refused_without_write(body, "null")

    def test_missing_or_invalid_internal_answer_is_refused(self):
        for value in (None, "not_a_value"):
            body = self.body()
            body["aqwal"][0]["value"] = value
            self.assert_refused_without_write(body, "مسألةُ قيمة")

    def test_answer_variable_cannot_be_used_as_a_condition(self):
        body = self.body()
        body["aqwal"][0]["conditions"] = {"var": "freedom", "op": "eq", "value": "partial"}
        self.assert_refused_without_write(body, "ولا يُقرأ في القيد")

    def test_negative_hukm_cannot_carry_an_answer_value(self):
        for hukm in ("LA_YAJUZ", ["THABIT"]):
            body = self.body()
            body["aqwal"][0]["hukm"] = hukm
            self.assert_refused_without_write(body, "حكمًا موجبًا")

    def test_one_bad_mapping_rejects_the_whole_batch(self):
        body = self.body()
        body["aqwal"].append(dict(body["aqwal"][0], who="قائل ثان", bridge_value="TAJIB"))
        self.assert_refused_without_write(body, "المحرّك يحسب")

    def test_missing_engine_source_fails_closed_before_writes(self):
        with mock.patch.object(zakat_khilaf, "AWJUH_KT", self.tmp / "missing.kt"):
            self.assert_refused_without_write(self.body(), "تعذّر قراءة مصدر قيم")

    def test_candidate_is_checked_against_real_kotlin_source_without_mutating_it(self):
        awjuh, table = self.real_engine_paths
        original = (awjuh.read_bytes(), table.read_bytes())
        with mock.patch.object(zakat_khilaf, "AWJUH_KT", awjuh), mock.patch.object(zakat_khilaf, "TABLE_KT", table):
            values, madhahib = zakat_khilaf.engine()
            self.assertEqual("LA_TAJIB", madhahib["zakat.huliy"]["hanbali"])
            result = self.ingest_body(self.body())
            self.assertEqual([], result["errors"])
            self.assertEqual("LA_TAJIB", fixture._r(self.map)[0]["candidates"][0]["value"])
        self.assertEqual(original, (awjuh.read_bytes(), table.read_bytes()))

    def test_binary_question_keeps_only_explicit_bridge_value(self):
        rows = fixture._r(self.part)
        for row in rows:
            if row.get("entity") == "Variable":
                row.pop("role")
            if row.get("entity") == "Qawl":
                row["ruling"].pop("value")
        fixture._w(self.part, rows)
        body = self.body()
        del body["aqwal"][0]["value"]
        result = self.ingest_body(body)
        self.assertEqual([], result["errors"])
        qawl = self.ent()[result["added"][0][1][0]]
        self.assertNotIn("value", qawl["ruling"])
        self.assertEqual("LA_TAJIB", fixture._r(self.map)[0]["candidates"][0]["value"])

    def test_held_value_addition_without_bridge_keeps_the_answer(self):
        rows = fixture._r(self.part)
        next(r for r in rows if r.get("id") == self.mid)["tags"] = ["value_question:held"]
        fixture._w(self.part, rows)
        body = self.body()
        del body["bridge"]
        del body["aqwal"][0]["bridge_value"]
        missing = copy.deepcopy(body)
        del missing["aqwal"][0]["value"]
        self.assert_refused_without_write(missing, "مسألةُ قيمة")
        before_map = self.map.read_bytes()
        result = self.ingest_body(body)
        self.assertEqual([], result["errors"])
        self.assertTrue(result["applied"])
        qawl = self.ent()[result["added"][0][1][0]]
        self.assertEqual({"var": self.vid, "value": "partial"}, qawl["ruling"]["value"])
        self.assertEqual(before_map, self.map.read_bytes())
        self.assertIn("value_question:held", self.ent()[self.mid]["tags"])

    def test_new_masala_enum_connects_to_gpt_recast_candidate(self):
        mid = "masala:zakat.b10.jewelry_answer"
        vid = "var:zakat.b10.jewelry_answer.answer"
        operation = {"op": "new_masala", "masala": mid, "for_khilaf": "zakat.huliy", "file": self.part.name,
                     "why": "اختبار اتصال إنشاء المسألة باستخراج مرشّحها",
                     "title": {"ar": "زكاة الحلي", "en": "Jewelry zakat"},
                     "question": {"ar": "ما حكم زكاة الحلي؟", "en": "What is the ruling on jewelry zakat?"},
                     "answer_variable": {"key": "answer", "name": {"ar": "جواب الزكاة", "en": "Zakat answer"},
                                         "values": {"liable": {"ar": "تجب", "en": "Due"},
                                                    "exempt": {"ar": "لا تجب", "en": "Not due"}}}}
        store = curate.Store(self.base, "zakat")
        self.assertTrue(curate.new_masala(store, operation))
        # حفظُ ناتج المنشئ في المثبّت المؤقّت، ليقرأه ingest من الملفات نفسها لا من كائنٍ مصطنع آخر.
        for path, rows in store.files.items():
            fixture._w(path, rows)
        created = self.ent()
        self.assertEqual([vid], created[mid]["variables"])
        self.assertEqual(("enum", "jawab", ["liable", "exempt"]),
                         (created[vid]["type"], created[vid]["role"], created[vid]["values"]))
        self.assertIn(curate.HELD, created[mid]["tags"])
        self.assertFalse(any(r.get("entity") == "Qawl" and r.get("masala_id") == mid for r in created.values()))
        self.assertIn(mid, fixture._r(self.map)[0]["masail"])
        self.assertEqual([], load(self.base).errors)
        excerpt = "وقال أحمد لا تجب الزكاة في حلي الاستعمال المباح"
        source = self.store / "kitab.jsonl"
        fixture._w(source, fixture._r(source) + [{"path": ["كتاب الزكاة"], "page": 12,
                                                "origin": "author", "text": excerpt}])
        body = self.body()
        body.update(masala=mid, page=12)
        body["aqwal"][0].update(value="exempt", bridge_value="LA_TAJIB", excerpt=excerpt)
        result = self.ingest_body(body)
        self.assertTrue(result["applied"])
        self.assertEqual([], result["errors"])
        self.assertEqual(mid, result["added"][0][0])
        entities = self.ent()
        qid = result["added"][0][1][0]
        qawl = entities[qid]
        claim = entities[qawl["claims"][0]]
        self.assertEqual(mid, qawl["masala_id"])
        self.assertEqual({"var": vid, "value": "exempt"}, qawl["ruling"]["value"])
        self.assertEqual(("R0", "R0", "disputed"), (qawl["trust"], claim["trust"], claim["status"]))
        self.assertEqual(("openai:gpt-session", "gpt"), (claim["extractor"]["model"], claim["extractor_family"]))
        self.assertEqual({"models": [], "agree": False}, claim["verifier"])
        self.assertIn(curate.HELD, entities[mid]["tags"])
        row, = fixture._r(self.map)
        self.assertEqual({}, row["links"])
        self.assertEqual(self.row["unlinked"], row["unlinked"])
        self.assertEqual([(mid, qid, "LA_TAJIB")],
                         [(c["masala_id"], c["qawl_id"], c["value"]) for c in row["candidates"]])
        locked = set((self.base / "ids.lock").read_text(encoding="utf-8").split())
        self.assertTrue({mid, vid, qid, claim["id"]} <= locked)
        self.assertEqual([], load(self.base).errors)
        self.assertEqual([], recast._guard_errors(self.paths))


if __name__ == "__main__":
    unittest.main()
