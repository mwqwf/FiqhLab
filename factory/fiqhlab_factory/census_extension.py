"""جولات تعداد ملحقة مقفلة بالبصمات؛ لا تعديل للدفتر الأصلي ولا استبدال لحكمه."""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path


def manifest_path(pack: str, out: Path) -> Path:
    return out / f"{pack}.census.extensions.json"


def _file(root: Path, ref: dict) -> tuple[Path, bytes]:
    name = ref["path"]
    p = Path(name)
    if not isinstance(name, str) or p.is_absolute() or ".." in p.parts or p == Path("."):
        raise ValueError("مسار دليل خارج مجلد التدقيق")
    target = root / p
    if any(x.is_symlink() for x in [target, *target.parents] if x != root.parent):
        raise ValueError("روابط رمزية غير مسموحة في دليل التعداد")
    if not target.resolve().is_relative_to(root.resolve()):
        raise ValueError("مسار دليل خارج مجلد التدقيق")
    raw = target.read_bytes()
    if hashlib.sha256(raw).hexdigest() != ref["sha256"]:
        raise ValueError("بصمة ملف الدليل لا تطابق: " + name)
    return target, raw


def _jsonl(raw: bytes) -> list[dict]:
    rows = [json.loads(line) for line in raw.decode("utf-8").splitlines() if line.strip()]
    if not all(isinstance(row, dict) for row in rows):
        raise ValueError("صف دليل ليس كائنًا")
    return rows


def _context_comparable(actual: dict, row: dict, tool: str) -> dict:
    """actual مشتق من المدونة لا من ورقة الأجوبة؛ الحالات القديمة لا تكتسب سياقاً بأثر رجعي."""
    comparable = {k: v for k, v in actual.items() if k not in ("verdict", "note")}
    if tool != "v14":
        comparable.pop("attribution_basis", None)
        if row.get("attribution_basis") is not None:
            raise ValueError("حقن سياق حديث في حالة تاريخية")
    elif row.get("attribution_basis") != comparable.get("attribution_basis"):
        raise ValueError("سياق النسبة لا يطابق سجل المصدر الحالي")
    return comparable


def load_extensions(pack: str, ids: set[str], root: Path, base_path: Path,
                    head: dict, original: list[dict], corpus=None, store: Path | None = None) -> tuple[list[dict], list[dict]]:
    """لا تقبل إلا دعاوى جديدة، وتتحقق من الأجوبة الخام وهوية كل عضو في دفعاتها."""
    from .audit import _batch_ok, recheck_open
    manifest = manifest_path(pack, root)
    if manifest.is_symlink():
        raise ValueError("بيان الامتداد رابط رمزي")
    if not manifest.exists():
        return [], []
    if corpus is None or corpus.errors:
        raise ValueError("الامتداد يحتاج المدوّنة الحالية الصحيحة صراحة")
    from .audit import items_from_corpus
    from . import audit_visual as av
    from .file_provider import case_id
    from .trust import load_store, STORE
    current = {r["claim"]: r for r in items_from_corpus(pack, corpus)}
    titles = {r["id"]: r["title"] for r in corpus.of("Source")}
    ar = av._arabic(corpus)
    segments = {}
    books = json.loads((Path(__file__).resolve().parents[1] / "books.json").read_text(encoding="utf-8"))
    archives = {b["source_id"]: b["archive"] for b in books.get("books", [])}
    doc = json.loads(manifest.read_text(encoding="utf-8"))
    if doc["version"] != 1 or doc["pack"] != pack or not isinstance(doc["rounds"], list) or not doc["rounds"]:
        raise ValueError("بيان جولات غير صالح")
    if doc["base_sha256"] != hashlib.sha256(base_path.read_bytes()).hexdigest():
        raise ValueError("تغير الدفتر الأصلي الذي يرتبط به الامتداد")
    primary = {r["claim"]: r for r in original if not r.get("_forge")}
    seen, result, evidence = set(), [], []
    for index, entry in enumerate(doc["rounds"]):
        chosen = entry["claim_ids"]
        if not isinstance(chosen, list) or not chosen or len(set(chosen)) != len(chosen):
            raise ValueError("مجموعة دعاوى الجولة غير صالحة")
        chosen = set(chosen)
        if not chosen <= ids or chosen & (set(primary) | seen):
            raise ValueError("دعوى مجهولة أو مكررة أو تستبدل حكم الدفتر الأصلي")
        actor = entry["auditor"]
        if actor not in ("file:claude-session", "file:gpt-session"):
            raise ValueError("هوية مدقق غير مدعومة")
        _, raw = _file(root, entry["sheet"])
        sheet = _jsonl(raw)
        sh, rows = sheet[0], sheet[1:]
        # D-314: قراءة الأثر القديم لا تجيز عبور معايرته إلى تشغيل جديد.
        pair = (head.get("tool"), head.get("forgery"), sh.get("tool"), sh.get("forgery"))
        historical = {(t, 3, t, 3) for t in ("v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14")}
        allowed = historical | {("v13", 3, "v14", 3), ("v14", 4, "v14", 4)}
        if pair not in allowed or type(head.get("forgery")) is not int or type(sh.get("forgery")) is not int:
            raise ValueError("انتقال آلة أو معايرة غير مسموح؛ دفتر 3 لا يستقبل جولة 4")
        # v14 يضيف سياق المصدر للمستقبل؛ دفتر الأصل يبقى بآلته وبصمته.
        tool = sh.get("tool")
        known_tools = {"v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14"}
        if tool not in known_tools or head.get("tool") not in known_tools:
            raise ValueError("نسخة آلة تعداد غير معروفة")
        if tool != head.get("tool") and not (head.get("tool") == "v13" and tool == "v14"):
            raise ValueError("نسخة آلة الجولة غير معروفة")
        if (sh.get("_audit"), sh.get("kind"), sh.get("forgery"), sh.get("auditor")) != (
                pack, "census", head.get("forgery"), [actor]):
            raise ValueError("هوية أو آلة الجولة لا تطابق البيان")
        # الامتداد الأول مخصص لتعداد الجلسة بعائلة حكامها نفسها، مع إفصاح إلزامي.
        if sh.get("same_family_as_arbiter") is not True:
            raise ValueError("الجولة بلا إفصاح اشتراك العائلة")
        real_rows = [r for r in rows if not r.get("_forge")]
        real = {r["claim"]: r for r in real_rows}
        if len(real) != len(real_rows) or not chosen <= set(real):
            raise ValueError("صفوف دعاوى مكررة أو مفقودة")
        _, raw = _file(root, entry["verdicts"])
        verdict_rows = _jsonl(raw)
        verdicts = {r["id"]: r for r in verdict_rows}
        if len(verdicts) != len(verdict_rows):
            raise ValueError("أجوبة حالة مكررة")
        _, raw = _file(root, entry["imports"])
        imports = _jsonl(raw)
        answers = {}
        for ref in entry["answers"]:
            path, raw = _file(root, ref)
            sha = ref["sha256"]
            ans = json.loads(raw)
            if not isinstance(ans, list) or any(not isinstance(a, dict) for a in ans):
                raise ValueError("ملف أجوبة غير صالح")
            by_id = {a["id"]: a for a in ans}
            if len(by_id) != len(ans) or sha in answers:
                raise ValueError("أجوبة أو بصمة مكررة")
            if not any(i.get("sha256") == sha and i.get("file") == path.name
                       and i.get("accepted") == len(ans) and i.get("rejected") == 0 for i in imports):
                raise ValueError("لا أثر استيراد كامل لملف الأجوبة")
            answers[sha] = by_id
        cases_path, raw = _file(root, entry["cases"])
        case_rows = _jsonl(raw)
        cases = {r["id"]: r for r in case_rows}
        if len(cases) != len(case_rows):
            raise ValueError("حالات معروضة مكررة")
        image_refs = {r["path"]: r for r in entry["images"]}
        if len(image_refs) != len(entry["images"]):
            raise ValueError("صور دليل مكررة")
        batches = {real[c].get("batch") for c in chosen}
        if None in batches or "" in batches:
            raise ValueError("دعوى ملحقة بلا دفعة")
        for batch in sorted(batches):
            members = [r for r in rows if r.get("batch") == batch]
            if not 2 <= len(members) <= 5 or not _batch_ok(members):
                raise ValueError("دفعة بلا معايرة مجتازة")
            forged = [r for r in members if r.get("_forge")]
            if len(forged) / len(members) < 0.2:
                raise ValueError("نسبة المزوّرات دون العتبة")
            case_ids = [r.get("_case") for r in members]
            if None in case_ids or len(set(case_ids)) != len(case_ids):
                raise ValueError("حالات الدفعة ناقصة أو مكررة")
            sha = members[0]["file_sha256"]
            if sha not in answers or set(answers[sha]) != set(case_ids):
                raise ValueError("ملف الإجابة لا يغطي الدفعة بعينها")
            for row in members:
                cid = row.get("claim")
                if cid not in current:
                    raise ValueError("دعوى ليست في المدوّنة الحالية")
                actual = current[cid]
                comparable = _context_comparable(actual, row, tool)
                if row.get("_forge"):
                    kind = row["_forge"]
                    if row.get("forged_from") != cid:
                        raise ValueError("أصل المزوّرة مجهول")
                    if any(not m.get("_forge") and (m.get("claim") == cid or m.get("masala") == actual.get("masala")) for m in members):
                        raise ValueError("أصل المزوّرة أو مسألته داخل الدفعة")
                    if kind == "condition":
                        cond = actual.get("conditions")
                        if not isinstance(cond, dict) or set(cond) != {"var", "op", "value"} or not isinstance(cond["value"], bool) or cond["op"] not in ("eq", "ne"):
                            raise ValueError("المزوّرة ليست قلب شرط منطقي مفرد")
                        if (actual.get("masala"), cond["var"]) in av.NO_FLIP or av._in_question(cond, actual.get("question", ""), ar):
                            raise ValueError("شرط المزوّرة مذكور في السؤال أو مستثنى من القلب")
                        comparable["conditions"] = {**cond, "value": not cond["value"]}
                    elif kind == "excerpt":
                        from .arabic import normalize
                        text = row.get("excerpt")
                        sid = actual["source"]
                        if sid not in segments:
                            segments[sid] = load_store(sid, store or STORE)
                        pages = [x for x in segments[sid] if x.get("page") == actual.get("page")
                                 and (actual.get("vol") is None or x.get("vol") == actual.get("vol"))]
                        if not pages or not text or not any(r.get("excerpt") == text and r.get("page") != actual.get("page") for r in current.values()):
                            raise ValueError("مقتطف المزوّرة ليس من صفحة أخرى معروفة")
                        if any(normalize(text) in normalize(x.get("text", "")) for x in pages):
                            raise ValueError("المقتطف المزوّر موجود في صفحة الأصل")
                        comparable["excerpt"] = text
                        comparable.pop("excerpt2", None)
                        comparable.pop("page2", None)
                    else:
                        raise ValueError("نوع مزوّرة غير مدعوم لإعادة التحقق")
                for field, value in comparable.items():
                    if row.get(field) != value:
                        raise ValueError("محتوى الدليل لا يطابق المدوّنة الحالية: " + field)
                for field in ("excerpt2", "page2", "value", "vol"):
                    if field not in comparable and row.get(field) is not None:
                        raise ValueError("حقل دليل زائد على المدوّنة: " + field)
                if row.get("evidence"):
                    raise ValueError("دليل نصي محقون في تعداد صوري")
                shown = cases.get(row.get("_case"), {})
                if shown.get("kind") != "image" or not shown.get("image") or shown.get("image2") or row.get("_leaf2") is not None:
                    raise ValueError("النسق الحالي يدعم صورة واحدة فقط؛ لا نص أو مجاورة غير معاد بنائها")
                if shown.get("batch") != batch or set(shown.get("allowed") or []) != {"correct", "wrong", "unclear"}:
                    raise ValueError("حالة معروضة لا تطابق دفعتها")
                image_path = str((cases_path.parent / shown["image"]).relative_to(root))
                if image_path not in image_refs:
                    raise ValueError("صورة الحالة بلا مرجع مثبت")
                _, pixels = _file(root, image_refs[image_path])
                sid = actual["source"]
                if sid not in segments:
                    segments[sid] = load_store(sid, store or STORE)
                page_segments = [seg for seg in segments[sid] if seg.get("page") == actual.get("page")
                                 and (actual.get("vol") is None or seg.get("vol") == actual.get("vol"))]
                expected_archives = {seg.get("archive") or archives.get(sid) for seg in page_segments}
                if not expected_archives or None in expected_archives or expected_archives != {row.get("_archive")}:
                    raise ValueError("أرشيف الصورة لا يطابق فهرس المصدر المراجع")
                leaves = {seg.get("leaf") for seg in page_segments}
                if row.get("_leaf") is None or row.get("_leaf") not in leaves:
                    raise ValueError("ورقة الصورة لا تطابق مخزن المصدر الحالي")
                prompt = av.prompt_for(row, titles.get(sid, ""), ar, False)
                if shown.get("prompt") != prompt:
                    raise ValueError("التعليمة المعروضة لا تطابق إعادة بنائها")
                raw_id = case_id(prompt, [pixels])
                if row.get("_cid") != raw_id or row.get("_case") != av.census_case(batch, raw_id, forgery=sh["forgery"]):
                    raise ValueError("بصمة الحالة لا تطابق النص والصورة والدفعة")
                if cid not in ids | set(primary):
                    raise ValueError("دعوى دعم مجهولة")
                if row.get("batch_state") != "trusted" or recheck_open(row) or row.get("rechecks") or row.get("withdrawn"):
                    raise ValueError("دفعة غير موثوقة أو ذات مراجعة/سحب")
                if row.get("by") != "machine:" + actor:
                    raise ValueError("هوية صف التعداد لا تطابق مدقق الجولة")
                saved = verdicts.get(row["_case"], {})
                answer = answers[sha][row["_case"]]
                if (saved.get("by"), saved.get("file_sha256"), saved.get("verdict")) != (actor, sha, row.get("verdict")):
                    raise ValueError("هوية أو حكم سجل الأجوبة لا يطابق الصف")
                if answer.get("verdict") != row.get("verdict") or not str(answer.get("why") or "").strip():
                    raise ValueError("الحكم الخام لا يطابق صف الدليل")
                if answer.get("why") != saved.get("why") or row.get("note") != saved.get("why"):
                    raise ValueError("سبب الحكم غير مطابق للأثر")
                if not row.get("_forge") and cid in primary:
                    old = primary[cid]
                    if recheck_open(old) or old.get("verdict") != row.get("verdict"):
                        raise ValueError("دعم متعارض مع الدفتر الأصلي أو مطروح للمراجعة")
                    for key in ("qawl", "masala", "question", "madhhab", "statement", "source", "page", "vol", "excerpt", "holder", "conditions", "value", "page2", "excerpt2"):
                        if old.get(key) != row.get(key):
                            raise ValueError("هوية دعوى الدعم تغيرت: " + key)
                item = copy.deepcopy(row)
                item["batch"] = f"extension:{index}:{batch}"
                if not item.get("_forge") and cid not in chosen:
                    item["_support"] = True
                result.append(item)
        seen |= chosen
        evidence.append({"sheet": entry["sheet"]["path"], "sha256": entry["sheet"]["sha256"],
                         "auditor": actor, "claim_ids": sorted(chosen), "same_family_as_arbiter": True})
    return result, evidence
