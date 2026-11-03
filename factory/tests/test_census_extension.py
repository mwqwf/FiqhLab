"""اختبارات أُعيد بناؤها بعد فقد مساحة العمل؛ ليست استعادة بايتية للاختبار السابق."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
from fiqhlab_factory import audit, audit_visual as av, file_provider as fp, trust
from fiqhlab_factory.census_extension import manifest_path


class ExtensionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.base = audit.census_path("p", self.root)
        self.head = {"_audit": "p", "kind": "census", "tool": "v13", "forgery": 3,
                     "auditor": ["file:claude-session"]}
        self.current = {}
        for name in ("a", "n", "f"):
            self.current["claim:" + name] = {
                "claim": "claim:" + name, "qawl": "qawl:" + name, "masala": "masala:" + name,
                "question": "هل يثبت الحكم؟", "statement": "قائل: THABIT", "source": "src:book",
                "page": 1, "excerpt": "نص المصدر " + name, "holder": "قائل", "madhhab": "other",
                "conditions": {"var": "var:x", "op": "eq", "value": True},
                "verifier_agree": True, "trust": "R1", "verdict": None, "note": ""}
        source = {"id": "src:book", "title": "كتاب"}
        self.corpus = SimpleNamespace(errors=[], of=lambda kind: [source] if kind == "Source" else [])
        patch = mock.patch.object(audit, "items_from_corpus", side_effect=lambda *a, **k: list(self.current.values()))
        patch.start(); self.addCleanup(patch.stop)
        patch = mock.patch.object(trust, "load_store", return_value=[{"page": 1, "leaf": 1, "archive": "reviewed-book"}])
        patch.start(); self.addCleanup(patch.stop)
        self.old = dict(self.current["claim:a"], batch="k001", batch_state="trusted",
                        verdict="correct", file_sha256="old", by="machine:file:claude-session")
        old_f = dict(self.current["claim:f"], batch="old2", batch_state="trusted", verdict="correct", file_sha256="old")
        self.base_rows = [self.head, self.old, dict(self.old, _forge="excerpt", verdict="wrong"),
                          old_f, dict(old_f, _forge="excerpt", verdict="wrong")]
        self.write_jsonl(self.base, self.base_rows)
        self.rows = [dict(self.current["claim:n"], verdict="correct"),
                     dict(self.current["claim:a"], verdict="correct"),
                     dict(self.current["claim:f"], _forge="condition", forged_from="claim:f", verdict="wrong",
                          conditions={"var": "var:x", "op": "eq", "value": False})]
        for row in self.rows:
            row.update(batch="k001", batch_state="trusted", by="machine:file:gpt-session",
                       note="نص الحكم", _leaf=1, _leaf2=None, _archive="reviewed-book")
        self.rebuild()

    def write_jsonl(self, path, rows):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))

    def ref(self, path):
        return {"path": str(path.relative_to(self.root)), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}

    def rebuild(self):
        cases, images = [], []
        for index, row in enumerate(self.rows):
            pixels = b"test image bytes"
            prompt = av.prompt_for(row, "كتاب", av._arabic(self.corpus), False)
            row["_cid"] = fp.case_id(prompt, [pixels])
            row["_case"] = av.census_case("k001", row["_cid"], forgery=self.head["forgery"])
            ip = self.root / f"round/img/{index}.jpg"
            ip.parent.mkdir(parents=True, exist_ok=True)
            ip.write_bytes(pixels)
            images.append(self.ref(ip))
            cases.append({"id": row["_case"], "batch": "k001", "kind": "image",
                          "image": f"img/{index}.jpg", "prompt": prompt,
                          "allowed": ["correct", "wrong", "unclear"]})
        case_file = self.root / "round/cases.jsonl"
        self.write_jsonl(case_file, cases)
        answer = self.root / "round/answers/b001.json"
        answer.parent.mkdir(parents=True, exist_ok=True)
        answer.write_text(json.dumps([{"id": r["_case"], "verdict": r["verdict"], "why": r["note"]}
                                      for r in self.rows], ensure_ascii=False))
        sha = self.ref(answer)["sha256"]
        for row in self.rows:
            row["file_sha256"] = sha
        self.sheet = self.root / "round/census.jsonl"
        self.write_jsonl(self.sheet, [dict(self.head, auditor=["file:gpt-session"], same_family_as_arbiter=True)] + self.rows)
        verdicts = self.root / "round/verdicts.jsonl"
        self.write_jsonl(verdicts, [{"id": r["_case"], "verdict": r["verdict"], "why": r["note"],
                                    "by": "file:gpt-session", "file_sha256": sha} for r in self.rows])
        imports = self.root / "round/imports.jsonl"
        self.write_jsonl(imports, [{"file": answer.name, "sha256": sha, "accepted": len(self.rows), "rejected": 0}])
        self.doc = {"version": 1, "pack": "p", "base_sha256": self.ref(self.base)["sha256"],
                    "rounds": [{"claim_ids": ["claim:n"], "auditor": "file:gpt-session",
                                "sheet": self.ref(self.sheet), "verdicts": self.ref(verdicts),
                                "imports": self.ref(imports), "answers": [self.ref(answer)],
                                "cases": self.ref(case_file), "images": images}]}
        self.save()

    def save(self):
        manifest_path("p", self.root).write_text(json.dumps(self.doc))

    def status(self):
        return audit.census_status("p", ["claim:a", "claim:n"], self.root, corpus=self.corpus)

    def denied(self):
        result = self.status()
        self.assertFalse(result["complete"])
        self.assertTrue(result.get("extension_errors"), result)

    def rewrite_sheet(self):
        self.write_jsonl(self.sheet, [dict(self.head, auditor=["file:gpt-session"], same_family_as_arbiter=True)] + self.rows)
        self.doc["rounds"][0]["sheet"] = self.ref(self.sheet)
        self.save()

    def modify_file(self, key, transform):
        entry = self.doc['rounds'][0]
        p = self.root / entry[key]['path']
        rows = list(map(json.loads, p.read_text().splitlines()))
        transform(rows)
        self.write_jsonl(p, rows)
        entry[key] = self.ref(p)
        self.save()

    def test_valid_extension_keeps_original_bytes(self):
        before = self.base.read_bytes()
        result = self.status()
        self.assertTrue(result['complete'], result)
        self.assertEqual(result['correct'], 2)
        self.assertEqual(result['extensions'][0]['auditor'], 'file:gpt-session')
        self.assertEqual(self.base.read_bytes(), before)

    def test_v14_context_round_on_v13_base_keeps_unclear(self):
        before = self.base.read_bytes()
        basis = {"version": 1, "rule": "D-209:a2", "kind": "madhhab_report",
                 "claim_kind": "corroboration", "madhhab": "hanafi",
                 "sources": [{"id": "src:book", "title": "كتاب", "role": ["madhhab_text"], "madhhab": "hanafi"}]}
        self.current['claim:n']['attribution_basis'] = basis
        self.rows[0]['attribution_basis'] = basis
        self.rows[0]['verdict'] = 'unclear'
        self.head['tool'] = 'v14'  # جولة جديدة فقط؛ بايتات دفتر v13 ثابتة
        self.rebuild()
        result = self.status()
        self.assertFalse(result['complete'], result)
        self.assertEqual(result['unclear'], 1)
        self.assertFalse(result.get('extension_errors'), result)
        self.assertEqual(before, self.base.read_bytes())

    def test_injected_context_in_v13_round_is_rejected(self):
        self.rows[0]['attribution_basis'] = {'version': 1}
        self.rewrite_sheet()
        self.denied()

    def test_unknown_round_tool_not_accepted_as_context_upgrade(self):
        self.head['tool'] = 'v99'
        self.rebuild()
        self.denied()

    def test_unknown_tool_rejected_even_when_base_and_round_agree(self):
        self.head['tool'] = 'v99'
        self.base_rows[0]['tool'] = 'v99'
        self.write_jsonl(self.base, self.base_rows)
        self.rebuild()
        self.denied()

    def test_v14_context_tampering_is_semantically_rejected_after_rehash(self):
        import copy
        basis = {"version": 1, "rule": "D-209:a2", "kind": "madhhab_report",
                 "claim_kind": "corroboration", "madhhab": "hanafi",
                 "sources": [{"id": "src:book", "title": "كتاب", "role": ["madhhab_text"], "madhhab": "hanafi"}]}
        self.current['claim:n']['attribution_basis'] = copy.deepcopy(basis)
        self.head['tool'] = 'v14'
        for field, value in [('role', ['comparative']), ('madhhab', 'maliki')]:
            with self.subTest(field=field):
                fake = copy.deepcopy(basis); fake['sources'][0][field] = value
                self.rows[0]['attribution_basis'] = fake
                self.rebuild()  # يعيد بصمات الورقة والحالات والأجوبة؛ ليس رفض SHA
                self.denied()
        self.rows[0].pop('attribution_basis')
        self.rebuild(); self.denied()
        self.current['claim:n'].pop('attribution_basis')
        self.rows[0]['attribution_basis'] = basis
        self.rebuild(); self.denied()

    def test_no_manifest_legacy_behavior(self):
        manifest_path('p', self.root).unlink()
        result = self.status()
        self.assertNotIn('extension_errors', result)
        self.assertEqual(result['correct'], 1)

    def test_missing_corpus_fails_closed(self):
        r = audit.census_status('p', ['claim:a','claim:n'], self.root)
        self.assertFalse(r['complete']); self.assertTrue(r['extension_errors'])

    def test_dangling_manifest_symlink(self):
        p = manifest_path('p', self.root); p.unlink(); p.symlink_to(self.root/'absent')
        self.denied()

    def test_hash_change_rejected(self):
        self.sheet.write_text(self.sheet.read_text()+'\n'); self.denied()

    def test_base_hash_change_rejected(self):
        self.base.write_text(self.base.read_text()+'\n'); self.denied()

    def test_source_substitution_rehashed(self):
        self.rows[0]['source']='src:invented'; self.rewrite_sheet(); self.denied()

    def test_excerpt_substitution_rehashed(self):
        self.rows[0]['excerpt']='نص مختلق'; self.rewrite_sheet(); self.denied()

    def test_claim_reassignment_rehashed(self):
        self.rows[0]['claim']='claim:unknown'; self.rewrite_sheet(); self.denied()

    def test_cid_substitution_rehashed(self):
        self.rows[0]['_cid']='invented'; self.rewrite_sheet(); self.denied()

    def test_support_question_substitution_rehashed(self):
        self.rows[1]['question']='سؤال آخر'; self.rewrite_sheet(); self.denied()

    def test_current_corpus_changed(self):
        self.current['claim:n']['question']='سؤال جديد'; self.denied()

    def test_text_evidence_injection(self):
        self.rows[0]['evidence']='dalail:invented:999'; self.rewrite_sheet(); self.denied()

    def test_archive_injection(self):
        self.rows[0]['_archive']='invented.pdf'; self.rewrite_sheet(); self.denied()

    def test_leaf_injection(self):
        self.rows[0]['_leaf']=999; self.rewrite_sheet(); self.denied()

    def test_multiimage_rejected(self):
        self.rows[0]['_leaf2']=2; self.rewrite_sheet(); self.denied()

    def test_wrong_actor_rejected(self):
        self.rows[0]['by']='machine:file:claude-session'; self.rewrite_sheet(); self.denied()

    def test_wrong_verdict_actor_rehashed(self):
        self.modify_file('verdicts', lambda rs: rs[0].update(by='file:claude-session')); self.denied()

    def test_bad_import_rehashed(self):
        self.modify_file('imports', lambda rs: rs[0].update(rejected=1)); self.denied()

    def test_unsupported_forgery_type(self):
        self.rows[-1]['_forge']='holder'; self.rewrite_sheet(); self.denied()

    def test_forge_not_really_flipped(self):
        self.rows[-1]['conditions']['value']=True; self.rewrite_sheet(); self.denied()

    def test_question_condition_forgery_rejected(self):
        with mock.patch.object(av, '_in_question', return_value=True): self.denied()

    def test_missed_forgery_rejected(self):
        self.rows[-1]['verdict']='correct'; self.rebuild(); self.denied()

    def test_untrusted_batch_rejected(self):
        self.rows[0]['batch_state']='untrusted'; self.rewrite_sheet(); self.denied()

    def test_open_review_rejected(self):
        self.rows[0]['rechecks']=[{'state':'open'}]; self.rewrite_sheet(); self.denied()

    def test_old_support_conflict_rejected(self):
        self.old['verdict']='wrong'; self.write_jsonl(self.base,self.base_rows)
        self.doc['base_sha256']=self.ref(self.base)['sha256']; self.save(); self.denied()

    def test_unknown_claim_in_manifest(self):
        self.doc['rounds'][0]['claim_ids']=['claim:unknown']; self.save(); self.denied()

    def test_existing_claim_cannot_be_replaced(self):
        self.doc['rounds'][0]['claim_ids']=['claim:a']; self.save(); self.denied()

    def test_duplicate_round_claim_rejected(self):
        self.doc['rounds'].append(self.doc['rounds'][0]); self.save(); self.denied()

    def test_outside_path_rejected(self):
        self.doc['rounds'][0]['sheet']['path']='../outside'; self.save(); self.denied()

    def test_symlink_sheet_rejected(self):
        original=self.root/'actual-sheet'; self.sheet.rename(original); self.sheet.symlink_to(original); self.denied()

    def test_image_changed_with_new_hash_rejected(self):
        entry=self.doc['rounds'][0]; p=self.root/entry['images'][0]['path']; p.write_bytes(b'other pixels')
        entry['images'][0]=self.ref(p); self.save(); self.denied()

    def test_raw_answer_reason_mismatch_rejected(self):
        self.modify_file('verdicts',lambda rs:rs[0].update(why='different reason')); self.denied()

    def test_pack_does_not_fall_back_to_sample(self):
        from fiqhlab_factory import pack
        self.rows[0]['source']='src:invented'; self.rewrite_sheet()
        with mock.patch.object(pack,'shippable_claims',return_value=[{'id':'claim:a'},{'id':'claim:n'}]), \
             mock.patch.object(pack,'family_claims',return_value=[]), \
             mock.patch.object(pack,'_sample_gate',return_value=[]):
            self.assertTrue(pack.audit_gate('p',self.corpus,self.root/'log.jsonl'))
