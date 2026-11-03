"""سؤال مصدري محجوب: منشأ قابل للفحص، وكتابة إلحاقية، وإضافة لاحقة صادقة.

كل المدونات والمخازن والملفات الناتجة مؤقتة؛ لا نموذج ولا شبكة ولا إدخال فقهي حي.
"""
import copy
import json
import sqlite3
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import curate, pack, recast, source_question, trust
from fiqhlab_factory.claims import load
from fiqhlab_factory.compile import search
from tests import test_recast as fixture


MID = "masala:faraid.b20.delivery"
VID = "var:faraid.b20.delivery.answer"
SID = "src:kitab"
DAY = "2026-11-03"
WITNESSES = [
    {"path": [fixture.KITAB, "باب تسليم المال"], "page": 20, "origin": "author",
     "text": "وقال مالك في صفة تسليم المال المقسوم يؤخذ من عينه"},
    {"path": [fixture.KITAB, "باب تسليم المال"], "page": 21, "origin": "author",
     "text": "ويعطى كل وارث نصيبه من المال على الصفة المذكورة"},
]


class SourceQuestion(fixture._Base):
    def setUp(self):
        super().setUp()
        fixture._w(self.store / "kitab.jsonl", fixture._r(self.store / "kitab.jsonl") + WITNESSES)
        self.bridge = self.base / "faraid" / "khilaf_map.jsonl"
        fixture._w(self.bridge, [{"entity": "KhilafLink", "code": "khilaf:test", "kind": "khilaf",
                                 "madhahib": ["maliki"], "masail": [], "links": {},
                                 "unlinked": {"maliki": "لا ربط"}, "candidates": []}])
        (self.base / "ids.purged").write_text("text:retired.keep\n", encoding="utf-8")
        self.provenance = self.tmp / "qa" / "curation_source_questions.jsonl"
        patcher = mock.patch.object(source_question, "STORE", self.store)
        patcher.start()
        self.addCleanup(patcher.stop)

    def disk(self):
        return {str(p.relative_to(self.tmp)): p.read_bytes() for p in self.tmp.rglob("*") if p.is_file()}

    def witness(self, seg, sid=SID):
        return {"source_id": sid, "path": list(seg["path"]), "page": seg["page"],
                "excerpt": seg["text"], "excerpt_hash": trust.excerpt_hash(seg["text"]),
                "segment_sha256": source_question.segment_hash(seg),
                **({"vol": seg["vol"]} if "vol" in seg else {})}

    def operation(self, pair=False):
        op = {"op": "new_masala", "masala": MID, "bab_id": "bab:faraid", "file": "p10.jsonl",
              "why": "سؤال قيمة مصدرية مستقل؛ لا قسمة ولا وجه جسر",
              "title": {"ar": "صفة تسليم المال المقسوم", "en": "Delivery of divided property"},
              "question": {"ar": "ما صفة تسليم المال المقسوم؟", "en": "How is divided property delivered?"},
              "answer_variable": {"key": "answer", "name": {"ar": "صفة التسليم", "en": "Delivery form"},
                                  "values": {"in_kind": {"ar": "من عينه", "en": "In kind"},
                                             "in_value": {"ar": "من قيمته", "en": "By value"}}},
              "source_question": {"version": 1, "researched_at": DAY, "researcher": "باحث الاختبار",
                                  "witnesses": [self.witness(s) for s in WITNESSES[:2 if pair else 1]],
                                  "duplicate_search": {"snapshot": "", "queries": ["تسليم المال"],
                                                       "candidates": [], "reviewed_by": "مراجع الاختبار",
                                                       "reviewed_at": DAY,
                                                       "summary": "فحص المدونة والقفل؛ لا مسألة مطابقة"}}}
        return self.refresh(op)

    def refresh(self, op):
        report = op["source_question"]["duplicate_search"]
        report["snapshot"] = source_question.snapshot(self.base)
        report["candidates"] = [{"masala": mid, "decision": "distinct",
                                 "why": "سؤال قائم يختلف في محل الجواب والقيد عن السؤال المقترح"}
                                for mid in source_question.candidates(curate.Store(self.base, "faraid"), op)]
        return op

    def apply_source(self, op=None):
        return curate.apply([op or self.operation()], base=self.base, queue_path=self.queue, stamp=DAY)

    def reject(self, op):
        before = self.disk()
        store = curate.Store(self.base, "faraid")
        memory = copy.deepcopy((store.files, store.taken))
        with self.assertRaises(SystemExit) as error:
            curate.new_masala(store, op)
        self.assertTrue(str(error.exception).strip(), "الرفض يحتاج سببًا مقروءًا")
        self.assertEqual(memory, (store.files, store.taken), "الرفض غيّر ذاكرة الكيانات")
        self.assertEqual(before, self.disk(), "الرفض غيّر ملفًا")
        with self.assertRaises(SystemExit):
            self.apply_source(op)
        self.assertEqual(before, self.disk(), "apply كتب أثرًا رغم الرفض")

    def add_answer(self, pair=False, **over):
        qawl = {"who": "مالك", "madhhab": "maliki", "hukm": "THABIT", "conditions": {"const": True},
                "value": "in_kind", **({"excerpts": [s["text"] for s in WITNESSES]} if pair
                                       else {"excerpt": WITNESSES[0]["text"]})}
        qawl.update(over)
        return {"masala": MID, "add": True, "source": SID, "page": 20, "kitab": fixture.KITAB,
                "why": "إضافة شاهد مصدري إلى السؤال المحجوب", "aqwal": [qawl]}

    def ingest_source(self, answer=None, dry=False):
        if answer is not None:
            self.answer(answer)
        return recast.ingest("faraid", self.answers, self.paths, stamp=DAY, dry_run=dry,
                             proposal_model="openai:gpt-session")

    def test_single_witness_creates_only_held_masala_answer_and_machine_texts(self):
        before = self.ent()
        disk = self.disk()
        result = self.apply_source()
        entities = self.ent()
        added = {i: e for i, e in entities.items() if i not in before}
        self.assertEqual({"Masala", "Variable", "Text"}, {e["entity"] for e in added.values()})
        self.assertEqual(12, len(added))
        self.assertEqual([VID], entities[MID]["variables"])
        self.assertIn(curate.HELD, entities[MID]["tags"])
        self.assertEqual(1, len([t for t in entities[MID]["tags"] if t.startswith("source_question:")]))
        self.assertIn("new_value_answer:" + VID, entities[MID]["tags"])
        self.assertEqual(("enum", "jawab", ["in_kind", "in_value"]),
                         (entities[VID]["type"], entities[VID]["role"], entities[VID]["values"]))
        texts = [e for e in added.values() if e["entity"] == "Text"]
        self.assertEqual(10, len(texts))
        for key in {t["key"] for t in texts}:
            self.assertEqual({"ar", "en"}, {t["lang"] for t in texts if t["key"] == key})
        self.assertTrue(all(t["provenance"] == "machine" for t in texts))
        self.assertEqual([], load(self.base).errors)
        self.assertEqual(before, {i: entities[i] for i in before})
        after = self.disk()
        changed = {name for name in disk if disk[name] != after.get(name)}
        self.assertEqual({"claims/faraid/p10.jsonl"}, changed)
        self.assertEqual({"qa/curation_source_questions.jsonl"}, set(after) - set(disk))
        self.assertTrue(result["new_masail"])

    def test_pair_runs_real_locus_and_boundary_guards_without_creating_loci(self):
        old_loci = {r["id"] for r in self.ent().values() if r["entity"] == "Locus"}
        with mock.patch.object(source_question, "verify_locus", wraps=trust.verify_locus) as verify, \
                mock.patch.object(source_question, "pair_problem", wraps=trust.pair_problem) as pair:
            self.apply_source(self.operation(pair=True))
        self.assertGreaterEqual(verify.call_count, 2)
        self.assertGreaterEqual(pair.call_count, 1)
        self.assertEqual(old_loci, {r["id"] for r in self.ent().values() if r["entity"] == "Locus"})

    def test_existing_line_bytes_blank_lines_and_bridge_stay_unchanged(self):
        raw = self.part.read_text(encoding="utf-8").splitlines()
        before = ("\n" + "\n".join("  " + line + "  " for line in raw) + "\n\n").encode("utf-8")
        self.part.write_bytes(before)
        bridge = self.bridge.read_bytes()
        self.apply_source()
        self.assertTrue(self.part.read_bytes().startswith(before))
        self.assertEqual(bridge, self.bridge.read_bytes())

    def test_identical_replay_is_byte_noop_even_after_corpus_snapshot_changes(self):
        op = self.operation()
        self.apply_source(op)
        self.assertNotEqual(op["source_question"]["duplicate_search"]["snapshot"],
                            source_question.snapshot(self.base))
        before = self.disk()
        self.apply_source(op)
        self.assertEqual(before, self.disk())
        store = curate.Store(self.base, "faraid")
        self.assertFalse(curate.new_masala(store, op))

    def test_replay_after_added_qawl_preserves_history_and_hold(self):
        op = self.operation()
        self.apply_source(op)
        self.assertTrue(self.ingest_source(self.add_answer())["applied"])
        before = self.disk()
        self.apply_source(op)
        self.assertEqual(before, self.disk())

    def test_replay_never_reinstates_a_later_removed_hold_or_old_question(self):
        op = self.operation()
        self.apply_source(op)
        rows = fixture._r(self.part)
        for row in rows:
            if row.get("id") == MID:
                row["tags"].remove(curate.HELD)
            if row.get("id") == "text:faraid.b20.delivery.q.ar":
                row["body"] = "ما صيغة السؤال بعد مراجعة لاحقة؟"
        fixture._w(self.part, rows)
        before = self.disk()
        try:
            self.apply_source(op)
        except SystemExit as error:
            self.assertTrue(str(error))
        self.assertEqual(before, self.disk())

    def test_changed_replay_definition_and_enum_order_are_rejected(self):
        op = self.operation()
        self.apply_source(op)
        for change in ("question", "label", "order", "witness", "title", "why"):
            altered = copy.deepcopy(op)
            if change == "question":
                altered["question"]["ar"] = "كيف يسلم المال المقسوم؟"
            elif change == "label":
                altered["answer_variable"]["values"]["in_kind"]["en"] = "Property itself"
            elif change == "order":
                altered["answer_variable"]["values"] = dict(reversed(list(altered["answer_variable"]["values"].items())))
            elif change == "witness":
                altered["source_question"]["witnesses"] = [self.witness(WITNESSES[1])]
            elif change == "title":
                altered["title"]["en"] = "A different title"
            else:
                altered["why"] = "سبب جديد لا يبدل الأصل المسجل"
            with self.subTest(change=change):
                self.reject(altered)

    def test_no_origin_empty_origin_and_mixed_origins_are_atomic_refusals(self):
        for value in (None, {}, [], "source"):
            op = self.operation()
            op["source_question"] = value
            with self.subTest(value=value):
                self.reject(op)
        op = self.operation()
        del op["source_question"]
        self.reject(op)
        for extra in ({"split_from": fixture.M}, {"for_khilaf": "khilaf:test"},
                      {"split_from": fixture.M, "for_khilaf": "khilaf:test"},
                      {"bridge": "khilaf:test@maliki"}, {"bridge_value": "in_kind"}):
            with self.subTest(extra=extra):
                self.reject(dict(self.operation(), **extra))

    def test_missing_answer_and_unknown_operation_fields_are_rejected(self):
        op = self.operation()
        del op["answer_variable"]
        self.reject(op)
        for key, value in (("verified", True), ("verifier", {"models": ["human:test"]}),
                           ("trust", "R4"), ("scope_key", "new_name")):
            with self.subTest(key=key):
                self.reject(dict(self.operation(), **{key: value}))

    def test_required_provenance_fields_and_unknown_attestation_are_rejected(self):
        for field in ("version", "researched_at", "researcher", "witnesses", "duplicate_search"):
            op = self.operation()
            del op["source_question"][field]
            with self.subTest(field=field):
                self.reject(op)
        for field, value in (("version", 2), ("researched_at", "yesterday"), ("researcher", " "),
                             ("verified", True), ("extractor", {"model": "deterministic:corroborate"})):
            op = self.operation()
            op["source_question"][field] = value
            with self.subTest(field=field, value=value):
                self.reject(op)

    def test_bab_file_pack_and_reason_are_explicit(self):
        for field, value in (("bab_id", "bab:missing"), ("bab_id", "bab:zakat"), ("bab_id", None),
                             ("file", "missing.jsonl"), ("file", "../common/sources.jsonl"),
                             ("file", str(self.part)), ("file", None),
                             ("masala", "masala:zakat.b20.delivery"), ("why", " ")):
            with self.subTest(field=field, value=value):
                self.reject(dict(self.operation(), **{field: value}))

    def test_parent_relative_pack_is_rejected_before_store_or_any_write(self):
        op = self.operation()
        before = self.disk()
        for name in ("..", "../faraid"):
            with self.subTest(pack=name), mock.patch.object(curate, "Store") as store:
                with self.assertRaises(SystemExit):
                    curate.apply([op], pack=name, base=self.base, queue_path=self.queue, stamp=DAY)
                store.assert_not_called()
                self.assertEqual(before, self.disk())

    def test_locus_fields_registered_source_and_exact_segment_are_required(self):
        changes = [("source_id", "src:missing"), ("path", ["كتاب لا يوجد"]), ("path", []),
                   ("page", "20"), ("page", True), ("page", 99), ("vol", 2),
                   ("excerpt", "هذا النص ليس في المخزن قط"), ("excerpt_hash", "sha256:" + "0" * 64),
                   ("segment_sha256", "sha256:" + "0" * 64), ("verified", True),
                   ("verifier", {"agree": True}), ("rank", "R4")]
        for field, value in changes:
            op = self.operation()
            op["source_question"]["witnesses"][0][field] = value
            with self.subTest(field=field, value=value):
                self.reject(op)
        for field in ("source_id", "path", "page", "excerpt", "excerpt_hash", "segment_sha256"):
            op = self.operation()
            del op["source_question"]["witnesses"][0][field]
            with self.subTest(missing=field):
                self.reject(op)

    def test_normalization_equal_store_edit_invalidates_raw_segment_fingerprint(self):
        op = self.operation()
        segments = fixture._r(self.store / "kitab.jsonl")
        for seg in segments:
            if seg["page"] == 20:
                seg["text"] = seg["text"].replace("مالك", "مَالِك")
        fixture._w(self.store / "kitab.jsonl", segments)
        self.assertIsNone(trust.verify_locus(op["source_question"]["witnesses"][0], segments))
        self.reject(op)

    def test_ambiguous_author_segments_are_rejected_even_with_one_selected_hash(self):
        op = self.operation()
        segs = fixture._r(self.store / "kitab.jsonl")
        segs.append(dict(WITNESSES[0], text="مقدمة " + WITNESSES[0]["text"]))
        fixture._w(self.store / "kitab.jsonl", segs)
        self.reject(op)

    def test_footnote_and_other_work_witnesses_are_rejected_by_real_guard(self):
        for origin in ("modern_addition", "other_work"):
            seg = dict(WITNESSES[0], origin=origin)
            existing = [s for s in fixture._r(self.store / "kitab.jsonl") if s["page"] != 20]
            fixture._w(self.store / "kitab.jsonl", existing + [seg])
            op = self.operation()
            op["source_question"]["witnesses"] = [self.witness(seg)]
            with self.subTest(origin=origin):
                self.reject(op)

    def test_boundary_pair_requires_two_complete_consecutive_ordered_witnesses(self):
        cases = [[], [None], [self.witness(WITNESSES[0]), None],
                 [self.witness(s) for s in reversed(WITNESSES)],
                 [self.witness(WITNESSES[0])] * 3]
        for witnesses in cases:
            op = self.operation()
            op["source_question"]["witnesses"] = witnesses
            with self.subTest(witnesses=witnesses):
                self.reject(op)
        op = self.operation(pair=True)
        op["source_question"]["witnesses"][1]["page"] = 22
        self.reject(op)

    def test_pair_with_another_source_book_or_volume_is_rejected(self):
        original = fixture._r(self.store / "kitab.jsonl")
        common = self.base / "common" / "sources.jsonl"
        for change in ("source", "book", "volume"):
            seg = copy.deepcopy(WITNESSES[1])
            sid = SID
            if change == "source":
                sid = "src:other"
                source = next(r for r in fixture._r(common) if r.get("id") == SID)
                if not any(r.get("id") == sid for r in fixture._r(common)):
                    fixture._w(common, fixture._r(common) + [dict(source, id=sid)])
                fixture._w(self.store / "other.jsonl", [seg])
            elif change == "book":
                seg["path"] = ["كتاب الحج", "باب تسليم المال"]
            else:
                seg["vol"] = 2
            fixture._w(self.store / "kitab.jsonl", [s for s in original if s["page"] != 21] + [seg])
            op = self.operation(pair=True)
            op["source_question"]["witnesses"][1] = self.witness(seg, sid)
            with self.subTest(change=change):
                self.reject(self.refresh(op))

    def test_pair_far_from_page_boundary_cannot_use_corroboration_exception(self):
        seg = dict(WITNESSES[0], text=WITNESSES[0]["text"] + " كلام" * 100)
        fixture._w(self.store / "kitab.jsonl", [s for s in fixture._r(self.store / "kitab.jsonl")
                                              if s["page"] != 20] + [seg])
        op = self.operation(pair=True)
        op["source_question"]["witnesses"][0]["segment_sha256"] = source_question.segment_hash(seg)
        self.reject(op)
        op["source_question"]["extractor"] = {"model": "deterministic:corroborate_sheet"}
        self.reject(op)

    def test_question_and_answer_guards_do_not_accept_compound_or_malformed_inputs(self):
        for question in ("هل يسلم المال؟", "ما صفة التسليم", "ما الصفة؟ وما السبب؟",
                         "ما الصفة وهل يجب؟", "ما صفة التسليم؛ وكم النصيب؟", "", ["سؤال"]):
            op = self.operation()
            op["question"]["ar"] = question
            with self.subTest(question=question):
                self.reject(op)
        for field in ("title", "question"):
            for lang in ("ar", "en"):
                op = self.operation()
                del op[field][lang]
                with self.subTest(field=field, lang=lang):
                    self.reject(op)
        for spec in (None, {}, [], ["ليس تعريفًا"], {"key": "answer", "name": {}, "values": {}},
                     dict(self.operation()["answer_variable"], role="shart"),
                     dict(self.operation()["answer_variable"], key="../answer")):
            op = self.operation()
            op["answer_variable"] = spec
            with self.subTest(spec=spec):
                self.reject(op)

    def test_each_generated_identifier_and_purged_identifier_are_reserved(self):
        ids = [MID, VID, "text:faraid.b20.delivery.q.ar",
               "text:faraid.b20.delivery.answer.name.value.in_kind.en"]
        for filename in ("ids.lock", "ids.purged"):
            path = self.base / filename
            original = path.read_bytes()
            for ident in ids:
                path.write_bytes(original + (ident + "\n").encode())
                with self.subTest(filename=filename, ident=ident):
                    self.reject(self.operation())
            path.write_bytes(original)

    def test_snapshot_covers_other_packs_lock_purged_and_retirement_changes(self):
        for change in ("lock", "purged", "retire", "other_pack"):
            op = self.operation()
            if change in ("lock", "purged"):
                p = self.base / ("ids.lock" if change == "lock" else "ids.purged")
                p.write_text(p.read_text(encoding="utf-8") + "text:old.changed\n", encoding="utf-8")
            elif change == "retire":
                rows = fixture._r(self.part)
                next(r for r in rows if r.get("id") == fixture.M)["status"] = "retired"
                fixture._w(self.part, rows)
            else:
                fixture._w(self.base / "zakat" / "other.jsonl", [])
            with self.subTest(change=change):
                self.assertNotEqual(op["source_question"]["duplicate_search"]["snapshot"],
                                    source_question.snapshot(self.base))
                self.reject(op)

    def test_candidate_search_includes_live_held_retired_and_rehome_history(self):
        for state in ("live", "held", "retired", "rehome"):
            rows = fixture._r(self.part)
            m = next(r for r in rows if r.get("id") == fixture.M)
            m["status"] = "retired" if state == "retired" else "active"
            m["tags"] = [curate.HELD] if state == "held" else []
            if state == "rehome":
                for r in rows:
                    if r.get("entity") == "Claim":
                        r["status"] = "retired"
                        r["history"] = ["2026-11-02 نُقل القول إلى مسألة أخرى"]
            fixture._w(self.part, rows)
            op = self.operation()
            op["source_question"]["witnesses"] = [self.witness(fixture._r(self.store / "kitab.jsonl")[0])]
            op = self.refresh(op)
            with self.subTest(state=state):
                self.assertIn(fixture.M, source_question.candidates(curate.Store(self.base, "faraid"), op))
                omitted = copy.deepcopy(op)
                omitted["source_question"]["duplicate_search"]["candidates"] = []
                self.reject(omitted)

    def test_shared_page_candidate_can_be_distinct_with_reviewed_reason(self):
        op = self.operation()
        op["source_question"]["witnesses"] = [self.witness(fixture._r(self.store / "kitab.jsonl")[0])]
        self.refresh(op)
        self.assertEqual([fixture.M], [c["masala"] for c in op["source_question"]["duplicate_search"]["candidates"]])
        before = copy.deepcopy(self.ent()[fixture.M])
        self.apply_source(op)
        self.assertEqual(before, self.ent()[fixture.M])

    def test_candidate_report_needs_complete_review_and_no_unresolved_case(self):
        op = self.operation()
        op["source_question"]["duplicate_search"]["queries"] = ["المبعض"]
        self.refresh(op)
        self.assertTrue(op["source_question"]["duplicate_search"]["candidates"])
        for field, value in (("decision", "ambiguous"), ("decision", "same"), ("why", " ")):
            bad = copy.deepcopy(op)
            bad["source_question"]["duplicate_search"]["candidates"][0][field] = value
            with self.subTest(field=field):
                self.reject(bad)
        for field, value in (("queries", []), ("queries", [" "]), ("reviewed_by", ""),
                             ("reviewed_at", "not-a-date"), ("summary", ""), ("candidates", [])):
            bad = copy.deepcopy(op)
            bad["source_question"]["duplicate_search"][field] = value
            with self.subTest(field=field):
                self.reject(bad)

    def test_exact_question_in_another_pack_cannot_be_approved_as_distinct(self):
        op = self.operation()
        other = "masala:zakat.same_question"
        fixture._w(self.base / "zakat" / "same.jsonl", [
            {"entity": "Masala", "id": other, "bab_id": "bab:faraid", "title_key": "text:zakat.same.title",
             "question_key": "text:zakat.same.q", "status": "retired", "variables": [], "tags": [curate.HELD]},
            dict(fixture._text(other, "text:zakat.same.title", "سؤال من مصدر آخر"), kind="title"),
            dict(fixture._text(other, "text:zakat.same.q", op["question"]["ar"].replace("صفة", "صِفَة")),
                 kind="question"),
        ])
        self.refresh(op)
        self.assertIn(other, [c["masala"] for c in op["source_question"]["duplicate_search"]["candidates"]])
        self.reject(op)

    def test_same_definition_under_new_identifier_and_changed_query_stays_duplicate(self):
        op = self.operation()
        self.apply_source(op)
        for change_wording in (False, True):
            other = copy.deepcopy(op)
            other["masala"] = "masala:faraid.b20.delivery_copy"
            other["source_question"]["duplicate_search"]["queries"] = ["لفظ غير موجود"]
            if change_wording:
                other["question"]["ar"] = "كيف تسلم حصص المال؟"
            self.refresh(other)
            self.assertIn(MID, [c["masala"] for c in other["source_question"]["duplicate_search"]["candidates"]])
            if not change_wording:
                self.reject(other)
            else:
                other["source_question"]["duplicate_search"]["candidates"] = []
                self.reject(other)

    def test_provenance_removed_or_changed_prevents_successful_replay(self):
        op = self.operation()
        self.apply_source(op)
        raw = self.provenance.read_bytes()
        self.provenance.write_bytes(b"")
        self.reject(op)
        self.provenance.write_bytes(raw.replace("باحث الاختبار".encode(), "كاتب آخر".encode()))
        self.reject(op)

    def test_new_source_operation_refuses_mixed_batch_before_any_write(self):
        op = self.operation()
        before = self.disk()
        for ops in ([{"op": "hold", "masala": fixture.M, "why": "اختبار"}, op],
                    [op, {"op": "new_masala", "masala": "masala:faraid.invalid"}]):
            with self.subTest(ops=ops), self.assertRaises(SystemExit):
                curate.apply(ops, base=self.base, queue_path=self.queue, stamp=DAY)
            self.assertEqual(before, self.disk())

    def test_write_failure_rolls_back_both_data_and_success_record(self):
        op = self.operation()
        before = self.disk()
        real_replace = source_question.os.replace
        calls = []

        def failing_once(src, dst):
            calls.append(str(dst))
            if len(calls) == 2:
                raise OSError("عطل كتابة اختباري بعد استبدال ملف واحد")
            return real_replace(src, dst)

        with mock.patch.object(source_question.os, "replace", side_effect=failing_once):
            with self.assertRaises((OSError, SystemExit)):
                self.apply_source(op)
        self.assertGreaterEqual(len(calls), 2)
        self.assertEqual(before, self.disk())
        self.apply_source(op)
        self.assertIn(MID, self.ent())

    def test_failed_rollback_keeps_original_backup_and_reports_no_success(self):
        op = self.operation()
        old_part = self.part.read_bytes()
        old_queue = self.queue.read_bytes()
        old_lock = (self.base / "ids.lock").read_bytes()
        real_replace = source_question.os.replace
        calls = []

        def fail_commit_and_restore(src, dst):
            calls.append((Path(src), Path(dst)))
            if len(calls) in (2, 3):
                raise OSError("عطل اختبار في الالتزام ثم الاستعادة")
            return real_replace(src, dst)

        with mock.patch.object(source_question.os, "replace", side_effect=fail_commit_and_restore):
            with self.assertRaises(SystemExit) as failure:
                self.apply_source(op)
        self.assertEqual(3, len(calls))
        self.assertIn("إخفاق استعادة", str(failure.exception))
        self.assertIn("لا نجاح", str(failure.exception))
        backups = list(self.tmp.rglob(".source-question-backup-*"))
        self.assertEqual(1, len(backups))
        self.assertEqual(old_part, backups[0].read_bytes())
        self.assertIn(str(backups[0]), str(failure.exception))
        self.assertNotEqual(old_part, self.part.read_bytes())
        self.assertFalse(self.provenance.exists(), "لا يكتب سجل نجاح بعد استعادة فاشلة")
        self.assertEqual(old_queue, self.queue.read_bytes())
        self.assertEqual(old_lock, (self.base / "ids.lock").read_bytes())

    def test_non_alphabetic_enum_order_survives_plan_replay_and_recast(self):
        op = self.operation()
        op["answer_variable"]["values"] = {"z_kind": {"ar": "من عينه", "en": "In kind"},
                                             "a_value": {"ar": "من قيمته", "en": "By value"}}
        self.apply_source(op)
        self.assertEqual(["z_kind", "a_value"], self.ent()[VID]["values"])
        saved = fixture._r(self.provenance)[0]
        self.assertEqual(["z_kind", "a_value"], list(saved["answer_variable"]["values"]))
        before = self.disk()
        self.apply_source(op)
        self.assertEqual(before, self.disk())
        result = self.ingest_source(self.add_answer(value="z_kind"))
        self.assertTrue(result["applied"], result)
        q = self.ent()[result["added"][0][1][0]]
        self.assertEqual({"var": VID, "value": "z_kind"}, q["ruling"]["value"])
        self.assertEqual(["z_kind", "a_value"], self.ent()[VID]["values"])

    def test_cli_dry_run_validates_on_copy_without_any_source_state(self):
        plan = self.tmp / "plan.jsonl"
        fixture._w(plan, [self.operation()])
        before = self.disk()
        with mock.patch.object(curate, "ROOT", self.tmp), mock.patch.object(curate, "QUEUE", self.queue):
            self.assertEqual(0, curate.main(["apply", "faraid", "--plan", str(plan), "--dry-run"]))
        self.assertEqual(before, self.disk())

    def test_cli_dry_run_of_already_applied_plan_copies_provenance_and_is_noop(self):
        op = self.operation()
        self.apply_source(op)
        plan = self.tmp / "plan.jsonl"
        fixture._w(plan, [op])
        before = self.disk()
        with mock.patch.object(curate, "ROOT", self.tmp), mock.patch.object(curate, "QUEUE", self.queue):
            self.assertEqual(0, curate.main(["apply", "faraid", "--plan", str(plan), "--dry-run"]))
        self.assertEqual(before, self.disk())

    def test_invalid_last_source_operation_does_not_commit_first_operation(self):
        op = self.operation()
        broken = copy.deepcopy(op)
        broken["masala"] = "masala:faraid.b20.broken"
        broken["source_question"]["witnesses"][0]["excerpt_hash"] = "invalid"
        before = self.disk()
        with self.assertRaises(SystemExit):
            curate.apply([op, broken], base=self.base, queue_path=self.queue, stamp=DAY)
        self.assertEqual(before, self.disk())

    def test_precommit_guard_failure_does_not_create_data_or_success_plan(self):
        op = self.operation()
        before = self.disk()
        real_guard = curate._guards

        def guard(corpus):
            return real_guard(corpus) + (["رفض حارس اختباري للسؤال الجديد"] if MID in corpus.entities else [])

        with mock.patch.object(curate, "_guards", side_effect=guard), self.assertRaises(SystemExit):
            self.apply_source(op)
        self.assertEqual(before, self.disk())

    def test_source_change_during_staged_guard_is_rechecked_before_any_commit(self):
        op = self.operation()
        before = self.disk()
        real_guard = curate._guards
        source = self.store / "kitab.jsonl"
        changes = []

        def change_source_during_guard(corpus):
            if MID in corpus.entities and not changes:
                segments = fixture._r(source)
                witness = next(s for s in segments if s["page"] == 20)
                witness["text"] = witness["text"].replace("مالك", "مَالِك")
                fixture._w(source, segments)
                changes.append(source.read_bytes())
            return real_guard(corpus)

        with mock.patch.object(curate, "_guards", side_effect=change_source_during_guard):
            with self.assertRaises(SystemExit):
                self.apply_source(op)
        self.assertEqual(1, len(changes), "الاختبار بدّل المخزن أثناء حارس النسخة الجديدة")
        self.assertNotEqual(before["store/kitab.jsonl"], changes[0])
        self.assertEqual({**before, "store/kitab.jsonl": changes[0]}, self.disk(),
                         "لا يتغير إلا المخزن الذي بدله الاختبار؛ لا التزام claims أو خطة نجاح أو طابور أو قفل")

    def test_source_file_symlink_and_provenance_symlink_are_rejected(self):
        op = self.operation()
        source = self.store / "kitab.jsonl"
        saved = self.tmp / "saved_source.jsonl"
        source.rename(saved)
        source.symlink_to(saved)
        self.reject(op)
        source.unlink()
        saved.rename(source)
        external = self.tmp / "untrusted_plan.jsonl"
        external.write_bytes(b"")
        self.provenance.symlink_to(external)
        self.reject(op)

    def test_missing_registered_source_store_is_rejected(self):
        op = self.operation()
        (self.store / "kitab.jsonl").rename(self.store / "missing_kitab.jsonl")
        self.reject(op)

    def test_recast_gpt_addition_is_r0_disputed_unverified_and_described_truthfully(self):
        self.apply_source()
        before = copy.deepcopy(self.ent())
        bridge = self.bridge.read_bytes()
        result = self.ingest_source(self.add_answer())
        self.assertTrue(result["applied"], result)
        self.assertEqual([], result["errors"])
        qid = result["added"][0][1][0]
        entities = self.ent()
        q = entities[qid]
        claim = entities[q["claims"][0]]
        self.assertEqual(("R0", "R0", "disputed", "gpt", "openai:gpt-session", recast.ADD_VERSION),
                         (q["trust"], claim["trust"], claim["status"], claim["extractor_family"],
                          claim["extractor"]["model"], claim["extractor"]["version"]))
        self.assertEqual({"models": [], "agree": False}, claim["verifier"])
        self.assertEqual({"var": VID, "value": "in_kind"}, q["ruling"]["value"])
        phrase = "أُضيف قول من شاهد مصدري إلى مسألة محجوبة"
        self.assertIn(phrase, claim["history"][0])
        item = next(r for r in fixture._r(self.queue) if r.get("qawl") == qid)
        self.assertIn(phrase, item["verifier"]["why"])
        self.assertNotIn("معسكر", claim["history"][0] + item["verifier"]["why"])
        self.assertEqual(before, {i: entities[i] for i in before})
        self.assertEqual(bridge, self.bridge.read_bytes())
        self.assertIn(curate.HELD, entities[MID]["tags"])
        self.assertIn(qid, recast.born(self.paths))
        snapshot = self.disk()
        self.assertFalse(recast.finalize("faraid", self.paths, dry_run=True, stamp=DAY)["applied"])
        self.assertEqual(snapshot, self.disk())
        self.assertFalse(self.ingest_source()["applied"])
        self.assertEqual(snapshot, self.disk())

    def test_recast_pair_keeps_one_claim_and_two_loci(self):
        self.apply_source(self.operation(pair=True))
        result = self.ingest_source(self.add_answer(pair=True))
        self.assertTrue(result["applied"], result)
        q = self.ent()[result["added"][0][1][0]]
        self.assertEqual(1, len(q["claims"]))
        claim = self.ent()[q["claims"][0]]
        self.assertEqual([20, 21], [self.ent()[lid]["page"] for lid in claim["locus_ids"]])
        self.assertEqual([], trust.pair_guard(load(self.base), self.store))

    def test_recast_json_cannot_forge_identity_rank_or_verification(self):
        self.apply_source()
        forged = {"proposal_model": "anthropic:claude-agent", "extractor_family": "claude",
                  "extractor": {"model": "anthropic:claude-agent"}, "trust": "R4", "status": "active",
                  "verifier": {"models": ["human:مزوّر"], "agree": True}}
        answer = self.add_answer(**forged)
        answer.update(forged)
        result = self.ingest_source(answer)
        self.assertTrue(result["applied"], result)
        q = self.ent()[result["added"][0][1][0]]
        claim = self.ent()[q["claims"][0]]
        self.assertEqual(("R0", "R0", "disputed", "gpt", "openai:gpt-session"),
                         (q["trust"], claim["trust"], claim["status"], claim["extractor_family"],
                          claim["extractor"]["model"]))
        self.assertEqual({"models": [], "agree": False}, claim["verifier"])

    def test_recast_source_tag_without_matching_plan_is_not_trusted(self):
        self.apply_source()
        self.provenance.write_bytes(b"")
        self.answer(self.add_answer())
        before = self.disk()
        result = self.ingest_source()
        self.assertTrue(result["errors"])
        self.assertFalse(result["applied"])
        self.assertEqual(before, self.disk())

    def test_recast_refuses_changed_title_metadata_without_any_write(self):
        self.apply_source()
        original = fixture._r(self.part)
        for field, value in (("key", "text:faraid.changed.title"), ("owner_ref", fixture.M),
                             ("provenance", "machine+verified")):
            rows = copy.deepcopy(original)
            title = next(r for r in rows if r.get("id") == "text:faraid.b20.delivery.title.ar")
            title[field] = value
            fixture._w(self.part, rows)
            self.answer(self.add_answer())
            before = self.disk()
            with self.subTest(field=field):
                result = self.ingest_source()
                self.assertTrue(result["errors"])
                self.assertFalse(result["applied"])
                self.assertEqual(before, self.disk())

    def test_later_addition_from_another_source_uses_same_truthful_description(self):
        self.apply_source()
        self.assertTrue(self.ingest_source(self.add_answer())["applied"])
        common = self.base / "common" / "sources.jsonl"
        source = next(r for r in fixture._r(common) if r.get("id") == SID)
        fixture._w(common, fixture._r(common) + [dict(source, id="src:later")])
        segment = dict(WITNESSES[0], text="وقال الشافعي في صفة تسليم المال المقسوم يؤخذ من عينه")
        fixture._w(self.store / "later.jsonl", [segment])
        answer = self.add_answer(who="الشافعي", madhhab="shafii", excerpt=segment["text"])
        answer["source"] = "src:later"
        result = self.ingest_source(answer)
        self.assertTrue(result["applied"], result)
        q = self.ent()[result["added"][0][1][0]]
        claim = self.ent()[q["claims"][0]]
        self.assertIn("أُضيف قول من شاهد مصدري إلى مسألة محجوبة", claim["history"][0])
        self.assertNotIn("أول", claim["history"][0])

    def test_first_add_from_another_valid_source_and_page_keeps_origin_and_trust_limits(self):
        self.apply_source()
        original_masala = copy.deepcopy(self.ent()[MID])
        original_provenance = self.provenance.read_bytes()
        common = self.base / "common" / "sources.jsonl"
        source = next(r for r in fixture._r(common) if r.get("id") == SID)
        fixture._w(common, fixture._r(common) + [dict(source, id="src:first_other")])
        segment = {"path": [fixture.KITAB, "باب آخر"], "page": 31, "origin": "author",
                   "text": "وقال مالك يعطى الوارث نصيبه من عين المال المقسوم"}
        fixture._w(self.store / "first_other.jsonl", [segment])
        answer = self.add_answer(excerpt=segment["text"])
        answer.update(source="src:first_other", page=31)
        result = self.ingest_source(answer)
        self.assertTrue(result["applied"], result)
        self.assertEqual([], result["errors"])
        q = self.ent()[result["added"][0][1][0]]
        claim = self.ent()[q["claims"][0]]
        locus = self.ent()[claim["locus_ids"][0]]
        self.assertEqual(("src:first_other", 31), (locus["source_id"], locus["page"]))
        self.assertEqual(("R0", "R0", "disputed", "gpt", "openai:gpt-session"),
                         (q["trust"], claim["trust"], claim["status"], claim["extractor_family"],
                          claim["extractor"]["model"]))
        self.assertEqual({"models": [], "agree": False}, claim["verifier"])
        self.assertEqual(original_masala, self.ent()[MID])
        self.assertIn(curate.HELD, self.ent()[MID]["tags"])
        self.assertEqual(original_provenance, self.provenance.read_bytes())

    def test_answer_flag_cannot_relabel_legacy_add_history(self):
        rows = fixture._r(self.part)
        next(r for r in rows if r.get("id") == fixture.M)["tags"] = ["camp_lost:held"]
        fixture._w(self.part, rows)
        answer = {"masala": fixture.M, "add": True, "source": SID, "page": 10, "kitab": fixture.KITAB,
                  "why": "معسكر ساقط عند الاستخراج", "source_question": self.operation()["source_question"],
                  "aqwal": [{"who": "ابو ثور", "madhhab": "other", "hukm": "JAIZ",
                             "conditions": {"const": True}, "excerpt": "وبه قال ابو ثور"}]}
        result = self.ingest_source(answer)
        self.assertTrue(result["applied"], result)
        q = self.ent()[result["added"][0][1][0]]
        claim = self.ent()[q["claims"][0]]
        expected = (f"{DAY} {recast.ADD_MARK} في {fixture.M} (openai:gpt-session، {recast.ADD_VERSION})"
                    " — معسكر ساقط عند الاستخراج — ينتظر تحكيماً أعمى")
        self.assertEqual(expected, claim["history"][0])
        item = next(r for r in fixture._r(self.queue) if r.get("qawl") == q["id"])
        self.assertEqual("معسكرٌ ساقطٌ كُتب من نصّ المخزن ولم يُدقَّق بعد — يُحكَّم بورقةٍ عمياء",
                         item["verifier"]["why"])

    def test_recast_bad_value_hukm_condition_and_excerpt_leave_only_created_skeleton(self):
        self.apply_source()
        for over in ({"value": None}, {"value": "unknown"}, {"hukm": "LA_YAJUZ"}, {"hukm": "UNKNOWN"},
                     {"hukm": "SABAB"}, {"conditions": {"var": "answer", "op": "eq", "value": "in_kind"}},
                     {"who": ""}, {"excerpt": "نص جرى تصحيحه وليس في المخزن"}):
            self.answer(self.add_answer(**over))
            before = self.disk()
            with self.subTest(over=over):
                result = self.ingest_source()
                self.assertTrue(result["errors"])
                self.assertFalse(result["applied"])
                self.assertEqual(before, self.disk())
                self.assertFalse([q for q in self.ent().values() if q.get("masala_id") == MID])

    def test_recast_signature_still_refuses_same_holder_hukm_condition_with_other_value(self):
        self.apply_source()
        self.assertTrue(self.ingest_source(self.add_answer())["applied"])
        self.answer(self.add_answer(value="in_value"))
        before = self.disk()
        result = self.ingest_source()
        self.assertTrue(any("مكرَّر" in e for e in result["errors"]), result)
        self.assertFalse(result["applied"])
        self.assertEqual(before, self.disk())

    def test_held_question_and_addition_are_absent_from_graph_sqlite_fts_and_manifest_counts(self):
        before = pack.pack_corpus("faraid", base=self.base)
        old_graph = pack._lines(before)
        self.apply_source()
        result = self.ingest_source(self.add_answer())
        self.assertTrue(result["applied"], result)
        c = pack.pack_corpus("faraid", base=self.base)
        self.assertIn(MID, c.held)
        self.assertEqual(old_graph, pack._lines(c))
        self.assertEqual([], pack.held_guard(c))
        out = self.tmp / "built"
        manifest = pack.build("source_question_fixture", c, out, dev=True)
        self.assertEqual(len(before.held) + 1, manifest["value_question_held"])
        self.assertNotIn(MID, (out / "graph.jsonl").read_text(encoding="utf-8"))
        with sqlite3.connect(out / "graph.sqlite") as db:
            self.assertEqual([], db.execute("SELECT id FROM entity WHERE id=? OR id=?", (MID, VID)).fetchall())
            self.assertEqual([], db.execute("SELECT id FROM text WHERE owner IN (?,?)", (MID, VID)).fetchall())
            self.assertNotIn(MID, search(db, "تسليم المال"))
            self.assertNotIn(VID, search(db, "صفة التسليم"))


if __name__ == "__main__":
    unittest.main()
