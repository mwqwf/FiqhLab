"""سياقُ كلمةٍ في صفحة المخزن: python ctx.py <source> <page> <كلمة> [عرض]
يطبع كلَّ موضعٍ للكلمة في نصّ الصفحة (مقاطع المؤلّف وغيرها بوسمها) بنافذةٍ حوله."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
src, page, word = sys.argv[1], int(sys.argv[2]), sys.argv[3]
w = int(sys.argv[4]) if len(sys.argv) > 4 else 300
for ln in (ROOT / "factory" / "store" / f"{src}.jsonl").read_text(encoding="utf-8").splitlines():
    d = json.loads(ln)
    if d.get("page") != page:
        continue
    t = d["text"].replace("\n", " ")
    i = t.find(word)
    while i >= 0:
        print(f"⟦{src} ص{page} {d.get('origin')}⟧ …{t[max(0, i - w):i + w]}…\n")
        i = t.find(word, i + w)
