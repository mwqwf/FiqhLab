"""D-313: منشأ سؤال قيمة محجوب وخطة curation محدودة، بلا حكم أو رتبة."""
from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import shutil
import tempfile
from datetime import date
from pathlib import Path

from .arabic import normalize
from .claims import Corpus, load
from .trust import STORE, pair_problem, verify_locus

TAG = "source_question:"
PLAN_NAME = "curation_source_questions.jsonl"
MARK = "أُضيف قول من شاهد مصدري إلى مسألة محجوبة"
OP_KEYS = {"op", "masala", "bab_id", "file", "why", "title", "question", "answer_variable", "source_question"}


def _canonical(value) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def fingerprint(value) -> str:
    # ترتيب قيم الجواب جزء من التعريف، ولو كان قاموس JSON متساوي المفاتيح.
    if isinstance(value, dict) and value.get("op") == "new_masala" and "source_question" in value:
        spec = value.get("answer_variable")
        values = spec.get("values") if isinstance(spec, dict) else None
        value = {"operation": value, "answer_order": list(values) if isinstance(values, dict) else None}
    return hashlib.sha256(_canonical(value)).hexdigest()


def segment_hash(segment: dict) -> str:
    return fingerprint(segment)


def _safe(path: Path, root: Path) -> Path:
    """لا إحالة خارجة ولا رابط رمزي في مواضع الفرع الجديد، حتى لو أعاد إلى الداخل."""
    root = root.absolute()
    path = path.absolute()
    try:
        parts = path.relative_to(root).parts
    except ValueError:
        raise SystemExit(f"مسار خارج نطاق السؤال المصدري: {path}")
    if ".." in parts or root.is_symlink():
        raise SystemExit(f"مسار غير آمن للسؤال المصدري: {path}")
    at = root
    for part in parts:
        at = at / part
        if at.is_symlink():
            raise SystemExit(f"رابط رمزي غير مسموح للسؤال المصدري: {at}")
    if not path.resolve().is_relative_to(root.resolve()):
        raise SystemExit(f"مسار هارب للسؤال المصدري: {path}")
    return path


def plan_path(base: Path) -> Path:
    return _safe(base.parent / "qa" / PLAN_NAME, base.parent)


def _claim_files(base: Path) -> list[Path]:
    _safe(base, base.parent)
    # فحص المجلدات أيضًا: rglob لا يتبع كل الروابط في كل إصدارات Python.
    for p in base.rglob("*"):
        _safe(p, base)
    return sorted(base.rglob("*.jsonl"))


def snapshot(base: Path) -> str:
    files = _claim_files(base) + [base / "ids.lock", base / "ids.purged"]
    return fingerprint({str(p.relative_to(base)): hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None
                        for p in files})


def _rows(store) -> list[dict]:
    return [row for f in _claim_files(store.base)
            for row in (store.files[f] if f in store.files else
                        [json.loads(line) for line in f.read_text(encoding="utf-8").splitlines() if line.strip()])]


def _plans(base: Path) -> list[dict]:
    p = plan_path(base)
    try:
        out = [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()] if p.exists() else []
    except (OSError, ValueError) as exc:
        raise SystemExit(f"خطة المنشأ غير مقروءة: {exc}")
    seen_ids, seen_hashes = set(), set()
    for op in out:
        if not isinstance(op, dict) or set(op) != OP_KEYS or op.get("op") != "new_masala":
            raise SystemExit("خطة المنشأ تحمل عملية ناقصة أو غير مصدرية")
        digest = fingerprint(op)
        if op["masala"] in seen_ids or digest in seen_hashes:
            raise SystemExit("تكرار أو تعارض في خطة المنشأ المصدري")
        seen_ids.add(op["masala"])
        seen_hashes.add(digest)
    return out


def _nonempty(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _day(value) -> bool:
    try:
        return isinstance(value, str) and date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def _witnesses(op: dict, rows: list[dict], source_store: Path | None = None) -> list[dict]:
    sq = op.get("source_question")
    keys = {"version", "researched_at", "researcher", "witnesses", "duplicate_search"}
    if not isinstance(sq, dict) or set(sq) != keys or type(sq["version"]) is not int or sq["version"] != 1 \
            or not _day(sq["researched_at"]) or not _nonempty(sq["researcher"]):
        raise SystemExit("source_question يحتاج منشأ مهيكلًا مؤرخًا بهوية الباحث، لا علم تحقق")
    witnesses = sq["witnesses"]
    if not isinstance(witnesses, list) or len(witnesses) not in (1, 2):
        raise SystemExit("المنشأ شاهد واحد أو زوج حد من شاهدين")
    sources = {r["id"] for r in rows if r.get("entity") == "Source"}
    root = source_store or STORE
    probe, loci, cache = Corpus(), [], {}
    required = {"source_id", "path", "page", "excerpt", "excerpt_hash", "segment_sha256"}
    for i, w in enumerate(witnesses):
        if not isinstance(w, dict) or not required <= set(w) <= required | {"vol"}:
            raise SystemExit("حقول الشاهد غير مسموحة أو ناقصة؛ لا extractor أو verified أو إعفاء تعاضد")
        sid = w["source_id"]
        if not isinstance(sid, str) or not re.fullmatch(r"src:[a-zA-Z0-9_.-]+", sid) or sid not in sources:
            raise SystemExit("مصدر الشاهد غير مسجل")
        if not isinstance(w["path"], list) or not w["path"] or not all(_nonempty(x) for x in w["path"]) \
                or type(w["page"]) is not int or w["page"] < 1 \
                or ("vol" in w and (type(w["vol"]) is not int or w["vol"] < 1)) \
                or not all(_nonempty(w[k]) for k in ("excerpt", "excerpt_hash", "segment_sha256")):
            raise SystemExit("الشاهد يحتاج كتابًا وصفحة ونصًا وبصمة، وجزءًا صحيحًا إن سُمّي")
        path = _safe(root / f"{sid.split(':', 1)[1]}.jsonl", root)
        if not path.is_file():
            raise SystemExit("لا مخزن للمصدر المسجل")
        if sid not in cache:
            cache[sid] = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
        segs = cache[sid]
        # بناء موضع من قائمة سماح فقط؛ لا نقل قاموس المدخل إلى دعوى موثوقة.
        loc = {k: w[k] for k in ("source_id", "path", "page", "excerpt", "excerpt_hash", "vol") if k in w}
        loc["id"] = f"loc:source_question_probe_{i}"
        if problem := verify_locus(loc, segs):
            raise SystemExit(f"شاهد السؤال المصدري: {problem}")
        hits = [s for s in segs if s.get("origin", "author") == "author"
                and s.get("path", [])[:len(w["path"])] == w["path"] and s.get("page") == w["page"]
                and s.get("vol") == w.get("vol") and normalize(w["excerpt"]) in normalize(s["text"])]
        if len(hits) != 1:
            raise SystemExit("موضع السؤال المصدري مفقود أو ملتبس بين مقاطع متن المؤلف")
        if segment_hash(hits[0]) != w["segment_sha256"]:
            raise SystemExit("بصمة المقطع أو الجزء لا تطابق شاهدًا من متن المؤلف")
        loci.append(loc)
        probe.entities[loc["id"]], probe.types[loc["id"]] = loc, "Locus"
    if problem := pair_problem(probe, {"locus_ids": [x["id"] for x in loci]}, root, cache):
        raise SystemExit(f"شاهد السؤال المصدري: {problem}")
    return loci


def _same_place(a: dict, b: dict) -> bool:
    return a.get("source_id") == b.get("source_id") and a.get("page") == b.get("page") \
        and a.get("vol") == b.get("vol") and a.get("path", [])[:1] == b.get("path", [])[:1]


def candidates(store, op: dict) -> list[str]:
    """مرشحو النص والاستعلامات والموضع، لا حكم آلي على وحدة المعنى."""
    rows = _rows(store)
    ix = {r["id"]: r for r in rows if r.get("id")}
    queries = [normalize(q) for q in op["source_question"]["duplicate_search"]["queries"]]
    witnesses = op["source_question"]["witnesses"]
    mid, found = op["masala"], set()
    texts = {}
    for row in rows:
        if row.get("entity") == "Text":
            texts.setdefault(row.get("key"), []).append(normalize(row.get("body", "")))
    target = normalize(op["question"]["ar"]).strip()
    for row in rows:
        if row.get("entity") != "Masala" or row["id"] == mid:
            continue
        qs = texts.get(row.get("question_key"), [])
        haystack = " ".join(qs + texts.get(row.get("title_key"), []))
        if target in qs or any(q in haystack for q in queries):
            found.add(row["id"])
    for claim in rows:
        if claim.get("entity") != "Claim":
            continue
        qawl = ix.get(claim.get("subject_ref"), {})
        if any(_same_place(ix.get(li, {}), w) for li in claim.get("locus_ids", []) for w in witnesses):
            if qawl.get("masala_id") and qawl["masala_id"] != mid:
                found.add(qawl["masala_id"])
    plans = _plans(store.base) + list(getattr(store, "source_plans", {}).values())
    for prior in plans:
        if prior["masala"] != mid and any(_same_place(w, old) for w in witnesses
                                         for old in prior["source_question"]["witnesses"]):
            found.add(prior["masala"])
    return sorted(found)


def _review(store, op: dict, rows: list[dict], existing: bool) -> None:
    review = op["source_question"]["duplicate_search"]
    required = {"snapshot", "queries", "candidates", "reviewed_by", "reviewed_at", "summary"}
    if not isinstance(review, dict) or set(review) != required \
            or not all(_nonempty(review[k]) for k in ("snapshot", "reviewed_by", "summary")) \
            or not _day(review["reviewed_at"]) or not isinstance(review["queries"], list) \
            or not review["queries"] or not all(_nonempty(q) and normalize(q).strip() for q in review["queries"]) \
            or not isinstance(review["candidates"], list):
        raise SystemExit("بحث التكرار ناقص: نسخة واستعلامات ومرشحون ومراجعة مؤرخة إلزامية")
    reviewed = []
    for candidate in review["candidates"]:
        if not isinstance(candidate, dict) or set(candidate) != {"masala", "decision", "why"} \
                or candidate["decision"] != "distinct" or not _nonempty(candidate["why"]) \
                or not _nonempty(candidate["masala"]):
            raise SystemExit("مرشح التكرار غير محسوم أو بلا سبب تمييز مراجع")
        reviewed.append(candidate["masala"])
    if len(set(reviewed)) != len(reviewed):
        raise SystemExit("مرشح تكرار مكرر في المراجعة")
    if existing:
        return  # لقطة البحث قبل الإنشاء لا تطالب بمطابقة مدونة تغيرت بالإنشاء نفسه.
    if review["snapshot"] != snapshot(store.base):
        raise SystemExit("بحث التكرار قديم: تغيرت المدونة أو قفل المعرفات")
    question = normalize(op["question"]["ar"]).strip()
    question_keys = {r["question_key"]: r["id"] for r in rows if r.get("entity") == "Masala"
                     and r["id"] != op["masala"]}
    duplicates = sorted({question_keys[r["key"]] for r in rows if r.get("entity") == "Text"
                         and r.get("key") in question_keys and normalize(r.get("body", "")).strip() == question})
    if duplicates:
        raise SystemExit(f"سؤال مطبع مطابق قائم؛ distinct لا يتجاوزه: {duplicates}")
    expected = candidates(store, op)
    if set(reviewed) != set(expected):
        raise SystemExit(f"مرشحو البحث المتجدد لا يطابقون المراجعة؛ المطلوب {expected}، المراجع {sorted(reviewed)}")


def prepare(store, op: dict) -> str:
    """كل فحوص المنشأ قبل تعديل Store.files أو Store.taken."""
    if set(op) != OP_KEYS or op.get("op") != "new_masala":
        raise SystemExit("source_question أصل منفرد: حقول العملية ناقصة أو غير مسموحة")
    if not re.fullmatch(r"masala:" + re.escape(store.pack) + r"\.[a-zA-Z0-9_.-]+", str(op["masala"])):
        raise SystemExit("معرف المسألة المصدرية غير صالح للحزمة")
    if not _nonempty(op["file"]) or Path(op["file"]).name != op["file"] or not op["file"].endswith(".jsonl"):
        raise SystemExit("file اسم ملف jsonl قائم داخل الحزمة، لا مسار خارجي")
    target = _safe(store.base / store.pack / op["file"], store.base)
    if not any(f.absolute() == target for f in store.files) or not target.is_file():
        raise SystemExit("ملف السؤال المصدري يجب أن يكون قائمًا في الحزمة")
    rows = _rows(store)
    if not isinstance(op["bab_id"], str) or not (op["bab_id"] == f"bab:{store.pack}" or op["bab_id"].startswith(f"bab:{store.pack}.")) \
            or not any(r.get("entity") == "Bab" and r.get("id") == op["bab_id"] for r in rows):
        raise SystemExit("باب السؤال المصدري يجب أن يكون قائمًا في الحزمة")
    if not isinstance(op["question"], dict) or not _nonempty(op["question"].get("ar")):
        raise SystemExit("السؤال المصدري يحتاج نص سؤال عربي")
    from .curate import _new_answer_rows
    _new_answer_rows(op["masala"], op["answer_variable"])
    _witnesses(op, rows)
    digest = fingerprint(op)
    tag = TAG + digest
    have = [r for r in rows if r.get("id") == op["masala"]]
    known = _plans(store.base) + list(getattr(store, "source_plans", {}).values())
    prior = [p for p in known if p["masala"] == op["masala"]]
    if have and (len(prior) != 1 or prior[0] != op or tag not in have[0].get("tags", [])
                 or have[0].get("bab_id") != op["bab_id"]):
        raise SystemExit("إعادة إنشاء مختلفة أو منشأ قائم مفقود؛ لا يعاد تعريف المسألة")
    if prior and not have:
        raise SystemExit("خطة منشأ بلا كيانها؛ لا يعاد استعمال المعرف")
    if have:
        _definition(op, have[0], {r["id"]: (None, r) for r in rows if r.get("id")})
    _review(store, op, rows, bool(have))
    if not have:
        # Store القديم يحرس قفل الحزمة؛ هذا الفرع يضيف جرد بقية المدونة والمعرفات المطروحة فقط.
        from .curate import _new_answer_rows
        stem = op["masala"][len("masala:"):]
        ids = {op["masala"], *(f"text:{stem}.{k}.{lang}" for k in ("title", "q") for lang in ("ar", "en"))}
        ids |= {r["id"] for r in _new_answer_rows(op["masala"], op["answer_variable"])}
        taken = {r["id"] for r in rows if r.get("id")} | store.taken
        purged = _safe(store.base / "ids.purged", store.base)
        if purged.exists():
            taken |= set(purged.read_text(encoding="utf-8").split())
        if conflict := sorted(ids & taken):
            raise SystemExit(f"معرفات السؤال المصدري مستعملة أو مطروحة: {conflict}")
    return tag


def _definition(op: dict, masala: dict, ix: dict) -> None:
    from .curate import _new_answer_rows
    answer = _new_answer_rows(masala["id"], op["answer_variable"])
    stem = masala["id"][len("masala:"):]
    if masala.get("bab_id") != op["bab_id"] or masala.get("variables") != [answer[0]["id"]]:
        raise SystemExit("تعريف المسألة المصدرية لا يطابق منشأها")
    expected = list(answer)
    for name, key, suffix in (("title", "title_key", "title"), ("question", "question_key", "q")):
        text_key = f"text:{stem}.{suffix}"
        if masala.get(key) != text_key:
            raise SystemExit("مفتاح نص المسألة المصدرية لا يطابق منشأه")
        for lang in ("ar", "en"):
            expected.append({"entity": "Text", "id": f"{text_key}.{lang}", "key": text_key,
                             "owner_ref": masala["id"], "kind": name, "lang": lang, "level": "student",
                             "body": op[name][lang].strip(), "provenance": "machine", "source_lang": "ar"})
    for row in expected:
        if ix.get(row["id"], (None, {}))[1] != row:
            raise SystemExit("تعريف الجواب أو نصوص المسألة المصدرية لا يطابق منشأه")


def verified_origin(base: Path, masala: dict, ix: dict, source_store: Path | None = None) -> dict | None:
    """يفحص recast العقد المثبت؛ الوسم وحده أو علم في الجواب لا يصنع منشأ."""
    tags = [t for t in masala.get("tags", []) if t.startswith(TAG)]
    if not tags:
        return None
    matching = [op for op in _plans(base) if TAG + fingerprint(op) in tags and op["masala"] == masala["id"]]
    if len(tags) != 1 or len(matching) != 1:
        raise SystemExit("منشأ المسألة المصدرية مفقود أو متعارض")
    op = matching[0]
    _definition(op, masala, ix)
    corpus = load(base)
    rows = [dict(value, entity=corpus.types[k]) for k, value in corpus.entities.items()]
    _witnesses(op, rows, source_store)
    return op


def apply(ops: list[dict], pack: str, base: Path, stamp: str | None = None) -> dict:
    """معاملة الفرع وحده: حراس على نسخة، ثم استبدال ملفات مجهزة واسترجاع عند إخفاق الكتابة."""
    from . import curate
    if not ops or any(op.get("op") != "new_masala" or "source_question" not in op for op in ops):
        raise SystemExit("لا يخلط source_question بعمليات curate الأخرى في الدفعة نفسها")
    if not isinstance(pack, str) or not re.fullmatch(r"[a-z][a-z0-9_]*", pack):
        raise SystemExit("اسم حزمة السؤال المصدري غير صالح")
    before_snapshot = snapshot(base)
    source_plan = plan_path(base)
    plan_before = source_plan.read_bytes() if source_plan.exists() else None
    store = curate.Store(base, pack)
    before_rows = copy.deepcopy(store.files)
    guard_before = curate._guards(load(base))
    created = []
    for op in ops:
        if curate.new_masala(store, op):
            created.append(copy.deepcopy(op))
    if not created:
        return {"new_masail": [], "ranks_now": {}, "source_questions": 0}
    writes = {}
    for path, rows in store.files.items():
        old = before_rows[path]
        if rows[:len(old)] != old:
            raise SystemExit("فرع السؤال المصدري لا يغير صفوفًا قائمة")
        if len(rows) > len(old):
            old_bytes = path.read_bytes()
            extra = b"".join(_canonical(row) + b"\n" for row in rows[len(old):])
            writes[path] = old_bytes + (b"\n" if old_bytes and not old_bytes.endswith(b"\n") else b"") + extra
    plan_bytes = plan_before or b""
    writes[source_plan] = plan_bytes + (b"\n" if plan_bytes and not plan_bytes.endswith(b"\n") else b"") \
        + b"".join(json.dumps(op, ensure_ascii=False, allow_nan=False).encode("utf-8") + b"\n" for op in created)
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp) / "claims"
        shutil.copytree(base, stage)
        for path, content in writes.items():
            if path == source_plan:
                continue
            (stage / path.relative_to(base)).write_bytes(content)
        corpus = load(stage)
        errors = corpus.errors + [e for e in curate._guards(corpus) if e not in guard_before]
        if errors:
            raise SystemExit("رُفض السؤال المصدري قبل الكتابة:\n" + "\n".join(errors[:10]))
    # قد يكون المخزن تغير أثناء الحراس؛ لا تُكتب خطة شاهد صار قديمًا في تلك النافذة.
    for op in created:
        _witnesses(op, _rows(store))
    if snapshot(base) != before_snapshot or (source_plan.read_bytes() if source_plan.exists() else None) != plan_before:
        raise SystemExit("تغير الأساس أثناء التحضير؛ لم يكتب السؤال المصدري")
    originals = {p: p.read_bytes() if p.exists() else None for p in writes}
    staged, backups, changed, retained = {}, {}, [], set()
    new_dirs = []
    try:
        for path, content in writes.items():
            _safe(path, base.parent)
            if not path.parent.exists():
                path.parent.mkdir(parents=True)
                new_dirs.append(path.parent)
            with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".source-question-", delete=False) as f:
                f.write(content)
                staged[path] = Path(f.name)
            if originals[path] is not None:
                shutil.copymode(path, staged[path])
                with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".source-question-backup-", delete=False) as f:
                    f.write(originals[path])
                    backups[path] = Path(f.name)
                shutil.copymode(path, backups[path])
        # خطة النجاح أخيرة؛ وعند استثناء يرد كل ملف استُبدل، بلا لمس الطابور أو القفل.
        for path in writes:
            _safe(path, base.parent)
            os.replace(staged[path], path)
            changed.append(path)
    except BaseException as failure:
        problems = []
        for path in reversed(changed):
            try:
                if originals[path] is None:
                    path.unlink(missing_ok=True)
                else:
                    os.replace(backups[path], path)
            except OSError as restore_error:
                backup = backups.get(path)
                if backup is not None:
                    retained.add(backup)
                problems.append(f"{path}: {restore_error}؛ نسخة الاستعادة: {backup or 'الملف لم يكن موجودًا'}")
        if problems:
            raise SystemExit("إخفاق كتابة السؤال المصدري ثم إخفاق استعادة جزئية؛ لا نجاح ولا إعادة تلقائية. "
                             "حُفظت نسخ الاستعادة ولم تُحذف:\n" + "\n".join(problems)) from failure
        raise
    finally:
        for p in [*staged.values(), *backups.values()]:
            if p not in retained:
                p.unlink(missing_ok=True)
        for directory in reversed(new_dirs):
            if not any(directory.iterdir()):
                directory.rmdir()
    return {"new_masail": [("source_question", op["masala"]) for op in created],
            "ranks_now": {}, "source_questions": len(created)}
