"""عرضُ مسألةٍ للحكم عليها: سؤالُها ووسومُها وكلُّ قولٍ حيٍّ برمزه وقيده ومقتطفه، ثم نصُّ صفحة الموضع من المخزن.
تشغيل (من factory): PYTHONPATH=. python ../qa/scan/2026-10-29_salah_polarity/show.py <masala-suffix> [--page]"""
import json
import sys

from fiqhlab_factory.claims import ROOT, load
from fiqhlab_factory.lint_claims import _live_by_masala, _questions, claim_excerpt

c = load(ROOT / "claims")
ar = _questions(c)
live = _live_by_masala(c, "salah")
want_page = "--page" in sys.argv
for suf in [a for a in sys.argv[1:] if not a.startswith("--")]:
    mid = suf if suf.startswith("masala:") else f"masala:salah.{suf}"
    m = c.entities[mid]
    print("══", mid, m.get("status"), m.get("tags"), "\n   س:", ar.get(m["question_key"]))
    for v in m.get("variables", []):
        print("   متغيّر:", v, (c.entities.get(v) or {}).get("values"), (c.entities.get(v) or {}).get("role"))
    pages = set()
    for k, q in live.get(mid, []):
        L0 = c.entities.get(k["locus_ids"][0])
        pages.add((L0["source_id"].split(":", 1)[1], L0["page"]))
        print(f"   - {q['id'].split('.')[-1]:8} {q.get('holder')} | {q['ruling']['hukm']} | "
              f"{json.dumps(q['ruling']['conditions'], ensure_ascii=False)} | {q.get('trust')} | {k['id']} | ص{L0['page']}\n"
              f"       «{claim_excerpt(c, k)}»")
    if want_page:
        for src, p in sorted(pages):
            for ln in (ROOT / "factory" / "store" / f"{src}.jsonl").read_text(encoding="utf-8").splitlines():
                d = json.loads(ln)
                if d.get("page") == p:
                    print(f"   ⟦{src} ص{p} {d.get('origin')}⟧ {d['text']}")
