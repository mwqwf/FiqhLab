"""قارئُ `factory/books.json` وحارسُه — مصدرٌ واحدٌ لما يقرؤه خطُّ الكتب (D-047).

كان `books_pipeline.sh` يقرأ الملفَّ بسطورِ بايثون مضمَّنةٍ فيه، ويفترض بابَ الفرائض حرفاً
(‏`faraid` و«كتاب الفرائض»)، فلا يقبل باباً آخر. فصار لكلّ كتابٍ حقولٌ اختيارية افتراضيُّها
ما كان عليه الخطُّ بالضبط، فلا يتغيّر شيءٌ في كتب الفرائض:

- `pack` (افتراضيّاً `faraid`) و`kitab` (افتراضيّاً «كتاب الفرائض») و`scope` (افتراضيّاً فارغ)؛
- `margin` (افتراضيّاً فارغ ⇐ `modern_addition` في ingest) — `other_work` حين يكون الهامشُ كتاباً
  آخر لمؤلّفٍ قديم (D-014)؛
- `candidates`: مدياتٌ **مقيسةٌ** لأبوابٍ قادمة (M9…) تُقرأ ولا تُشغَّل تلقائياً؛ ومحورُ `taqrir` (D-202)
  إعادةُ استخراج باب الفرائض من كتب المذاهب بنطاقٍ جديد بعد أن صار تقريرُ المؤلّف قولاً لمذهبه.
- ⛔ **كتابُ الاختيار** (دورُه `ikhtiyar` وليس `madhhab_text`، D-215) لا يُستخرج إلا بنطاق `ikhtiyar` وبصوتين ثابتين في
  `extract.IKHTIYAR_BOOKS`، والنطاقُ لا يُعطى لغيره — فاسمُ القطعة يقول بأيّ موجّهٍ استُخرجت (`check` بسجلّ المصادر).

⛔⛔ **واسمُ المخزن هو لاحقةُ معرّف المصدر حتماً**: `trust.load_store` يفتح `store/<لاحقة المصدر>.jsonl`،
والخطُّ يُدخل المخزنَ باسم `store`. فإن اختلفا أُدخل الكتابُ ثم قال الاستخراجُ «لا نصّ في المخزن»
بعد قراءةٍ مدفوعةٍ كاملة (وقع في سطر الباجوري: `bajuri-shanshuri` ≠ `hashiyat-al-bajuri-shanshuri`).

تشغيل: python -m fiqhlab_factory.books pending   (سطرٌ لكل كتابٍ غير منجَز، أعمدتُه مفصولةٌ بـ\x1f)
       python -m fiqhlab_factory.books plan <محور>   (أوامرُ الاستخراج للمدى المقيس، للقراءة لا للتنفيذ)
       python -m fiqhlab_factory.books check
"""
from __future__ import annotations

import json
import re
import shlex
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
BOOKS = HERE / "books.json"
SOURCES = HERE.parent / "claims" / "common" / "sources.jsonl"

DEFAULTS = {"pack": "faraid", "kitab": "كتاب الفرائض", "scope": "", "margin": "", "layout": "margin"}
PACK_RE = re.compile(r"^[a-z0-9]+$")
SCOPE_RE = re.compile(r"^([a-z][a-z0-9]*)?$")
MARGINS = ("", "modern_addition", "other_work")
# ترتيبُ أعمدة `pending` — يقرؤها `books_pipeline.sh` بهذا الترتيب نفسه
# ⛔ والفاصلُ \x1f لا الجدولة: الجدولةُ مسافةٌ بيضاء في IFS، فحقلان فارغان متتاليان ينهاران في `read`
#    وتنزاح الأعمدة (نطاقٌ فارغ ثم margin=other_work ⇐ يُقرأ النطاقُ other_work).
SEP = "\x1f"
COLUMNS = ("store", "archive", "from", "to", "layout", "source_id", "pack", "kitab", "scope", "margin")
# حجمُ قطعة خطّ الكتب كما يستخرج `books_pipeline.sh` (‏`FIQHLAB_BOOK_CHUNK` افتراضاً) — به تُعدّ القطعُ الباقية (D-191)
BOOK_CHUNK = 4


def load(path: Path = BOOKS) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def source_ids(path: Path = SOURCES) -> set[str]:
    if not path.exists():
        return set()
    return {json.loads(ln)["id"] for ln in path.read_text(encoding="utf-8").splitlines()
            if ln.strip() and json.loads(ln).get("entity") == "Source"}


def source_rows(path: Path = SOURCES) -> dict[str, dict]:
    """{معرّف المصدر: سطرُه في السجلّ} — لأدوار المصدر في `check` (D-215)."""
    if not path.exists():
        return {}
    rows = (json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip())
    return {r["id"]: r for r in rows if r.get("entity") == "Source"}


def bab_ids(path: Path = SOURCES) -> set[str]:
    """معرّفاتُ الأبواب المسجَّلة (`bab:<حزمة>`) — الاستخراجُ يكتب `bab_id` من اسم الحزمة حرفاً (D-237)."""
    if not path.exists():
        return set()
    return {json.loads(ln)["id"] for ln in path.read_text(encoding="utf-8").splitlines()
            if ln.strip() and json.loads(ln).get("entity") == "Bab"}


def with_defaults(b: dict) -> dict:
    return {**DEFAULTS, **{k: v for k, v in b.items() if v is not None}}


def pending(cfg: dict) -> list[dict]:
    """الكتبُ غيرُ المنجزة بحقولها كاملةً (الافتراضيُّ مملوء)."""
    out = []
    for b in cfg.get("books", []):
        if b.get("done"):
            continue
        b = with_defaults(b)
        out.append({**b, "from": b["leaves"][0], "to": b["leaves"][1]})
    return out


def _check_range(where: str, r) -> list[str]:
    if not (isinstance(r, list) and len(r) == 2 and all(isinstance(x, int) and x >= 0 for x in r)):
        return [f"{where}: المدى يجب أن يكون [أول، آخر] بعددين غير سالبين"]
    return [f"{where}: مدى مقلوب {r}"] if r[0] > r[1] else []


def check(cfg: dict, known_sources: set[str] | None = None, sources: dict[str, dict] | None = None,
          babs: set[str] | None = None) -> list[str]:
    """أخطاءُ الشكل التي تُفسد الخطَّ بعد إنفاقٍ لا قبله. و`sources` (سطورُ السجلّ بمعرّفها) تُفحص بها كتبُ الاختيار (D-215).
    و`babs` (الأبوابُ المسجَّلة): حزمةُ كتابٍ معلّقٍ أو مرشّحٍ بلا `bab:<حزمة>` في السجلّ تُكتب مسائلُها لبابٍ غير موجود
    فيحمرّ فحصُ الدعاوى بعد الاستخراج المدفوع لا قبله (D-237)."""
    from .extract import IKHTIYAR_BOOKS, IKHTIYAR_SCOPE, is_ikhtiyar_source, remaining
    errs: list[str] = []
    seen: set[tuple[str, str]] = set()
    for i, raw in enumerate(cfg.get("books", [])):
        b = with_defaults(raw)
        sid = b.get("source_id", "")
        where = f"books.json[{i}] {sid or '؟'}"
        for k in ("source_id", "store", "archive", "leaves"):
            if k not in raw:
                errs.append(f"{where}: بلا حقل {k}")
        if not sid.startswith("src:"):
            errs.append(f"{where}: معرّف المصدر لا يبدأ بـsrc:")
            continue
        if known_sources is not None and sid not in known_sources:
            errs.append(f"{where}: مصدرٌ غير مسجَّل في claims/common/sources.jsonl")
        if raw.get("store") != sid.split(":", 1)[1]:
            errs.append(f"{where}: اسم المخزن «{raw.get('store')}» ≠ لاحقة المصدر «{sid.split(':', 1)[1]}»"
                        " — فيُدخَل الكتابُ باسمٍ ولا يجده الاستخراجُ باسمه")
        if "leaves" in raw:
            errs += _check_range(where, raw["leaves"])
        if not PACK_RE.match(b["pack"]):
            errs.append(f"{where}: حزمةٌ غير صالحة «{b['pack']}»")
        if not SCOPE_RE.match(b["scope"]):
            errs.append(f"{where}: نطاقٌ غير صالح «{b['scope']}» (حروفٌ لاتينية صغيرة وأرقام، يبدأ بحرف)")
        if b["margin"] not in MARGINS:
            errs.append(f"{where}: margin غير معروف «{b['margin']}»")
        if not b["kitab"].startswith("كتاب"):
            errs.append(f"{where}: الكتاب «{b['kitab']}» لا يبدأ بـ«كتاب» فلن يطابق عنوانَ المخزن")
        src = (sources or {}).get(sid)
        if src is not None:
            # D-215: كتابُ الاختيار بالموجّه العامّ يُضيّع صوتَ مؤلّفه ونقلَه عن شيخه، وقطعُه بلا نطاقٍ لا تُعرف من قطع الموجّه القديم
            if is_ikhtiyar_source(src) and not raw.get("done"):
                if b["scope"] != IKHTIYAR_SCOPE:
                    errs.append(f"{where}: كتابُ اختيارٍ معلّقٌ بنطاق «{b['scope']}» — يُستخرج بنطاق «{IKHTIYAR_SCOPE}» "
                                "وحده (D-215)")
                if sid not in IKHTIYAR_BOOKS:
                    errs.append(f"{where}: كتابُ اختيارٍ بلا صوتين ثابتين في `extract.IKHTIYAR_BOOKS` — يرفضه الاستخراج (D-215)")
            if b["scope"] == IKHTIYAR_SCOPE and not is_ikhtiyar_source(src):
                errs.append(f"{where}: نطاقُ «{IKHTIYAR_SCOPE}» لكتابٍ ليس كتابَ اختيار — يُسمّي قطعَه بموجّهٍ لم يُستخرج به (D-215)")
            # ⛔ ومنجزٌ بنطاق الاختيار وقطعُه لم تُكتب = كتابٌ لا يعود إليه الخطّ أبداً (وسمٌ دمجه شوطٌ قديمٌ مع النطاق الجديد)
            elif b["scope"] == IKHTIYAR_SCOPE and raw.get("done") and \
                    (left := remaining(b["pack"], sid, b["kitab"], BOOK_CHUNK, b["scope"])):
                errs.append(f"{where}: موسومٌ منجزاً وبقيت {left} قطعةً بنطاق «{IKHTIYAR_SCOPE}» — يُزال `done` فيعود إليه الخطّ (D-215)")
        if babs is not None and not raw.get("done") and f"bab:{b['pack']}" not in babs:
            errs.append(f"{where}: حزمةٌ بلا باب «bab:{b['pack']}» في claims/common/sources.jsonl (D-237)")
        key = (sid, b["pack"])
        if not raw.get("done") and key in seen:
            errs.append(f"{where}: مدخلان غير منجزين للمصدر والحزمة نفسيهما — يُقرأ أحدهما فوق الآخر")
        seen.add(key)
        for axis, rows in (raw.get("candidates") or {}).items():
            for j, c in enumerate(rows):
                cw = f"{where} candidates.{axis}[{j}]"
                if not str(c.get("kitab", "")).startswith("كتاب"):
                    errs.append(f"{cw}: بلا كتابٍ صالح")
                errs += _check_range(cw, c.get("leaves"))
                if not SCOPE_RE.match(c.get("scope", "")) or not c.get("scope"):
                    errs.append(f"{cw}: النطاقُ لازمٌ في المرشّح (كتبٌ عدّةٌ في حزمةٍ واحدة)")
                if not PACK_RE.match(c.get("pack", "")):
                    errs.append(f"{cw}: حزمةٌ غير صالحة")
                if babs is not None and f"bab:{c.get('pack', '')}" not in babs:
                    errs.append(f"{cw}: حزمةٌ بلا باب «bab:{c.get('pack', '')}» في claims/common/sources.jsonl (D-237)")
                if not c.get("measured"):
                    errs.append(f"{cw}: مرشّحٌ بلا `measured` (كيف قيس؟) — لا يُكتب مدىً مخمَّن")
    return errs


def plan(cfg: dict, axis: str) -> list[str]:
    """أوامرُ الاستخراج لمرشّحات محورٍ، بالترتيب — تُطبع لتُقرأ، ولا تُنفَّذ هنا."""
    cmds = []
    for b in cfg.get("books", []):
        for c in (b.get("candidates") or {}).get(axis, []):
            cmds.append(" ".join(["python -m fiqhlab_factory.extract", c["pack"], b["source_id"],
                                  shlex.quote(c["kitab"]), f"--scope={c['scope']}",
                                  f"--leaves={c['leaves'][0]}-{c['leaves'][1]}"]))
    return cmds


def next_candidate(cfg: dict, axis: str, pack: str, scope: str, per_chunk: int = 2) -> dict | None:
    """الكتابُ التالي الذي بقيت له قطعٌ (D-178): الحاليُّ إن بقي منه شيء، وإلا ما بعده في الترتيب
    دورةً واحدةً كاملة؛ وNone حين لا يبقى شيء — فتقف السلسلة. حتميّةٌ بلا نموذج."""
    from .extract import remaining
    cands = [(b["source_id"], c) for b in cfg.get("books", []) for c in (b.get("candidates") or {}).get(axis, [])
             if c["pack"] == pack]
    if not cands:
        return None
    start = next((i for i, (_, c) in enumerate(cands) if c["scope"] == scope), 0)
    for i in range(len(cands)):
        src, c = cands[(start + i) % len(cands)]
        left = remaining(pack, src, c["kitab"], per_chunk, c["scope"], tuple(c["leaves"]))
        if left:
            return {"pack": pack, "source": src, "kitab": c["kitab"], "scope": c["scope"],
                    "leaves": f"{c['leaves'][0]}-{c['leaves'][1]}", "remaining": left}
    return None


def axis_of(cfg: dict, pack: str, scope: str) -> str:
    """محورُ المرشّحات الذي فيه الحزمةُ والنطاقُ معاً، وإلا `m9` كما كان (D-202).

    سلسلةُ الاستخراج (‏`books next <pack> <scope>`) كانت مثبّتةً على `m9`؛ ومحورُ `taqrir` (إعادةُ استخراج
    كتب المذاهب بنطاقٍ جديد بعد D-202) يُعرف بنطاقه، فتمضي السلسلةُ فيه كتاباً بعد كتاب. والنطاقُ لازمٌ في
    كلّ مرشّح، فالنطاقُ الفارغ (الفرائض من المغني) لا يطابق محوراً ويبقى على `m9` بلا مرشّحٍ كما كان."""
    for b in cfg.get("books", []):
        for axis, rows in (b.get("candidates") or {}).items():
            if scope and any(c.get("pack") == pack and c.get("scope") == scope for c in rows):
                return axis
    return "m9"


def mark_done(cfg: dict, store: str, path: Path | None = None, when: str = "") -> bool:
    """`done: true` للكتاب بعد إدخاله المخزنَ واستخراجِ بابه (D-180): كان يُوسم يدويّاً فتبقى الكتبُ «معلّقة»
    إلى الأبد ويعيد الخطُّ قراءتها. الملفُّ يُكتب بالتنسيق نفسه (مسافةٌ واحدة، عربيّةٌ غيرُ مهرَّبة)."""
    for b in cfg.get("books", []):
        if b.get("store") == store and not b.get("done"):
            b["done"] = True
            b["note"] = (b.get("note", "") + f" · أُدخل المخزنَ آليّاً {when}").strip(" ·")
            (path or BOOKS).write_text(json.dumps(cfg, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            return True
    return False


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else "check"
    cfg = load()
    if cmd == "mark-done":
        import datetime
        ok = mark_done(cfg, argv[1], when=datetime.date.today().isoformat())
        print(("✓ وُسم منجزاً: " if ok else "✗ لا كتابَ معلّقاً باسم: ") + argv[1])
        return 0 if ok else 1
    if cmd == "next":   # books next <pack> <scope> [per_chunk] — أسطرُ بيئةٍ للشوط التالي، أو لا شيء
        scope = argv[2] if len(argv) > 2 else ""
        nxt = next_candidate(cfg, axis_of(cfg, argv[1], scope), argv[1], scope,
                             int(argv[3]) if len(argv) > 3 else 2)
        if nxt:
            for k, v in nxt.items():
                print(f"{k}={v}")
        return 0
    if cmd == "pending":
        for b in pending(cfg):
            print(SEP.join(str(b[k]) for k in COLUMNS))
        return 0
    if cmd == "plan":
        for c in plan(cfg, argv[1] if len(argv) > 1 else "m9"):
            print(c)
        return 0
    errs = check(cfg, source_ids(), source_rows(), bab_ids())
    for e in errs:
        print("✗", e)
    if not errs:
        print(f"✓ books.json: {len(cfg.get('books', []))} كتاباً بلا خطأ شكل")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
