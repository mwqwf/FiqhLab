"""إحصاءُ أزواج (فعل السؤال بعد «هل»، الرمز) في أقوال الصلاة الحيّة بمسائلها النشطة غير المحجوبة — تمهيدٌ للمسح.
تشغيل (من factory): python ../qa/scan/2026-10-29_salah_polarity/census.py"""
import collections

from fiqhlab_factory.claims import ROOT, load
from fiqhlab_factory.lint_claims import _live_by_masala, _questions, question_class

c = load(ROOT / "claims")
ar = _questions(c)
cnt = collections.Counter()
for mid, rows in _live_by_masala(c, "salah").items():
    m = c.entities[mid]
    if m.get("status") != "active" or any(str(t).endswith(":held") for t in m.get("tags") or []):
        continue
    cls, verb = question_class(ar.get(m.get("question_key", ""), ""))
    if verb == "<بلا هل>":
        continue
    for k, q in rows:
        cnt[(verb, q["ruling"]["hukm"])] += 1
for (v, h), n in sorted(cnt.items()):
    print(v, h, n)
