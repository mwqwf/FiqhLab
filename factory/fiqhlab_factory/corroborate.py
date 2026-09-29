"""M3.4 مطابقة المصادر: ربط مسائل مصدر ثانٍ بمسائل المصدر الأول ليتعاضد القول (R1 ← R2).

لكل مسألة في المصدر الثاني يُسأل النموذج: أيّ مسائل المصدر الأول هي نفسها (أو لا شيء)؟
- المطابَقة: تُنقل أقوالها إلى المسألة الأولى؛ فإن وافق قولٌ قولاً موجوداً (المذهب نفسه والحكم نفسه، وصاحبه
  نفسه إن كان other) أُلحقت دعواه بالقول الموجود، وإلا صار قولاً جديداً فيها. ومتغيّراتها تُضاف إلى المسألة.
- غير المطابَقة: تبقى مسألة مستقلة.
الرتبة بعدها يحسبها حارس الثقة من المواضع (compute_rank)، ولا يعلنها هذا الملف: يُكتب trust المحسوب فقط.
تشغيل: python -m fiqhlab_factory.corroborate <pack> <primary-src-slug> <secondary-src-slug>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from .claims import ROOT, load
from .extract import append
from .llm import EXTRACTOR, Client
from .match import _idf, score, words
from .trust import compute_rank, verified_loci

SHORTLIST = 10   # أقرب عشر مسائل بالترشيح الحتميّ تُعرض على النموذج

MATCH_PROMPT = """أمامك قائمة مسائل مرقّمة من كتاب «{a}»، ثم مسألة من كتاب «{b}».
هل مسألة «{b}» هي **بعينها** إحدى مسائل القائمة (السؤال الفقهي نفسه، لا مجرد موضوع قريب)؟
أعد JSON فقط: {{"match": رقم المسألة المطابقة أو null}}

القائمة:
{listing}

مسألة «{b}»: {q}"""


def _rows(pack_dir: Path, slug: str) -> dict[Path, list[dict]]:
    return {f: [json.loads(ln) for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()]
            for f in sorted(pack_dir.glob(f"{slug}.p*.jsonl"))}


def _text(rows: list[dict], key: str) -> str:
    return next((r["body"] for r in rows if r["entity"] == "Text" and r["key"] == key and r["lang"] == "ar"), "")


def locked_in(rows_by_file: dict[Path, list[dict]], lock_path: Path) -> list[str]:
    """معرّفاتُ المصدر الثاني المقفلة في `ids.lock` — وهي ما يحذفه `run` أو ينقله بمعرّفٍ جديد."""
    if not lock_path.exists():
        return []
    locked = set(lock_path.read_text(encoding="utf-8").split())
    return sorted({r["id"] for rows in rows_by_file.values() for r in rows if r.get("id") in locked})


def run(pack: str, primary: str, secondary: str) -> dict:
    """⛔ مهجور (D-101): يحذف مسألة المصدر الثاني وينقل أقوالها بمعرّفاتٍ جديدة، وذلك يخرق INV-08
    متى أُقفلت المعرّفات. البديلُ غيرُ الهادم: `python -m fiqhlab_factory.corroborate_sheet`."""
    pack_dir = ROOT / "claims" / pack
    A, B = _rows(pack_dir, primary), _rows(pack_dir, secondary)
    hit = locked_in(B, ROOT / "claims" / "ids.lock")
    if hit:
        raise SystemExit(f"✗ corroborate.run مهجور: سيحذف أو يعيد تسمية {len(hit)} معرّفاً مقفلاً في ids.lock "
                         f"(INV-08، مثل {hit[0]}) — استعمل: python -m fiqhlab_factory.corroborate_sheet (D-101)")
    a_rows = [r for rows in A.values() for r in rows]
    a_masail = [r for r in a_rows if r["entity"] == "Masala"]
    a_questions = [_text(a_rows, m["question_key"]) for m in a_masail]
    # ترشيحٌ حتميّ قبل النموذج: أقربُ عشرٍ بتشابه IDF بدل عرض كل مسائل المصدر الأول في كل نداء
    # (الأصل كان يُرسل المئة والمئتين في كلّ سؤال: حصةٌ تُنفَق ودقّةٌ تضيع في الزحام).
    idf = _idf([{"text": q} for q in a_questions])
    client = Client(EXTRACTOR)
    stats = {"matched": 0, "unmatched": 0, "claims_joined": 0, "qawl_added": 0}
    a_file_of = {r["id"]: f for f, rows in A.items() for r in rows if r["entity"] == "Masala"}
    for bf, brows in B.items():
        by_id = {r.get("id"): r for r in brows}
        for m in [r for r in brows if r["entity"] == "Masala"]:
            q = _text(brows, m["question_key"])
            qw = words(q)
            short = sorted(range(len(a_masail)), key=lambda i: -score(qw, words(a_questions[i]), idf))[:SHORTLIST]
            if not short:
                stats["unmatched"] += 1
                continue
            listing = "\n".join(f"{i}. {a_questions[i]}" for i in short)
            ans, _ = client.ask(MATCH_PROMPT.format(a=primary, b=secondary, listing=listing, q=q), tag=f"match:{m['id']}")
            idx = ans.get("match") if isinstance(ans, dict) else None
            # الرقم المعاد هو رقمُ المسألة في الفهرس الأصلي (فالقائمة مرقّمة به لا بترتيب الترشيح)
            if not isinstance(idx, int) or idx not in short:
                stats["unmatched"] += 1
                continue
            stats["matched"] += 1
            target = a_masail[idx]
            af = a_file_of[target["id"]]
            arows = A[af]
            target["variables"] = sorted(set(target["variables"]) | set(m["variables"]))
            # المتغيّرات ونصوصها تنتقل مع أقوالها
            moved_vars = [r for r in brows if r["entity"] in ("Variable",) and r["id"] in m["variables"]]
            moved_texts = [r for r in brows if r["entity"] == "Text" and any(r["owner_ref"] == v["id"] for v in moved_vars)]
            arows += [r for r in moved_vars + moved_texts if r not in arows]
            a_qawls = [r for r in arows if r["entity"] == "Qawl" and r["masala_id"] == target["id"]]
            moved: set[str] = set()  # المتغيّرات تبقى في B أيضاً: قد تشاركها مسائل غير مطابَقة (والتكرار المطابق مقبول)
            for bq in [r for r in brows if r["entity"] == "Qawl" and r["masala_id"] == m["id"]]:
                same = next((aq for aq in a_qawls if aq["madhhab"] == bq["madhhab"]
                             and aq["ruling"]["hukm"] == bq["ruling"]["hukm"]
                             and (bq["madhhab"] != "other" or aq.get("holder") == bq.get("holder"))), None)
                claims = [by_id[c] for c in bq["claims"] if c in by_id]
                loci = [by_id[li] for c in claims for li in c["locus_ids"] if li in by_id]
                # نصوص القول المنقول تنتقل معه بمالكها الجديد، وإلا بقيت في B تحيل إلى قولٍ زال
                qawl_texts = [r for r in brows if r["entity"] == "Text" and r.get("owner_ref") == bq["id"]]
                if same:  # القول نفسه من مصدر ثانٍ: تُلحق دعواه به (التعاضد)
                    for c in claims:
                        c["subject_ref"] = same["id"]
                    same["claims"] = sorted(set(same["claims"]) | set(bq["claims"]))
                    stats["claims_joined"] += len(claims)
                    for t in qawl_texts:
                        t["owner_ref"] = same["id"]
                else:  # قول لم يذكره المصدر الأول في هذه المسألة: قول جديد فيها
                    n = sum(1 for aq in a_qawls if aq["madhhab"] == bq["madhhab"]) + 1
                    scope = bq["madhhab"] + (f".{n}" if n > 1 else "")
                    new_id = f"qawl:{target['id'][7:]}.{scope}"
                    for c in claims:
                        c["subject_ref"] = new_id
                    nq = dict(bq, id=new_id, masala_id=target["id"])
                    arows.append(nq)
                    a_qawls.append(nq)
                    stats["qawl_added"] += 1
                    for t in qawl_texts:
                        t["owner_ref"] = new_id
                    # الصفوف المطابقة كلّها تُنقل لا الأوّل وحده (جدولٌ ذو صفّين كان تسقط بقيّته)
                    for r in brows:
                        if r["entity"] == "DecisionTable" and r["masala_id"] == m["id"]:
                            rows_of_bq = [row for row in r["rows"] if row["qawl_id"] == bq["id"]]
                            if rows_of_bq:
                                arows.append(dict(r, masala_id=target["id"], source_scope=scope,
                                                  rows=[dict(row, qawl_id=new_id) for row in rows_of_bq]))
                arows += [r for r in claims + loci + qawl_texts if r not in arows]
                moved |= {bq["id"]} | {r["id"] for r in claims + loci + qawl_texts}
            # المسألة المدموجة ونصوصها وجداولها وكل ما نُقل منها يُحذف من ملف المصدر الثاني (لم تُقفل معرّفاتها بعد)
            moved |= {m["id"]} | {r["id"] for r in brows if r["entity"] == "Text" and r["owner_ref"] == m["id"]}
            brows[:] = [r for r in brows if r.get("id") not in moved
                        and not (r["entity"] == "DecisionTable" and r["masala_id"] == m["id"])]
        B[bf] = brows
    # الكتابة ثم التحقق — **وإن فسدت المدوّنة رُدّت الملفات كما كانت**: رتبةٌ تُحسب من مدوّنةٍ
    # ناقصة ليست رتبةً محسوبة، والتسجيلُ في الطابور لا يُصلح ملفاً كُتب.
    before = {f: f.read_text(encoding="utf-8") for f in list(A) + list(B)}
    for f, rows in list(A.items()) + list(B.items()):
        f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    c = load(ROOT / "claims")
    if c.errors:
        for f, text in before.items():
            f.write_text(text, encoding="utf-8")
        for e in c.errors[:20]:
            append(ROOT / "qa" / "review_queue.jsonl", {"why": "خطأ بعد المطابقة (رُدّت الملفات)", "error": e})
        raise SystemExit("✗ المدوّنة فسدت بالمطابقة فرُدّت كما كانت:\n" + "\n".join(c.errors[:5]))
    ok = verified_loci(c)
    for f in list(A) + list(B):
        rows = [json.loads(ln) for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()]
        for r in rows:
            if r["entity"] == "Qawl" and r["id"] in c.entities:
                r["trust"] = compute_rank(c, c.entities[r["id"]], ok)
        f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    return stats


if __name__ == "__main__":
    print(run(*sys.argv[1:4]))
