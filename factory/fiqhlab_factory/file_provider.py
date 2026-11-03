"""المزوّدُ الملفّيّ (D-108): حَكَمٌ بلا شبكةٍ ولا مفتاح — **وكلاءُ الجلسة** يحكمون من ملفّات.

**لماذا:** المدقّقُ البصريّ (D-050) يشترط عائلةً لم تستخرج ولم تتحقّق ولم تحكم، ويشترط أن يرى
صورةَ الورقة. وعائلةُ `claude` متاحةٌ في الجلسة نفسها بلا سرٍّ ولا حصّة — لكنها لا تُنادى من
الشيفرة. فصار النداءُ **ملفّاً**: الشيفرةُ تكتب الحالة، والوكيلُ يحكم، والشيفرةُ تقرأ الحكم.

الدورة (والتفصيلُ ونصُّ تكليف الوكيل حرفياً في `docs/FILE_PROVIDER.md`):
  1. `FIQHLAB_FILE_PROVIDER=<مجلد> python -m fiqhlab_factory.audit_visual cycle faraid`
     ⇐ كلُّ بندٍ بلا حكمٍ يُكتب في `<مجلد>/cases.jsonl` (وصورتُه في `img/`) ويبقى «ينتظر».
  2. `python -m fiqhlab_factory.file_provider export <مجلد>` ⇐ دفعاتٌ في `<مجلد>/batches/`.
  3. وكيلٌ لكلّ دفعة يعيد JSON؛ ثم `import <مجلد> <ملف>...` يتحقّق ويكتب `verdicts.jsonl`.
  4. يُعاد الأمرُ (1) فتُقرأ الأحكام، ثم `report`.

⛔ **الضماناتُ في البنية لا في النيّة:**
  - `cases.jsonl` لا يحمل إلا `id` و`prompt` و`image` (و`image2` للمجاورة) و`allowed` و`kind` — **لا `_forge` ولا
    معرّفَ دعوى**؛ فالوكيلُ والجلسةُ الأمّ لا يعرفان أيَّ الحالات مزوّرة.
  - الحالةُ المنتظرة **ليست حكماً**: `Pending` يُرفع فلا يُكتب شيءٌ في الورقة ولا في الدعاوى.
  - كلُّ ملفّ أحكامٍ يُستورد تُسجَّل بصمتُه (sha256) في `imports.jsonl`، وما لم يُتحقَّق منه يُرفض.

الاستعمال:
  python -m fiqhlab_factory.file_provider status <مجلد>
  python -m fiqhlab_factory.file_provider export <مجلد> [--image-batch 5] [--text-batch 11] [--only r --out batches_recheck]
  python -m fiqhlab_factory.file_provider import <مجلد> <ملف_أحكام.json> [...]
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import shutil
import sys
import threading
import time
from pathlib import Path

from .llm import Pending, parse_json

def selected_auditor() -> str:
    """اختيار صريح عند بدء العملية؛ اسم عائلة جلسة لا إصدار نموذج مخمّن."""
    model = os.environ.get("FIQHLAB_FILE_AUDITOR", "file:claude-session")
    if model not in {"file:claude-session", "file:gpt-session"}:
        raise ValueError("هوية المدقق الملفّي غير مدعومة: " + model)
    return model


MODEL = selected_auditor()
DEFAULT_ALLOWED = ("correct", "wrong", "unclear")
IMAGE_BATCH = 5    # 4–6 حالاتٍ للصورة: الصورةُ ثقيلةٌ على سياق الوكيل
TEXT_BATCH = 11    # 10–12 للنصّ
_LOCK = threading.Lock()   # `audit_visual.run` يسأل من أربعة خيوط


def case_id(prompt: str, image: bytes | list[bytes] | None = None) -> str:
    """معرّفُ الحالة: بصمةُ التعليمة **وبصمةُ الصورة** — فصورةٌ أخرى بالتعليمة نفسها حالةٌ أخرى.

    وحين تكون صورتان (الصفحةُ والمجاورة · D-128) تدخل بصمتاهما معاً بترتيبهما؛ والصورةُ الواحدة
    بصمتُها كما كانت فلا تتبدّل معرّفاتُ الحالات القائمة.
    """
    images = image if isinstance(image, list) else ([] if image is None else [image])
    fp = "".join(hashlib.sha256(im).hexdigest() for im in images)
    return hashlib.sha256((prompt + fp).encode("utf-8")).hexdigest()[:16]


def allowed_verdicts(prompt: str) -> list[str]:
    """القيمُ المسموحة تُقرأ من التعليمة نفسها (`"verdict": "a|b|c"`) فلا تفترق عنها."""
    hits = re.findall(r'"verdict"\s*:\s*"([a-z_|]+)"', prompt)
    return hits[-1].split("|") if hits else list(DEFAULT_ALLOWED)


def _rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out = []
    for ln in path.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            try:
                out.append(json.loads(ln))
            except json.JSONDecodeError:
                continue
    return out


def verdicts(d: Path, expected_model: str | None = None) -> dict[str, dict]:
    """{المعرّف: الحكم} — وأوّلُ حكمٍ لمعرّفٍ هو الحَكَم (لا يُكتب فوقه)."""
    out: dict[str, dict] = {}
    for r in _rows(d / "verdicts.jsonl"):
        out.setdefault(r.get("id", ""), r)
    if expected_model is not None:
        for row in out.values():
            # الآثار القديمة بلا هوية لا تُرقّى إلى شهادة من عائلة جديدة.
            by = row.get("by", "file:claude-session")
            if by != expected_model:
                raise ValueError("هوية حكم محفوظ لا تطابق المدقق المختار؛ استخدم مجلدًا جديدًا: " + str(by))
    return out


def cases(d: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for r in _rows(d / "cases.jsonl"):
        out.setdefault(r.get("id", ""), r)
    return out


def _split(parts: list[dict]) -> tuple[str, list[bytes]]:
    prompt = "".join(p.get("text", "") for p in parts if "text" in p)
    images = [base64.b64decode(p["inline_data"]["data"]) for p in parts if p.get("inline_data")]
    return prompt, images


def scoped_case_id(cid: str, namespace: str) -> str:
    """نطاق استئناف اختياري؛ لا يغيّر النص والصورة ولا معرّفهما التاريخي."""
    if not isinstance(namespace, str) or not namespace:
        raise ValueError("نطاق الحالة فارغ أو غير صالح")
    return hashlib.sha256(f"{namespace}:{cid}".encode("utf-8")).hexdigest()[:16]


def answer(d: Path, parts: list[dict], namespace: str | None = None) -> str:
    """حكمٌ مسجَّلٌ لهذه الحالة (نصَّ JSON)، أو تُكتب الحالةُ ويُرفع `Pending`.

    ⛔ لا يُخترع هنا حكمٌ بحال: غيابُ الحكم انتظارٌ لا «unclear» ولا «correct».
    """
    prompt, images = _split(parts)
    cid = case_id(prompt, images)
    if namespace is not None:
        cid = scoped_case_id(cid, namespace)
    with _LOCK:
        got = verdicts(d, expected_model=MODEL).get(cid)
        if got:
            return json.dumps({"verdict": got["verdict"], "why": got.get("why", "")}, ensure_ascii=False)
        if cid not in cases(d):
            write_case(d, cid, prompt, images)
    raise Pending(f"الحالة {cid} تنتظر حكمَ الملف في {d}")


def write_case(d: Path, cid: str, prompt: str, images: list[bytes], batch: str | None = None) -> dict:
    """يكتب حالةً واحدةً منتظرة (وصورَها في `img/`) — بلا قفل: المنادي يمسكه أو يكتب وحده.

    و`batch` وسمُ دفعةٍ يعيّنها التعدادُ الشامل (D-141) فيحفظها `export` مجموعةً لا يفرّقها؛ وهو وسمٌ
    مرتَّبٌ لا يدلّ على شيء (⛔ لا `_forge` ولا معرّفَ دعوى، كسائر الحقول).
    """
    d.mkdir(parents=True, exist_ok=True)
    image = images[0] if images else None
    row = {"id": cid, "kind": "image" if image is not None else "text",
           "allowed": allowed_verdicts(prompt), "prompt": prompt}
    if batch:
        row["batch"] = batch
    if image is not None:
        (d / "img").mkdir(exist_ok=True)
        (d / "img" / f"{cid}.jpg").write_bytes(image)
        row["image"] = f"img/{cid}.jpg"
        if len(images) > 1:
            # الصورةُ الثانية: الورقةُ المجاورة حين يعبر الموضعُ حدَّ الصفحة (D-128)
            (d / "img" / f"{cid}.2.jpg").write_bytes(images[1])
            row["image2"] = f"img/{cid}.2.jpg"
    with (d / "cases.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row


# ─────────────────────────────── التصدير والاستيراد ───────────────────────────────

def export(d: Path, image_batch: int = IMAGE_BATCH, text_batch: int = TEXT_BATCH,
           only: str | None = None, out_name: str = "batches") -> list[Path]:
    """يقسم الحالاتِ التي بلا حكمٍ إلى دفعات: `batches/bNNN/cases.json` وصورُها بجوارها.

    ⛔ الدفعةُ مجلّدٌ مستقلّ: الوكيلُ يقرأ مجلّدَ دفعته وحده، ولا يحتاج شيئاً خارجه.
    و`only`: الموسومُ بدفعةٍ يبدأ وسمُها به وحده (‏`r` لدفعات المراجعة · D-152) في `out_name` — فلا يُمسّ `batches/`.
    """
    done = verdicts(d)
    todo = [c for c in cases(d).values() if c.get("id") not in done]
    if only:
        todo = [c for c in todo if str(c.get("batch") or "").startswith(only)]
    if not out_name or "/" in out_name or out_name.startswith("."):
        raise SystemExit(f"✗ اسمُ مجلّد الدفعات {out_name!r} غيرُ صالح")
    out = d / out_name
    if out.exists():
        shutil.rmtree(out)   # الدفعاتُ مشتقّةٌ تُعاد كاملةً (لا تُخلط بدفعاتِ تصديرٍ سابق)
    made: list[Path] = []
    # ⛔⛔ حالاتُ التعداد الشامل (D-141) موسومةٌ بدفعتها: تُصدَّر **دفعةً كما وُسمت** لا تُقطَّع مع غيرها —
    #    فكلُّ دفعةٍ فيها مزوّرتُها، ووكيلٌ واحدٌ يحكم فيها كلِّها (وبه تُعرف ثقتُها). وما لا وسمَ له كما كان.
    chunks: list[list[dict]] = []
    tagged: dict[str, list[dict]] = {}
    for c in todo:
        if c.get("batch"):
            tagged.setdefault(c["batch"], []).append(c)
    chunks += [tagged[k] for k in sorted(tagged)]
    for kind, size in (("image", image_batch), ("text", text_batch)):
        group = [c for c in todo if c.get("kind", "text") == kind and not c.get("batch")]
        chunks += [group[i:i + size] for i in range(0, len(group), size)]
    for chunk in chunks:
        b = out / f"b{len(made) + 1:03d}"
        b.mkdir(parents=True)
        items = []
        for c in chunk:
            item = {"id": c["id"], "allowed": c.get("allowed") or list(DEFAULT_ALLOWED),
                    "prompt": c["prompt"]}
            if c.get("image"):
                src = d / c["image"]
                if not src.exists():
                    continue   # حالةٌ بلا صورتها لا تُعرض (لا حكمَ على صورةٍ غائبة)
                shutil.copyfile(src, b / f"{c['id']}.jpg")
                item["image"] = f"{c['id']}.jpg"
            if c.get("image2"):
                src2 = d / c["image2"]
                if not src2.exists():
                    continue   # ⛔ صورتان مطلوبتان وغابت الثانية: لا تُعرض بنصفها
                shutil.copyfile(src2, b / f"{c['id']}.2.jpg")
                item["image2"] = f"{c['id']}.2.jpg"
            items.append(item)
        if not items:
            shutil.rmtree(b)
            continue
        (b / "cases.json").write_text(json.dumps({"batch": b.name, "cases": items},
                                                 ensure_ascii=False, indent=1), encoding="utf-8")
        made.append(b)
    print(f"✓ {len(made)} دفعة في {out} — {len(todo)} حالة بلا حكم ({len(done)} محكومة)")
    return made


def _answers(raw: str) -> list:
    got = parse_json(raw)
    if isinstance(got, dict):
        got = got.get("verdicts") or got.get("answers") or [got]
    return got if isinstance(got, list) else []


def answer_files(d: Path) -> dict[str, tuple[Path, list]]:
    """{sha256: (المسار، أجوبتُه)} لكلّ ملفّ أجوبةٍ محفوظٍ تحت المجلّد (‏`answers*/…json`) — **الأجوبةُ الخامُ
    كما أعادها الوكيل**، وبصمتُها هي `file_sha256` في `verdicts.jsonl`: فبها تُعرف الدفعةُ وما أجاب فيها (D-141)."""
    out: dict[str, tuple[Path, list]] = {}
    for f in sorted(d.glob("answers*/*.json")):
        raw = f.read_bytes()
        try:
            rows = _answers(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            rows = []
        out.setdefault(hashlib.sha256(raw).hexdigest(), (f, rows))
    return out


def import_(d: Path, files: list[Path]) -> dict:
    """يستورد أحكامَ الوكلاء بعد التحقّق: معرّفٌ معروف، وحكمٌ من المسموح لحالته، وسببٌ غيرُ فارغ.

    وما سوى ذلك **يُرفض ويُطبع سببُه** ولا يُكتب — والحالةُ تبقى منتظرةً تُعاد في تصديرٍ قادم.
    """
    known, done = cases(d), verdicts(d, expected_model=MODEL)
    stats = {"accepted": 0, "rejected": 0, "duplicate": 0}
    rejected: list[str] = []
    new: list[dict] = []
    log: list[dict] = []
    for f in files:
        raw = f.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        try:
            rows = _answers(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as e:
            rows = []
            rejected.append(f"{f.name}: لا JSON ({e})")
        acc = rej = 0
        for r in rows:
            cid = (r or {}).get("id") if isinstance(r, dict) else None
            v = (r or {}).get("verdict") if isinstance(r, dict) else None
            why = str((r or {}).get("why") or "").strip() if isinstance(r, dict) else ""
            if not isinstance(cid, str) or cid not in known:
                rejected.append(f"{f.name}: معرّفٌ غيرُ معروف {cid!r}")
            elif v not in (known[cid].get("allowed") or DEFAULT_ALLOWED):
                rejected.append(f"{f.name}: {cid} حكمٌ غيرُ مسموح {v!r}")
            elif not why:
                rejected.append(f"{f.name}: {cid} بلا سبب")
            elif cid in done:
                stats["duplicate"] += 1
                continue
            else:
                row = {"id": cid, "verdict": v, "why": why, "by": MODEL, "file_sha256": digest,
                       "t": int(time.time())}
                done[cid] = row
                new.append(row)
                acc += 1
                continue
            rej += 1
        stats["accepted"] += acc
        stats["rejected"] += rej
        log.append({"file": f.name, "sha256": digest, "accepted": acc, "rejected": rej,
                    "t": int(time.time())})
    with _LOCK:
        d.mkdir(parents=True, exist_ok=True)
        if new:
            with (d / "verdicts.jsonl").open("a", encoding="utf-8") as fh:
                for r in new:
                    fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        with (d / "imports.jsonl").open("a", encoding="utf-8") as fh:
            for r in log:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    for msg in rejected[:30]:
        print(f"  ✗ {msg}")
    print(f"✓ استيراد: {stats}")
    stats["reasons"] = rejected
    return stats


def status(d: Path) -> dict:
    c, v = cases(d), verdicts(d)
    res = {"cases": len(c), "judged": sum(1 for k in c if k in v), "pending": sum(1 for k in c if k not in v)}
    print(f"المزوّد الملفّيّ {d}: {res}")
    return res


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    cmd, d, rest = argv[0], Path(argv[1]), argv[2:]
    opts = {a: b for a, b in zip(rest, rest[1:]) if a.startswith("--")}
    if cmd == "status":
        status(d)
    elif cmd == "export":
        export(d, int(opts.get("--image-batch", IMAGE_BATCH)), int(opts.get("--text-batch", TEXT_BATCH)),
               only=opts.get("--only"), out_name=opts.get("--out", "batches"))
    elif cmd == "import":
        files = [Path(a) for a in rest if not a.startswith("--")]
        if not files:
            print("⛔ أعطِ ملفَّ أحكامٍ واحداً على الأقلّ")
            return 2
        return 0 if import_(d, files)["rejected"] == 0 else 1
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
