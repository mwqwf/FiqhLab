"""حوافُّ الرسم المحسوبة: «مسائل مشابهة» تُحسب حتميّاً عند البناء (D-051 §٢).

**لماذا محسوبةٌ لا مدَّعاة:** الترابطُ نصفُ تفرّد المنتج، ولا ينتظر كتاباً يقول «هذه تشبه
تلك». لكنّ التشابهَ **حكمُنا نحن لا حكايةُ مصدر**، فلا يجوز أن يلبس ثوبَ الدعوى: يُوسَم
`origin: "computed"` بلا دعوى ولا موضع، ويُعرض «مسائل مشابهة» لا «قال فلان إنها مثلها».

**ما يُعدّ شبهاً** (ثلاثةُ أوجهٍ صريحةٍ في البيانات، لا تخمينَ دلاليّ):
  ١. **سببُ خلافٍ من النوع نفسه** (‏`Sabab.type`) — أقواها: مسألتان اختلف فيهما الفقهاء
     للعلّة نفسها بابُهما واحد في الفهم.
  ٢. **قاعدةٌ مشتركة** يُحيل إليها كلتاهما (‏حافّةُ `applies_qaida`).
  ٣. **متغيّراتٌ متشابهة**: اشتراكُ مفاتيح المتغيّرات (المفتاحُ بعد نطاق القطعة) بنسبة
     Jaccard ≥ العتبة — فمسألتان تدوران على «عدد الجدّات» و«درجة القرابة» متشابهتان.

**والحتميّة شرط:** الترتيبُ بالمعرّفات، والعتباتُ ثابتة، وحدُّ الجيران ثابت — فإعادةُ البناء
تُعطي الحوافَّ نفسها بايتاً ببايت، ولا تتبدّل الحزمةُ بلا سبب فيُنزِّلها المستخدم بلا فائدة.
"""
from __future__ import annotations

from .claims import Corpus

JACCARD_MIN = 0.5     # نصفُ المتغيّرات مشتركة: أقلُّ من ذلك يجمع ما لا يجمعه إلا اللفظ
MAX_NEIGHBOURS = 5    # خمسةٌ تكفي القارئ، والزيادةُ ضجيجٌ يُثقل الحزمة


def _var_keys(masala: dict) -> set[str]:
    """مفاتيحُ المتغيّرات بلا نطاق القطعة: `var:faraid.b106.qisma` ⇐ `qisma`.

    نطاقُ القطعة يمنع تصادمَ التعريفات، لكنه يجعل كلَّ متغيّرٍ فريداً فلا يلتقي بنظيره
    في مسألةٍ أخرى. والمقارنةُ إنما تكون بالمفتاح الأخير.
    """
    return {v.rsplit(".", 1)[-1] for v in masala.get("variables", [])}


def similar_edges(c: Corpus) -> list[dict]:
    """يُخرج حوافَّ `similar_to` المحسوبة، مرتّبةً حتميّاً."""
    masail = {m["id"]: m for m in c.of("Masala") if m.get("status") != "retired"}
    if not masail:
        return []

    sabab_of: dict[str, set[str]] = {}
    for s in c.of("Sabab"):
        if s.get("masala_id") in masail and s.get("type") and s["type"] != "other":
            sabab_of.setdefault(s["masala_id"], set()).add(s["type"])

    qaida_of: dict[str, set[str]] = {}
    for e in c.of("Edge"):
        if e.get("type") == "applies_qaida" and e.get("from") in masail:
            qaida_of.setdefault(e["from"], set()).add(e["to"])

    vars_of = {mid: _var_keys(m) for mid, m in masail.items()}
    ids = sorted(masail)
    out: dict[str, list[tuple[tuple, str, str]]] = {}

    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            shared_sabab = sabab_of.get(a, set()) & sabab_of.get(b, set())
            shared_qaida = qaida_of.get(a, set()) & qaida_of.get(b, set())
            va, vb = vars_of[a], vars_of[b]
            jac = len(va & vb) / len(va | vb) if (va or vb) else 0.0
            why = ("sabab" if shared_sabab else "qaida" if shared_qaida
                   else "variables" if jac >= JACCARD_MIN else None)
            if not why:
                continue
            # الرتبةُ: سببُ الخلاف ثم القاعدة ثم المتغيّرات، وعند التساوي المعرّفُ — فالترتيبُ حتميّ
            rank = ({"sabab": 0, "qaida": 1, "variables": 2}[why], -round(jac, 4))
            out.setdefault(a, []).append((rank, b, why))
            out.setdefault(b, []).append((rank, a, why))

    edges = []
    for src in sorted(out):
        for _, dst, why in sorted(out[src], key=lambda x: (x[0], x[1]))[:MAX_NEIGHBOURS]:
            # ⛔ بلا دعوى ولا موضع: هذه حافّةٌ نحسبها نحن، ولا تُنسب إلى كتاب
            edges.append({"entity": "Edge", "from": src, "to": dst, "type": "similar_to",
                          "origin": "computed", "why": why, "claims": []})
    return edges


def guard(c: Corpus) -> list[str]:
    """⛔ لا تلبس المحسوبةُ ثوبَ المحكيّة ولا العكس (D-051)."""
    errs = []
    for e in c.of("Edge"):
        computed = e.get("origin") == "computed"
        if computed and e.get("claims"):
            errs.append(f"edge {e['from']}>{e['to']}: محسوبةٌ ومعها دعوى — المحسوب لا يُنسب إلى كتاب")
        if e.get("type") == "similar_to" and not computed:
            errs.append(f"edge {e['from']}>{e['to']}: `similar_to` لا تكون إلا محسوبة (origin: computed)")
        if not computed and not e.get("claims"):
            errs.append(f"edge {e['from']}>{e['to']}: حافّةٌ محكيّةٌ بلا دعوى (INV-01)")
    # ⛔ ووسمُ `computed` وحده لا يكفي: كلُّ `similar_to` في الحزمة يجب أن يُعيد الحسابُ الحتميُّ
    #    إنتاجَها بوجهِ شبهها نفسه — فلا تُدسّ «مشابهةٌ» بيدٍ ثم تُوسَم محسوبة (M5.9)
    recomputed = {(e["from"], e["to"], e["why"]) for e in similar_edges(c)}
    for e in c.of("Edge"):
        if e.get("type") == "similar_to" and (e.get("from"), e.get("to"), e.get("why")) not in recomputed:
            errs.append(f"edge {e['from']}>{e['to']}: `similar_to` لا يُعيد الحسابُ إنتاجَها — غيرُ محسوبة")
    return errs
