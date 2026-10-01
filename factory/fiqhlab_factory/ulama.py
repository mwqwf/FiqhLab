"""حرّاسُ طبقة «ترجيحات العلماء» (MT.1 · D-135 · P-014): العالِم واختياره والقولُ `other` وقائمةُ المعاصرين.

الطبقةُ حكايةٌ منسوبةٌ بموضعها تحت الحرّاس القائمة كما هي، لا تمسّ رتبةَ المذهب ولا ثابتاً:
- ⛔ قولٌ مذهبُه `other` لا يتجاوز R2 (والحدُّ نفسُه في `trust.compute_rank`، وهنا حارسُ المعلَن).
- ⛔ دعوى `ikhtiyar` لا تدخل `Qawl.claims` أبداً: `compute_rank` يعدّ مؤلّفي دعاوى القول، فدعوى اختيارٍ
  هناك ترفع قولاً من R1 إلى R2 بلا نسبةٍ ثانية (P-014 §٣). مكانُها كيانُ `Ikhtiyar` المستقلّ.
- ⛔ `Ikhtiyar` دعواه من نوع `ikhtiyar` لا `tarjih`، وعالِمُه كيانُ `Alim`، وأقوالُه من مسألته.
- ⛔ العالِمُ المعاصر لا يدخل المدوّنة إلا من قائمة المالك، والمستبعَدُ لا يدخلها بأيّ عصر.

`python -m fiqhlab_factory.ulama` يفحص القائمةَ والمدوّنة؛ والحارسُ مربوطٌ في `trust.guard`
فيجري مع `claims` و`trust` وفي حرّاس الإصدار (`pack.release_checks`).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from .claims import Corpus

ALLOWLIST = Path(__file__).resolve().parents[1] / "data" / "ulama" / "muasirun.json"
ALIM_ID = re.compile(r"^alim:[a-z0-9]+([._-][a-z0-9]+)*$")
# أعلى رتبةٍ لقولٍ مذهبُه `other` (D-135 §٢): يبلغ R2 بتعاضد مؤلّفَين ولا يبلغ R3 «بحسب كتاب مذهبه»
OTHER_MAX = "R2"
_RANKS = ["R0", "R1", "R2", "R3", "R3+", "R4"]


def load_allowlist(path: Path = ALLOWLIST) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def allowlist_errors(data: dict) -> list[str]:
    """شكلُ القائمة: معرّفاتٌ صحيحةٌ بلا تكرار، ولا معرّفَ في المقبولين والمستبعَدين معاً."""
    errors: list[str] = []
    inc = [r.get("id", "") for r in data.get("included", [])]
    exc = [i for g in data.get("excluded", []) for i in g.get("ids", [])]
    for i in inc + exc:
        if not ALIM_ID.match(i):
            errors.append(f"قائمة المعاصرين: معرّفٌ غير صالح {i!r}")
    for i in sorted({i for i in inc if inc.count(i) > 1}):
        errors.append(f"قائمة المعاصرين: {i} مكرّر في included")
    for i in sorted(set(inc) & set(exc)):
        errors.append(f"قائمة المعاصرين: {i} مقبولٌ ومستبعَدٌ معاً")
    for r in data.get("included", []):
        if not r.get("name"):
            errors.append(f"قائمة المعاصرين: {r.get('id')} بلا اسم")
    return errors


def display_order(alims: list[dict]) -> list[dict]:
    """ترتيبُ العرض بلا انتقاء (D-135 §٤): بالوفاة ثم الميلاد، والحيُّ ومجهولُ السنة بعد من عُرفت سنته."""
    big = 10 ** 6
    return sorted(alims, key=lambda a: (a.get("death_ah", big), a.get("birth_ah", big), a["id"]))


def guard(c: Corpus, allow: dict | None = None) -> list[str]:
    allow = load_allowlist() if allow is None else allow
    errors = allowlist_errors(allow)
    included = {r["id"] for r in allow.get("included", [])}
    excluded = {i for g in allow.get("excluded", []) for i in g.get("ids", [])}

    for a in c.of("Alim"):
        if a["id"] in excluded:
            errors.append(f"{a['id']}: عالِمٌ مستبعَدٌ بقائمة المالك لا يدخل المدوّنة (D-135)")
        elif a["era"] == "muasir" and a["id"] not in included:
            errors.append(f"{a['id']}: عالِمٌ معاصرٌ خارج قائمة المالك (factory/data/ulama/muasirun.json · D-135)")

    for q in c.of("Qawl"):
        if q.get("madhhab") == "other" and _RANKS.index(q["trust"]) > _RANKS.index(OTHER_MAX):
            errors.append(f"{q['id']}: قولٌ مذهبُه other برتبة {q['trust']} فوق {OTHER_MAX} (D-135)")
        for cid in q.get("claims", []):
            k = c.entities.get(cid)
            if k and c.types.get(cid) == "Claim" and k["kind"] == "ikhtiyar":
                errors.append(f"{q['id']}: دعوى اختيارٍ {cid} في claims القول — مكانُها Ikhtiyar، "
                              "وإلا رفعت الرتبةَ بلا نسبةٍ ثانية (D-135)")
        if (aid := q.get("alim_id")) and aid in c.entities and c.types.get(aid) != "Alim":
            errors.append(f"{q['id']}: alim_id {aid} ليس كيانَ Alim")

    for x in c.of("Ikhtiyar"):
        if c.types.get(x["alim_id"]) not in (None, "Alim"):
            errors.append(f"{x['id']}: alim_id {x['alim_id']} ليس كيانَ Alim")
        k = c.entities.get(x["claim_id"])
        if k is not None and (c.types.get(x["claim_id"]) != "Claim" or k["kind"] != "ikhtiyar"):
            errors.append(f"{x['id']}: دعواه {x['claim_id']} ليست من نوع ikhtiyar (لا tarjih ولا غيره)")
        for qid in x["target_qawl_ids"]:
            q = c.entities.get(qid)
            if q is not None and c.types.get(qid) == "Qawl" and q["masala_id"] != x["masala_id"]:
                errors.append(f"{x['id']}: القول {qid} من مسألةٍ أخرى غير {x['masala_id']}")
    return errors


def main() -> int:
    from .claims import ROOT, load
    c = load(ROOT / "claims")
    errors = c.errors + guard(c)
    for e in errors[:40]:
        print(f"✗ {e}")
    if not errors:
        allow = load_allowlist()
        print(f"✓ حرّاس ترجيحات العلماء: {len(c.of('Alim'))} عالِماً و{len(c.of('Ikhtiyar'))} اختياراً، "
              f"وقائمة المعاصرين {len(allow['included'])} اسماً")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
