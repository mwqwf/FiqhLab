"""D-295 · الشرط (٢) من ملحق P-018 (ب) لصفّ `kharshi-wasaya-j8`: ترقيمُ دلائل 91 ج8 مقيسٌ من مواصفة حاشية العدوي.

كلُّ صفٍّ في `qa/hashiya_adawi.jsonl` (D-271) قُرئ موضعُه من المخزن (صور طبعة بولاق 1317) في صفحة دلائل مسمّاةٍ برقمها
المطبوع ومعرّفها («دلائل 91 ج8 ص194 (page_id 2253)»). فإن كان رقمُها المطبوع رقمَ صفحة المخزن نفسَه، وكان
page_id − الصفحة ثابتاً في الكلّ، فالترقيمُ مطابقٌ بإزاحةٍ واحدة. لا نصَّ من الشاملة في الناتج.
تشغيل: python qa/dalail_witness/2026-11-01_d292/kharshi_numbering.py  ⇐ kharshi_numbering.jsonl بجواره
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RE = re.compile(r"ج8 ص(\d+) \(page_id (\d+)\)")
out = []
for ln in (ROOT / "qa" / "hashiya_adawi.jsonl").read_text(encoding="utf-8").splitlines():
    r = json.loads(ln)
    m = RE.search(r.get("dalail", ""))
    if not m:
        continue
    dp, pid = int(m.group(1)), int(m.group(2))
    out.append({"locus": r["locus"], "store_page": r["page"], "dalail_page": dp, "dalail_page_id": pid,
                "offset": pid - dp, "match": dp == r["page"]})
offsets = sorted({x["offset"] for x in out})
dst = Path(__file__).with_name("kharshi_numbering.jsonl")
dst.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in out), encoding="utf-8")
print(f"✓ {sum(x['match'] for x in out)} من {len(out)} موضعاً على {len({x['store_page'] for x in out})} صفحة · الإزاحات {offsets}")
