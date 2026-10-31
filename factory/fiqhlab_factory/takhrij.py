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
بمزوّرات (MH.3.b)، ونقلُ عبارة الحكم إلى الحزمة (MH.4) بشروط D-277 §٤: كتابٌ متقدّمٌ في الملك العامّ، والعزوُ
بالجزء والصفحة، واللفظُ حرفيّاً، ولا شيءَ من تحقيقٍ أو تعليقٍ معاصر.

**MH.3.b (D-277):** الوكيلُ يقرأ صفحةَ الموضع (`get_pages`) ويحفظ مقطعَها الحرفيّ خارج المستودع؛ و`export` يبني
ورقةً عمياء (جملةُ المؤلف + المقطع) بمزوّراتٍ ثلاثة الأنواع (قريبُ اللفظ `near`، طريقٌ آخر `route`، ومقطعُ حديثٍ آخر
دوّار `rotate`)؛ وثلاثةُ حكّامٍ `claude -p` مستقلّون؛ و`apply` لا يقبل إلا إجماعاً من حكّامٍ اجتازوا المعايرة، وعبارةَ
حكمٍ واحدةً موجودةً حرفاً في المقطع، فتُكتب في `qa/takhrij/verdicts.jsonl` (داخليّ، لا يُشحن).

تشغيل:
  python -m fiqhlab_factory.takhrij targets [--out PATH]
  python -m fiqhlab_factory.takhrij locate <raw.json…> [--out PATH]   (ومعها ردودُ `sought.jsonl`، D-281)
  python -m fiqhlab_factory.takhrij export --passages P.jsonl --out DIR --key KEY.json [--seed N] [--date D]
  python -m fiqhlab_factory.takhrij apply --dir DIR --key KEY.json [--out PATH]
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
ALIASES = OUT_DIR / "aliases.jsonl"       # عبارةٌ بديلةٌ مراجَعة لمتنٍ خلت عبارتاه (D-278)
VERDICTS = OUT_DIR / "verdicts.jsonl"     # MH.3.b: حكمُ كتاب التخريج على الحديث — داخليٌّ (D-277)
SOUGHT = OUT_DIR / "sought.jsonl"         # MH.3.c: عبارةُ طلب الحكم على الطريق المسمّى، مراجَعة (D-281)
SOUGHT_SCOPES = frozenset({"takhrij", "ilal"})   # كتبُ التخريج والعلل المتقدّمة وحدها (≤ DEATH_MAX)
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
    for a in aliases():
        row = rows.get(a["dalil_id"])
        if not row or not row.get("query") or normalize(a["query"]) in (row["query"], row.get("fallback")):
            raise SystemExit(f"✗ عبارةٌ بديلةٌ لغير حديثٍ مقبولٍ بعبارة، أو مكرّرة: {a}")
        row["alt"] = a["query"]
    return [rows[k] for k in sorted(rows)]


def aliases(path: Path | None = None) -> list[dict]:
    """العباراتُ البديلة (D-278): لفظُ الحديث في كتب الحديث حين يرويه الفقيهُ بالمعنى («ميقاتها» ⇐ «وقتها»)
    أو حين يُسقط التطبيعُ همزتَه («ماوه» ⇐ «ماؤه»). كلُّ سطرٍ مراجَعٌ بعلّته، ولا يُبحث به إلا بعد خلوّ العبارتين."""
    p = path or ALIASES
    rows = _read(p) if p.exists() else []
    for a in rows:
        if not a.get("dalil_id") or not a.get("query") or not a.get("why"):
            raise SystemExit(f"✗ سطرُ عبارةٍ بديلةٍ ناقص: {a}")
    return rows


def sought(path: Path | None = None) -> list[dict]:
    """عباراتُ طلب الحكم (MH.3.c · D-281): حين لا يكون في مواضع العبارة الحتميّة حكمٌ على **الطريق الذي سمّاه
    المؤلف** (ابنُ عباس لا عمرو بن شعيب، وابنُ عمر لا عليّ…)، يُبحث بعبارةٍ مراجَعةٍ من لفظ ذلك الطريق في كتب التخريج
    أو العلل المتقدّمة. كلُّ سطرٍ مراجَعٌ بعلّته ونطاقه، وردُّه يُضاف **كلُّه** إلى المواضع (لا يُنتقى منه موضع)،
    ولا يحلّ محلَّ ردِّ العبارة الحتميّة؛ والحكمُ بعدُ للّجنة العمياء وحدها."""
    p = path or SOUGHT
    rows = _read(p) if p.exists() else []
    for s in rows:
        if not s.get("dalil_id") or not s.get("query") or not s.get("why") or s.get("scope") not in SOUGHT_SCOPES:
            raise SystemExit(f"✗ سطرُ طلب حكمٍ ناقص أو بنطاقٍ غير مسموح: {s}")
    return rows


def locate(raws: list[dict], wanted: list[dict], asked: list[dict] | None = None) -> tuple[list[dict], list[dict]]:
    """ردودُ البحث ⇐ (مواضع بلا نصّ، تغطيةٌ لكلّ حديث). ردٌّ لعبارةٍ غير مطلوبة يُرفض.

    ⛔ **لا انتقاء:** العبارةُ الاحتياطيّة لا تُقبل إلا إن خلت الأولى (`empty`)، فلا يُستبدل بردٍّ قائمٍ ردٌّ أحسن.
    و`unavailable` و`needs_scope` تُسجَّل كما هي: تعطّلُ البحث ليس عدماً.
    وردُّ عبارة طلب الحكم (`sought`، D-281) يُضاف إلى مواضع الحديث بوسمه، ولا يمسّ اختيارَ ما سبق.
    """
    by_id = {t["dalil_id"]: t for t in wanted if t.get("query")}
    asked_keys = {(s["dalil_id"], s["query"]) for s in (sought() if asked is None else asked)}
    seen: dict[str, dict[str, dict]] = {}
    extra: dict[str, dict[str, dict]] = {}
    for raw in raws:
        t = by_id.get(raw.get("dalil_id"))
        via = ("primary" if t and raw.get("query") == t["query"] else
               "fallback" if t and raw.get("query") == t.get("fallback") else
               "alt" if t and t.get("alt") and raw.get("query") == t["alt"] else
               "sought" if t and (t["dalil_id"], raw.get("query")) in asked_keys else None)
        if not via:
            raise SystemExit(f"✗ ردٌّ لا يطابق هدفاً: {raw.get('dalil_id')} «{raw.get('query')}»")
        if via == "sought":
            extra.setdefault(t["dalil_id"], {})[raw["query"]] = raw.get("response") or {}
            continue
        seen.setdefault(t["dalil_id"], {})[via] = raw.get("response") or {}
    locs: list[dict] = []
    cover = []
    for did in sorted(by_id):
        t, got = by_id[did], seen.get(did, {})
        if "fallback" in got and (got.get("primary") or {}).get("status") != "empty":
            raise SystemExit(f"✗ {did}: عبارةٌ احتياطيّة والأولى لم تخلُ — لا انتقاء بين الردود")
        if "alt" in got and any((got.get(v) or {}).get("status") != "empty"
                                for v in ("primary", "fallback") if v == "primary" or t.get("fallback")):
            raise SystemExit(f"✗ {did}: عبارةٌ بديلة وما قبلها لم يخلُ كلُّه — لا انتقاء بين الردود")
        if not got:
            cover.append({"dalil_id": did, "pack": t["pack"], "status": "not_searched", "located": 0})
            continue
        via = "alt" if "alt" in got else "fallback" if "fallback" in got else "primary"
        resp, kept = got[via], {}

        def keep(response: dict, how: str, query: str) -> None:
            for h in response.get("hits", []):
                death = h.get("authorDeath")
                if (h.get("location") != "body" or (h.get("match") or {}).get("kind") not in ACCEPTED_MATCH
                        or not isinstance(death, int) or death > DEATH_MAX):
                    continue
                kept.setdefault((h["bookId"], h["pageId"]), {
                    "dalil_id": did, "pack": t["pack"], "query": query,
                    "via": how, "ref": f"sh:{h['bookId']}:{h['pageId']}", "book_id": h["bookId"],
                    "page_id": h["pageId"], "book": h.get("book"), "author": h.get("author"), "death": death,
                    "part": h.get("part"), "page": h.get("page"), "match": h["match"]["kind"]})

        keep(resp, via, t[via if via in ("fallback", "alt") else "query"])
        located = len(kept)
        for q, r in sorted(extra.get(did, {}).items()):
            keep(r, "sought", q)
        locs += sorted(kept.values(), key=lambda r: (r["death"], r["book_id"], r["page_id"]))
        row = {"dalil_id": did, "pack": t["pack"], "via": via, "status": resp.get("status"),
               "primary_status": (got.get("primary") or {}).get("status"),
               "completeness": (resp.get("coverage") or {}).get("completeness"), "located": located}
        if did in extra:
            row["sought"] = len(kept) - located
        cover.append(row)
    return locs, cover


def _write(rows: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows), encoding="utf-8")


def _read(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


# ───────────────────────── MH.3.b: الورقةُ العمياء (D-277) ─────────────────────────
MATCHES = ("same", "other_route", "other_hadith", "unclear")
SPEAKERS = ("author", "quoted", "none")
CALIBRATION_MIN = 0.85      # كلُّ حَكَمٍ يكشف المزوّرات بهذه النسبة على الأقلّ وإلا سقطت أحكامُه كلُّها
ROTATE = 3                  # المزوّرُ الدوّار: مقطعُ البند i مع جملة مؤلّف البند i+3

SHEET_BRIEF = """# تعليمات الحَكَم الأعمى — ورقة «موضع الحديث في كتب التخريج» ({date})

أنت حَكَمٌ مستقلّ. في `sheet.json` بنود. في كلّ بند:
- `author_sentence`: جملةٌ من كتاب فقهٍ ساق فيها المؤلّفُ حديثاً دليلاً (بلفظه كما في الطبعة، وقد يكون فيها خطأ قراءةٍ آليّة).
- `passage`: مقطعٌ حرفيٌّ من كتاب تخريجٍ متقدّم (`book`، لـ`book_author`)، من متن الكتاب لا من حاشية محقّقه.

أجب لكلّ بند بثلاثة أشياء، من النصّين وحدهما بلا معرفةٍ من خارجهما:
1. `match`: هل المقطعُ يتكلّم على **الحديث نفسه** الذي ساقه المؤلّف؟
   - `same`: الحديثُ نفسه (ولفظُه قد يختلف يسيراً)؛ وإن سمّى المؤلّفُ صحابيّاً أو راوياً فالمقطعُ على طريقه هو أو لا يعيّن طريقاً.
   - `other_route`: المتنُ نفسه أو قريبٌ منه، لكنّ المقطع على طريقٍ أو صحابيٍّ غير الذي سمّاه المؤلّف، أو هو موقوفٌ والمؤلّفُ ساقه مرفوعاً.
   - `other_hadith`: حديثٌ آخر (ولو قارب لفظُه أو معناه).
   - `unclear`: لا يُقطع من النصّين.
2. `verdict`: إن كان في المقطع حكمٌ على **هذا** الحديث أو طريقه (تصحيحٌ، تضعيف، «متّفق عليه»، «إسناده على شرط مسلم»، «فيه فلان وهو ضعيف»، «منقطع»…) فانسخ عبارةَ الحكم **حرفيّاً من المقطع** بلا زيادةٍ ولا نقصٍ ولا تشكيلٍ مُضاف؛ وإلا فاتركها فارغة `""`. لا تكتب حكماً من عندك أبداً.
3. `speaker`: قائلُ الحكم: `author` (مؤلّفُ كتاب التخريج نفسه) · `quoted` (ينقله عن غيره: «قال الترمذي…») · `none` (لا حكم).
   وإن كان `quoted` فاكتب في `quoted_from` اسمَ المنقول عنه كما في المقطع.

اكتب الجواب في `judge.json` قائمةً بهذا الشكل فقط:
[{{"id": "t01", "match": "same", "verdict": "", "speaker": "none", "quoted_from": ""}}, …]
لا تقرأ ملفّاً غير `sheet.json`، ولا تخمّن، ولا تترك بنداً.
"""


def _passages(path: Path) -> list[dict]:
    rows = _read(path)
    for r in rows:
        if not r.get("dalil_id") or not r.get("ref") or not r.get("passage"):
            raise SystemExit(f"✗ مقطعٌ ناقص: {r}")
    return rows


def _author_sentences(claims_dir: Path | None = None) -> dict[str, dict]:
    """جملةُ المؤلّف (موضعُ الدليل) ومصدرُها وصفحتُها لكلّ حديثٍ مقبول."""
    root = claims_dir or ROOT / "claims"
    out = {}
    for pack_dir in sorted(p for p in root.iterdir() if p.is_dir() and p.name != "common"):
        c = load(pack_dir)
        for d in c.of("Dalil"):
            loc = c.entities.get(d.get("text_locus", ""))
            if d.get("kind") == "hadith" and loc:
                src = c.entities.get(loc["source_id"], {})
                out[d["id"]] = {"sentence": loc["excerpt"], "source": src.get("title", loc["source_id"]),
                                "page": loc.get("page")}
    return out


def export_sheet(passages: Path, out: Path, key_path: Path, *, seed: int = 277, date: str = "") -> dict:
    """ورقةٌ عمياء: المقاطعُ الحقيقيّة، ومزوّراتٌ ثلاثة الأنواع، مخلوطةً بترتيبٍ حتميّ من البذرة."""
    import random
    rows = _passages(passages)
    authors = _author_sentences()
    locs = {(l["dalil_id"], l["ref"]): l for l in _read(LOCATORS)}
    items, key = [], {}
    real = [r for r in rows if not r.get("decoy")]
    for r in rows:
        loc = locs.get((r["dalil_id"], r["ref"]))
        if r.get("decoy") not in (None, "near", "route"):
            raise SystemExit(f"✗ نوعُ مزوّرٍ مجهول: {r['decoy']}")
        if not r.get("decoy") and not loc:
            raise SystemExit(f"✗ مقطعٌ لموضعٍ ليس في الفهرس: {r['dalil_id']} {r['ref']}")
        items.append((r["dalil_id"], r, r.get("decoy")))
    # المزوّرُ الدوّار: جملةُ مؤلّفٍ مع مقطع حديثٍ آخر (حتميّ: بالترتيب والإزاحة)
    real_sorted = sorted(real, key=lambda r: r["dalil_id"])
    for i, r in enumerate(real_sorted[:max(1, len(real_sorted) // 4)]):
        other = real_sorted[(i + ROTATE) % len(real_sorted)]
        if other["dalil_id"] != r["dalil_id"]:
            items.append((r["dalil_id"], other, "rotate"))
    rng = random.Random(seed)
    rng.shuffle(items)
    sheet = []
    for n, (did, r, forged) in enumerate(items, 1):
        a = authors.get(did)
        if not a:
            raise SystemExit(f"✗ لا جملةَ مؤلّفٍ لـ{did}")
        _, b, p = r["ref"].split(":")
        meta = locs.get((r["dalil_id"], r["ref"])) or {}
        tid = f"t{n:02d}"
        sheet.append({"id": tid, "author_sentence": a["sentence"], "author_book": a["source"],
                      "author_page": a["page"], "passage": r["passage"],
                      "book": meta.get("book") or r.get("book", ""), "book_author": meta.get("author") or r.get("author", ""),
                      "part": meta.get("part"), "page": meta.get("page")})
        key[tid] = {"dalil_id": did, "ref": r["ref"], "forged": forged,
                    "expect": None if not forged else ("other_route" if forged == "route" else "other_hadith"),
                    "passage": r["passage"]}
    out.mkdir(parents=True, exist_ok=True)
    (out / "sheet.json").write_text(json.dumps(sheet, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "BRIEF.md").write_text(SHEET_BRIEF.format(date=date or "—"), encoding="utf-8")
    key_path.write_text(json.dumps(key, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    return {"items": len(sheet), "forged": sum(1 for k in key.values() if k["forged"])}


def _vkey(v: str) -> str:
    """عبارةُ الحكم مطبَّعةً بلا واو العطف في أوّلها («والكلبي…» = «الكلبي…»): حدُّ النسخ لا يغيّر الحكم."""
    s = normalize(v or "").strip()
    return s[1:] if s.startswith("و") and len(s) > 1 else s


def _agreed_verdict(ans: list[dict], passage: str) -> tuple[dict, str] | None:
    """عبارةُ حكمٍ اتّفق عليها الحكّام ⇐ (جوابُ الحَكَم الذي تُنقل عبارتُه كما نسخها، ووسمُ الاتّفاق) أو None.

    - كلُّهم نسخوا العبارةَ نفسها ⇐ هي (`""`).
    - D-281: اختلفوا في **حدِّ** النسخ لا في الحكم (كلُّ عبارتين إحداهما داخلةٌ في الأخرى):
      - إن نسخ اثنان فأكثرُ عبارةً واحدةً ⇐ هي (`"majority"`)، والثالثُ داخلٌ فيها أو هي فيه؛
      - وإلا ⇐ أقصرُها، وهي داخلةٌ في عبارة كلٍّ منهم (`"core"`): ما شهد به الثلاثةُ حرفاً.
    ⛔ ولا تُقبل إلا عبارةٌ موجودةٌ حرفاً في المقطع نفسه (INV-02)."""
    from collections import Counter
    keys = [_vkey(a.get("verdict", "")) for a in ans]
    if "" in keys or any(not (x in y or y in x) for x in keys for y in keys):
        return None
    count = Counter(keys)
    top, n = count.most_common(1)[0]
    pick, how = (top, "" if n == len(keys) else "majority") if n >= 2 else (min(keys, key=len), "core")
    if pick not in normalize(passage):
        return None
    return next(a for a, k in zip(ans, keys) if k == pick), how


def apply_sheet(sheet_dir: Path, key_path: Path) -> tuple[list[dict], dict]:
    """أحكامُ الحكّام ⇐ (أحكامٌ مقبولة، تقرير). ⛔ لا يُقبل إلا إجماعٌ ثلاثيٌّ من حكّامٍ اجتازوا المعايرة،
    وعبارةُ حكمٍ واحدةٌ بعد التطبيع موجودةٌ حرفاً في المقطع نفسه (لا نصَّ مولَّداً، INV-02)."""
    key = json.loads(key_path.read_text(encoding="utf-8"))
    judges = {}
    for f in sorted(sheet_dir.glob("judge_*.json")):
        ans = {a["id"]: a for a in json.loads(f.read_text(encoding="utf-8"))}
        for a in ans.values():
            if a.get("match") not in MATCHES or a.get("speaker") not in SPEAKERS:
                raise SystemExit(f"✗ {f.name}: جوابٌ خارج القيم المسموحة: {a}")
        judges[f.stem.split("_", 1)[1]] = ans
    if len(judges) != 3:
        raise SystemExit(f"✗ يلزم ثلاثة حكّام، وُجد {len(judges)}")
    forged = [t for t, k in key.items() if k["forged"]]
    calib = {}
    for j, ans in judges.items():
        caught = sum(1 for t in forged if ans.get(t, {}).get("match") not in ("same", None))
        calib[j] = caught / len(forged) if forged else 1.0
    passed = [j for j, s in calib.items() if s >= CALIBRATION_MIN]
    report = {"judges": calib, "passed": passed, "accepted": 0, "no_verdict": 0, "queued": 0, "forged": len(forged)}
    out = []
    if len(passed) < 3:
        report["refused"] = "حَكَمٌ لم يجتز المعايرة العمياء — لا يُطبَّق حكمٌ واحد"
        return out, report
    for t, k in sorted(key.items()):
        if k["forged"]:
            continue
        ans = [judges[j][t] for j in passed]
        matches = {a["match"] for a in ans}
        verdicts = {normalize(a.get("verdict", "")) for a in ans}
        speakers = {a["speaker"] for a in ans}
        row = {"dalil_id": k["dalil_id"], "ref": k["ref"], "matches": sorted(a["match"] for a in ans)}
        if matches != {"same"}:
            row["status"] = "queue"
            report["queued"] += 1
        elif verdicts == {""}:
            row["status"] = "same_no_verdict"
            report["no_verdict"] += 1
        elif len(speakers) == 1 and (got := _agreed_verdict(ans, k["passage"])):
            a, how = got
            row.update(status="accepted", verdict=a["verdict"], speaker=a["speaker"],
                       quoted_from=a.get("quoted_from", ""))
            if how:
                row["agreed"] = how
            report["accepted"] += 1
        else:
            row["status"] = "queue"
            row["why"] = "عبارةُ الحكم أو قائلُه مختلَفٌ فيهما بين الحكّام أو ليست حرفاً في المقطع"
            report["queued"] += 1
        out.append(row)
    return out, report


# ───────────────────────── MH.4: الحكمُ المقبول إلى الحزمة (D-279) ─────────────────────────
def shippable(verdicts: Path | None = None, locators: Path | None = None) -> dict[str, list[dict]]:
    """أحكامٌ تُشحن تحت دليلها: المقبولةُ وحدها (إجماعٌ ثلاثيٌّ وعبارةٌ حرفيّة)، من كتابٍ متقدّمٍ (≤ `DEATH_MAX`)
    بموضعه المطبوع (الجزء والصفحة)، وقائلُها مؤلّفُ الكتاب أو من نقل عنه مسمّىً (D-277 §٤). مرتّبةً بالوفاة."""
    vp, lp = verdicts or VERDICTS, locators or LOCATORS
    if not vp.exists():
        return {}
    locs = {(l["dalil_id"], l["ref"]): l for l in _read(lp)}
    out: dict[str, list[dict]] = {}
    for v in _read(vp):
        loc = locs.get((v["dalil_id"], v["ref"]))
        if v.get("status") != "accepted" or not loc or not isinstance(loc.get("death"), int) \
                or loc["death"] > DEATH_MAX or v.get("speaker") not in ("author", "quoted"):
            continue
        row = {"verdict": v["verdict"], "book": loc["book"], "author": loc["author"], "death": loc["death"],
               "vol": loc.get("part"), "page": loc["page"], "speaker": v["speaker"]}
        if v["speaker"] == "quoted" and v.get("quoted_from"):
            row["quoted_from"] = v["quoted_from"]
        out.setdefault(v["dalil_id"], []).append(row)
    for rows in out.values():
        rows.sort(key=lambda r: (r["death"], r["book"], r["page"]))
    return out


def attach(c, verdicts: Path | None = None, locators: Path | None = None) -> int:
    """يُلحق بكلّ `Dalil` في نسخة الحزمة أحكامَه المقبولة (`takhrij`) ⇐ عددُ الأدلّة. لا يمسّ المدوّنة."""
    ship = shippable(verdicts, locators)
    n = 0
    for d in c.of("Dalil"):
        if d["id"] in ship:
            d["takhrij"] = ship[d["id"]]
            n += 1
    return n


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in ("targets", "locate", "export", "apply"):
        print(__doc__)
        return 2
    opts = {a: b for a, b in zip(argv, argv[1:]) if a.startswith("--")}
    if argv[0] == "export":
        r = export_sheet(Path(opts["--passages"]), Path(opts["--out"]), Path(opts["--key"]),
                         seed=int(opts.get("--seed", 277)), date=opts.get("--date", ""))
        print(f"✓ ورقةٌ عمياء: {r['items']} بنداً منها {r['forged']} مزوّرة ⇐ {opts['--out']}")
        return 0
    if argv[0] == "apply":
        rows, rep = apply_sheet(Path(opts["--dir"]), Path(opts["--key"]))
        print(json.dumps(rep, ensure_ascii=False))
        if rep.get("refused"):
            return 1
        dest = Path(opts.get("--out", VERDICTS))
        # كلُّ ورقةٍ تحلّ محلَّ أحكامِ مواضعها وحدها؛ وأحكامُ الأوراق السابقة لغيرها باقية
        mine = {(r["dalil_id"], r["ref"]) for r in rows}
        kept = [r for r in (_read(dest) if dest.exists() else []) if (r["dalil_id"], r["ref"]) not in mine]
        _write(sorted(kept + rows, key=lambda r: (r["dalil_id"], r["ref"])), dest)
        return 0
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
