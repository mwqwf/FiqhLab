"""نصُّ «دلائل» (الشاملة) إلى المخزن، ووسيطُه في التعداد — للكتب المسجَّلة وحدها (D-274 · P-018 الملحق (ب)).

**لماذا:** قرّر المالك (2026-10-31) أن يُستخرج كتابُ الزكاة الثاني من نصّ «تبيين الحقائق» في دلائل (23023، ج1
ص251–311)، وطبعتُه هي طبعتُنا المسجّلة (بولاق) بترقيمها، ورفع قيدَ «الشاملة: داخلي فقط» عن هذا الكتاب وحده؛ وأمرُه
الدائم: ما يُجلب من دلائل لا يُجلب من غيره. والمصنعُ لا ينادي MCP، فالوكيلُ يجلب الصفحاتِ بـ`get_pages` ويحفظ الردودَ
الخامَ **خارج المستودع** (INV-09: الخامُ لا يُودَع)، وهذه الأداةُ تبني منها مقاطعَ المخزن كما يبنيها `ingest` من القراءة
الآليّة: `{path, vol, page, origin, text}` — ومعها `dalail` (‏`<book_id>:<page_id>`) شاهداً لكلّ مقطع.

**الفصلُ ثلاثة:** (١) **المتنُ والحاشية:** الشاملةُ تفصل حاشيةَ الشِّلبي بسطرٍ فاصلٍ «ــ» ثم «[حاشية …]»؛ فما قبله
`author` وما بعده `other_work` (كتابٌ آخرُ لمؤلّفٍ آخر مطبوعٌ مع المصدر، كالشرح الكبير تحت المغني) فلا يُتحقّق عليه
موضعٌ للزيلعي (‏`trust.verify_locus`). (٢) **الكنزُ والتبيين:** لفظُ المتن المشروح («كنز الدقائق» للنسفي) مطبوعٌ في
الشرح بين قوسين بعد «قال رحمه الله»، فيبقى في مقطع الشرح (المقتطفُ يعبر الحدَّ بينهما كثيراً، وقطعُه يُسقط مقتطفاتٍ صحيحة)
ويُسجَّل لكلّ مقطعٍ في `matn`: قائمةُ عبارات الكنز بنصّها. (٣) **عملُ الشاملة:** إحالاتُ الآيات «[البقرة: ٤٣]» إضافةُ
الصافّ لا لفظُ الطبعة (D-014) فتُحذف، وسطرُ النقاط الذي يملأ حاشيةً فارغة لا يُعدّ نصّاً.

⛔ **لا يمسّ إلا كتابَه:** مقاطعُ المخزن الأخرى (كتابُ الفرائض من ج6 بقراءة الصور) تبقى بايتاً بايتاً، ويُستبدل ما كان
لكتاب الصفّ وجزئه وحده. والصفحاتُ يُشترط أن تكون كاملةً بلا ثغرة (`totalCharacters`) ومن الجزء المسجَّل.

**وسيطُ التعداد (`medium`):** لدعوى موضعُها في كتابٍ مسجَّلٍ هنا (المصدر والجزء ومدى الصفحات) تُعرض على المدقّق الأعمى
صفحةُ المخزن (أي نصُّ دلائل للطبعة نفسها) بدل صورة الورقة، بشروط الملحق (ب) الأربعة (`conditions`): الطبعةُ نفسُها،
وترقيمٌ مقيسٌ ≥10 مواضع بلا استثناء، والفصلُ بالفاصل، ولفظُ المقتطف في متن الصفحة بعد التطبيع (يُفحص لكلّ دعوى في
`audit_visual`). ⛔ ولا بابَ لكتابٍ غير مسجَّل: بلا صفٍّ هنا لا وسيطَ نصّيّ، والصورةُ وحدها كما كانت.

تشغيل: python -m fiqhlab_factory.dalail_store ingest <key> <raw.json…>
       python -m fiqhlab_factory.dalail_store check
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from .arabic import normalize
from .trust import STORE

REGISTRY = Path(__file__).resolve().parents[1] / "data" / "dalail_books.json"
SEPARATOR_RE = re.compile(r"^\s*ــ\s*$")
# الفواصلُ المعروفة بين المتن والحاشية في نصوص الشاملة: «ــ» (تبيين الحقائق، الإنصاف) وسطرُ الشرطات السفلية
# «_________» (كشّاف القناع ط وزارة العدل، D-298)؛ والصفُّ يسمّي فاصلَه، فلا يُقطع نصُّ كتابٍ بفاصل كتابٍ آخر
SEPARATORS = {"ــ": SEPARATOR_RE, "_________": re.compile(r"^\s*_{5,}\s*$")}
LABEL_RE = re.compile(r"^\s*\[حاشية[^\]]*\]\s*$")
DOTS_RE = re.compile(r"^[\s.]*$")
# إحالةُ الآية في الشاملة: «[البقرة: ٤٣]» · «[التوبة: ١٠٣ - ١٠٤]» — عملُ الصافّ لا لفظُ الطبعة (D-014)
AYAH_REF_RE = re.compile(r"\s*\[[^\[\]\n:]{2,30}:\s*[٠-٩0-9]+(?:\s*[-–]\s*[٠-٩0-9]+)?\]")
HEADING_RE = re.compile(r"^\[[^\[\]]+\]$")   # عنوانٌ وضعه الصافّ سطراً وحده
MATN_RE = re.compile(r"\(([^()]{2,})\)")
MIN_NUMBERING = 10   # الشرط (٢): ≥10 مواضع مقيسة على الصفحة نفسها بلا استثناء
NUMBERED = "ترقيم الكتاب موافق للمطبوع"


def books(path: Path | None = None) -> list[dict]:
    p = path or REGISTRY
    return json.loads(p.read_text(encoding="utf-8")).get("books", []) if p.exists() else []


def entry(key: str, path: Path | None = None) -> dict:
    for b in books(path):
        if b.get("key") == key:
            return b
    raise SystemExit(f"✗ لا صفَّ «{key}» في {REGISTRY.name} — كتابٌ غيرُ مسجَّل لا يُدخل من دلائل (D-274)")


def conditions(b: dict) -> list[str]:
    """أسبابُ ردّ الصفّ وسيطاً (الشروط الأربعة في ملحق P-018 (ب)) — فارغةٌ إن استوفاها."""
    out = []
    for k in ("key", "decision", "source_id", "book_id", "vol", "kitab", "pages"):
        if b.get(k) in (None, ""):
            out.append(f"بلا حقل {k}")
    ed = b.get("edition") or {}
    if NUMBERED not in (ed.get("card") or "") or not ed.get("numbered_as_print") or not ed.get("registry"):
        out.append("الشرط (١): البطاقةُ لا تقول «ترقيم الكتاب موافق للمطبوع» أو لا تسمّي الطبعةَ المسجّلة")
    num = b.get("numbering") or {}
    if not num.get("measured") or (num.get("n") or 0) < MIN_NUMBERING or num.get("matched") != num.get("n"):
        out.append(f"الشرط (٢): الترقيمُ غيرُ مقيسٍ على ≥{MIN_NUMBERING} مواضع بلا استثناء")
    elif num.get("basis") == "dalail" and not num.get("image_vols") and not _markers_ok(b) and not _offset_pending_ok(b):
        # D-302: مجلّدٌ بلا وسيطٍ في المخزن ولا صورة يُقاس ترقيمُه بردّ دلائل نفسِه (المعرّفُ والجزءُ والرقمُ المطبوع)؛
        # وهذا يثبت الإزاحةَ لا موافقةَ المطبوع، فلا يُقبل إلا وموافقةُ الطبعة نفسِها مقيسةٌ بالصورة في أجزاءٍ أخرى تُسمّى
        # — أو (D-304) كتابُ آثارٍ بفواصل الطبعة ⦗N⦘ داخل نصّه (`paging: markers`) وتأكيدُ الصورة معلَّقٌ معلَنٌ (`image_pending`)
        out.append("الشرط (٢): ترقيمٌ مقيسٌ بردّ دلائل وحده بلا جزءٍ من الطبعة نفسها مقيسٍ بالصورة (`image_vols`)")
    if b.get("paging") == "markers" and not _window(b):
        out.append("D-304: صفُّ فواصل بلا نافذة معرّفاتٍ (`page_ids` = [الأوّل، الأخير])")
    if (b.get("hashiya") or {}).get("separator") not in SEPARATORS:
        out.append("الشرط (٣): لا فاصلَ مسجَّلٌ بين المتن والحاشية")
    return out


def page_texts(raws: list[Path], book_id: int) -> dict[int, dict]:
    """{page_id: {part, page, text}} من ردود `get_pages` الخامِ، والنصُّ الطويلُ يُجمع من قطعه بإزاحاتها.

    ⛔ صفحةٌ لم تكتمل قطعُها (مجموعُها دون `totalCharacters`) لا تُعطى: لا مقطعَ بنصٍّ مبتور.
    """
    parts: dict[int, dict] = {}
    for f in raws:
        for p in json.loads(Path(f).read_text(encoding="utf-8")).get("pages", []):
            s = p.get("source") or {}
            if p.get("status") != "ok" or s.get("bookId", p.get("bookId")) != book_id:
                continue
            e = s.get("excerpt") or {}
            got = parts.setdefault(s["pageId"], {"part": s.get("part"), "page": s.get("page"), "chunks": {},
                                                 "total": e.get("totalCharacters")})
            if s.get("part") is not None:
                got["part"], got["page"] = s.get("part"), s.get("page")
            got["chunks"][e.get("start", 0)] = s.get("text", "")
    out = {}
    for pid, g in parts.items():
        text, pos = "", 0
        for start in sorted(g["chunks"]):
            if start != pos:
                break
            text += g["chunks"][start]
            pos = len(text)
        if g["total"] is not None and len(text) != g["total"]:
            continue
        out[pid] = {"part": str(g["part"]), "page": g["page"], "text": text}
    return out


MARKER_RE = re.compile(r"\s*⦗([٠-٩0-9]+)⦘\s*")
_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def _window(b: dict) -> list[int] | None:
    w = b.get("page_ids")
    return w if isinstance(w, list) and len(w) == 2 and all(isinstance(x, int) for x in w) and w[0] <= w[1] else None


def _markers_ok(b: dict) -> bool:
    """D-304: كتابُ آثارٍ مقسومٌ في الشاملة حديثاً حديثاً (معرّفاتٌ كثيرةٌ للصفحة المطبوعة الواحدة)، وفواصلُ الطبعة ⦗N⦘ في
    نصّه نفسِه. فالقياسُ لكلّ معرّفٍ أنّ رقمَه المطبوع هو الصفحةُ الجارية بعد آخر فاصل — لا إزاحةٌ ثابتة. ولا جزءَ من
    الطبعة مقيسٌ بالصورة، فيُقبل بشرطين: نافذةُ معرّفاتٍ مسمّاة، وتأكيدُ الصورة معلَّقٌ معلَنٌ (`image_pending`) يطبعه
    `numbering_gap` في ready والبيان."""
    num = b.get("numbering") or {}
    return b.get("paging") == "markers" and _window(b) is not None and bool(num.get("image_pending"))


def _offset_pending_ok(b: dict) -> bool:
    """D-309: كتابُ مذهبٍ جديدٌ بإزاحةٍ ثابتة (لا فواصلَ في نصّه) لم يُقَس منه جزءٌ بالصورة بعد، وarchive.org محجوبٌ من الحاوية.
    يُقبل كصفّ الفواصل (D-304) بشرطين صريحين: نوعُ الترقيم معلَنٌ `paging: "offset"`، وتأكيدُ الصورة معلَّقٌ معلَنٌ
    (`image_pending`) يطبعه `numbering_gap` في ready والبيان. والصفُّ بلا هذا الإعلان مرفوضٌ كما كان (D-302)."""
    num = b.get("numbering") or {}
    return b.get("paging") == "offset" and bool(num.get("image_pending"))


def _ends_clean(t: dict | None) -> bool:
    """D-305: المعرّفُ السابق مقروءٌ (فالانتقالُ إلى الصفحة التالية عند حدّه لا عن ثغرة)."""
    return t is not None


def marker_pages(b: dict, texts: dict[int, dict]) -> tuple[dict[int, dict], list[str]]:
    """({الصفحة المطبوعة: {text، ids}}، الأخطاء) من معرّفات نافذة الصفّ بفواصل ⦗N⦘ (D-304).

    ⛔ معرّفٌ غائب، أو من جزءٍ آخر، أو رقمُه المطبوعُ غيرُ الصفحة الجارية، أو فاصلٌ غيرُ التالي ⇒ خطأ (لا مخزنَ بثغرة).
    ولا تُعطى إلا صفحةٌ رُئي أوّلُها وآخرُها داخل النافذة: الأولى والأخيرة ناقصتان فتُطرحان.
    """
    a, z = _window(b)
    part = str(b.get("part", b["vol"]))
    errs, pages, order = [], {}, []
    cur = None
    for pid in range(a, z + 1):
        t = texts.get(pid)
        if t is None or t["part"] != part:
            errs.append(f"المعرّف {pid} غائبٌ أو من جزءٍ آخر")
            continue
        if cur is None:
            cur = t["page"]
        elif t["page"] == cur + 1 and pid > a and _ends_clean(texts.get(pid - 1)):
            # D-305: حدُّ الصفحة عند حدّ المعرّف — الشاملةُ لا تضع ⦗N⦘ إذا بدأ الحديثُ أوّلَ الصفحة، ورقمُ المعرّف المطبوعُ
            # هو الصفحةُ التالية بعينها؛ فلا ثغرة. ⛔ وقفزةٌ بأكثرَ من صفحة أو رجوعٌ يبقيان خطأً كما كانا.
            cur = t["page"]
            if cur not in order:
                order.append(cur)
        elif t["page"] != cur:
            errs.append(f"المعرّف {pid}: رقمُه المطبوع {t['page']} والصفحةُ الجارية {cur}")
            cur = t["page"]
        chunks = MARKER_RE.split(t["text"])
        for i, chunk in enumerate(chunks):
            if i % 2:
                n = int(chunk.translate(_DIGITS))
                if n != cur + 1:
                    errs.append(f"المعرّف {pid}: الفاصل ⦗{n}⦘ بعد الصفحة {cur}")
                cur = n
                continue
            if chunk.strip():
                g = pages.setdefault(cur, {"parts": [], "ids": []})
                g["parts"].append(chunk.strip())
                if pid not in g["ids"]:
                    g["ids"].append(pid)
                if cur not in order:
                    order.append(cur)
    full = {p: {"text": "\n".join(g["parts"]), "ids": g["ids"]} for p, g in pages.items()
            if order and order[0] < p < order[-1]}
    return full, errs


def split(text: str, separator: str = "ــ") -> tuple[str, str]:
    """(المتن، الحاشية) عند أوّل سطرٍ فاصلٍ (‏`separator` من `SEPARATORS`، و«ــ» افتراضاً)؛ ويُطرح سطرُ «[حاشية …]»
    وما كان نقاطاً فقط."""
    sep_re = SEPARATORS[separator]
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    cut = next((i for i, ln in enumerate(lines) if sep_re.match(ln)), len(lines))
    main, hashiya = lines[:cut], lines[cut + 1:]
    hashiya = [ln for ln in hashiya if not LABEL_RE.match(ln) and not DOTS_RE.match(ln)]
    return _tidy(main), _tidy(hashiya)


def _tidy(lines: list[str]) -> str:
    return "\n".join(ln.strip() for ln in lines if ln.strip())


def clean_main(main: str) -> str:
    """المتنُ بلا إحالات الآيات ولا عناوين الأبواب المعقوفة «[بَابُ الرِّكَازِ]» — كلاهما عملُ الصافّ (D-014)."""
    lines = (re.sub(r"\s{2,}", " ", AYAH_REF_RE.sub("", ln)).strip() for ln in main.split("\n"))
    return "\n".join(ln for ln in lines if ln and not HEADING_RE.match(ln)).strip()


def matn_spans(main: str) -> list[str]:
    """عباراتُ «كنز الدقائق» في الشرح: ما بين القوسين الهلاليّين بنصّه (الآياتُ بين {} والأحاديثُ بين «» خارجها)."""
    return [m.strip() for m in MATN_RE.findall(main) if normalize(m).strip()]


def segments(b: dict, texts: dict[int, dict]) -> list[dict]:
    """مقاطعُ الصفّ من نصوص صفحاته: متنٌ `author` (ومعه `matn`) وحاشيةٌ `other_work`، صفحةً صفحة.

    ⛔ صفحةٌ غائبة، أو من جزءٍ آخر، أو رقمُها المطبوع غيرُ رقم الطلب ⇒ يُرفض الإدخالُ كلُّه (لا مخزنَ بثغرة).
    """
    a, z = b["pages"]
    off = int(b.get("page_id_offset") or 0)
    tag = (b.get("hashiya") or {}).get("label", "حاشية")
    miss, out = [], []
    if b.get("paging") == "markers":
        # D-304: الصفحةُ المطبوعة تُجمع من معرّفاتها بفواصل الطبعة، وشاهدُها أوّلُ معرّفٍ فيها
        full, errs = marker_pages(b, texts)
        if errs:
            raise SystemExit("✗ " + " · ".join(errs[:10]))
        for page in range(a, z + 1):
            g = full.get(page)
            if g is None:
                miss.append(page)
                continue
            main = clean_main(g["text"])
            out.append({"path": [b["kitab"]], "vol": b["vol"], "page": page, "origin": "author", "text": main,
                        "dalail": f"{b['book_id']}:{g['ids'][0]}", "dalail_ids": g["ids"]})
        if miss:
            raise SystemExit(f"✗ صفحاتٌ لم يُرَ أوّلُها وآخرُها في النافذة: {miss}")
        return out
    for page in range(a, z + 1):
        t = texts.get(page + off)
        if t is None or t["part"] != str(b.get("part", b["vol"])) or t["page"] != page:
            miss.append(page)
            continue
        main, hashiya = split(t["text"], (b.get("hashiya") or {}).get("separator", "ــ"))
        main = clean_main(main)
        base = {"path": [b["kitab"]], "vol": b["vol"], "page": page}
        dal = f"{b['book_id']}:{page + off}"
        if main:
            out.append({**base, "origin": "author", "text": main, "dalail": dal, "matn": matn_spans(main)})
        if hashiya:
            out.append({**base, "origin": (b.get("hashiya") or {}).get("origin", "other_work"), "text": hashiya,
                        "dalail": dal, "hashiya": tag})
    if miss:
        raise SystemExit(f"✗ صفحاتٌ ناقصةٌ أو غيرُ مطابقة في الردود الخامّ: {miss[:10]}{'…' if len(miss) > 10 else ''}")
    return out


def own(b: dict, seg: dict) -> bool:
    """المقطعُ من كتاب الصفّ وجزئه (فيُستبدل) — وما سواه لا يُمسّ."""
    if seg.get("path", [""])[0] != b["kitab"] or seg.get("vol") != b["vol"]:
        return False
    # D-304: صفوفُ الفواصل نوافذُ من الكتاب والجزء نفسيهما، فلا يملك الصفُّ إلا صفحاتِ مداه
    return b.get("paging") != "markers" or b["pages"][0] <= (seg.get("page") or -1) <= b["pages"][1]


def merge(rows: list[dict], b: dict, segs: list[dict]) -> list[dict]:
    """المخزنُ بعد الإدخال: ما ليس من الصفّ كما هو وبترتيبه، ثم مقاطعُ الصفّ."""
    return [r for r in rows if not own(b, r)] + segs


def _dump(rows: list[dict]) -> str:
    return "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)


def ingest(key: str, raws: list[Path], store: Path = STORE, registry: Path | None = None) -> dict:
    b = entry(key, registry)
    bad = conditions(b)
    if bad:
        raise SystemExit(f"✗ {key}: " + " · ".join(bad))
    segs = segments(b, page_texts(raws, b["book_id"]))
    f = store / f"{b['source_id'].split(':', 1)[1]}.jsonl"
    rows = [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines() if x.strip()] if f.exists() else []
    f.write_text(_dump(merge(rows, b, segs)), encoding="utf-8")
    stats = {"pages": b["pages"][1] - b["pages"][0] + 1, "author": sum(s["origin"] == "author" for s in segs),
             "hashiya": sum(s["origin"] != "author" for s in segs), "kept": sum(not own(b, r) for r in rows),
             "matn_spans": sum(len(s.get("matn", [])) for s in segs)}
    print(f"✓ {f.name} ← {key}: {json.dumps(stats, ensure_ascii=False)}")
    return stats


def check(store: Path = STORE, registry: Path | None = None) -> list[str]:
    """أخطاءُ المخزن لكلّ صفٍّ مسجَّل: شروطُه، وصفحةُ متنٍ واحدةٌ بشاهدها لكلّ رقمٍ في مداه، ولا مقطعَ من كتابه بلا شاهد."""
    errs = []
    for b in books(registry):
        errs += [f"{b.get('key')}: {e}" for e in conditions(b)]
        f = store / f"{b['source_id'].split(':', 1)[1]}.jsonl"
        rows = [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines() if x.strip()] if f.exists() else []
        mine = [r for r in rows if own(b, r)]
        if not mine:
            continue   # لم يُدخل بعد
        a, z = b["pages"]
        pages = sorted(r["page"] for r in mine if r.get("origin") == "author")
        if pages != list(range(a, z + 1)):
            errs.append(f"{b['key']}: صفحاتُ المتن في المخزن ليست {a}–{z} كلٌّ مرّةً واحدة")
        if any(not r.get("dalail") for r in mine):
            errs.append(f"{b['key']}: مقطعٌ من {b['kitab']} ج{b['vol']} بلا شاهد دلائل")
    return errs


def medium(source_id: str, vol, page, registry: Path | None = None) -> dict | None:
    """صفُّ الوسيط النصّيّ لموضعٍ (المصدرُ والجزءُ ومدى الصفحات) إن استوفى الشروط — وإلا None فالصورةُ وحدها."""
    for b in books(registry):
        if b.get("source_id") == source_id and vol is not None and b.get("vol") == vol and page is not None \
                and b["pages"][0] <= page <= b["pages"][1] and not conditions(b):
            return b
    return None


def numbering_gap(b: dict) -> str:
    """ما لم يُقَس من الترقيم في جزء الصفّ نفسه — فارغٌ إن قيس النصُّ في الجزء ذاته (يُعلَن في ready والبيان)."""
    num = b.get("numbering") or {}
    if num.get("vol", b.get("vol")) != b.get("vol"):
        return num.get("gap") or f"الترقيمُ مقيسٌ في ج{num.get('vol')} لا في ج{b.get('vol')}"
    if num.get("basis") == "dalail" and not num.get("image_vols") and num.get("image_pending"):
        # D-304: لا جزءَ من الطبعة مقيسٌ بالصورة بعد — يُعلَن حتى تُجلب أوراقُها
        how = "بإزاحةٍ ثابتة" if b.get("paging") == "offset" else "بفواصل الطبعة"   # D-309 · D-304
        return num.get("gap") or (f"ترقيمُ ج{b.get('vol')} مقيسٌ {how} في ردّ دلائل لا بالصورة، ولا جزءَ من هذه "
                                  f"الطبعة مقيسٌ بالصورة بعد: {num['image_pending']}")
    if num.get("basis") == "dalail":
        # D-302: إزاحةُ الجزء مقيسةٌ بردّ دلائل، وموافقةُ المطبوع بالصورة في أجزاءٍ أخرى من الطبعة — يُعلَن حتى تُقاس بصوره
        return num.get("gap") or (f"ترقيمُ ج{b.get('vol')} مقيسٌ بردّ دلائل لا بالصورة؛ وموافقةُ الطبعة للمطبوع مقيسةٌ "
                                  f"بالصورة في ج{'/ج'.join(str(v) for v in num.get('image_vols') or [])}")
    return ""


def witness_leaves(pack: str, base: Path | None = None, registry: Path | None = None) -> list[dict]:
    """أوراقُ عيّنة شاهد الترقيم بالصورة لكتب الباب (‏`witness`) ببنود `leaves_needed` — للجلب وحده.

    ⛔ لا تدخل مجتمعاً ولا ورقةَ تدقيق: تُقاس بها مطابقةُ الجزء الذي لم يُقَس نصُّه (‏`numbering_gap`).
    """
    from .audit_visual import LEAVES
    out = []
    for b in books(registry):
        w = b.get("witness") or {}
        if b.get("pack") != pack or not w.get("archive"):
            continue
        lo, hi = w.get("leaf_offsets", [0, 0])
        for lf in sorted({p + k for p in w.get("pages", []) for k in range(lo, hi + 1)}):
            path = (base or LEAVES) / w["dir"] / f"{lf}.jpg"
            out.append({"archive": w["archive"], "leaf": lf, "path": path, "have": path.exists(),
                        "claims": 0, "neighbor_of": 0})
    return out


def page_view(b: dict, page: int, segs: list[dict]) -> tuple[str, str] | None:
    """(متنُ الصفحة، حاشيتُها) من المخزن لكتاب الصفّ — أو None إن لم تُدخل."""
    here = [s for s in segs if own(b, s) and s.get("page") == page and s.get("dalail")]
    main = "\n".join(s["text"] for s in here if s.get("origin") == "author")
    if not main:
        return None
    return main, "\n".join(s["text"] for s in here if s.get("origin") != "author")


def evidence_page_id(b: dict, page: int, segs: list[dict] | None = None) -> int | None:
    """معرّفُ صفحة دلائل لموضعٍ في صفّ السجلّ: الإزاحةُ الثابتة، أو (D-304) أوّلُ معرّفٍ في الصفحة من مقطع المخزن."""
    if b.get("paging") != "markers":
        return int(page) + int(b.get("page_id_offset") or 0)
    for s in segs or []:
        if own(b, s) and s.get("page") == page and s.get("dalail"):
            return int(str(s["dalail"]).split(":")[1])
    return None


def main(argv: list[str]) -> int:
    if argv[:1] == ["ingest"] and len(argv) >= 3:
        ingest(argv[1], [Path(a) for a in argv[2:]])
        return 0
    if argv[:1] == ["check"]:
        errs = check()
        for e in errs:
            print("✗", e)
        print("✓ مخزنُ دلائل سليم" if not errs else f"✗ {len(errs)} خطأ")
        return 1 if errs else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
