"""MH.3 (P-016 · D-276): مواضعُ الحديث المقبول في كتب التخريج المتقدّمة — **دليلُ أماكن لا حكم**.

**ما تسدّه:** كلُّ حديثٍ قُبل دليلاً (دعوى `dalil` نشطةٌ وافق عليها الحكّام بموضعٍ قائم) يُعرض «كما ساقه
المؤلف» بلا حكمٍ عليه، لأنّ حكمَ التصحيح والتضعيف لكتب التخريج وحدها (INV-06). وأوّلُ الطريق إليها أن يُعرف
**أين** ذُكر الحديثُ فيها: الكتابُ والجزءُ والصفحة. هذه الوحدةُ تبني ذلك الفهرس حتميّاً، بلا نموذجٍ وبلا شبكة.

**الطورُ الثلاثيّ:**
  ١. `targets`: لكلّ حديثٍ مقبول عبارةُ بحثٍ حتميّة من متنه كما ساقه المؤلف (أوّلُ `QUERY_WORDS` كلمات من
     المتن المطبَّع)، وعبارةٌ احتياطيّةٌ بأوّل `MIN_QUERY_WORDS` كلماتٍ تُستعمل إن خلت الأولى: التطبيعُ يُسقط
     الهمزةَ على الياء («شيئا» ⇐ «شيا») ودلائلُ لا يطويها كذلك، فتفشل العبارةُ الطويلةُ بكلمةٍ واحدة. ومتنٌ أقصرُ
     من `MIN_QUERY_WORDS` لا يُبحث به (لفظُه لا يميّز حديثاً).
  ٢. الوكيلُ يبحث بكلّ عبارةٍ في «دلائل» (`search_text`، ‏`scope.discipline = takhrij`، ‏`death_to = DEATH_MAX`،
     بترتيب الوفاة) ويحفظ الردودَ **خارج المستودع** (INV-09: الخامُ لا يُودَع) — فالمصنعُ لا ينادي MCP.
  ٣. `locate`: يقرأ الردودَ ويكتب `qa/takhrij/locators.jsonl`: مواضعُ **بلا نصّ** (رقمُ الكتاب والصفحة في
     دلائل، والجزءُ والصفحةُ المطبوعان، والمؤلفُ ووفاتُه)، مع تغطيةِ كلّ عبارة.

**ما يُقبل موضعاً:** مطابقةُ العبارة بترتيبها (`phrase`/`phrase_loose`) لا الكلماتُ المتفرّقة؛ وفي **متن** الكتاب لا
في حاشيته (الحاشيةُ عملُ المحقّق الحديث، D-014)؛ ولمؤلّفٍ متوفّىً حتى `DEATH_MAX` (التخريجُ المتقدّم، D-132 §٤).

⛔ **لا حكمَ هنا:** الموضعُ قرينةُ مكانٍ لا حكم؛ وكتبُ التخريج تحكم على **طريقٍ** بعينه (حديثُ ابن عباس ضعيف،
وحديثُ عمرو بن شعيب غيرُه)، فمطابقةُ الطريق الذي ساقه المؤلف بالطريق المحكوم عليه حكمٌ يحتاج لجنةً عمياء
بمزوّرات (MH.3.b)، ونقلُ عبارة الحكم إلى الحزمة ينتظر قرارَ المالك في شحن لفظ الشاملة (DS-006 · P-018 §٤).

تشغيل:
  python -m fiqhlab_factory.takhrij targets [--out PATH]
  python -m fiqhlab_factory.takhrij locate <raw.json…> [--out PATH]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from .arabic import normalize
from .claims import ROOT, load

OUT_DIR = ROOT / "qa" / "takhrij"
TARGETS = OUT_DIR / "targets.jsonl"
LOCATORS = OUT_DIR / "locators.jsonl"
QUERY_WORDS = 5        # خمسُ كلماتٍ تميّز المتنَ ولا تتجاوز قصَّ المؤلف له
MIN_QUERY_WORDS = 3    # «في البحر» و«وقد سيل» لا تميّز حديثاً
DEATH_MAX = 1000       # التخريجُ المتقدّم (D-132 §٤)
ACCEPTED_MATCH = frozenset({"phrase", "phrase_loose"})


def _verified(c, claim_ids: list[str]) -> bool:
    for k in claim_ids:
        cl = c.entities.get(k)
        if (cl and cl.get("kind") == "dalil" and cl.get("status") == "active"
                and (cl.get("verifier") or {}).get("agree")
                and any(l in c.entities for l in cl.get("locus_ids", []))):
            return True
    return False


def targets(claims_dir: Path | None = None) -> list[dict]:
    """كلُّ حديثٍ مقبولٍ دليلاً في كلّ حزمة، وعبارةُ بحثه الحتميّة — مرتّباً بالمعرّف."""
    root = claims_dir or ROOT / "claims"
    rows: dict[str, dict] = {}
    for pack_dir in sorted(p for p in root.iterdir() if p.is_dir() and p.name != "common"):
        c = load(pack_dir)
        texts = {t.get("owner_ref"): t for t in c.of("Text") if t.get("kind") == "wajh"}
        for i in c.of("Istidlal"):
            d = c.entities.get(i.get("dalil_id", ""))
            if not d or d.get("kind") != "hadith" or not _verified(c, i.get("claims", [])):
                continue
            body = (texts.get(d["id"]) or {}).get("body", "")
            words = normalize(body).split()
            row = rows.setdefault(d["id"], {"dalil_id": d["id"], "pack": pack_dir.name, "ref": d.get("ref"),
                                             "matn": body, "qawl_ids": []})
            row["qawl_ids"] = sorted(set(row["qawl_ids"]) | {i.get("qawl_id")})
            if len(words) >= MIN_QUERY_WORDS:
                row["query"] = " ".join(words[:QUERY_WORDS])
                if len(words) > MIN_QUERY_WORDS:
                    row["fallback"] = " ".join(words[:MIN_QUERY_WORDS])
            else:
                row["skip"] = f"متنٌ أقصرُ من {MIN_QUERY_WORDS} كلمات لا يميّز حديثاً"
    return [rows[k] for k in sorted(rows)]


def locate(raws: list[dict], wanted: list[dict]) -> tuple[list[dict], list[dict]]:
    """ردودُ البحث ⇐ (مواضع بلا نصّ، تغطيةٌ لكلّ حديث). ردٌّ لعبارةٍ غير مطلوبة يُرفض.

    ⛔ **لا انتقاء:** العبارةُ الاحتياطيّة لا تُقبل إلا إن خلت الأولى (`empty`)، فلا يُستبدل بردٍّ قائمٍ ردٌّ أحسن.
    و`unavailable` و`needs_scope` تُسجَّل كما هي: تعطّلُ البحث ليس عدماً.
    """
    by_id = {t["dalil_id"]: t for t in wanted if t.get("query")}
    seen: dict[str, dict[str, dict]] = {}
    for raw in raws:
        t = by_id.get(raw.get("dalil_id"))
        via = ("primary" if t and raw.get("query") == t["query"] else
               "fallback" if t and raw.get("query") == t.get("fallback") else None)
        if not via:
            raise SystemExit(f"✗ ردٌّ لا يطابق هدفاً: {raw.get('dalil_id')} «{raw.get('query')}»")
        seen.setdefault(t["dalil_id"], {})[via] = raw.get("response") or {}
    locs: list[dict] = []
    cover = []
    for did in sorted(by_id):
        t, got = by_id[did], seen.get(did, {})
        if "fallback" in got and (got.get("primary") or {}).get("status") != "empty":
            raise SystemExit(f"✗ {did}: عبارةٌ احتياطيّة والأولى لم تخلُ — لا انتقاء بين الردود")
        if not got:
            cover.append({"dalil_id": did, "pack": t["pack"], "status": "not_searched", "located": 0})
            continue
        via = "fallback" if "fallback" in got else "primary"
        resp, kept = got[via], {}
        for h in resp.get("hits", []):
            death = h.get("authorDeath")
            if (h.get("location") != "body" or (h.get("match") or {}).get("kind") not in ACCEPTED_MATCH
                    or not isinstance(death, int) or death > DEATH_MAX):
                continue
            kept.setdefault((h["bookId"], h["pageId"]), {
                "dalil_id": did, "pack": t["pack"], "query": t[via if via == "fallback" else "query"],
                "via": via, "ref": f"sh:{h['bookId']}:{h['pageId']}", "book_id": h["bookId"],
                "page_id": h["pageId"], "book": h.get("book"), "author": h.get("author"), "death": death,
                "part": h.get("part"), "page": h.get("page"), "match": h["match"]["kind"]})
        locs += sorted(kept.values(), key=lambda r: (r["death"], r["book_id"], r["page_id"]))
        cover.append({"dalil_id": did, "pack": t["pack"], "via": via, "status": resp.get("status"),
                      "primary_status": (got.get("primary") or {}).get("status"),
                      "completeness": (resp.get("coverage") or {}).get("completeness"), "located": len(kept)})
    return locs, cover


def _write(rows: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows), encoding="utf-8")


def _read(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in ("targets", "locate"):
        print(__doc__)
        return 2
    out = None
    if "--out" in argv:
        i = argv.index("--out")
        out = Path(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    if argv[0] == "targets":
        rows = targets()
        _write(rows, out or TARGETS)
        q = sum(1 for r in rows if r.get("query"))
        print(f"✓ {len(rows)} حديثاً مقبولاً · {q} بعبارة بحث · {len(rows) - q} متنُه أقصرُ من أن يُبحث")
        return 0
    raws = [json.loads(Path(p).read_text(encoding="utf-8")) for p in argv[1:]]
    locs, cover = locate(raws, _read(TARGETS))
    dest = out or LOCATORS
    _write(locs, dest)
    _write(cover, dest.with_name("coverage.jsonl"))
    found = sum(1 for c in cover if c["located"])
    print(f"✓ {len(locs)} موضعاً في كتب التخريج · {found}/{len(cover)} حديثاً له موضعٌ واحدٌ على الأقلّ")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
