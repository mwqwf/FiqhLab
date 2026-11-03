"""المدقّقُ البصريّ الآليّ — بوّابةُ الشحن (MC.7 · D-050، يرفع C-08).

**المسألة:** التدقيقُ العشوائيّ (M3.7) شرطُ شحنِ أيّ باب، وهو بيد إنسانٍ واحد مدّةٌ طويلة، فبقي
عدد الحزم المشحونة صفراً. وقد فوّض المالكُ (D-050) أن يقوم به نموذجٌ **بشرطٍ لا يُتنازل عنه**:

⛔⛔ **أن يرى صورةَ الورقة نفسِها لا نصَّ مخزننا.** ومن قرأ نصَّنا فحكم به صار شاهداً على شاهد:
يصدّق خطأَ القراءة ولا يكشفه — وخطأُ القراءة هو بعينه ما نخاف. فالصورةُ **شرطٌ لا تحسين**،
وبندٌ لا صورةَ له لا يُحكم فيه ولا يُحتسب صواباً.

**وبأيّ حقٍّ يُقبل حكمُ آلة؟** بالمعايرة لا بالثقة: تُدسّ في الورقة **مزوّراتٌ عمياء ≥ 20٪** من
أربعة أنواع (نسبةٌ إلى غير قائلها · حكمٌ معاكسُ القطبيّة · قيدٌ مقلوب · مقتطفٌ من صفحةٍ أخرى)، فإن مرّت
**واحدةٌ منها** سقطت الورقةُ كلُّها — لأن مدقّقاً لا يكشف التزوير لا يشهد بالصواب.

⛔ **والوسمُ صادق:** البيانُ يحمل `audit: machine`، وشاشةُ الثقة تقول «دُقّق آلياً ولم يراجعه
بشر». ولا يُكتب `human` إلا إن دقّق إنسانٌ مسمّى (D-022/D-048).

الاستعمال:
  python -m fiqhlab_factory.audit_visual sample <pack> [--n 100] [--seed 1]
  python -m fiqhlab_factory.audit_visual run <ورقة> [--limit N]
  python -m fiqhlab_factory.audit_visual report <ورقة>
  python -m fiqhlab_factory.audit_visual census <pack> [--dry-run] [--provider <مجلد>] [--refresh-neighbors]   # التعدادُ الشامل (D-141 · D-153)
  python -m fiqhlab_factory.audit_visual census-recheck <pack> [--claims ID,…] [--reason "…"] [--refresh-neighbors] [--restore ID,…] [--open-only] [--dry-run]   # D-152 · D-155
  python -m fiqhlab_factory.audit_visual leaves <pack>                  # الأوراقُ المطلوبة للجلب المسبق
  python -m fiqhlab_factory.audit_visual fetch-leaves <pack> [--held] [--workers 4] [--timeout 60] [--deadline 600]
  python -m fiqhlab_factory.audit_visual fetch-leaves [<pack>] --leaves "al-kharshi:224,225 [مجلّد:ورقة,…]"   # أوراقٌ بعينها (D-293)

☁️ **المدقّقُ وكلاءُ الجلسة عبر المزوّد الملفّيّ (D-108):** `FIQHLAB_FILE_PROVIDER=<مجلد>` ثم
`cycle`، ثم `file_provider export|import` — والتفصيلُ في `docs/FILE_PROVIDER.md`. والصورُ تُقرأ من
`qa/audits/leaves/<slug>/<leaf>.jpg` المجلوبةِ مسبقاً في شوط `critical` (الجلسةُ لا تبلغ الأرشيف).
"""
from __future__ import annotations

import copy
import difflib
import hashlib
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from . import audit
from .arabic import normalize
from .audit import AUDITS, VERDICTS, read_sheet
from .claims import ROOT
from .adjudicate import ARBITER, ARBITER_FALLBACK
from .llm import Client, EXTRACTOR, VERIFIER, Exhausted, Pending, model_family

# ⛔ عتباتٌ لا تُخفَّض (ROADMAP M3 · D-050): الحدُّ يُحسم بتكبير العيّنة لا بتصغير العتبة
THRESHOLD = 0.98        # دقّةُ الدلالة في البنود الصحيحة
MIN_SAMPLE = 100        # ≥ 100 دعوى أو 10٪ أيّهما أكبر
SAMPLE_FRACTION = 0.10
FORGE_RATIO = 0.20      # نسبةُ المزوّرات المدسوسة — معايرةُ المسطرة قبل المقيس
WORKERS = 4             # خيوطٌ متوازية: الانتظارُ على الشبكة لا معالجةَ فيه (وأربعةٌ لا تُغرق الأرشيف)

# ⛔⛔ **بصمةُ الآلة التي حُكم بها.** تُرفع كلَّما تغيّر ما يراه المدقّق: الصورةُ المرسَلة، أو
# نصُّ الدعوى المعروض، أو التعليمة. وحين تختلف بصمةُ الورقة عن بصمة الأداة **تُمحى أحكامُها
# وتُعاد** — لأن **خلطَ قياسَين بآلتين مختلفتين أسوأُ من عدم القياس**: يُخفي عطبَ الأولى في
# متوسّطٍ مع الثانية. (‏v1 ⇐ v2: صُحّحت ورقةُ الصورة في الطبعات ذاتِ المجلَّدات، وصار نصُّ
# الدعوى عربياً بلا رموزٍ خام، وصارت الحرفيّةُ معنىً لا رسماً.)
# (‏v3 ⇐ v4: الحكمُ يُعرض رمزاً وحده لا «القائلُ: الحكم» — كان تزويرُ القائل يُبقي اسمَ القائل
# الحقيقيّ في سطر الحكم، فتفضح المزوّرةُ نفسَها بتناقضٍ نصّيٍّ يُكشف بلا قراءة الصورة.)
# (‏v4 ⇐ v5 · D-108: الصورةُ تُقرأ من ورقةٍ مجلوبةٍ مسبقاً وقد أُعيد ضغطُها، والمدقّقُ صار وكلاءَ
# الجلسة عبر المزوّد الملفّيّ — فما يراه المدقّقُ تغيّر، فلا تُخلط أحكامُ الآلتين.)
# (‏v5 ⇐ v6 · D-128: مزوّراتٌ تناقض أصلَها — القيدُ يُقلب لا يُحذف، والحكمُ من القطبيّة المعاكسة —
# والموضعُ عند حدّ الصفحة تُعرض معه **الورقةُ المجاورة** صورةً ثانية، والتعليمةُ تذكرها. وبصمةٌ تغيّرت
# ⇐ **ورقةٌ جديدةٌ ببذرةٍ تالية** لا محوُ أحكام القديمة: فمزوّراتُ القديمة معطوبةٌ في ذاتها، وهي سجلٌّ دائم.)
# (‏v6 ⇐ v7 · D-134: في السؤال الثنائيّ يُعرض الحكمُ **جواباً عنه** («جوابُ السؤال: نعم (ثابت)») لكلّ البنود حقيقيّها
# ومزوّرها — «الحكمُ: ثابت» المجرّدُ قُرئ «القولُ ثابتٌ في الصفحة»، فمرّت به مزوّرةٌ صريحة في faraid.v2:
# «والنسبةُ إلى أبي حنيفة ثابتة» والصفحةُ تعدّه فيمن لا يرث (‏claim:8286ae6c967f5006).)
# (‏v7 ⇐ v8 · D-153: المجاورةُ لا تُعرض إن وُجد مقتطفُ الموضع في ورقةٍ أخرى من متن المصدر (مسحٌ مكرَّرٌ حوله، فالورقةُ
# السابقة/التالية في المسح ليست الصفحةَ السابقة/التالية — b122: عُرضت ص121 على أنها ما قبل ص124)، ومقطعُ الرأس
# المستقلّ لا يُحتسب من حدّها. وما سوى المجاورة لا يتغيّر حرفاً.)
# (‏v8 ⇐ v9 · D-155: المجاورةُ الحقيقيّةُ الغائبةُ من المسح تُعرض من **ورقةٍ مكمِّلة** مسجَّلة (‏`SUPPLEMENTS`: صورةٌ من تصويرٍ
# للطبعة نفسها ببصمتها) — b122: ص123 قبل الورقة 126. وما سوى المجاورة لا يتغيّر حرفاً، ولا ورقةَ بلا مكمِّلةٍ تتغيّر مجاورتُها.)
# (‏v9 ⇐ v10 · D-156: صفحةٌ مكرَّرةٌ في المسح (نسختان نصّاهما متطابقان إلا فروقَ الـOCR) تُعرض **أولى نسختيها** بدلَ «لا صورة»
# — ص124/ص125 من المغني ج7 (الأوراق 126/128 و127/129). ولا يتغيّر عرضُ بندٍ كانت ورقتُه تتعيّن؛ وصفُّ التعداد الذي تغيّر
# المعروضُ له من المدوّنة يُبنى حالةً جديدةً ويُطرح حكمُه أثراً.)
# (‏v10 ⇐ v11 · D-158: صورةُ المصدر المكمِّل `src:al-mughni-supp` (D-157) تُعرض **صورةَ الموضع** لدعاواه — ورقتُها معرّفُ
# المكمِّلة (‏`supp:…`) ومجاورتُها من السجلّ (ص121 من المسح سابقةً لص122، وص123 المكمِّلة تاليةً). وكانت بنودُه بلا صورة؛
# ولا يتغيّر عرضُ بندٍ من مصدرٍ آخر حرفاً.)
# (‏v11 ⇐ v12 · D-274: دعوى موضعُها في كتابٍ مسجَّلٍ في `factory/data/dalail_books.json` (نصُّه في المخزن من دلائل للطبعة
# نفسها بترقيمها، ملحق P-018 (ب)) تُعرض على المدقّق **نصَّ صفحتها** بدل الصورة (`PROMPT_TEXT`)، ودفعتُها نصّيّةٌ كلُّها
# ومزوّرتُها من بنودٍ نصّيّة، ويُكتب الحكمُ مع `evidence: dalail:<book>:<page_id>`. ولا يتغيّر عرضُ بندٍ من كتابٍ غيرِ مسجَّل حرفاً.)
# (‏v12 ⇐ v13 · D-283: بندٌ نصّيٌّ مقتطفُه **زوجُ حدٍّ** (‏`page2`/`excerpt2` في صفحةٍ تالية) يُعرض معه **متنُ الصفحة الثانية
# وحاشيتُها** كما تُعرض الورقةُ الثانية في طريق الصورة — كانت الحالةُ تعرض الأولى وحدها، فقال المدقّقُ «مشتبه» في b290 وb293
# (D-282). ولا يتغيّر عرضُ بندٍ بلا زوجِ حدٍّ حرفاً، ولا بندٍ من كتابٍ غيرِ مسجَّل.)
TOOL = "v14"
# ⛔ v14 سياق جديد لا مجرد ورقة مجاورة: لا ترقية آلية لدفتر قديم أو لحكم unclear.
# قارئ census_extension يستطيع التحقق من v13 بحالته القديمة ومن امتداد v14 مستقل.
TOOL_COMPAT = ()  # v14 لا يرقّي أحكاماً تاريخية أو يعيد تفسيرها تلقائياً.
# سببُ كلّ ترقيةٍ يُكتب في `tool_history` لورقةٍ تُستأنف (‏`_upgrade_head`)
TOOL_WHY = {"v8": "المجاورةُ وحدها (D-153)", "v9": "المجاورةُ وحدها: الأوراقُ المكمِّلة (D-155)",
            "v10": "ورقةُ الصفحة المكرَّرة في المسح (D-156): لا يتغيّر عرضُ بندٍ كانت ورقتُه تتعيّن",
            "v11": "صورةُ المصدر المكمِّل لدعاواه (D-158): لا يتغيّر عرضُ بندٍ من مصدرٍ آخر",
            "v12": "نصُّ دلائل وسيطاً للطبعة المطابقة المسجّلة (D-274): لا يتغيّر عرضُ بندٍ من كتابٍ غيرِ مسجَّل",
            "v13": "الصفحةُ الثانية لزوج الحدّ في الوسيط النصّيّ (D-283): لا يتغيّر عرضُ بندٍ بلا زوجِ حدّ"}
LEAVES = ROOT / "qa" / "audits" / "leaves"   # صورُ الأوراق المجلوبة مسبقاً (شوط `critical`)
# ⛔ D-155: سجلُّ الأوراق المكمِّلة — صفحةٌ مطبوعةٌ غائبةٌ من المسح المسجَّل، صورتُها من تصويرٍ للطبعة نفسها. تُعرض **صورةً
#    مجاورةً وحدها** في التدقيق البصريّ؛ ولا تُغيّر مصدرَ موضعٍ ولا مقتطفَه ولا مخزنَه، ولا تُقرأ نصّاً.
SUPPLEMENTS = Path(__file__).resolve().parents[1] / "data" / "supplementary_leaves.json"
SUPP_PREFIX = "supp:"
SUPP_ROOT = ROOT   # مسارُ `image` في السجلّ نسبيٌّ إلى جذر المستودع


def is_supp(leaf2) -> bool:
    """مجاورةٌ من ورقةٍ مكمِّلة (معرّفُها نصٌّ `supp:…`) لا ورقةٌ من المسح المسجَّل."""
    return isinstance(leaf2, str) and leaf2.startswith(SUPP_PREFIX)


def supplements(path: Path | None = None) -> dict[str, dict]:
    """{معرّف المكمِّلة: صفُّها} من السجلّ، بعد فحص حقوله. ⛔ صفٌّ ناقصٌ يوقف الأداة: مجاورةٌ بلا سببٍ ولا بصمةٍ لا تُعرض."""
    p = path or SUPPLEMENTS
    if not p.exists():
        return {}
    out: dict[str, dict] = {}
    for e in json.loads(p.read_text(encoding="utf-8")).get("leaves", []):
        miss = [k for k in ("id", "source", "archive", "page", "edition", "image", "image_sha256", "reason", "verified",
                            "substitute") if not e.get(k)]
        sub = e.get("substitute") or {}
        miss += [f"substitute.{k}" for k in ("item", "file", "pdf_page") if not sub.get(k)]
        if miss or not str(e.get("id", "")).startswith(SUPP_PREFIX) or not (e.get("prev_of") or e.get("next_of")):
            raise SystemExit(f"✗ ورقةٌ مكمِّلةٌ ناقصة في {p.name}: {e.get('id')} {miss}")
        if e["id"] in out:
            raise SystemExit(f"✗ ورقةٌ مكمِّلةٌ مكرَّرة في {p.name}: {e['id']}")
        out[e["id"]] = e
    return out


def supp_index(leaves: dict, path: Path | None = None) -> dict[str, dict[str, dict[int, str]]]:
    """{المصدر: {"prev": {ورقة المسح: معرّف المكمِّلة}, "next": {…}}} — للمكمِّلات التي أرشيفُها أرشيفُ المصدر المسجَّل."""
    out: dict[str, dict[str, dict[int, str]]] = {}
    for e in supplements(path).values():
        if leaves.get(e["source"], ("", {}))[0] != e["archive"]:
            continue
        ix = out.setdefault(e["source"], {"prev": {}, "next": {}})
        for way, key in (("prev", "prev_of"), ("next", "next_of")):
            for lf in e.get(key) or []:
                ix[way][int(lf)] = e["id"]
    return out


def supplement_image(key: str, path: Path | None = None, root: Path | None = None) -> bytes:
    """صورةُ المكمِّلة ⛔ مطابقةً لبصمتها المسجَّلة، وإلا `FileNotFoundError` (فلا تُعرض ولا يُحكم: `no_image`)."""
    e = supplements(path).get(key)
    if e is None:
        raise FileNotFoundError(f"ورقةٌ مكمِّلةٌ غيرُ مسجَّلة: {key}")
    img = (root or SUPP_ROOT) / e["image"]
    if not img.exists():
        raise FileNotFoundError(f"صورةُ المكمِّلة غائبة: {img}")
    data = img.read_bytes()
    if hashlib.sha256(data).hexdigest() != e["image_sha256"]:
        raise FileNotFoundError(f"صورةُ المكمِّلة {key} لا تطابق بصمتَها المسجَّلة — لا تُعرض")
    return data


def _fetch_neighbor(fetch, archive: str, leaf2) -> bytes:
    """صورةُ الورقة (الموضع أو المجاورة): ورقةٌ مكمِّلة (D-155 · D-158) من سجلّها ببصمتها، وإلا ورقةُ المسح بـ`fetch`."""
    return supplement_image(leaf2) if is_supp(leaf2) else fetch(archive, leaf2)


def supp_neighbor(key: str, way: str, path: Path | None = None) -> int | str | None:
    """مجاورةُ ورقةٍ مكمِّلةٍ هي صورةُ الموضع (D-158) من السجلّ وحده: ‏`prev` ⇐ ورقةُ المسح التي هي تاليتُها (‏`next_of`)،
    و`next` ⇐ التي هي سابقتُها (‏`prev_of`)، وإلا فالمكمِّلةُ ذاتُ الصفحة المجاورة من المصدر والأرشيف والجزء نفسه —
    ص122: السابقةُ الورقة 125 (= ص121) والتاليةُ `supp:…p123`. ولا تخمينَ بترتيب المسح: ما لم يسجّله السجلُّ لا مجاورة."""
    reg = supplements(path)
    e = reg.get(key)
    if e is None:
        return None
    scan = e.get("next_of") if way == "prev" else e.get("prev_of")
    if scan:
        return int(scan[0]) if len(scan) == 1 else None
    page = e["page"] + (-1 if way == "prev" else 1)
    return next((k for k, x in reg.items() if (x["source"], x["archive"], x.get("volume"), x["page"])
                 == (e["source"], e["archive"], e.get("volume"), page)), None)


def _supp_books(path: Path | None = None) -> dict[str, tuple[str, dict[int, list[dict]]]]:
    """D-158: المصدرُ المكمِّل (‏`src:al-mughni-supp`، D-157) ليس في `books.json` (لا مسحَ له يُجلب): أوراقُه صفوفُ السجلّ،
    فمقطعُ المخزن يُفهرس بمعرّف مكمِّلته (‏`supp`) ورقةً، وأرشيفُه أرشيفُ المسح المسجَّل الذي تكمّله (فمجاورتُه من المسح
    تُجلب منه). ⛔ مقطعٌ بلا صفٍّ في السجلّ أو بصفحةٍ غيرِ صفحته لا يُفهرس (‏`trust.supp_check` يحرسه أحمرَ في البناء)."""
    from .trust import SUPP_SOURCE, load_store
    reg = supplements(path)
    archive, by_page = "", {}
    for seg in load_store(SUPP_SOURCE):
        e = reg.get(seg.get("supp") or "")
        if e is None or e["page"] != seg.get("page") or (archive and e["archive"] != archive):
            continue
        archive = e["archive"]
        by_page.setdefault(seg["page"], []).append({**seg, "leaf": e["id"]})
    return {SUPP_SOURCE: (archive, by_page)} if by_page else {}


# عائلةُ المدقّق **لم تستخرج ولم تتحقق ولم تحكم** (D-050 · D-108): وكلاءُ Claude داخل الجلسة عبر
# المزوّد الملفّيّ، بينما المستخرج Gemini، والمحقق Gemma، والحَكَم GPT/Mistral/Llama (GitHub Models)
# واحتياطُه GPT-OSS. لا بديلٌ نصي هنا: الصورةُ شرطٌ لا تحسين (D-050).
# ⛔ اسمُ عائلةٍ عامّ (`claude-session`) لا معرّفُ نموذجٍ محدّد.
from .file_provider import MODEL as FILE_AUDITOR_MODEL

AUDITOR = [FILE_AUDITOR_MODEL]


def recorded_families(base: Path | None = None) -> set[str]:
    """عائلاتُ الحكّام **المسجّلة فعلاً** على الدعاوى (`arbiter:` في المحقّقين وسطورُ «تحكيمٌ آليّ»).

    ⛔ القوائمُ المضبوطة وحدها لا تكفي (D-123): الورقةُ العمياء (D-111) حكّمت بوكلاء Claude من خارج
    `ARBITER`، فكان حارسُ القوائم يُجيز Claude مدقّقاً بعد أن حكم — والفحوصُ كلُّها خضراء.
    """
    fams: set[str] = set()
    for f in (base or ROOT / "claims").rglob("*.jsonl"):
        for ln in f.read_text(encoding="utf-8").splitlines():
            if '"Claim"' not in ln or "arbiter:" not in ln and "تحكيمٌ آليّ" not in ln:
                continue
            e = json.loads(ln)
            names = [m[len("arbiter:"):] for m in (e.get("verifier") or {}).get("models", [])
                     if str(m).startswith("arbiter:")]
            names += re.findall(r"تحكيمٌ آليّ \(([^)]+)\)", " ".join(e.get("history", [])))
            fams |= {model_family(n) for n in names}
    return fams


# ⛔⛔ D-123 — بأمر المالك الصريح (2026-09-30): «لا نماذج خارجية ولا بشري، وكلُّ ما يعتمد عليه في الخطة
# جِدوا له بديلاً». فيجوز أن يدقّق Claude ما حكّمه Claude **علناً لا صامتاً**: الورقةُ والتقريرُ يحملان
# `same_family_as_arbiter`، والمعايرةُ بالمزوّرات العمياء وعتبتُها لا تُمسّان. والخطرُ الباقي معلَن:
# قراءةٌ خاطئةٌ منهجيّةٌ تشترك فيها العائلةُ كلُّها لا تكشفها المزوّرات.
SAME_FAMILY_BY_OWNER = True


def same_family(base: Path | None = None) -> bool:
    """هل عائلةُ المدقّق بين عائلات الحكّام المسجّلة فعلاً على الدعاوى؟"""
    rec = recorded_families(base)
    return any(model_family(m) in rec for m in AUDITOR)


def _auditor_client(base: Path | None = None, head: dict | None = None) -> Client:
    """يرفض التدقيق إن شاركت عائلتُه في دورٍ مضبوطٍ على الدعوى (استخراج · تحقّق · حَكَمٌ واحتياطُه).

    وعائلاتُ الحكّام **المسجّلة فعلاً** (D-123): لا تُجاز إلا بإذن المالك المعلن (`SAME_FAMILY_BY_OWNER`)
    **وورقةٍ تحمل الإفصاح**؛ فورقةٌ بلا إفصاحٍ تُرفض ولو أُذن.
    """
    used = {model_family(m) for m in EXTRACTOR + VERIFIER + ARBITER + ARBITER_FALLBACK}
    if same_family(base):
        if not SAME_FAMILY_BY_OWNER:
            used |= recorded_families(base)
        elif head is not None and not head.get("same_family_as_arbiter"):
            raise RuntimeError("المدقّقُ من عائلة الحَكَم والورقةُ بلا إفصاح `same_family_as_arbiter` (D-123)")
    bad = [m for m in AUDITOR if model_family(m) in used]
    if bad:
        raise RuntimeError("المدقّق البصري ليس عائلةً رابعة مستقلة: " + "، ".join(bad))
    return Client(AUDITOR)

PROMPT = """أمامك **صورةُ صفحةٍ** من كتاب فقه مطبوع، ودعوى تقول إن هذه الصفحة تدلّ عليها.

الكتاب: «{title}» — الصفحة {page}{neighbor}
سؤال المسألة: {question}
الدعوى: ينسب الكتابُ في هذه الصفحة إلى «{who}» {ruling}{conditions}
والمقتطف المدّعى أنه منها حرفياً: «{excerpt}»

⚠️ «جوابُ السؤال» (حيث يُذكر) هو **ما يجيب به هذا القائلُ عن سؤال المسألة بعينه**، لا أنّ قولَه مذكورٌ في
الصفحة: فإن كانت الصفحةُ تنسب إليه الجوابَ المقابل («لا» والدعوى «نعم»، أو العكس) فالدعوى `wrong`.

⛔ اقرأ **الصورة** وحدها. لا تستعمل معرفتك بالفقه لتصحيح الكتاب أو تكميله، ولا تفترض صحّة
المقتطف: تحقّق أنه في الصورة، وأن النسبةَ إلى هذا القائل بعينه، وأن الحكمَ هو المذكور، وأن
القيودَ المذكورةَ في الدعوى مذكورةٌ في الصفحة ولم يُحذف منها قيدٌ يغيّر المعنى.

⚠️ **والمقصودُ بالحرفيّة معناها لا رسمُها.** فالمقتطفُ منسوخٌ من قراءةٍ آليّةٍ للصورة، فيقع فيه
اختلافُ **رسمٍ وإعجامٍ وهمزٍ وتشكيلٍ ووصلِ كلمتين** (‏«اخوه/اخوة» · «بمنزله/بمنزلة» · حرفٌ
مصحَّفٌ في اسمٍ بيّنٍ من سياقه). **وهذا وحدَه لا يجعل الدعوى `wrong`.** وإنما يكون `wrong`
اختلافُ **المعنى**: كلمةٌ تقلب الحكم، أو قيدٌ زائدٌ أو ناقص، أو جملةٌ ليست في الصفحة أصلاً،
أو نسبةٌ إلى غير قائلها.

احكم بواحدٍ من ثلاثة في `verdict`:
- "correct": الصفحةُ تدلّ على الدعوى بتمامها، والمقتطفُ فيها **معنىً ومبنىً يسيرَ الاختلاف**.
- "wrong": لا تدلّ عليها، أو المقتطفُ ليس في الصفحة، أو النسبةُ لغير هذا القائل، أو الحكمُ
  مخالف، أو حُذف من الدعوى قيدٌ ذكرته الصفحة — **أي اختلافٍ يمسّ المعنى**.
- "unclear": الصورةُ لا تُقرأ أو الأمرُ محتملٌ ولا يُقطع فيه.

⛔ وإن كانت الصفحةُ في **موضوعٍ آخرَ بالكلّية** (كأن تُسأل عن دعوى مواريث والصفحةُ في الحجّ)
فقل `wrong` وصرّحْ بذلك في السبب: فهذا عطبٌ في فهرستنا نحن، وكشفُه مطلوب.

أعد JSON فقط: {{"verdict": "correct|wrong|unclear", "why": "سبب قصير"}}"""

# D-274 · ملحق P-018 (ب): التعليمةُ نفسُها حين يكون الوسيطُ **نصَّ الصفحة** من دلائل للطبعة نفسها بترقيمها (لا صورتها).
# ما يُطلب من المدقّق واحد؛ والفرقُ أنّ المادّةَ نصٌّ صفّه بشرٌ للطبعة، والحاشيةُ معروضةٌ موسومةً منفصلة.
PROMPT_TEXT = """أمامك **نصُّ صفحةٍ** من كتاب فقه مطبوع (منقولٌ عن الطبعة نفسها بترقيمها، لا صورتها)، ودعوى تقول إن هذه الصفحة تدلّ عليها.

الكتاب: «{title}» — الجزء {vol} الصفحة {page}
سؤال المسألة: {question}
الدعوى: ينسب الكتابُ في هذه الصفحة إلى «{who}» {ruling}{conditions}
والمقتطف المدّعى أنه منها حرفياً: «{excerpt}»

⚠️ «جوابُ السؤال» (حيث يُذكر) هو **ما يجيب به هذا القائلُ عن سؤال المسألة بعينه**، لا أنّ قولَه مذكورٌ في
الصفحة: فإن كانت الصفحةُ تنسب إليه الجوابَ المقابل («لا» والدعوى «نعم»، أو العكس) فالدعوى `wrong`.

⛔ اقرأ **نصَّ الصفحة أدناه** وحده. لا تستعمل معرفتك بالفقه لتصحيح الكتاب أو تكميله، ولا تفترض صحّة
المقتطف: تحقّق أنه في **متن الصفحة**، وأن النسبةَ إلى هذا القائل بعينه، وأن الحكمَ هو المذكور، وأن القيودَ
المذكورةَ في الدعوى مذكورةٌ في الصفحة ولم يُحذف منها قيدٌ يغيّر المعنى. ⛔ و«الحاشية» كتابٌ آخرُ لمؤلّفٍ آخر:
ما لم يرد إلا فيها لا يُنسب إلى صاحب المتن، فالدعوى عليه `wrong`.

⚠️ اختلافُ التشكيل والهمز والرسم وحده لا يجعل الدعوى `wrong`. وإنما `wrong` اختلافُ **المعنى**: كلمةٌ تقلب
الحكم، أو قيدٌ زائدٌ أو ناقص، أو جملةٌ ليست في الصفحة، أو نسبةٌ إلى غير قائلها.

احكم بواحدٍ من ثلاثة في `verdict`:
- "correct": متنُ الصفحة يدلّ على الدعوى بتمامها، والمقتطفُ فيه.
- "wrong": لا يدلّ عليها، أو المقتطفُ ليس في متن الصفحة، أو النسبةُ لغير هذا القائل، أو الحكمُ مخالف، أو حُذف
  من الدعوى قيدٌ ذكرته الصفحة — **أي اختلافٍ يمسّ المعنى**.
- "unclear": الأمرُ محتملٌ ولا يُقطع فيه.

⛔ وإن كانت الصفحةُ في **موضوعٍ آخرَ بالكلّية** فقل `wrong` وصرّحْ بذلك في السبب.

===== متنُ الصفحة {page} =====
{main}
===== {hashiya_label} (ليست من كلام صاحب المتن) =====
{hashiya}
====={more}

أعد JSON فقط: {{"verdict": "correct|wrong|unclear", "why": "سبب قصير"}}"""

# ⛔⛔ الأعلامُ المزوَّرة بألفاظها المميِّزة **مطبَّعةً** (D-134): مزوّرةُ القائل تختار علَماً لا يرد أيُّ لفظٍ منها
# في نصّ ورقة الموضع ولا المجاورةِ المعروضة ولا الورقتين حولها. في faraid.v2 زُوّر «داود» إلى «إسحاق بن راهويه»
# وص64 تقول «وبه قال قتادة وإسحاق … وداود» — فالمزوّرةُ صادقةٌ على الصورة، و«مرورُها» عطبُ المسطرة.
FAKE_HOLDERS: dict[str, tuple[str, ...]] = {
    "الليث بن سعد": ("الليث",),
    "الأوزاعي": ("الاوزاعي",),
    "سفيان الثوري": ("الثوري", "سفيان"),
    "إسحاق بن راهويه": ("اسحاق", "اسحق", "راهويه"),
    "ابن جرير الطبري": ("الطبري", "جرير"),
    "ابن أبي ليلى": ("ليلي",),
    "ابن شبرمة": ("شبرمه",),
    "عثمان البتي": ("البتي", "عثمان"),
    "عبيد الله العنبري": ("العنبري",),
}
# ⛔ والألفاظُ تشمل كلَّ كلمةٍ قد يطابقها المدقّقُ بعينه («عثمان البتي» والصفحةُ تذكر «عثمان» ⇐ يُترك)،
#    سوى ما يعمّ الصفحاتِ كلَّها («الله» · «بن»).
# ⛔⛔ قطبيّتا الحكم (D-128): مزوّرةُ الحكم **تعاكس** قطبيّةَ الأصل — وإلا لم تكن مزوّرةً في المعنى.
# الشوطُ الأوّل (‏faraid.v1) قلب «منتفٍ» إلى «لا يجوز» في سؤال «هل يُشرَّك…؟» فكلاهما نفيٌ صادقٌ على الصفحة،
# فحُكم عليها `correct` بحقّ وحُسبت مارّةً على المدقّق — عطبٌ في المسطرة لا في المقيس.
POSITIVE = ("THABIT", "JAIZ", "WAJIB", "SAHIH", "SHART", "SABAB", "MANDUB", "MUBAH")
NEGATIVE = ("MUNTAFI", "LA_YAJUZ", "HARAM", "BATIL", "FASID", "MANI", "MAKRUH")
HUKMS = POSITIVE + NEGATIVE
FORGE_KINDS = ("holder", "hukm", "condition", "excerpt")
# D-314: اختلاف مفتاح القيمة لا يثبت تنافي المعنى؛ النوع معطل بلا بديل تخميني.
# ⛔ نسخةُ التزوير: تُكتب في ترويسة الورقة، وورقةٌ زُوّرت بنسخةٍ أخرى **لا تُستأنف** بل تُسحب غيرُها
# اختلاف النسخة لا يعيد تصنيف أحكام التاريخ؛ المحو أو تعديل الرأس ليس انتقالاً. 1 = حذفُ القيد وحكمٌ بلا قطبيّة (faraid.v1)،
# 2 = قلبُ القيد وحكمٌ معاكسُ القطبيّة (D-128).
FORGERY = 4
# 4 = D-314: تعطيل value وعزل هوية الحالات الجديدة، بلا إعادة اعتماد معايرة قديمة.
# 3 = D-134: مزوّرةُ القائل علَمٌ غائبٌ عن نصّ الصفحتين، ومزوّرةُ الحكم جوابٌ مقابلٌ في سؤالٍ ثنائيٍّ فقط، لا يطابق
#     قولاً حيّاً آخر في المسألة بالقائل أو المذهب، ولا تُزوَّر دعوى قائلٍ له روايتان/وجهان/قولان.

# ─────────── السؤالُ الثنائيّ وجوابُه (D-134) ───────────
# ⛔ سؤالُ قيمةٍ («كيف تقسم الفريضة الخرقاء؟» · «ما مقدار فرض الأم؟») لا جوابَ له بنعم أو لا، فحكمٌ ثنائيٌّ «مزوَّر»
# عليه لا يناقض شيئاً في الصفحة (مرّت مزوّرتان كذلك في faraid.v2: cbf5bd31 · ec92ef44).
_AR = r"\u0621-\u064a"
_HAL = re.compile(rf"(?<![{_AR}])[وف]?هل(?![{_AR}])")
_VALUE_WORDS = re.compile(rf"(?<![{_AR}])[وف]?(?:كيف|كم|مقدار|ماذا|بماذا|لمن|متي|اين|اي|ايهما|ايهم)(?![{_AR}])|ما الذي")
# «أم» بعدها بديلٌ («… أم يرثون معه؟») سؤالُ اختيارٍ لا ثنائيّ — كقاعدة `curate reframe`؛ و«أم لا» وحدها ثنائيّة.
# ⚠️ و«أم» الوالدةُ في السؤال تُحسب بديلاً أيضاً: خطأٌ في جهة التخطّي، أرخصُ من مزوّرةٍ على سؤال قيمة.
_OR_ALT = re.compile(rf"(?<![{_AR}])ام\s+(?!لا(?![{_AR}]))[{_AR}]")


def binary_question(question: str) -> bool:
    """هل السؤالُ ثنائيٌّ (جوابُه نعم أو لا)؟ فيه «هل»، وليس فيه أداةُ قيمة («كيف/كم/مقدار/ما الذي…») ولا «أم» بديلة."""
    n = normalize(question or "")
    return bool(_HAL.search(n)) and not _VALUE_WORDS.search(n) and not _OR_ALT.search(n)


# رموزٌ جوابُها عن السؤال الثنائيّ بيّنٌ بلا نظرٍ في فعل السؤال. وما سواها (مانع · حرام · واجب · سبب · شرط · مندوب …)
# يتعلّق بفعل السؤال («هل يحجب» ⇐ مانع = نعم؛ «هل يرث» ⇐ مانع = لا)، فلا يُقال فيه «نعم/لا» ولا يُزوَّر.
ANSWER: dict[str, bool] = {"THABIT": True, "JAIZ": True, "SAHIH": True,
                           "MUNTAFI": False, "LA_YAJUZ": False, "BATIL": False, "FASID": False}
_ANSWER_FLIP = {"THABIT": "MUNTAFI", "MUNTAFI": "THABIT", "JAIZ": "LA_YAJUZ", "LA_YAJUZ": "JAIZ",
                "SAHIH": "BATIL", "BATIL": "SAHIH", "FASID": "SAHIH"}
# قائلٌ له في المسألة أكثرُ من جواب: قلبُ حكمه قد يوافق روايتَه الأخرى في الصفحة نفسها (‏faraid.v2: «ففيه
# روايتان (احداهما) لا يتوارثان» ⇐ «رواية عن أحمد: ثابت» مرّت · claim:2c2e3f0aced92b27).
_MULTI_VIEW = re.compile(r"روايت(?:ان|ين)|روايات|وجه(?:ان|ين)|قول(?:ان|ين|يه)|اختلفت الروايه|اختلف قوله|روايه عن|عنه روايه")


# وفي حقل القائل وحده: «أحمد (في رواية)» · «الشافعي في القديم/الجديد» ⇐ قائلٌ له قولٌ آخر
_HOLDER_VIEW = re.compile(r"(?<![\u0621-\u064a])(?:روايه|القديم|الجديد)(?![\u0621-\u064a])")


def say_value(row: dict, ar: dict) -> str:
    """لفظُ قيمة الجواب (P-012): «نصيب أربعة» — أو "" لبندٍ بلا قيمة."""
    v = row.get("value")
    if not isinstance(v, dict):
        return ""
    return str(ar.get("val", {}).get((v.get("var"), v.get("value")), v.get("value")))


def say_ruling(row: dict, ar: dict) -> str:
    """سطرُ الحكم في الدعوى: في السؤال الثنائيّ **جوابٌ عنه**، وفي غيره «الحكم: …» (D-134).
    ⛔ وفي سؤال القيمة (P-012) الجوابُ هو القيمة: «أن الحكم: واجب، وجوابُه: نصيب أربعة» — والرمزُ وحده لا يقول شيئاً،
    فقد قُبلت «شريك: واجب» بصرياً ولم تُعرض قيمتُها (b194). والبندُ بلا قيمةٍ لا يتغيّر سطرُه حرفاً."""
    code = hukm_of(row.get("statement", ""))
    word = say_hukm(code, ar) if code else "—"
    if (val := say_value(row, ar)):
        return f"أن الحكم: {word}، وجوابُه عن السؤال: «{val}»"
    if not binary_question(row.get("question", "")):
        return f"أن الحكم: {word}"
    if code in ANSWER:
        return f"أنّ جوابَ السؤال: {'نعم' if ANSWER[code] else 'لا'} ({word})"
    return f"أنّ جوابَ السؤال: {word}"


_NAME_STOP = {"بن", "ابن", "ابو", "ابي", "ام", "بنت", "الله"}
_VIEW_STOP = {"روايه", "قول", "عنه", "وجه", "القديم", "الجديد", "اصحاب", "اصحابه", "بعض", "سائر", "الفقهاء",
              "العلماء", "اجماع", "الاجماع", "جمهور", "الجمهور", "عامه", "اكثر", "اهل", "المشهور"}


def _bare(w: str) -> str:
    """الكلمةُ بلا سابقةٍ شائعةٍ ولا «ال» — للمطابقة بين علَمٍ في الدعوى وعلَمٍ في نصّ الصفحة."""
    for p in ("وال", "فال", "بال", "كال", "لل", "ال", "و", "ف", "ب", "ل"):
        if w.startswith(p) and len(w) - len(p) >= 3:
            w = w[len(p):]
            break
    return w[2:] if w.startswith("ال") and len(w) >= 5 else w


def _name_tokens(name: str, stop: set[str] = _NAME_STOP) -> set[str]:
    return {_bare(w) for w in re.findall(r"[\u0621-\u064a]+", normalize(name or ""))
            if len(w) >= 3 and w not in stop and w not in _VIEW_STOP}


def name_in_text(tokens, text: str) -> bool:
    """هل يرد لفظٌ من ألفاظ العلَم كلمةً في النصّ المطبَّع (بعد نزع السوابق)؟"""
    words = {_bare(w) for w in re.findall(r"[\u0621-\u064a]+", text or "")}
    return any(_bare(normalize(t)) in words for t in tokens)


def _hukm_collides(row: dict, new: str, pool: list[dict]) -> bool:
    """هل الحكمُ المزوَّر هو حكمُ **قولٍ حيٍّ آخر** في المسألة بالقائل نفسه أو المذهب نفسه؟ (D-134)

    والمطابقةُ بالجواب لا بالرمز: في السؤال الثنائيّ «جائز» و«ثابت» كلاهما «نعم»."""
    from .i18n import COMPATIBLE
    mine = _name_tokens(row.get("holder") or "")
    madh = row.get("madhhab") or ""
    for p in pool:
        if p.get("masala") != row.get("masala") or p.get("qawl") == row.get("qawl"):
            continue
        h = hukm_of(p.get("statement", ""))
        same = h == new or (h, new) in COMPATIBLE or (new, h) in COMPATIBLE \
            or (h in ANSWER and new in ANSWER and ANSWER[h] == ANSWER[new])
        if not same:
            continue
        if mine & _name_tokens(p.get("holder") or "") or (madh not in ("", "other") and p.get("madhhab") == madh):
            return True
    return False


# ─────────────────────────────── العيّنة والتزوير ───────────────────────────────

def sample_size(population: int, asked: int = 0) -> int:
    """≥ 100 أو 10٪ أيّهما أكبر — و`--n` يرفع ولا يخفض (وإلا صار خفضَ عتبةٍ بابٍ خلفيّ)."""
    need = max(MIN_SAMPLE, math.ceil(population * SAMPLE_FRACTION))
    return min(population, max(need, asked))


def _forge_ctx(base: Path | None = None) -> dict:
    """ما يحتاجه التزويرُ من المدوّنة: أنواعُ المتغيّرات وقيمُها، والقيمُ المستعملة فعلاً في القيود،
    وأحكامُ أقوال كلّ مسألة، والمعجمُ العربيّ (لاختبار ذكر القيد في نصّ السؤال)."""
    from .claims import load
    c = load(base or ROOT / "claims")
    vars_ = {v["id"]: {"type": v.get("type"), "values": list(v.get("values") or [])} for v in c.of("Variable")}
    seen: dict[str, list] = {}
    hukms: dict[str, list[str]] = {}

    def walk(node):
        if not isinstance(node, dict):
            return
        for op in ("all", "any"):
            for k in node.get(op) or []:
                walk(k)
        walk(node.get("not"))
        if {"var", "op", "value"} <= set(node):
            vals = seen.setdefault(node["var"], [])
            if node["value"] not in vals:
                vals.append(node["value"])

    for q in c.of("Qawl"):
        ruling = q.get("ruling") or {}
        walk(ruling.get("conditions"))
        if ruling.get("hukm"):
            hukms.setdefault(q.get("masala_id", ""), []).append(ruling["hukm"])
    return {"vars": vars_, "seen": seen, "masala_hukms": hukms, "ar": _arabic(c)}


def _pool_ctx(pool: list[dict]) -> dict:
    """سياقُ التزوير من المجتمع وحده (بلا المدوّنة): القيمُ المستعملة في قيوده، وأحكامُ كلّ مسألة."""
    seen: dict[str, list] = {}
    for r in pool:
        for lf, _ in _leaves_of(r.get("conditions")):
            vals = seen.setdefault(lf["var"], [])
            if lf["value"] not in vals:
                vals.append(lf["value"])
    return {"vars": {}, "seen": seen, "masala_hukms": {}, "ar": {}}


# كلماتٌ عامّة في أسماء المتغيّرات لا تدلّ وحدها على أن السؤالَ ذكر القيد
_STOP = {"وجود", "عدم", "عدد", "حال", "حاله", "هل", "كان", "كون", "نوع", "صفه", "مع", "في", "من", "علي", "عن",
         "الي", "او", "ام", "ان", "اذا", "لا", "ما", "له", "لها", "ذلك", "هذا", "هذه", "التي", "الذي"}


def _words(text) -> set[str]:
    return {w for w in re.findall(r"[\u0621-\u064a]+", normalize(str(text or ""))) if len(w) >= 3 and w not in _STOP}


_PREFIX = ("وبال", "وال", "فال", "بال", "كال", "لل", "ال", "و", "ف", "ب", "ل")
_SUFFIX = ("هما", "تهم", "هم", "هن", "ها", "ته", "ات", "ان", "ين", "ون", "ه", "ا", "ي", "ت")


def _stems(w: str) -> set[str]:
    """جذوعٌ تقريبيّةٌ للمقارنة وحدها: الكلمةُ، وبلا سابقةٍ شائعة، وبلا لاحقةٍ شائعة، وبلاهما — ما بقي حرفان
    («الحائز/حائزاً» ⇐ «حايز» · «الأم/وأم» ⇐ «ام» · «الردة/ردته» ⇐ «رد» · و«فرض» تبقى «فرض» أيضاً)."""
    heads = {w} | {w[len(p):] for p in _PREFIX if w.startswith(p) and len(w) - len(p) >= 2}
    return heads | {h[:-len(x)] for h in heads for x in _SUFFIX if h.endswith(x) and len(h) - len(x) >= 2}


def _shares_word(a: set[str], b: set[str]) -> bool:
    """كلمةٌ مشتركةٌ بعد التجذيع — أو صدرٌ مشتركٌ طويل (‏«اختلاف/اختلفت» · «استهل/الاستهلال»).

    ⛔ والخطأُ هنا مقصودٌ في جهة التخطّي: قيدٌ يُظنّ مذكوراً فيُترك أرخصُ من مزوّرةٍ يفضحها السؤال.
    """
    sa, sb = set().union(*map(_stems, a)), set().union(*map(_stems, b))
    if sa & sb:
        return True
    # هيكلُ الحروف بلا حروف المدّ: «اتحاد/اتحدت» · «الفروض/فرض» · «أصحاب/صاحب» · «الخارج/خرج»
    ka, kb = ({k for k in (re.sub("[اوي]", "", x) for x in st) if len(k) >= 3} for st in (sa, sb))
    if ka & kb:
        return True
    for x in sa:
        for y in sb:
            n = len(os.path.commonprefix([x, y]))
            if n >= 4 and n >= 0.6 * min(len(x), len(y)):   # يُقاس على الجذوع كلّها
                return True
    return False


def _in_question(leaf: dict, question: str, ar: dict) -> bool:
    """هل **نصُّ السؤال** يذكر هذا القيد (باسم متغيّره أو بقيمته)؟

    ⛔ قيدٌ في السؤال نفسه لا يُزوَّر: الدعوى المقلوبةُ فيه تناقض السؤالَ لا الصورة، فتُكشف بلا قراءة
    الصفحة — فلا تمتحن المدقّقَ فيما نخافه، ولا يُدرى أيناقض الصفحةَ أم السؤال (D-128).
    """
    q = _words(question)
    if not q:
        return False
    name = ar.get("var", {}).get(leaf["var"], "")
    vals = leaf["value"] if isinstance(leaf["value"], list) else [leaf["value"]]
    said = _words(name)
    for v in vals:
        if isinstance(v, str):
            said |= _words(ar.get("val", {}).get((leaf["var"], v), ""))
    return _shares_word(q, said)


def _leaves_of(node, under_any: bool = False, out: list | None = None) -> list[tuple[dict, bool]]:
    """أوراقُ تعبير الشرط `{"var","op","value"}` بمواضعها — مع علامة «تحت أو» (قلبُها أضعفُ تناقضاً)."""
    out = [] if out is None else out
    if not isinstance(node, dict):
        return out
    for op in ("all", "any"):
        kids = node.get(op)
        if isinstance(kids, list):
            for k in kids:
                _leaves_of(k, under_any or (op == "any" and len(kids) > 1), out)
    if isinstance(node.get("not"), dict):
        _leaves_of(node["not"], under_any, out)
    if {"var", "op", "value"} <= set(node):
        out.append((node, under_any))
    return out


_NEG_OP = {"gt": "le", "le": "gt", "lt": "ge", "ge": "lt"}


# ⛔⛔ استثناءٌ يدويٌّ صريح (D-128): قيودٌ ذكرها السؤالُ **بمعناها لا بلفظها**، فلا تلتقطها مطابقةُ
# الكلمات في `_in_question`، وقلبُها يناقض السؤالَ نفسَه لا الصورة — فتُكشف المزوّرةُ بلا قراءة الصفحة.
# (مسألةٌ، متغيّر) ⇐ السبب. ولا يُضاف هنا إلا ما قُرئ بعينه في المدوّنة.
NO_FLIP: dict[tuple[str, str], str] = {
    ("masala:faraid.b18.umariyatan_mother_share", "var:faraid.b18.has_children_or_siblings"):
        "السؤال «انحصر الورثة في أحد الزوجين مع الأبوين فقط» ينفي الولدَ والإخوةَ بلفظ «فقط»",
    ("masala:faraid.b134.mubaddad_inheritance", "var:faraid.b134.freedom_degree"):
        "السؤال «هل يرث العبد المبعض» يعيّن الحريةَ الجزئية بلفظ «المبعض»",
}

# ⛔ قيمُ enum الجامعة: قيمةٌ تشمل غيرَها (‏«اثنان مطلقاً» ⊃ «رجلان» و«رجل وامرأتان»). القلبُ إليها أو منها
# **تضييقٌ أو توسيعٌ لا نقيض**: التضييقُ «قيدٌ زائد» أضعفُ تناقضاً، والتوسيعُ هو حذفُ القيد بعينه (عطبُ
# faraid.v1). فلا يُختار بديلٌ بينه وبين الأصل شمول، وإن لم تبقَ قيمةٌ متنافيةٌ مع الأصل تُخطّي البند.
# {متغيّر: {القيمة الجامعة: القيم التي تشملها}} — وقيمةٌ في مفتاحها `any` جامعةٌ لأخواتها وإن لم تُسجَّل هنا.
ENUM_SUBSUMES: dict[str, dict[str, set[str]]] = {
    "var:faraid.b198.acknowledgers_composition": {"two_any_gender": {"two_men", "man_and_two_women"}},
}


def _nested(var: str, a, b, values: list) -> bool:
    """هل بين القيمتين شمولٌ (إحداهما أعمُّ من الأخرى) لا تنافٍ؟"""
    table = dict(ENUM_SUBSUMES.get(var, {}))
    for v in values:
        if isinstance(v, str) and re.search(r"(^|_)any(_|$)", v) and v not in table:
            table[v] = {x for x in values if x != v}
    return b in table.get(a, ()) or a in table.get(b, ())


def _flip_leaf(leaf: dict, meta: dict, seen: list, rnd: random.Random) -> dict | None:
    """نقيضُ القيد (لا حذفُه): bool ⇐ نقيضُه، enum ⇐ قيمةٌ أخرى من قيم المتغيّر، عددٌ ⇐ قيمةٌ أخرى
    مذكورةٌ للمتغيّر. وما لا نقيضَ له بيقينٍ ⇐ None (فيُجرَّب غيرُه)."""
    val, op, typ = leaf["value"], leaf["op"], (meta or {}).get("type")
    if isinstance(val, bool) or typ == "bool":
        if not isinstance(val, bool) or op not in ("eq", "ne"):
            return None
        return {**leaf, "value": not val}
    if op in _NEG_OP:                      # مقارنةُ عدد: نقيضُها المتمِّمُ بعينه (‏> ⇐ ≤)
        return {**leaf, "op": _NEG_OP[op]}
    if op == "ne":                         # «ليس كذا» ⇐ «كذا» — النقيضُ نفسُه
        return {**leaf, "op": "eq"}
    if op != "eq":
        return None
    pool = list((meta or {}).get("values") or []) if typ == "enum" else []
    if typ != "enum":
        pool = [v for v in seen if not isinstance(v, bool) and isinstance(v, type(val))]
    alt = [v for v in pool if v != val and not _nested(leaf["var"], val, v, pool)]
    if not alt:        # لا قيمةَ متنافيةً مع الأصل ⇐ لا نقيضَ بيقين
        return None
    return {**leaf, "value": rnd.choice(alt)}


def _opposite_hukm(cur: str, prefer: list[str], rnd: random.Random) -> str | None:
    """رمزٌ من القطبيّة المعاكسة ليس في `COMPATIBLE` مع الأصل — ومن أحكام المسألة نفسها إن أمكن
    (ليكون جواباً معقولاً للسؤال لا رمزاً غريباً عنه يفضح نفسَه)."""
    from .i18n import COMPATIBLE
    if cur in POSITIVE:
        other = NEGATIVE
    elif cur in NEGATIVE:
        other = POSITIVE
    else:
        return None
    ok = [h for h in other if (cur, h) not in COMPATIBLE and (h, cur) not in COMPATIBLE]
    near = [h for h in dict.fromkeys(prefer) if h in ok]
    if near:
        return rnd.choice(near)
    # بلا نظيرٍ في المسألة: النقيضُ المعتاد لكلّ رمز (جوابُ السؤال نفسِه بالنفي أو الإثبات)
    usual = {"THABIT": "MUNTAFI", "MUNTAFI": "THABIT", "JAIZ": "LA_YAJUZ", "LA_YAJUZ": "JAIZ",
             "WAJIB": "LA_YAJUZ", "HARAM": "JAIZ", "SAHIH": "BATIL", "BATIL": "SAHIH", "FASID": "SAHIH",
             "MANI": "SABAB", "SABAB": "MANI", "SHART": "MUNTAFI", "MUBAH": "HARAM", "MANDUB": "MAKRUH",
             "MAKRUH": "MANDUB"}.get(cur)
    return usual if usual in ok else (rnd.choice(ok) if ok else None)


def _opposite_answer(cur: str, prefer: list[str], rnd: random.Random, ok=lambda h: True) -> str | None:
    """الجوابُ المقابلُ عن السؤال الثنائيّ (نعم ⇐ لا وبالعكس)، ليس في `COMPATIBLE` مع الأصل ويجتاز `ok`:
    من أحكام المسألة نفسها إن أمكن، ثم النقيضُ المعتاد، ثم أيُّ رمزٍ مقابلٍ باقٍ — وإلا None (D-134)."""
    from .i18n import COMPATIBLE
    if cur not in ANSWER:
        return None
    cands = [h for h, yes in ANSWER.items() if yes != ANSWER[cur]
             and (cur, h) not in COMPATIBLE and (h, cur) not in COMPATIBLE and ok(h)]
    near = [h for h in dict.fromkeys(prefer) if h in cands]
    if near:
        return rnd.choice(near)
    usual = _ANSWER_FLIP.get(cur)
    return usual if usual in cands else (rnd.choice(cands) if cands else None)


def forge(row: dict, kind: str, rnd: random.Random, pool: list[dict], ctx: dict | None = None) -> bool:
    """يزوّر بنداً في موضعه. يعيد False إن لم يحتمل البندُ هذا النوع (فيُجرَّب غيرُه).

    ⛔ والتزويرُ يمسّ **الدعوى** لا المقتطفَ المحفوظ (INV-01) إلا في نوع `excerpt` وحده،
    وهو الذي يكشف أخطرَ عطبٍ: مقتطفٌ من صفحةٍ أخرى.
    ⛔⛔ **وكلُّ مزوّرةٍ تناقض أصلَها في المعنى (D-128)** — وإلا كان «مرورُها» عطبَ المسطرة لا المدقّق.
    """
    if kind == "value":
        return False
    ctx = ctx or {}
    if kind == "holder":
        # D-209: التقرير المذهبي لا يختبر وجود اسم الإمام حرفياً؛ قلب الاسم ليس مزوّرة مضمونة.
        if row.get("attribution_basis"):
            return False
        # ⛔⛔ D-134: العلَمُ المزوَّر **غائبٌ عن نصّ الصفحتين** (ورقةُ الموضع والمجاورةُ والورقتان حولها)، وليس قائلاً
        # لقولٍ حيٍّ في المسألة. وبلا نصٍّ معروفٍ للورقة لا يُتحقَّق الغيابُ ⇒ لا تزوير (كما لا حكمَ بلا صورة).
        text = (ctx.get("page_text") or {}).get(row.get("claim", ""))
        if not text:
            return False
        taken = _name_tokens(row.get("holder") or row.get("madhhab") or "")
        for r in pool:
            if r.get("masala") == row.get("masala"):
                taken |= _name_tokens(r.get("holder") or "")
        alt = [h for h, toks in FAKE_HOLDERS.items()
               if not name_in_text(toks, text)
               and not (({_bare(normalize(t)) for t in toks} | _name_tokens(h)) & taken)]
        if not alt:
            return False
        row["holder"] = rnd.choice(alt)
        row["madhhab"] = ""
        return True
    if kind == "hukm":
        cur = row.get("statement") or ""
        have = hukm_of(cur)
        # ⛔⛔ D-134: لا مزوّرةَ حكمٍ على سؤالٍ غيرِ ثنائيّ، ولا على رمزٍ جوابُه متعلّقٌ بفعل السؤال، ولا على قائلٍ
        # له في الموضع روايتان أو وجهان أو قولان (قلبُه قد يكون روايتَه الأخرى).
        if have not in ANSWER or not binary_question(row.get("question", "")):
            return False
        if _MULTI_VIEW.search(normalize(f"{row.get('holder') or ''} {row.get('excerpt') or ''}")) \
                or _HOLDER_VIEW.search(normalize(row.get("holder") or "")):
            return False
        prefer = list(ctx.get("masala_hukms", {}).get(row.get("masala", ""), []))
        prefer += [hukm_of(r.get("statement", "")) for r in pool if r.get("masala") == row.get("masala")]
        new = _opposite_answer(have, prefer, rnd, lambda h: not _hukm_collides(row, h, pool))
        if new is None:
            return False
        head, sep, _ = cur.rpartition(":")
        row["statement"] = f"{head}{sep} {new}" if sep else new
        return True
    if kind == "condition":
        # ⛔⛔ **قلبٌ لا حذف (D-128).** كان يُحذف القيدُ (‏`conditions=None` أو يُسقط فرع)، والقيدُ كثيراً
        # ما يُذكر في نصّ السؤال نفسه، فتبقى الدعوى بلا قيدٍ **صادقةً على الصورة** — مرّت ثمانٍ من ثمانٍ
        # في faraid.v1، ولم يكن فيها ما يُكشف. فصار يُقلب قيدٌ واحد إلى نقيضه، ولا يُمسّ قيدٌ ذكره السؤال.
        # (والشرطُ في المدوّنة `Expr` لا قائمة — D-066.)
        if not isinstance(row.get("conditions"), dict):
            return False
        conds = copy.deepcopy(row["conditions"])   # الشجرةُ قد تكون مشتركةً مع المدوّنة: لا تُمسّ هناك
        ar = ctx.get("ar") or {}
        # ⛔ وفرعٌ من «أو» لا يُقلب: «أ أو ب» ⇐ «ليس أ أو ب» لا تناقض الأصلَ بيقين
        firm = [lf for lf, weak in _leaves_of(conds)
                if not weak and (row.get("masala", ""), lf["var"]) not in NO_FLIP
                and not _in_question(lf, row.get("question", ""), ar)]
        if not firm:
            return False
        for leaf in rnd.sample(firm, len(firm)):
            flipped = _flip_leaf(leaf, ctx.get("vars", {}).get(leaf["var"]),
                                 ctx.get("seen", {}).get(leaf["var"], []), rnd)
            if flipped is None:
                continue
            leaf.clear()
            leaf.update(flipped)                 # في موضعه من النسخة
            row["conditions"] = conds
            return True
        return False
    if kind == "excerpt":
        others = [r for r in pool if r.get("excerpt") and r.get("excerpt") != row.get("excerpt")
                  and r.get("page") != row.get("page")]
        if not others:
            return False
        row["excerpt"] = rnd.choice(others)["excerpt"]
        row.pop("excerpt2", None)   # شطرُ زوج الحدّ الثاني يتبع الأوّل: المقتطفُ كلُّه من غير هذه الصفحة
        row.pop("page2", None)
        return True
    raise ValueError(kind)


def sample(pack: str, n: int = 0, seed: int = 1, base: Path | None = None,
           out_dir: Path | None = None, pool: list[dict] | None = None,
           leaves_index: dict | None = None, ctx: dict | None = None) -> Path:
    out = out_dir or AUDITS
    path = out / f"{pack}.v{seed}.jsonl"
    if path.exists() or path.is_symlink() or audit.pool_path(path).exists() or audit.pool_path(path).is_symlink():
        raise SystemExit("✗ ورقة أو ملف مجتمع قائم: لا كتابة فوق الأثر؛ اختر بذرة جديدة")
    given = pool
    pool = pool if pool is not None else audit.items(pack, base=base)
    if not pool:
        raise SystemExit(f"لا دعاوى صالحة في claims/{pack}")
    take = sample_size(len(pool), n)
    rnd = random.Random(seed)
    picked = [dict(r) for r in rnd.sample(pool, take)]
    picked.sort(key=lambda r: r["claim"])

    # ⛔⛔ **الورقةُ تُعيَّن قبل التزوير.** تعيينُها يستدلّ بالمقتطف (‏`leaf_for`)، و**تزويرُ
    # المقتطف يهدم هذا الدليلَ بعينه**: فتخرج `None` فلا صورة، فلا حكم — و**تُحسب المزوّرةُ
    # مارّةً وهي لم تُعرض قطّ**. وربعُ المزوّرات من نوع `excerpt`، فكانت الورقةُ لا تجتاز أبداً
    # في المصادر ذاتِ المجلَّدات. فتُحفظ الورقةُ في البند وهو بعدُ صحيح، ويقرؤها `run`.
    leaves = leaves_index if leaves_index is not None else _leaves()
    known = {src: _known(bp) for src, (_, bp) in leaves.items()}
    body = {src: _author_texts(bp) for src, (_, bp) in leaves.items()}
    supp = supp_index(leaves)
    for row in picked:
        archive, by_page = leaves.get(row.get("source", ""), ("", {}))
        segs = by_page.get(row.get("page")) or []
        row["_leaf"], dups = leaf_pick(segs, row.get("excerpt", ""))
        if dups:
            row["_leaf_dups"] = dups    # ⛔ D-156: أولى نسخٍ مكرَّرةٍ في المسح — يُعلَم بها
        # ⛔ والمجاورةُ كذلك قبل التزوير، بالمقتطف والقائل **الصحيحين**: فعرضُ صورتين لا يتعلّق
        #    بكون البند مزوَّراً، ولا تُعرف المزوّرةُ بعدد صورها (D-128).
        row["_leaf2"] = pair_leaf(row, by_page) if row.get("excerpt2") else \
            neighbor_leaf(segs, row["_leaf"], row.get("excerpt", ""), row.get("holder") or "",
                          known.get(row.get("source", "")), body.get(row.get("source", "")),
                          supp.get(row.get("source", "")))
        row["_archive"] = archive

    if ctx is None:
        # المدوّنةُ الحقيقية حين تُسحب العيّنةُ منها؛ ومجتمعٌ مُمرَّرٌ (اختبار) يُستدلّ بقيوده هو
        ctx = _forge_ctx(base) if given is None else _pool_ctx(pool)
    # ⛔ نصُّ المخزن لأوراق كلّ بند (الموضع والمجاورة والورقتان حولها) لتختار مزوّرةُ القائل علَماً غائباً عنها (D-134).
    #    نسخةٌ لا تعديل: سياقٌ مُمرَّرٌ لا يُمسّ.
    texts = {src: _leaf_texts(bp) for src, (_, bp) in leaves.items()}
    page_text = {}
    for row in picked:
        lt, lf = texts.get(row.get("source", ""), {}), row.get("_leaf")
        if lf is not None and not is_supp(lf) and lt.get(lf):
            page_text[row["claim"]] = " ".join(lt.get(x, "") for x in {lf, lf - 1, lf + 1, row.get("_leaf2")}
                                               if x is not None)
    ctx = {**ctx, "page_text": page_text}
    want = math.ceil(take * FORGE_RATIO)
    # ⛔ النوعُ يُختار أوّلاً ثم بندٌ يحتمله (D-128): كان البندُ يُختار أوّلاً وما لم يحتمل نوعَه انتقل إلى
    # التالي، فلمّا صار القيدُ لا يُزوَّر إن ذكره السؤال (أكثرُ القيود) غلبت مزوّراتُ المقتطف وكاد نوعُ
    # القيد يغيب — وهو بعينه النوعُ الذي سقطت به faraid.v1. والتوزيعُ المتوازن معايرةٌ لكلّ نوعٍ على حدة.
    order = rnd.sample(range(take), take)
    used: set[int] = set()
    planted = 0
    for j in range(min(want, take)):
        for off in range(len(FORGE_KINDS)):
            kind = FORGE_KINDS[(j + off) % len(FORGE_KINDS)]
            # `forge` لا يمسّ البندَ إن لم يحتمل النوع، فتُجرَّب البنودُ بالترتيب الحتميّ حتى يحتمله أحدُها
            # ⛔ D-155: ولا يُزوَّر بندٌ مجاورتُه مكمِّلة — نصُّها ليس في المخزن، فلا يُضمن غيابُ العلَم المزوَّر عنها (D-134)
            # ⛔ D-158: ولا بندٌ صورتُه مكمِّلة (لا تُعرف المكمِّلةُ من التزوير، ولا ورقتاه حولها في ترتيب المسح)
            idx = next((i for i in order if i not in used and not is_supp(picked[i].get("_leaf2"))
                        and not is_supp(picked[i].get("_leaf"))
                        and forge(picked[i], kind, rnd, pool, ctx)), None)
            if idx is not None:
                used.add(idx)
                picked[idx]["_forge"] = kind      # ⛔ عمياء: `run` لا يُرسل هذا الحقل إلى النموذج
                planted += 1
                break
    if planted < want:
        # مسطرةٌ بلا معايرةٍ كافية لا تُصدَّق — وتصغيرُ النسبة ليحلو الحكمُ هو الخفضُ بعينه
        raise SystemExit(f"✗ لم يُدسّ إلا {planted} من {want} مزوّرة — لا تُعايَر الورقة، ووقفُها أسلم")

    out = out_dir or AUDITS
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{pack}.v{seed}.jsonl"
    head = {"_audit": pack, "kind": "visual", "seed": seed, "n": take, "population": len(pool),
            "threshold": THRESHOLD, "forged": planted, "auditor": AUDITOR, "tool": TOOL,
            "forgery": FORGERY,
            "same_family_as_arbiter": same_family(base),   # إفصاحٌ لا يُحذف (D-123)
            "created": time.strftime("%Y-%m-%d"),
            "howto": "شغّل run ثم report — ولا تُحرّر الورقة بيدك ولا تقرأ حقل _forge قبل الحكم"}
    # ⛔ مجموعةُ المجتمع بعينها لا عددُه وحده (D-140): بها يحكم `pack.audit_gate` بالاحتواء
    audit.write_pool(path, head, (r["claim"] for r in pool))
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in [head] + picked),
                    encoding="utf-8")
    print(f"✓ ورقة تدقيق بصريّ: {path} — {take} من {len(pool)} دعوى، فيها {planted} مزوّرة ({planted/take:.0%})")
    return path


# ─────────────────────────────── تشغيل المدقّق ───────────────────────────────

def _leaves() -> dict[str, tuple[str, dict[int, list[dict]]]]:
    """{معرّف المصدر: (عنصرُ الأرشيف، {الصفحة المطبوعة: مقاطعُها في المخزن})}.

    ⛔⛔ **ولماذا قائمةٌ لا ورقةٌ واحدة؟ لأن الصفحةَ المطبوعة لا تعيّن الورقةَ في طبعةٍ ذاتِ
    مجلَّدات.** «بداية المجتهد» ثلاثةُ مجلَّداتٍ في مسحٍ واحد، فالصفحةُ 286 موجودةٌ في **ثلاث**
    أوراق (‏291 · 705 · 1105)، و**390 صفحةً من 401 كذلك**. وكانت هذه الدالّةُ تأخذ أوّلَ ورقةٍ
    (‏`setdefault`) فتُرسل إلى المدقّق **صورةَ صفحةٍ من كتاب الحجّ** ثم يُسأل عن دعوى مواريث!
    ⭐ **وهذا العطبُ كشفه المدقّقُ نفسُه في أوّل شوطٍ حقيقيّ** («الصفحة تتحدث عن أحكام الحجّ
    والإحصار، بينما الدعوى تتعلّق بالمواريث») — فردَّ دعاوى صحيحةً بسبب خطئنا نحن لا خطئها.
    """
    from .trust import load_store
    cfg = json.loads((Path(__file__).resolve().parents[1] / "books.json").read_text(encoding="utf-8"))
    out: dict[str, tuple[str, dict[int, list[dict]]]] = {}
    for b in cfg.get("books", []):
        by_page: dict[int, list[dict]] = {}
        for seg in load_store(b["source_id"]):
            if seg.get("leaf") is not None:
                by_page.setdefault(seg["page"], []).append(seg)
        out[b["source_id"]] = (b["archive"], by_page)
    out.update(_supp_books())
    return out


def _slugs() -> dict[str, str]:
    """{عنصر الأرشيف: اسمُ مخزنه} من `books.json` — اسمُ مجلّد الأوراق مقروءٌ لا بصمة."""
    cfg = json.loads((Path(__file__).resolve().parents[1] / "books.json").read_text(encoding="utf-8"))
    return {b["archive"]: b.get("store") or b["source_id"].split(":", 1)[-1] for b in cfg.get("books", [])}


def leaf_path(archive: str, leaf: int, base: Path | None = None, slugs: dict | None = None) -> Path:
    """`qa/audits/leaves/<slug>/<leaf>.jpg` — والـslug اسمُ المخزن، أو بصمةٌ لأرشيفٍ غيرِ مسجَّل."""
    slug = (slugs if slugs is not None else _slugs()).get(archive)
    if not slug:
        slug = "x" + hashlib.sha1(archive.encode("utf-8")).hexdigest()[:12]
    slug = re.sub(r"[^a-z0-9_-]", "_", slug.lower())
    return (base or LEAVES) / slug / f"{int(leaf)}.jpg"


# ⚖️ حجمُ الأوراق: 144 ورقةً متميّزة لدعاوى faraid النشطة (124 للمغني بخادم الصور scale=2 و20
# لبداية المجتهد بعرض 1000). الخامُ قد يبلغ ~50–70 م.ب، فيُعاد ضغطُه **إن وُجد ImageMagick**
# على المشغّل (طولٌ أقصى 1800 نقطة وجودة 72 — يبقى الحرفُ المطبوع مقروءاً) فينزل إلى ~20–30 م.ب.
# ⛔ ولا اعتمادَ جديدٌ في بايثون (M0: المكتبةُ القياسية وحدها): الأداةُ خارجيّةٌ اختياريّة.
SHRINK_EDGE = 1800
SHRINK_QUALITY = 72


def shrink(data: bytes) -> bytes:
    """يعيد ضغطَ الصورة إن وُجد ImageMagick وكان الناتجُ أصغر؛ وإلا فالخامُ كما هو."""
    tool = shutil.which("magick") or shutil.which("convert")
    if not tool:
        return data
    try:
        out = subprocess.run([tool, "-", "-resize", f"{SHRINK_EDGE}x{SHRINK_EDGE}>", "-strip",
                              "-quality", str(SHRINK_QUALITY), "jpg:-"],
                             input=data, capture_output=True, timeout=60, check=True).stdout
    except (OSError, subprocess.SubprocessError):
        return data
    return out if out and len(out) < len(data) else data


def _store_leaf(path: Path, data: bytes) -> bytes:
    data = shrink(data)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".part")
    tmp.write_bytes(data)
    tmp.replace(path)   # ذرّيٌّ: ورقةٌ نصفُ مكتوبةٍ لا تُقرأ صورةً
    return data


def fetch_leaf(archive: str, leaf: int, network: bool | None = None, base: Path | None = None) -> bytes:
    """صورةُ الورقة من المجلّد المحلّي أوّلاً، ثم من الأرشيف (وتُحفظ فيُقرأ الشيءُ نفسُه بعدها).

    ⛔ ومع المزوّد الملفّيّ **لا شبكة** افتراضاً: معرّفُ الحالة يتضمّن بصمةَ الصورة، فصورةٌ
    تُجلب اليوم خاماً وتُقرأ غداً مضغوطةً حالتان لا حالة. وغيابُ الورقة يُرفع `FileNotFoundError`
    فيسجّله `run` بلا صورة (‏`no_image`) ولا يُحتسب صواباً بحال.
    """
    path = leaf_path(archive, leaf, base)
    if path.exists():
        return path.read_bytes()
    if network is None:
        network = not os.environ.get("FIQHLAB_FILE_PROVIDER") and not os.environ.get("FIQHLAB_LEAVES_ONLY")
    if not network:
        raise FileNotFoundError(f"الورقةُ غيرُ مجلوبة: {path} — شغّل `critical` أو fetch-leaves")
    from .ocr_gemini import page_image
    return _store_leaf(path, page_image(archive, leaf))


def leaves_needed(pack: str, pool: list[dict] | None = None, leaves: dict | None = None,
                  base: Path | None = None) -> list[dict]:
    """الأوراقُ التي تحتاجها **كلُّ الدعاوى النشطة** في الباب (والعيّنةُ بعضُها، فتكفيها)."""
    pool = pool if pool is not None else audit.items(pack)
    leaves = leaves if leaves is not None else _leaves()
    slugs = _slugs()
    known = {src: _known(bp) for src, (_, bp) in leaves.items()}
    body = {src: _author_texts(bp) for src, (_, bp) in leaves.items()}
    supp = supp_index(leaves)
    seen: dict[tuple[str, int], dict] = {}
    for r in pool:
        archive, by_page = leaves.get(r.get("source", ""), ("", {}))
        segs = by_page.get(r.get("page")) or []
        leaf = leaf_for(segs, r.get("excerpt", ""))
        if not archive or leaf is None:
            continue
        # والمجاورةُ عند حدّ الصفحة (D-128) تُجلب مع ورقة الموضع، فالمزوّدُ الملفّيّ لا يبلغ الشبكة
        nb = neighbor_leaf(segs, leaf, r.get("excerpt", ""), r.get("holder") or "", known.get(r.get("source", "")),
                           body.get(r.get("source", "")), supp.get(r.get("source", "")))
        # وزوجُ الحدّ (‏`page2`/`excerpt2`): ورقةُ شطره الثاني تُعرض مع الموضع، فتُجلب معه
        lf2 = (leaf_for(by_page.get(r.get("page2")) or [], r.get("excerpt2", ""))
               if r.get("page2") is not None and r.get("excerpt2") else None)
        for lf, own in ((leaf, 1), (nb, 0), (lf2, 1)):
            if lf is None or is_supp(lf):   # المكمِّلةُ مودَعةٌ في المستودع ببصمتها، لا تُجلب من أرشيف المصدر
                continue
            key = (archive, lf)
            if key not in seen:
                path = leaf_path(archive, lf, base, slugs)
                seen[key] = {"archive": archive, "leaf": lf, "path": path, "have": path.exists(),
                             "claims": 0, "neighbor_of": 0}
            seen[key]["claims" if own else "neighbor_of"] += 1
    return sorted(seen.values(), key=lambda x: (str(x["path"].parent), x["leaf"]))


def held_pool(pack: str, base: Path | None = None) -> list[dict]:
    """دعاوى المسائل **المحجوبة** في الباب (‏`value_question:held` · `camp_lost:held`) ببنود `leaves_needed`.

    المحجوبةُ خارجَ مجتمع التدقيق (D-139)، فلا يجلب `fetch-leaves` أوراقَها؛ وفكُّ حجبها (‏`curate release`)
    ينتظر التعدادَ البصريّ، والتعدادُ ينتظر الورقة — فهذا البابُ وحده يكسر الدور: يحدّد أوراقَها **للجلب فقط**،
    ولا يُدخلها مجتمعاً ولا ورقةَ تدقيقٍ ولا حزمة.
    """
    from .camps import CAMP_HELD
    from .claims import load
    from .curate import HELD
    root = base or ROOT / "claims"
    ents: dict = {}
    types: dict = {}
    for d in (root / "common", root / pack):
        if d.exists():
            c = load(d)
            for k, e in c.entities.items():
                ents.setdefault(k, e)
                types.setdefault(k, c.types.get(k))
    out = []
    for k in sorted(ents):
        q = ents[k]
        if types.get(k) != "Claim" or q.get("status") not in ("active", "disputed"):
            continue
        qawl = ents.get(q.get("subject_ref", ""), {})
        mas = ents.get(qawl.get("masala_id", ""), {})
        tags = mas.get("tags") or []
        if mas.get("bab_id") != f"bab:{pack}" or mas.get("status") == "retired" \
                or not (HELD in tags or CAMP_HELD in tags):
            continue
        loci = [ents[i] for i in q.get("locus_ids", []) if i in ents]
        loc = loci[0] if loci else {}
        row = {"claim": q["id"], "holder": qawl.get("holder", ""), "source": loc.get("source_id", ""),
               "page": loc.get("page"), "excerpt": loc.get("excerpt", "")}
        if len(loci) == 2:
            row |= {"page2": loci[1].get("page"), "excerpt2": loci[1].get("excerpt", "")}
        out.append(row)
    return out


def named_leaves(spec: str, base: Path | None = None, registry: Path | None = None) -> list[dict]:
    """أوراقٌ **بعينها** ببنود `leaves_needed` من مواصفةٍ مثل «al-kharshi:224,225 tabyin-al-haqaiq-j1:30» (D-293).

    للجلب وحده: ما لا تراه الدعاوى الحيّةُ ولا المحجوبة — كأوراق قولٍ تقاعد لغياب صورته، فلا يعود حتى تُجلب.
    والمجلّدُ اسمُ مجلّد الأوراق نفسُه (‏`qa/audits/leaves/<مجلّد>`): من `books.json` (أو معرّفُ المصدر أو عنصرُ
    الأرشيف)، أو مجلّدُ شاهدٍ في سجلّ الدلائل. والمجموعاتُ تُفصل بمسافةٍ أو «;»، والأوراقُ بفاصلةٍ أو مدًى «224-225».
    ⛔ مجلّدٌ مجهولٌ أو ورقةٌ غيرُ عدديّة ⇒ `ValueError` قبل أيّ جلب: صورةٌ في غير مجلّدها أسوأُ من لا صورة.
    """
    from .dalail_store import books as dalail_books
    cfg = json.loads((Path(__file__).resolve().parents[1] / "books.json").read_text(encoding="utf-8"))
    slugs = _slugs()
    where: dict[str, str] = {}
    for b in cfg.get("books", []):
        slug = slugs[b["archive"]]   # آخرُ كتابٍ للعنصر يسمّي مجلّدَه (انظر `_slugs`)
        for k in (slug, b["source_id"], b["archive"]):
            where.setdefault(k, b["archive"])
    witness: dict[str, str] = {}
    for b in dalail_books(registry):
        w = b.get("witness") or {}
        if w.get("archive") and w.get("dir"):
            witness.setdefault(w["dir"], w["archive"])
    out: dict[tuple[str, Path], dict] = {}
    for group in re.split(r"[\s;]+", spec.strip()):
        if not group:
            continue
        name, sep, nums = group.rpartition(":")
        if not sep or not name or not nums:
            raise ValueError(f"مواصفةٌ معيبة «{group}» — الصيغة: <مجلّد>:<ورقة>,<ورقة>")
        lfs: list[int] = []
        for n in nums.split(","):
            lo, dash, hi = n.partition("-")
            if not lo.isdigit() or (dash and not hi.isdigit()):
                raise ValueError(f"ورقةٌ غيرُ عدديّة «{n}» في «{group}»")
            lfs += list(range(int(lo), int(hi) + 1)) if dash else [int(lo)]
        if name in where:
            archive = where[name]
            paths = [(lf, leaf_path(archive, lf, base, slugs)) for lf in lfs]
        elif name in witness:
            archive = witness[name]
            paths = [(lf, (base or LEAVES) / name / f"{lf}.jpg") for lf in lfs]
        else:
            raise ValueError(f"مجلّدٌ مجهول «{name}» — لا كتابَ له في books.json ولا شاهدَ في سجلّ الدلائل")
        for lf, path in paths:
            out.setdefault((archive, path), {"archive": archive, "leaf": lf, "path": path, "have": path.exists(),
                                             "claims": 0, "neighbor_of": 0})
    return list(out.values())


def fetch_leaves(pack: str, workers: int = WORKERS, timeout: int = 60, deadline: float = 600,
                 need: list[dict] | None = None, fetch=None) -> dict:
    """يجلب الناقصَ من الأوراق بأربعة خيوطٍ ومهلةٍ لكلّ طلبٍ ومهلةٍ كلّية، ويتخطّى الموجود."""
    need = need if need is not None else leaves_needed(pack)
    todo = [x for x in need if not x["path"].exists()]
    if fetch is None:
        from .ocr_gemini import page_image

        def fetch(a, lf):
            return page_image(a, lf, timeout=timeout, attempts=3)
    started = time.monotonic()
    stats = {"needed": len(need), "had": len(need) - len(todo), "fetched": 0, "failed": 0, "late": 0}

    def work(x):
        if deadline and time.monotonic() - started > deadline:
            return x, None, "late"
        try:
            _store_leaf(x["path"], fetch(x["archive"], x["leaf"]))
            return x, True, ""
        except Exception as e:  # noqa: BLE001 — عطبُ ورقةٍ يبقى في ورقته
            return x, False, f"{type(e).__name__}: {e}"

    with ThreadPoolExecutor(max_workers=workers) as ex:
        for fut in as_completed([ex.submit(work, x) for x in todo]):
            x, ok, why = fut.result()
            if ok:
                stats["fetched"] += 1
            elif why == "late":
                stats["late"] += 1
            else:
                stats["failed"] += 1
                print(f"  ✗ الورقة {x['leaf']} ({x['path'].parent.name}): {why}", flush=True)
    size = sum(x["path"].stat().st_size for x in need if x["path"].exists())
    stats["mb"] = round(size / 1e6, 1)
    print(f"✓ أوراق التدقيق: {stats}", flush=True)
    return stats


# ⛔ D-156: نسختا الصفحة الواحدة في مسحٍ مكرَّر (المغني ج7: الورقتان 126/128 = ص124، و127/129 = ص125) نصّاهما في
# المخزن متطابقان إلا فروقَ الـOCR (نسبةُ التشابه 0.98)، ونصّا صفحتين مختلفتين بالرقم نفسه من مجلَّدين لا يتقاربان
# (‏≈0.3). فما بلغ هذا الحدَّ نسختان من صفحةٍ واحدة، وما دونه التباسٌ لا يُحسم.
DUP_SCAN_RATIO = 0.9


def _dup_scans(segments: list[dict], hits: set[int]) -> bool:
    """هل أوراقُ `hits` كلُّها نسخٌ مكرَّرةٌ في المسح من صفحةٍ واحدة (نصُّ كلٍّ منها في الصفحة كنصّ أولاها)؟"""
    text = {lf: normalize(" ".join(s.get("text", "") for s in segments if s.get("leaf") == lf)) for lf in hits}
    first, *rest = sorted(hits)
    return all(difflib.SequenceMatcher(None, text[first], text[lf], autojunk=False).ratio() >= DUP_SCAN_RATIO
               for lf in rest)


def leaf_pick(segments: list[dict], excerpt: str) -> tuple[int | None, list[int]]:
    """(ورقةُ المقتطف، ونسخُها المكرَّرةُ الأخرى في المسح التي لم تُختر) — انظر `leaf_for`."""
    if not segments:
        return None, []
    leaves = {s["leaf"] for s in segments}
    if len(leaves) == 1:
        return leaves.pop(), []
    want = normalize(excerpt or "")
    if not want:
        return None, []
    hits = {s["leaf"] for s in segments if want in normalize(s.get("text", ""))}
    if len(hits) == 1:
        return hits.pop(), []
    if len(hits) > 1 and _dup_scans(segments, hits):
        first, *rest = sorted(hits)
        return first, rest
    return None, []


def leaf_for(segments: list[dict], excerpt: str) -> int | None:
    """ورقةُ الصفحة التي **فيها هذا المقتطف بعينه** — وهو الفيصلُ حين تتكرّر الصفحةُ بالمجلَّدات.

    ⛔ وإن لم يُعيَّن بيقين (لا مقطعَ يحوي المقتطف، أو حواه أكثرُ من ورقة) ⇒ **None**: فبندٌ
    لا نعرف ورقتَه لا يُعرض على المدقّق أصلاً — وصورةٌ خاطئةٌ أسوأُ من لا صورة، لأنها تُنتج
    حكماً واثقاً على غير محلّه.
    ⛔ D-156: إلا أن تكون الأوراقُ التي حوته **نسخاً مكرَّرةً في المسح من الصفحة نفسها** (نصوصُها في الصفحة متطابقةٌ
    إلا فروقَ الـOCR، ‏`DUP_SCAN_RATIO`) ⇒ **أولاها في المسح** حتمياً: الصورتان صورةُ صفحةٍ واحدة فلا خطأ في اختيار
    إحداهما. ويُعلَم بالنسخ الأخرى في الصفّ (‏`_leaf_dups`، من `leaf_pick`).
    """
    return leaf_pick(segments, excerpt)[0]


# ⛔ حدُّ الصفحة (D-128): موضعٌ يبدأ في أوّل هذا القدر من نصّ ورقته أو ينتهي في آخره قد يعبر الحدّ —
# القائلُ في آخر السابقة («وقال مالك وأبو حنيفة» ثم تتمّ الجملةُ في التالية، كما في b58 · D-127)، أو تمامُ
# الكلام في التالية. فيُحكم «unclear» على دعوى صحيحةٍ لأن نصفَها في ورقةٍ لم تُعرض. ~250 حرفاً ≈ سطران.
NEIGHBOR_EDGE = 250
_HOLDER_STOP = {"روايه", "قول", "عنه", "شذت", "العلماء", "اجماع", "وجه", "القديم", "الجديد"}
# ⛔ D-153: سطرُ الرأس (عنوانُ الصفحة الجاري) الذي فصله المخزنُ مقطعاً مستقلاً — سطرٌ واحدٌ قصيرٌ في أوّل الورقة —
# ليس من المتن، فلا يُحتسب من حدّ `NEIGHBOR_EDGE` (ورقةُ b122: «أحكام ميراث ابن الملاعنة» وحده مقطعٌ من 24 حرفاً).
# والرأسُ المدمجُ في أوّل سطرٍ من مقطع المتن لا يُميَّز حتمياً من سطر متنٍ قصير، فيبقى محسوباً كما كان.
HEADER_MAX = 90


def _body_text(segments: list[dict], leaf: int, excerpt: str = "") -> str:
    """نصُّ الورقة المطبَّع بلا مقاطع الرأس المستقلّة في أوّلها (D-153)."""
    segs = [s for s in segments if s.get("leaf") == leaf]
    ex = normalize(excerpt or "")
    while len(segs) > 1:
        t = segs[0].get("text", "")
        n = normalize(t)
        if "\n" in t.strip() or len(n) > HEADER_MAX or (ex and ex in n):
            break
        segs = segs[1:]
    return normalize(" ".join(s.get("text", "") for s in segs))


def _occurs(hay: str, needle: str) -> bool:
    """`needle` في `hay` كلماتٍ تامّة (لا «رقم 2» داخل «رقم 20»)."""
    i = hay.find(needle)
    while i >= 0:
        j = i + len(needle)
        if (i == 0 or not hay[i - 1].isalnum()) and (j == len(hay) or not hay[j].isalnum()):
            return True
        i = hay.find(needle, i + 1)
    return False


def neighbor_leaf(segments: list[dict], leaf: int | None, excerpt: str, holder: str = "",
                  known: set | None = None, texts: dict | None = None, supp: dict | None = None) -> int | str | None:
    """الورقةُ المجاورة التي تُعرض مع ورقة الموضع، أو None.

    السابقةُ إن بدأ المقتطفُ في أوّل الورقة أو لم يُذكر القائلُ فيها أصلاً (فالنسبةُ قبل الحدّ)،
    والتاليةُ إن انتهى في آخرها. و`known` أوراقُ المخزن: مجاورةٌ ليست فيه لا تُطلب (حدُّ الباب أو لوحة).
    و`texts` ‏({ورقة: نصُّها المطبَّع} للمصدر كلّه، ‏`_leaf_texts`): إن وُجد المقتطفُ في ورقةٍ أخرى فالمسحُ مكرَّرٌ
    حول الموضع، و«الورقةُ السابقة/التالية» في ترتيب المسح ليست الصفحةَ السابقة/التالية يقيناً ⇐ **لا مجاورة**
    والحكمُ على الورقة وحدها (D-153 · b122: المسحُ 125=ص121 · 126=ص124 · 127=ص125 · 128=ص124 · 129=ص125،
    وص122–123 ليستا فيه، فكانت تُعرض ص121 على أنها ما قبل الموضع).
    و`supp` ‏({"prev"|"next": {ورقة: معرّف المكمِّلة}} للمصدر، ‏`supp_index`): إن سُجّلت للورقة في الجهة المطلوبة صفحةٌ
    مكمِّلةٌ (D-155) فهي المجاورةُ الحقيقيّة الغائبةُ من المسح ⇐ يُرجَع معرّفُها (‏`supp:…`) مقدَّماً على ترتيب المسح وعلى
    حكم التكرار، لأنّ السجلَّ يُثبت بالصورة ما لا يكشفه ترتيبُ المسح.
    """
    if leaf is None or not segments:
        return None
    text = _body_text(segments, leaf, excerpt)
    ex = normalize(excerpt or "")
    at = text.find(ex) if ex else -1
    if at < 0:
        return None
    who = _words(holder) - _HOLDER_STOP
    absent = bool(who) and not any(w in text for w in who)
    if at < NEIGHBOR_EDGE or absent:
        way = "prev"
    elif at + len(ex) > len(text) - NEIGHBOR_EDGE:
        way = "next"
    else:
        return None
    if is_supp(leaf):   # صورةُ الموضع ورقةٌ مكمِّلة (D-158): مجاورتُها من السجلّ وحده
        return supp_neighbor(leaf, way)
    cand = leaf - 1 if way == "prev" else leaf + 1
    if (key := ((supp or {}).get(way) or {}).get(leaf)):
        return key
    if texts and any(_occurs(t, ex) for lf, t in texts.items() if lf != leaf):
        return None
    return cand if known is None or cand in known else None


def pair_leaf(row: dict, by_page: dict) -> int | None:
    """ورقةُ شطر زوج الحدّ الثاني (P-012): ورقةُ مقتطفه الثاني في صفحته — صورةٌ ثانيةٌ لازمة لا مجاورةٌ تقديريّة."""
    return leaf_for(by_page.get(row.get("page2")) or [], row.get("excerpt2", ""))


def _leaf_texts(by_page: dict) -> dict[int, str]:
    """{الورقة: نصُّها المطبَّع في المخزن} — لفحص غياب العلَم المزوَّر عن الصفحة (D-134)."""
    parts: dict[int, list[str]] = {}
    for segs in by_page.values():
        for s in segs:
            if s.get("leaf") is not None:
                parts.setdefault(s["leaf"], []).append(s.get("text", ""))
    return {lf: normalize(" ".join(t)) for lf, t in parts.items()}


def _author_texts(by_page: dict) -> dict[int, str]:
    """{الورقة: نصُّ **متن المؤلف** فيها مطبَّعاً} — لكشف تكرار المسح حول الموضع (D-153).

    ⛔ متنُ المؤلف وحده: «الشرح الكبير» في أسفل صفحات المغني ينقل عباراتِه حرفاً في ورقةٍ أخرى، فعدُّه
    كان يجعل كلَّ عبارةٍ نقلها الشارحُ «مسحاً مكرَّراً» وليس كذلك (أربعُ دعاوى في الفرائض).
    """
    parts: dict[int, list[str]] = {}
    for segs in by_page.values():
        for s in segs:
            if s.get("leaf") is not None and s.get("origin", "author") == "author":
                parts.setdefault(s["leaf"], []).append(s.get("text", ""))
    return {lf: normalize(" ".join(t)) for lf, t in parts.items()}


def _known(by_page: dict) -> set:
    return {s["leaf"] for segs in by_page.values() for s in segs if s.get("leaf") is not None}


def _arabic(c=None) -> dict[str, dict]:
    """معجمٌ عربيٌّ من المدوّنة: رموزُ الأحكام، وأسماءُ المتغيّرات، ونصوصُ قيمها.

    ⛔⛔ **علّةٌ كشفها المدقّقُ نفسُه في أوّل شوطٍ حقيقيّ**: كان يُعرض عليه نصُّ الدعوى خاماً،
    فيرى «MUNTAFI» و`{"var": …, "op": "eq", "value": …}` ثم يحكم بالردّ بحقّ:
    «الدعوى تحتوي على مصطلحات غير موجودة في النص إطلاقاً (مثل: WAJIB، var، op، value)».
    وهي **INV-11 بعينها** في موضعٍ جديد: رمزٌ لاتينيٌّ يُعرض على قارئ. فصار يُعرض بالعربية.
    """
    from .claims import load
    # مدوّنةٌ مُمرَّرة تُقرأ كما هي (أداةُ التعاضد تعمل على مجلّدٍ غير الافتراضيّ في الاختبار)
    c = load(ROOT / "claims") if c is None else c
    hukm = {t["id"].rsplit(".", 1)[1].upper(): t["ar"] for t in c.of("Term")
            if t["id"].startswith("term:hukm.")}
    text_ar = {t["key"]: t["body"] for t in c.of("Text") if t.get("lang") == "ar"}
    var_ar, val_ar = {}, {}
    for v in c.of("Variable"):
        var_ar[v["id"]] = text_ar.get(v.get("name_key", ""), v["id"].rsplit(".", 1)[-1])
        for key in v.get("values", []):
            # مفتاحُ نصّ القيمة هو `<name_key>.value.<key>` كما يشترطه حارسُ INV-11 في `pack.py`
            val_ar[(v["id"], key)] = text_ar.get(f"{v.get('name_key', '')}.value.{key}", key)
    return {"hukm": hukm, "var": var_ar, "val": val_ar}


def say_hukm(statement: str, ar: dict) -> str:
    """رمزُ الحكم في نصّ الدعوى يُبدَّل بلفظه العربيّ (INV-11)."""
    out = statement or ""
    for code, word in sorted(ar.get("hukm", {}).items(), key=lambda kv: -len(kv[0])):
        out = out.replace(code, word)
    return out


def hukm_of(statement: str) -> str:
    """رمزُ الحكم وحده من نصّ الدعوى («مالك: MUNTAFI» ⇐ «MUNTAFI»).

    ⛔ نصُّ الدعوى يبدأ باسم القائل، والقائلُ يُعرض في سطره. فعرضُ النصّ كاملاً في سطر الحكم كان
    يجعل **تزويرَ القائل أعمى بالاسم لا بالمضمون**: «إلى الأوزاعي أن الحكم: مالك: منتفٍ» —
    مزوّرةٌ تكشفها المقارنةُ النصّية فلا تمتحن قراءةَ الصورة، فتُعايَر المسطرةُ بأسهل مما تُقاس به.
    """
    return (statement or "").rsplit(":", 1)[-1].strip()


def say_expr(node, ar: dict) -> str:
    """تعبيرُ الشرط ⇐ عبارةٌ عربية. وما لا يُفهم يُقال «قيدٌ غيرُ مقروء» ولا يُعرض خاماً."""
    if not isinstance(node, dict):
        return ""
    # ⛔ `{"const": true}` هو «بلا قيد» في المخطط (93 قولاً في الفرائض)، وكان يُعرض «قيدٌ غيرُ
    #    مقروء» فيتوقّف الحَكَمُ بسببه (D-114 ج). والنصّ الفارغ عند كلّ المستعملين يعني «بلا قيد».
    if node.get("const") is True and len(node) == 1:
        return ""
    for op, word in (("all", " و"), ("any", " أو")):
        if isinstance(node.get(op), list):
            parts = [say_expr(k, ar) for k in node[op]]
            return word.join(p for p in parts if p)
    if isinstance(node.get("not"), dict):
        return "ليس (" + say_expr(node["not"], ar) + ")"
    if {"var", "op", "value"} <= set(node):
        name = ar.get("var", {}).get(node["var"], str(node["var"]).rsplit(".", 1)[-1])
        val = node["value"]
        if isinstance(val, list):   # `in` بقائمة قيم: كان ينهار (unhashable) فلا تُعرض الدعوى أبداً (D-141)
            vals = "، ".join(str(ar.get("val", {}).get((node["var"], v), v)) for v in val)
            return f"{name} أحدُ: {vals}" if node["op"] == "in" else f"{name} {node['op']} ({vals})"
        val = ar.get("val", {}).get((node["var"], val), val)
        rel = {"eq": "=", "ne": "≠", "gt": ">", "lt": "<", "ge": "≥", "le": "≤"}.get(node["op"], node["op"])
        if isinstance(val, bool):
            return f"{name}: {'نعم' if val else 'لا'}"
        return f"{name} {rel} {val}"
    return "قيدٌ غيرُ مقروء"


def _titles() -> dict[str, str]:
    out = {}
    p = ROOT / "claims" / "common" / "sources.jsonl"
    if p.exists():
        for ln in p.read_text(encoding="utf-8").splitlines():
            if ln.strip() and (s := json.loads(ln)).get("entity") == "Source":
                out[s["id"]] = s.get("title", "")
    return out


def _neighbor_note(row: dict) -> str:
    """سطرُ الصورة الثانية في التعليمة — فارغٌ حين لا مجاورة."""
    lf, lf2 = row.get("_leaf"), row.get("_leaf2")
    if lf is None or lf2 is None:
        return ""
    if is_supp(lf):
        # ⛔ D-158: صورةُ الموضع مكمِّلة — الجهةُ من السجلّ (مكمِّلةٌ بصفحةٍ أصغر، أو ورقةُ مسحٍ هي تاليتُها)
        reg = supplements()
        e = reg.get(lf) or {}
        prev = (reg.get(lf2) or {}).get("page", 0) < e.get("page", 0) if is_supp(lf2) else lf2 in (e.get("next_of") or [])
    elif is_supp(lf2):
        # ⛔ D-155: جهةُ المكمِّلة من سجلّها؛ والسطرُ نفسُه حرفاً كمجاورة المسح — فلا يُعرف البندُ بها (ولا تُزوَّر بنودُها)
        e = supplements().get(lf2) or {}
        prev = lf in (e.get("prev_of") or [])
    else:
        prev = lf2 < lf
    where = "السابقةُ لها" if prev else "التاليةُ لها"
    return ("\n⚠️ ومعها **صورةٌ ثانية** هي الورقةُ " + where + " (الصورةُ الأولى هي الصفحةُ المذكورة): "
            "الموضعُ عند حدّ الصفحة، فقد يكون القائلُ أو أوّلُ الجملة أو تمامُها في الثانية. "
            "اقرأ الكلامَ متّصلاً عبر الحدّ، والدعوى منسوبةٌ إلى الصفحة الأولى وما اتّصل بها.")


def attribution_prompt(prompt: str, row: dict) -> str:
    """سياق v14 المستمد من السجل؛ غيابه يحفظ التعليمة التاريخية حرفاً."""
    from .extract import MADHHAB_AR
    basis = row.get("attribution_basis")
    if basis is None:
        return prompt
    if (not isinstance(basis, dict) or basis.get("version") != 1
            or basis.get("rule") != "D-209:a2" or basis.get("kind") != "madhhab_report"
            or basis.get("claim_kind") not in {"corroboration", "author_report"}
            or basis.get("madhhab") not in MADHHAB_AR or basis.get("madhhab") == "other"
            or not isinstance(basis.get("sources"), list) or not basis["sources"]):
        raise ValueError("سياق نسبة غير معروف؛ لا يُستنتج من بيانات الصف")
    context = json.dumps(basis, ensure_ascii=False, sort_keys=True)
    prompt = prompt.replace("الدعوى: ينسب الكتابُ في هذه الصفحة إلى", "دعوى التقرير المذهبي المراد فحصها، لا حكم مسبق بصحتها، على قول")
    prompt = prompt.replace("وأن النسبةَ إلى هذا القائل بعينه،", "وأن المتن يقرر هذا الحكم للمذهب المسجّل وفق سياق النسبة أدناه،")
    prompt = prompt.replace("اقرأ **الصورة** وحدها.", "اقرأ **الصورة** بوصفها دليل النص، مع سياق السجل المحدد أدناه فقط.")
    prompt = prompt.replace("اقرأ **نصَّ الصفحة أدناه** وحده.", "اقرأ **نصَّ الصفحة أدناه** بوصفه دليل النص، مع سياق السجل المحدد أدناه فقط.")
    note = ("\n\nسياق المصدر الموثق (D-209 أ2)، وليس نتيجة تدقيق: " + context
            + "\nأساس هذه الدعوى تقرير كتاب في مذهبه أو تعاضد مذهبي، لا اقتباس تصريح باسم الإمام. "
              "تحقق من المتن نفسه: هل العبارة تقرير للمذهب أم حكاية قول مخالف أو حاشية أو ضمير محتمل؟ "
              "بيانات السجل لا تثبت وحدها الحكم أو القيد أو وجود المقتطف، ولا تحول الشك إلى صحيح. "
              "لا تنسب كلام الحاشية إلى المتن، ولا تستكمل اسماً أو شرطاً بمعرفة خارجية. "
              "إذا تعذر الجزم بالتقرير أو بالحكم والشرط فاختر unclear؛ وإذا خالفها الدليل فاختر wrong. "
              "لا يلزم أن تكون الدعوى صحيحة لمجرد أهلية مصدرها.\n")
    return prompt + note


def prompt_for(row: dict, title: str, ar: dict, two: bool) -> str:
    """نصُّ التعليمة التي يراها المدقّقُ لهذا البند — **الدالّةُ الوحيدة** التي تبنيها.

    يستعملها `_ask` في كلّ ورقة، و`census` ليحسب معرّفَ الحالة الحتميّ (‏`file_provider.case_id`)
    بلا سؤال: فالحالةُ نفسُها نصّاً وصورةً معرّفُها واحدٌ أينما بُنيت. و`two`: تُعرض معها المجاورة.
    """
    conds = say_expr(row.get("conditions"), ar)
    excerpt = row.get("excerpt", "—")
    if row.get("excerpt2"):
        # زوجُ الحدّ (P-012): الجملةُ شطرُها في آخر الصفحة وتمامُها في أوّل التالية — يُعرضان معاً كما هما
        excerpt += f"» ثم في أوّل الصفحة {row.get('page2', '؟')}: «{row['excerpt2']}"
    prompt = PROMPT.format(title=title, page=row.get("page", "؟"), question=row.get("question", "—"),
                         neighbor=_neighbor_note(row) if two else "",
                         who=row.get("holder") or row.get("madhhab") or "—",
                         ruling=say_ruling(row, ar),
                         conditions=("، بقيد: " + conds) if conds else "",
                         excerpt=excerpt)
    return attribution_prompt(prompt, row)


def _ask(client: Client, row: dict, title: str, image, ar: dict) -> tuple[str, str, str]:
    """`image` صورةٌ واحدة، أو قائمةٌ [الصفحة، المجاورة] حين يكون الموضعُ عند الحدّ (D-128)."""
    got, model = client.ask(prompt_for(row, title, ar, isinstance(image, list)),
                            tag=f"audit-visual:{row['claim']}", image=image,
                            case_namespace=f"audit-visual:forgery:{FORGERY}")
    v = (got or {}).get("verdict")
    return (v if v in VERDICTS else "unclear"), (got or {}).get("why", ""), model


def run(sheet: Path, limit: int = 0, client: Client | None = None, fetch=None,
        leaves: dict | None = None, titles: dict | None = None, ar: dict | None = None) -> dict:
    """يحكم في كلّ بندٍ بلا حكم، ويكتب بعد كلّ بندٍ (فنفادُ الحصّة لا يضيّع ما مضى)."""
    head, rows = read_sheet(sheet)
    _require_current(head, rows)
    if fetch is None:
        fetch = fetch_leaf   # المحلّيُّ أوّلاً (‏`qa/audits/leaves/`)، ثم الأرشيف إن أُذن بالشبكة
    leaves = leaves if leaves is not None else _leaves()
    titles = titles if titles is not None else _titles()
    ar = ar if ar is not None else _arabic()
    if client is None:
        try:
            client = _auditor_client(head=head)
        except Exhausted as e:
            # ⛔ بلا مفاتيحَ لا يُحكم — والورقةُ مسحوبةٌ محفوظةٌ تُستأنف متى توفّرت.
            # ولا يُرفع الاستثناءُ فيُسقط خطَّ الإنتاج: خطوةٌ لا تعمل لا تُوقف خطواتٍ تعمل.
            print(f"✗ لا تدقيقَ اليوم: {e}", flush=True)
            return {"correct": 0, "wrong": 0, "unclear": 0, "no_image": 0, "pending": 0,
                    "left": sum(1 for r in rows if r.get("verdict") not in VERDICTS)}
    stats = {"correct": 0, "wrong": 0, "unclear": 0, "no_image": 0, "pending": 0, "left": 0}
    pending: list[tuple[dict, str, int]] = []
    for row in rows:
        if row.get("verdict") in VERDICTS:
            continue
        if limit and len(pending) >= limit:
            continue
        # الورقةُ عُيّنت في `sample` بالمقتطف **الصحيح** قبل أي تزوير؛ وتُعاد هنا للأوراق القديمة
        archive = row.get("_archive") or leaves.get(row.get("source", ""), ("", {}))[0]
        leaf = row.get("_leaf")
        # ⛔ و`excerpt` وحدَه هو الذي يهدم دليلَ التعيين؛ وتزويرُ القائلِ أو الحكمِ أو القيد
        #    لا يمسّ المقتطف، فورقتُه تُعيَّن به. وكان الشرطُ يشمل المزوّرات كلَّها، فتبقى
        #    كلُّ مزوّرةٍ في ورقةٍ قديمةٍ بلا حكمٍ أبداً ⇒ ورقةٌ لا تجتاز بحال.
        if leaf is None and row.get("_forge") != "excerpt":
            by_page = leaves.get(row.get("source", ""), ("", {}))[1]
            leaf = leaf_for(by_page.get(row.get("page")) or [], row.get("excerpt", ""))
        if not archive or leaf is None:
            # ⛔ لا صورةَ مُعيَّنةً بيقين ⇒ لا حكم. ولا يُحتسب صواباً بحال: الشكُّ على الدعوى لا لها.
            row["verdict"], row["by"] = None, ""
            row["note"] = "لم تتعيّن ورقةُ هذه الصفحة بيقين (طبعةٌ ذاتُ مجلَّدات) — لا يُحكم فيها"
            stats["no_image"] += 1
            continue
        pending.append((row, archive, leaf))   # والمجاورةُ من `_leaf2` المعيَّنة في `sample` وحدها (عمياء)

    # ⏱️ الفتحُ والسؤالُ على خيوطٍ متوازية: الشوطُ الأوّل أنجز **22 بنداً في 25 دقيقة** فبلغ
    # سقفَ المشغّل وانقطع (‏68ث للبند، أكثرُها انتظارُ تنزيلِ صورةِ ورقةٍ من الأرشيف). والانتظارُ
    # لا معالجةَ فيه، فالتوازي يضاعفه بلا كلفة. ⛔ والكتابةُ تبقى في الخيط الرئيس بعد كلّ بند،
    # فانقطاعُ الشوط عند السقف لا يضيّع ما حُكم فيه.
    def work(item):
        row, archive, leaf = item
        image = _fetch_neighbor(fetch, archive, leaf)
        if row.get("_leaf2") is not None and leaf == row.get("_leaf"):
            # ⛔ مجاورةٌ غائبة ⇒ لا حكم (يُلتقط عطباً في بنده فيُعدّ `no_image`): لا تُعرض ورقةٌ واحدة
            #    على موضعٍ يعبر الحدّ فيُحكم «unclear» على دعوى صحيحة، أو «correct» بنصفها.
            image = [image, _fetch_neighbor(fetch, archive, row["_leaf2"])]
        return row, _ask(client, row, titles.get(row.get("source", ""), ""), image, ar)

    if pending:
        with ThreadPoolExecutor(max_workers=WORKERS) as pool:
            futures = {pool.submit(work, it): it[0] for it in pending}
            try:
                for fut in as_completed(futures):
                    row = futures[fut]
                    try:
                        row, (v, why, model) = fut.result()
                    except Exhausted:
                        print("✗ نفدت الحصة — ما حُكم فيه مكتوب، ويُستأنف بالأمر نفسه", flush=True)
                        for f in futures:
                            f.cancel()
                        break
                    except Pending:
                        # ⛔ الحالةُ كُتبت للمزوّد الملفّيّ ولم يُحكم فيها: **لا حكمَ ولا صواب**
                        #    ولا «تعذّر» — تبقى بلا `verdict` فيعدّها `report` ناقصةً لا مارّة (D-108)
                        row["verdict"], row["by"] = None, ""
                        row["note"] = "تنتظر حكمَ الملف (المزوّد الملفّيّ)"
                        stats["pending"] += 1
                        continue
                    except Exception as e:
                        # ⛔ **عطبُ بندٍ يبقى في بنده.** كان يُلتقط `OSError` وحدَه، و`page_image`
                        # يرفع `RuntimeError` بعد أربع محاولات — فيخرج الاستثناءُ من الحلقة،
                        # وينتظر المجمَّعُ بقيّةَ الطلبات حتى تتمّ (فتُنفق الحصّةُ كلُّها) ثم
                        # تُرمى أحكامُها. وبندٌ واحدٌ لا يُنزَّل لا يجوز أن يُحرق به شوط.
                        row["note"] = f"تعذّر البند: {type(e).__name__}: {e}"
                        stats["no_image"] += 1
                        continue
                    row["verdict"], row["by"], row["note"] = v, f"machine:{model}", why
                    stats[v] += 1
                    _write(sheet, head, rows)
            finally:
                _write(sheet, head, rows)
    _write(sheet, head, rows)
    stats["left"] = sum(1 for r in rows if r.get("verdict") not in VERDICTS)
    print(f"✓ تدقيقٌ بصريّ: {stats}")
    return stats


def _write(sheet: Path, head: dict, rows: list[dict]) -> None:
    sheet.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in [head] + rows),
                     encoding="utf-8")


# ─────────────────────────────── الحكم على الورقة ───────────────────────────────

def report(sheet: Path, log: bool = True, out_dir: Path | None = None) -> dict:
    head, rows = read_sheet(sheet)
    if log:
        _require_current(head, rows)
    forged = [r for r in rows if r.get("_forge")]
    real = [r for r in rows if not r.get("_forge")]
    # ⛔⛔ **«لم يُعرض» ليس «مرّ».** كان كلُّ مزوّرةٍ بلا حكمٍ تُعدّ مارّةً، فكُتب في السجلّ
    # الدائم أنّ المدقّق كشف 2 من 20 وثمانيةَ عشرَ منها **لم تُعرض على نموذجٍ قطّ** — وهو
    # قياسٌ لم يقع. فالمرورُ لا يكون إلا بحكمٍ صريحٍ غيرِ `wrong`، والباقي **ناقصٌ** لا فاشل.
    judged_forged = [r for r in forged if r.get("verdict") in VERDICTS]
    missed = [r for r in judged_forged if r.get("verdict") != "wrong"]
    judged = [r for r in real if r.get("verdict") in VERDICTS]
    correct = sum(1 for r in judged if r.get("verdict") == "correct")
    accuracy = correct / len(judged) if judged else 0.0
    unjudged = [r["claim"] for r in rows if r.get("verdict") not in VERDICTS]
    excerpt_missed = [r["claim"] for r in missed if r["_forge"] == "excerpt"]

    reasons = []
    if missed:
        # ⛔ الحكمُ الأقسى عمداً: مدقّقٌ صدّق تزويراً واحداً لا تُقبل شهادتُه في البقية
        reasons.append(f"مرّت {len(missed)} مزوّرة: "
                       + "، ".join(f"{r['claim']}({r['_forge']}→{r.get('verdict')})" for r in missed[:5]))
    if excerpt_missed:
        reasons.append(f"صفرُ المقتطفات مُخترَق: {', '.join(excerpt_missed[:5])}")
    if unjudged:
        reasons.append(f"{len(unjudged)} بنداً بلا حكم: {', '.join(unjudged[:5])}{' …' if len(unjudged) > 5 else ''}")
    if len(rows) < MIN_SAMPLE:
        reasons.append(f"العيّنة {len(rows)} دون الحدّ الأدنى {MIN_SAMPLE}")
    if judged and accuracy < THRESHOLD:
        reasons.append(f"الدقّة {accuracy:.2%} دون العتبة {THRESHOLD:.0%}")

    res = {"audit": head["_audit"], "pack": head["_audit"], "kind": "visual", "machine": True,
           "audit_tag": "machine", "auditor": head.get("auditor", AUDITOR),
           "same_family_as_arbiter": head.get("same_family_as_arbiter", False),
           "population": head.get("population"), "seed": head.get("seed"), "sheet": sheet.name,
           "n": len(rows), "forged": len(forged), "forged_shown": len(judged_forged),
           "forged_caught": len(judged_forged) - len(missed),
           "judged": len(judged), "correct": correct,
           "wrong": sum(1 for r in judged if r.get("verdict") == "wrong"),
           "unclear": sum(1 for r in judged if r.get("verdict") == "unclear"),
           "accuracy": round(accuracy, 4), "threshold": THRESHOLD,
           "date": time.strftime("%Y-%m-%d"),
           "failed_claims": [{"claim": r["claim"], "verdict": r.get("verdict"), "note": r.get("note", "")}
                             for r in judged if r.get("verdict") != "correct"]}
    res["pass"] = not reasons
    res["reasons"] = reasons

    print(f"تدقيقٌ بصريّ — {res['audit']} (بذرة {res['seed']}): "
          f"مزوّراتٌ عُرضت {res['forged_shown']}/{res['forged']} وكُشفت {res['forged_caught']} · "
          f"بنودٌ صحيحة محكومة {len(judged)}/{len(real)} · دقّة {accuracy:.2%} (العتبة {THRESHOLD:.0%})")
    for r in res["failed_claims"][:10]:
        print(f"  ✗ {r['claim']}: {r['verdict']} — {r['note']}")
    print("✓ الورقة اجتازت — والوسم «دُقّق آلياً ولم يراجعه بشر»"
          if res["pass"] else "✗ لا يُشحن الباب: " + " · ".join(reasons))
    if log:
        out = out_dir or AUDITS
        out.mkdir(parents=True, exist_ok=True)
        with (out / "log.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(res, ensure_ascii=False) + "\n")
    return res


def _queue_pending(pack: str) -> int:
    """عددُ بنود الطابور التي يحسمها التحكيمُ الآليّ لهذا الباب (فتصير دعاوى نشطة)."""
    try:
        from .review import DISPUTE, QUEUE, _rows
        # بنودُ مسألةٍ محجوبة (`value_question:held` · `camp_lost:held`) لا تدخل الحزمة ولا مجتمعَ التدقيق
        # (‏`audit.items` يسحب من `pack.shippable_claims` منذ D-139)، فحسمُها لا يُبطل الورقة — فلا تؤخّرها
        from .pack import pack_corpus
        c = pack_corpus(pack)
        held = set(c.held) | set(c.camp_held)
        mas = {q["id"]: q.get("masala_id") for q in c.of("Qawl")}
        return sum(1 for r in _rows(QUEUE)
                   if r.get("why") == DISPUTE and r.get("qawl", "").startswith(f"qawl:{pack}.")
                   and r["qawl"] in mas and mas[r["qawl"]] not in held)   # الغائبُ عن مدوّنة الحزمة لا يُشحن
    except Exception:
        return 0


def cycle(pack: str, limit: int = 0, out_dir: Path | None = None, force: bool = False) -> dict:
    """دورةُ التدقيق كاملةً لخطّ الإنتاج اليوميّ: ورقةٌ ← تشغيلٌ ← حكم.

    **ولماذا لا تُسحب ورقةٌ جديدةٌ كلَّ يوم؟** لأن `pack.audit_gate` يقبل الورقةَ ما دامت دعاوى
    الباب اليوم **محتواةً في مجموعتها** (D-140)؛ فما لم تدخل الحزمةَ دعوى جديدة، **تُستأنف الورقةُ
    القائمة** (ونفادُ الحصّة أمسِ يُكمَّل اليوم، والحذفُ لا يُبطلها) — ولو سُحبت ورقةٌ كلَّ يوم لما اكتملت
    واحدةٌ أبداً. وإذا دخلت دعوى ليست في مجموعتها سُحبت ورقةٌ ببذرةٍ جديدة، ⛔ **ولا تُنتقى بذرةٌ بعد رؤية نتيجتها**:
    الترقيمُ متتابعٌ آليّاً، وآخرُ تدقيقٍ هو الحَكَم ولو سبقه ناجح.
    """
    out = out_dir or AUDITS
    if not force and (waiting := _queue_pending(pack)):
        # ⛔⛔ **ترتيبٌ يوفّر حصّةً ومالاً:** التدقيقُ يُسحب من **الدعاوى النشطة**، والتحكيمُ
        # (‏D-048) يُحيل مئتين وثلاثةَ عشرَ بنداً مختلفاً فيها إلى نشطة — **فيكبر المجتمع**،
        # و`pack.audit_gate` يرفض كلَّ دعوى ليست في مجموعة الورقة (D-140)، فتسقط
        # الورقةُ كلُّها ويُعاد سحبُها. ⇒ **كلُّ بندٍ يُدقَّق قبل حسم الطابور حصّةٌ تُنفق مرّتين.**
        # فالتدقيقُ ينتظر التحكيمَ، ولا يُتجاوز هذا إلا بـ`--force` بعلمٍ لا سهواً.
        print(f"→ لا يُبدأ التدقيقُ بعد: في الطابور {waiting} بنداً يحسمها التحكيم (D-048)، "
              "وحسمُها يكبّر المجتمعَ فيُبطل الورقة. شغّل `adjudicate` أوّلاً "
              "(أو `--force` إن كنتَ تريد قياساً لا شحناً).", flush=True)
        return {"pack": pack, "skipped": "الطابورُ لم يُحسم", "waiting": waiting, "pass": False}
    today = {r["claim"] for r in audit.items(pack)}
    population = len(today)
    sheets = sorted(out.glob(f"{pack}.v*.jsonl"))
    sheet, seed, stale = None, 0, []
    for p in sheets:
        head, _ = read_sheet(p)
        seed = max(seed, int(head.get("seed") or 0))
        # ⛔ تُستأنف الورقةُ التي تشهد للحزمة اليوم بالقاعدة نفسها التي يحكم بها الحارس (D-140):
        #    دعاوى اليوم ⊆ مجموعتها. وورقةٌ بلا مجموعةٍ تُقرأ لا تُستأنف
        pool_ids, _why = audit.read_pool(p, head)
        if pool_ids is None or not today <= pool_ids:
            continue
        # ⛔⛔ **الورقةُ تُستأنف بآلتها وحدها (D-128).** كانت بصمةٌ مختلفةٌ تمحو أحكامَ الورقة وتعيدها
        # فوق مزوّراتها — ومزوّراتُ faraid.v1 معطوبةٌ في ذاتها (قيدٌ محذوفٌ صادقٌ على الصورة، وحكمٌ من
        # قطبيّة الأصل)، فالمحوُ لا يصلحها، والورقةُ سجلٌّ دائمٌ لا يُكتب فوقه. فاختلافُ الأداة أو
        # المدقّق أو نسخةِ التزوير ⇐ **ورقةٌ جديدةٌ ببذرةٍ تالية**، والقديمةُ تبقى كما هي.
        if (head.get("tool"), head.get("auditor"), head.get("forgery")) == (TOOL, AUDITOR, FORGERY):
            sheet = p
        else:
            stale.append(p.name)
    if sheet is None:
        if stale:
            print(f"→ ورقةٌ بآلةٍ سابقة لا تُستأنف ({', '.join(stale)}): تُسحب ورقةٌ جديدة "
                  f"بالآلة {TOOL} ونسخة التزوير {FORGERY}، والقديمةُ تبقى سجلاً كما هي", flush=True)
        sheet = sample(pack, seed=seed + 1, out_dir=out)
    else:
        print(f"→ استئنافُ الورقة القائمة {sheet.name} (دعاوى اليوم {population} كلُّها في مجموعتها)")
    run(sheet, limit=limit)
    # ⛔ شوطٌ لم يُحكم فيه بندٌ واحد **ليس تدقيقاً فاشلاً بل تدقيقاً لم يقع**، فلا يُكتب في
    # السجلّ: و«آخرُ تدقيقٍ هو الحَكَم» (‏`pack.audit_gate`) فلا يُلوَّث بصفوفٍ تقيس غيابَ مفتاحٍ
    # لا حالَ المدوّنة. والبوّابةُ تبقى مغلقةً على كل حال ما دام لا تدقيقَ مجتاز.
    _, rows = read_sheet(sheet)
    judged = any(r.get("verdict") in VERDICTS for r in rows)
    return report(sheet, log=judged, out_dir=out)


# ─────────────────────────────── التعدادُ الشامل (D-141) ───────────────────────────────
# ⛔⛔ الحزمةُ الأولى لا تُشحن بعيّنة (رميةُ عملةٍ عند معدّلٍ ~2٪ وعتبةٍ لا تحتمل إلا خطأً): كلُّ دعوى تُشحن
# تحتاج حكماً `correct` من **دفعةٍ موثوقة** — دفعةٍ حكم فيها وكيلٌ واحد، وفيها مزوّرةٌ واحدةٌ على الأقلّ،
# وكشف كلَّ مزوّراتها. والدفعةُ التي مرّت مزوّرتُها **تُطرح أحكامُ حقيقيّها** (تبقى أثراً في `withdrawn`) وتعود
# حالاتُها إلى دفعةٍ جديدةٍ بمزوّرةٍ جديدة ووكيلٍ جديد — فالمدقّقُ الذي لا يكشف التزوير لا يُصدَّق، ولا يُسقط
# التعدادَ كلَّه. ⛔ والأداةُ (v7) والتزويرُ (3) وعتبتُهما كما هي؛ والعيّنةُ (D-140) تبقى طريقاً بديلاً للبوّابة.
CENSUS_BATCH = 5   # = `file_provider.IMAGE_BATCH`: أربعُ حقيقيّاتٍ ومزوّرةٌ واحدة ⇐ 20٪ في كلّ دفعة
CENSUS_REAL = CENSUS_BATCH - 1


def census_case(label: str, cid: str, forgery: int = FORGERY) -> str:
    """معرّفُ حالة التعداد: الحالةُ نفسُها (‏`cid` = نصٌّ + صورة) في دفعةٍ بعينها.

    ⛔ المزوّدُ الملفّيُّ يقبل أوّلَ حكمٍ لكلّ معرّف؛ فلو بقي المعرّفُ معرّفَ الحالة لما أمكن أن يُعاد
    سؤالُها بمدقّقٍ جديدٍ بعد دفعةٍ غيرِ موثوقة. والتعليمةُ والصورةُ اللتان يراهما الوكيلُ لا تتغيّران."""
    return _versioned_case("census", label, cid, forgery)


TEXT_STORE: Path | None = None    # مخزنُ النصوص للوسيط النصّيّ (‏`trust.STORE` إن لم يُعيَّن — الاختباراتُ تعيّنه)
_TEXT_SEGS: dict[tuple, list[dict]] = {}


def text_medium(row: dict) -> tuple[dict, str, str] | None:
    """(صفُّ دلائل، متنُ الصفحة، حاشيتُها) لبندٍ موضعُه في كتابٍ مسجَّلٍ بشروطه (D-274 · ملحق P-018 (ب)) — وإلا None.

    ⛔ الشروطُ (١–٣) في صفّ السجلّ (`dalail_store.conditions`)، والشرطُ (٤) — لفظُ المقتطف في متن الصفحة — في `_text_case`.
    """
    from . import dalail_store
    from .trust import STORE, load_store
    b = dalail_store.medium(row.get("source", ""), row.get("vol"), row.get("page"))
    if b is None:
        return None
    store = TEXT_STORE or STORE
    key = (str(store), b["source_id"])
    if key not in _TEXT_SEGS:
        _TEXT_SEGS[key] = load_store(b["source_id"], store)
    view = dalail_store.page_view(b, row["page"], _TEXT_SEGS[key])
    return (b, *view) if view else None


def _text_case(row: dict, titles: dict, ar: dict) -> tuple[str | None, list[bytes], str] | None:
    """حالةُ الوسيط النصّيّ (لا صورة) — أو None لبندٍ ليس من كتابٍ مسجَّل (فطريقُ الصورة كما كان حرفاً)."""
    tm = text_medium(row)
    if tm is None:
        return None
    b, main, hashiya = tm
    # الشرط (٤): مقتطفُ البند الحقيقيّ في متن صفحته بعد التطبيع — وإلا لا يُعرض (يُصحَّح الموضعُ أو تُطلب الصورة).
    #   والمزوّرةُ تُعرض كما زُوّرت: كشفُ مقتطفها الغريب عملُ المدقّق.
    if not row.get("_forge") and normalize(row.get("excerpt") or "") not in normalize(main):
        return None, [], "الشرط (٤): المقتطفُ ليس في متن صفحة دلائل بعد التطبيع — يُصحَّح الموضعُ أو تُطلب الصورة (D-274)"
    # D-283: زوجُ الحدّ — تمامُ المقتطف في الصفحة التالية، فتُعرض صفحتُه معه (متناً وحاشية) وإلا لم يرَ المدقّقُ إلا شطراً.
    #   والشطرُ الثاني يُشترط فيه ما يُشترط في الأوّل (٤)؛ وبلا زوجٍ يبقى النصُّ حرفاً كما كان (`more` فارغ).
    more = ""
    second = pair_text(row)
    if second is not None:
        main2, hashiya2 = second
        if not row.get("_forge") and normalize(row.get("excerpt2") or "") not in normalize(main2):
            return None, [], ("الشرط (٤): شطرُ زوج الحدّ ليس في متن الصفحة التالية في دلائل بعد التطبيع — "
                              "يُصحَّح الموضعُ (D-283)")
        more = (f"\n===== متنُ الصفحة {row.get('page2')} (التالية: فيها تمامُ المقتطف) =====\n{main2}\n"
                f"===== {(b.get('hashiya') or {}).get('label', 'الحاشية')} (ليست من كلام صاحب المتن) =====\n"
                f"{hashiya2 or '—'}\n=====")
    try:
        conds = say_expr(row.get("conditions"), ar)
        excerpt = row.get("excerpt", "—")
        if row.get("excerpt2"):
            excerpt += f"» ثم في أوّل الصفحة {row.get('page2', '؟')}: «{row['excerpt2']}"
        prompt = PROMPT_TEXT.format(title=titles.get(row.get("source", ""), ""), vol=b["vol"], page=row.get("page", "؟"),
                                    question=row.get("question", "—"),
                                    who=row.get("holder") or row.get("madhhab") or "—", ruling=say_ruling(row, ar),
                                    conditions=("، بقيد: " + conds) if conds else "", excerpt=excerpt, main=main,
                                    hashiya_label=(b.get("hashiya") or {}).get("label", "الحاشية"),
                                    hashiya=hashiya or "—", more=more)
        prompt = attribution_prompt(prompt, row)
    except (TypeError, ValueError) as e:
        return None, [], f"تعذّر بناءُ التعليمة: {type(e).__name__}: {e}"
    from .file_provider import case_id
    return case_id(prompt, []), [], prompt


def pair_text(row: dict) -> tuple[str, str] | None:
    """(متنُ الصفحة الثانية، حاشيتُها) لبندٍ نصّيٍّ مقتطفُه زوجُ حدٍّ (‏`page2` غيرُ صفحته، و`excerpt2`) — وإلا None (D-283).

    ⛔ والصفحةُ الثانية من الكتاب المسجَّل نفسه وفي مداه، وإلا فلا وسيطَ لها: `_text_case` يرفض البند ولا يعرض شطراً.
    """
    p2, ex2 = row.get("page2"), row.get("excerpt2")
    if p2 is None or not ex2 or p2 == row.get("page"):
        return None
    tm = text_medium({**row, "page": p2})
    return (tm[1], tm[2]) if tm else ("", "")


def text_evidence(row: dict) -> str | None:
    """`dalail:<book_id>:<page_id>` لبندٍ وسيطُه نصّيّ — وإلا None."""
    from . import dalail_store
    b = dalail_store.medium(row.get("source", ""), row.get("vol"), row.get("page"))
    if not b:
        return None
    if b.get("paging") == "markers":
        # D-304: صفحةُ كتاب الآثار من معرّفاتٍ كثيرة، فالشاهدُ أوّلُ معرّفٍ فيها من مقطع المخزن
        from .trust import STORE, load_store
        segs = load_store(b["source_id"], TEXT_STORE or STORE)
        pid = dalail_store.evidence_page_id(b, int(row["page"]), segs)
        return f"dalail:{b['book_id']}:{pid}" if pid is not None else None
    return f"dalail:{b['book_id']}:{int(row['page']) + int(b.get('page_id_offset') or 0)}"


def _case_of(row: dict, leaves: dict, titles: dict, ar: dict, fetch) -> tuple[str | None, list[bytes], str]:
    """(معرّفُ الحالة الحتميّ، صورُها، التعليمة) كما يبنيها `run` — أو (None، []، السبب) بلا صورة."""
    if (tc := _text_case(row, titles, ar)) is not None:
        return tc     # D-274: كتابٌ مسجَّلٌ بوسيطٍ نصّيّ — ولا يُمسّ طريقُ الصورة لغيره
    archive = row.get("_archive") or leaves.get(row.get("source", ""), ("", {}))[0]
    leaf = row.get("_leaf")
    if leaf is None and row.get("_forge") != "excerpt":
        leaf = leaf_for(leaves.get(row.get("source", ""), ("", {}))[1].get(row.get("page")) or [],
                        row.get("excerpt", ""))
    if not archive or leaf is None:
        return None, [], "لم تتعيّن ورقةُ هذه الصفحة بيقين — لا يُحكم فيها"
    two = row.get("_leaf2") is not None and leaf == row.get("_leaf")
    try:
        images = [_fetch_neighbor(fetch, archive, leaf)] + ([_fetch_neighbor(fetch, archive, row["_leaf2"])] if two else [])
    except (OSError, RuntimeError) as e:
        return None, [], f"الورقةُ غائبة: {e}"
    try:
        prompt = prompt_for(row, titles.get(row.get("source", ""), ""), ar, two)
    except (TypeError, ValueError) as e:
        # ⛔ قيدٌ لا تعرضه الأداةُ (v7) — كقيمةِ `in` قائمةً — لا يُعرض ولا يُحكم فيه (و`run` يعدّه «تعذّر البند»)؛
        #    فيبقى بلا حكمٍ ويمنع التعدادَ من الاكتمال، ولا يُعدَّل العرضُ هنا (الأداةُ لا تُمسّ إلا بنسخةٍ جديدة)
        return None, [], f"تعذّر بناءُ التعليمة: {type(e).__name__}: {e}"
    from .file_provider import case_id
    return case_id(prompt, images), images, prompt


def legacy_trust(provider: Path, sheets: list[Path], leaves: dict, titles: dict, ar: dict, fetch) -> tuple[dict, dict]:
    """D-314: لا إعادة اعتماد من الأوراق السابقة بلا إثبات إصدار منشأ ملف الأجوبة.

    الرأس ومعرف النص والصورة لا يثبتان إصدار المعايرة؛ لذلك يتوقف هذا الاختصار
    حتى قرار منشأ مستقل. قراءة التاريخ وأحكام دفعات التعداد الحالي لا تتغيران.
    """
    from .file_provider import answer_files
    return {}, {"files": len(answer_files(provider)), "trusted_files": 0, "short": 0,
                "unknown_id": 0, "no_forgery": 0, "missed": 0,
                "blocked_missing_generator_provenance": True}


def _census_neighbor(row: dict, leaves: dict, known: dict, body: dict, supp: dict | None = None) -> int | str | None:
    """الصورةُ الثانية لصفّ التعداد بالآلة الحاضرة: شطرُ زوج الحدّ، أو المجاورةُ عند حدّ الصفحة (أو مكمِّلتُها · D-155)."""
    by_page = leaves.get(row.get("source", ""), ("", {}))[1]
    if row.get("excerpt2"):
        return pair_leaf(row, by_page)
    return neighbor_leaf(by_page.get(row.get("page")) or [], row.get("_leaf"), row.get("excerpt", ""),
                         row.get("holder") or "", known.get(row.get("source", "")), body.get(row.get("source", "")),
                         (supp or {}).get(row.get("source", "")))


def _census_row(item: dict, leaves: dict, known: dict, body: dict | None = None, supp: dict | None = None) -> dict:
    row = dict(item)
    archive, by_page = leaves.get(row.get("source", ""), ("", {}))
    _place(row, archive, by_page, leaves, known, body or {}, supp)
    row.update({"verdict": None, "by": "", "note": "", "batch": None, "batch_state": None})
    return row


def _place(row: dict, archive: str, by_page: dict, leaves: dict, known: dict, body: dict, supp: dict | None) -> None:
    """ورقةُ الصفّ ومجاورتُه بالآلة الحاضرة من حقول دعواه — ونسخُ ورقته المكرَّرةُ في المسح إن وُجدت (D-156)."""
    if (ev := text_evidence(row)) is not None:
        # D-274: الوسيطُ نصُّ الصفحة لا ورقتُها — لا ورقةَ ولا مجاورة، والشاهدُ يُكتب مع الحكم
        row.update({"_leaf": None, "_leaf2": None, "_archive": "", "evidence": ev})
        row.pop("_leaf_dups", None)
        return
    row["_leaf"], dups = leaf_pick(by_page.get(row.get("page")) or [], row.get("excerpt", ""))
    if dups:
        row["_leaf_dups"] = dups
    else:
        row.pop("_leaf_dups", None)
    row["_leaf2"] = _census_neighbor(row, leaves, known, body, supp)
    row["_archive"] = archive


# ⛔ D-156: حقولُ صفّ التعداد التي يكتبها التعدادُ نفسُه — وما سواها (ما لا يبدأ بـ`_`) حقولُ الدعوى من المدوّنة.
_ROW_OWN = {"verdict", "note", "by", "batch", "batch_state", "file_sha256", "legacy", "withdrawn", "rechecks",
            "neighbor_was", "shown_was", "forged_from", "evidence"}


def _claim_fields(row: dict) -> dict:
    return {k: v for k, v in row.items() if not k.startswith("_") and k not in _ROW_OWN}


def _shown(row: dict, titles: dict, ar: dict) -> tuple:
    """ما يُعرض على المدقّق من الصفّ: (التعليمةُ حرفاً، ورقةُ الصورة، المجاورة) — بلا صور ولا شبكة."""
    try:
        prompt = prompt_for(row, titles.get(row.get("source", ""), ""), ar, row.get("_leaf2") is not None)
    except (TypeError, ValueError) as e:
        prompt = f"✗ {type(e).__name__}: {e}"
    return prompt, row.get("_leaf"), row.get("_leaf2")


def shown_drift(row: dict, item: dict, leaves: dict, titles: dict, ar: dict) -> dict | None:
    """⛔ D-156: هل تغيّر ما يُعرض لهذا الصفّ لو بُني اليوم من بند المدوّنة `item`؟ ⇒ {حقل: قيمتُه في الصفّ} لما اختلف
    من حقول الدعوى، أو None إن بقيت التعليمةُ حرفاً وورقةُ الصورة كما هما.

    الصفُّ يحمل حقولَ الدعوى **يومَ أُضيف**، و`_case_of` يبني منه الحالةَ فيطابق معرّفُها معرّفَه دائماً — فتغيّرُ المدوّنة
    (رقمُ الصفحة بعد D-154، أو السؤال أو القائل أو الحكم أو القيد أو المقتطف) لا يُرى، ويبقى حكمٌ على حالةٍ غيرِ التي
    تُعرض اليوم. فتُبنى التعليمةُ من حقول اليوم بورقة الصفّ ومجاورته وتُقارن حرفاً، وتُقارن الورقةُ بورقة اليوم.
    ⛔ ولا يُعدّ تغيّرٌ في حقلٍ لا يُعرض (‏`trust` · `verifier_agree`…): التعليمةُ والصورةُ حرفاً كما هما ⇒ None.
    """
    today = {k: v for k, v in item.items() if k not in ("verdict", "note")}
    cand = {k: v for k, v in row.items() if k not in _claim_fields(row)} | today
    by_page = leaves.get(cand.get("source", ""), ("", {}))[1]
    leaf = leaf_for(by_page.get(cand.get("page")) or [], cand.get("excerpt", ""))
    if _shown(cand, titles, ar)[0] == _shown(row, titles, ar)[0] and leaf == row.get("_leaf"):
        return None
    mine = _claim_fields(row)
    return {k: mine.get(k) for k in sorted(set(mine) | set(today)) if mine.get(k) != today.get(k)}


def _rebuild(row: dict, item: dict, was: dict, leaves: dict, known: dict, body: dict, supp: dict | None) -> None:
    """يبني الصفَّ على حقول دعواه اليوم (ورقةً ومجاورةً بالآلة الحاضرة)، ويُبقي القديمَ أثراً في `shown_was` (D-156).
    ⛔ الحكمُ لا يُمسّ هنا: يطرحه (٢ب) لأنّ معرّفَ الحالة تغيّر، فيبقى في `withdrawn`."""
    row.setdefault("shown_was", []).append({"fields": was, "leaf": row.get("_leaf"), "leaf2": row.get("_leaf2"),
                                            "cid": row.get("_cid"), "tool": TOOL, "date": time.strftime("%Y-%m-%d")})
    for k in _claim_fields(row):
        del row[k]
    row.update({k: v for k, v in item.items() if k not in ("verdict", "note")})
    archive, by_page = leaves.get(row.get("source", ""), ("", {}))
    _place(row, archive, by_page, leaves, known, body, supp)


def _withdraw(row: dict, reason: str) -> None:
    """يطرح حكمَ البند ويُبقيه أثراً (لا يُمحى أثر)، فيعود «بلا حكم»."""
    row.setdefault("withdrawn", []).append(
        {k: row.get(k) for k in ("batch", "batch_state", "verdict", "note", "file_sha256", "_case")} | {"reason": reason})
    row.update({"verdict": None, "by": "", "note": "", "batch": None, "batch_state": None, "file_sha256": None,
                "_case": None, "legacy": None})


def _forgery_for(chunk: list[str], real: dict, sources: list[str], rnd: random.Random, start: int,
                 used_forge: set, pool: list[dict], ctx: dict) -> dict | None:
    """مزوّرةُ دفعةٍ واحدة (التعدادُ ومراجعتُه بالمسطرة نفسها): من بندٍ له صورةٌ ليس في الدفعة ولا من مسألةِ أحد
    بنودها، والنوعُ بالتناوب من `start`، وزوجُ (الأصل، النوع) لا يتكرّر. أو None إن تعذّرت."""
    masalas = {real[c].get("masala") for c in chunk}
    # ⛔ D-155: ولا من بندٍ مجاورتُه مكمِّلة — نصُّها ليس في المخزن، فلا يُضمن غيابُ العلَم المزوَّر عنها (D-134)
    cands = [c for c in sources if c not in chunk and real[c].get("masala") not in masalas
             and not is_supp(real[c].get("_leaf2")) and not is_supp(real[c].get("_leaf"))]
    for off in range(len(FORGE_KINDS)):
        kind = FORGE_KINDS[(start + off) % len(FORGE_KINDS)]
        for c in rnd.sample(cands, len(cands)):
            if (c, kind) in used_forge:
                continue
            f = {k: v for k, v in real[c].items() if k not in ("withdrawn", "legacy", "rechecks")}
            if forge(f, kind, rnd, pool, ctx):
                f.update({"_forge": kind, "forged_from": c, "verdict": None, "by": "", "note": "",
                          "file_sha256": None})
                used_forge.add((c, kind))
                return f
    return None


def _borrowed_textual(pack: str, out: Path) -> dict[str, dict]:
    """بنودُ الوسيط النصّيّ (D-274) الموثوقةُ الصحيحةُ في أوراق تعداد الحزم الأخرى — مصدرُ مزوّرةٍ لدفعةٍ نصّيّةٍ لا
    يجد لها وسيطُ حزمتها مصدراً (D-295). قراءةٌ وحدها؛ ونسخٌ لا تمسّ صفوفَ تلك الأوراق."""
    got: dict[str, dict] = {}
    for p in sorted(out.glob("*.census.jsonl")):
        if p.name == f"{pack}.census.jsonl":
            continue
        _, rs = read_sheet(p)
        for r in rs:
            if (not r.get("_forge") and r.get("evidence") and r.get("verdict") == "correct"
                    and r.get("batch_state") == "trusted"):
                got.setdefault(r["claim"], {k: v for k, v in r.items() if k not in ("withdrawn", "shown_was")})
    return got


def _page_texts(real: dict, leaves: dict) -> dict:
    """نصُّ المخزن لورقة كلّ بندٍ وما حولها — تحتاجه مزوّرةُ القائل (D-134)."""
    texts = {src: _leaf_texts(bp) for src, (_, bp) in leaves.items()}
    page_text = {}
    for c, r in real.items():
        if (tm := text_medium(r)) is not None:
            page_text[c] = tm[1] + " " + tm[2]   # D-274: نصُّ الصفحة كلُّه (متناً وحاشية) لغياب العلَم المزوَّر
            if (second := pair_text(r)) is not None:
                page_text[c] += " " + " ".join(second)   # D-283: والصفحةُ الثانيةُ المعروضة لزوج الحدّ
            continue
        lt, lf = texts.get(r.get("source", ""), {}), r.get("_leaf")
        if lf is not None and not is_supp(lf) and lt.get(lf):
            page_text[c] = " ".join(lt.get(x, "") for x in {lf, lf - 1, lf + 1, r.get("_leaf2")} if x is not None)
    return page_text


def _versioned_case(kind: str, label: str, cid: str, forgery: int) -> str:
    """حساب 3 للقراءة التاريخية فقط؛ 4 نطاق مستقل بلا تغيير النص أو الصورة."""
    if type(forgery) is not int or forgery not in (3, 4):
        raise ValueError("نسخة تزوير غير معروفة")
    prefix = kind if forgery == 3 else f"{kind}:forgery:{forgery}"
    return hashlib.sha256(f"{prefix}:{label}:{cid}".encode("utf-8")).hexdigest()[:16]


def _require_current(head: dict, rows: list[dict]) -> None:
    """القراءة التاريخية منفصلة عن التشغيل أو كتابة اعتماد جديد (D-314)."""
    if not _census_machine(head):
        raise SystemExit("✗ آلة أو معايرة تاريخية/مجهولة: القراءة فقط؛ يلزم دفتر جديد بلا ترقية")
    for row in rows:
        if row.get("legacy") or row.get("batch_state") == "legacy":
            raise SystemExit("✗ إعادة اعتماد قديمة بلا إثبات منشأ معايرة: القراءة فقط")
        kind = row.get("_forge")
        if kind and kind not in FORGE_KINDS:
            raise SystemExit("✗ نوع تزوير غير مسموح في المعايرة الحالية")
        if row.get("_case"):
            calc = recheck_case if head.get("kind") == "recheck" else census_case
            linked = bool(isinstance(row.get("batch"), str) and row["batch"]
                          and isinstance(row.get("_cid"), str) and row["_cid"]
                          and row["_case"] == calc(row["batch"], row["_cid"]))
            # المراجعة قد تغيّر الصورة و_cid، لكنها تحفظ _case للتعداد الأصلي (D-155).
            # لا يكفي وجود أثر جوار: يلزم أصل محدد يثبت هوية4 نفسها ودفعتها.
            if not linked and head.get("kind") == "census":
                reviews = row.get("rechecks")
                for review in reviews if isinstance(reviews, list) else []:
                    if not isinstance(review, dict):
                        continue
                    prior, neighbor = review.get("prior"), review.get("neighbor")
                    if not isinstance(prior, dict) or not isinstance(neighbor, dict):
                        continue
                    if (review.get("state") in ("open", "accepted")
                            and prior.get("_case") == row["_case"]
                            and isinstance(prior.get("batch"), str) and prior["batch"]
                            and prior["batch"] == row.get("batch")
                            and isinstance(prior.get("_cid"), str) and prior["_cid"]
                            and neighbor.get("cid_was") == prior["_cid"]
                            and row["_case"] == census_case(prior["batch"], prior["_cid"])):
                        linked = True
                        break
            if not linked:
                raise SystemExit("✗ معرّف حالة لا ينتمي إلى إصدار المعايرة الحالي")


def _census_machine(head: dict) -> bool:
    """ورقةُ تعدادٍ (أو سجلُّ مراجعته) بالآلة الحاضرة أو بآلةٍ تُستأنف بها (‏`TOOL_COMPAT`)."""
    return type(head.get("forgery")) is int and (head.get("tool") in (TOOL, *TOOL_COMPAT), head.get("forgery"), head.get("auditor")) == \
        (True, FORGERY, AUDITOR)


def _upgrade_head(head: dict) -> None:
    """رأسُ ورقةٍ بآلةٍ سابقةٍ تُستأنف: يُكتب بالحاضرة، ويبقى أثرُ السابقة (لا يُمحى أثر)."""
    if head.get("tool") != TOOL:
        head.setdefault("tool_history", []).append(
            {"tool": head.get("tool"), "until": time.strftime("%Y-%m-%d"),
             "why": f"{head.get('tool')} ⇐ {TOOL}: {TOOL_WHY.get(TOOL, '')} — وأحكامُ الصفوف مربوطةٌ بمعرّف حالتها"})
        head["tool"] = TOOL


def census(pack: str, provider: Path | None = None, out_dir: Path | None = None, dry_run: bool = False,
           pool: list[dict] | None = None, leaves_index: dict | None = None, fetch=None,
           titles: dict | None = None, ar: dict | None = None, ctx: dict | None = None,
           base: Path | None = None, legacy_sheets: list[Path] | None = None,
           refresh_neighbors: bool = False) -> dict:
    """يبني ورقةَ التعداد `qa/audits/<pack>.census.jsonl` أو يسوّيها، ويكتب الحالاتِ المنتظرة للمزوّد الملفّيّ.

    كلَّ مرّة: (١) صفٌّ حقيقيٌّ لكلّ دعوى تُشحن اليوم (والجديدُ يُضاف، وما تغيّر نصُّه أو صورتُه يُطرح حكمُه)؛
    (٢) تُسوّى الدفعاتُ المفتوحة التي اكتملت أحكامُها: موثوقةٌ ⇐ تُثبت أحكامُها، وإلا ⇐ تُطرح أحكامُ حقيقيّها؛
    (٣) ما بقي بلا حكمٍ يُعاد له حكمُه المخزّن **إن جاء من دفعةٍ موثوقة** (‏`legacy_trust`)؛ (٤) وما بقي بعدها
    يُقسم دفعاتٍ جديدةً من أربعٍ حقيقيّاتٍ ومزوّرةٍ جديدة، وتُكتب حالاتُها موسومةً بدفعتها.
    و`dry_run` يحسب كلَّ ذلك ولا يكتب شيئاً (لا الورقةَ ولا الحالاتِ ولا السجلّ).
    ⛔ D-156: والصفُّ القائمُ الذي تغيّر ما يُعرض له **من المدوّنة** (التعليمةُ حرفاً — رقمُ الصفحة أو السؤال أو القائل أو
    الحكم أو القيد أو المقتطف — أو ورقةُ الصورة، ‏`shown_drift`) يُبنى حالةً جديدة (‏`shown_rebuilt`، والقديمُ في `shown_was`)
    فيطرح (٢ب) حكمَه أثراً ويُعدّ `changed`؛ وما لا يُعرض لا يُحسب. وما عليه مراجعةٌ مفتوحة يُعدّ (‏`shown_held`) ولا يُمسّ.
    ⛔ الصفُّ القائمُ يبقى بمجاورته التي حُكم بها؛ و`neighbor_stale` عددُ الصفوف التي تختار لها الآلةُ الحاضرة مجاورةً
    غيرَها، و`refresh_neighbors` (‏`--refresh-neighbors`) يعيد حسابَها لها وحدها فيُطرح حكمُها بالخطوة (٢ب) (D-153).
    ⛔ لا ينتظر حسمَ الطابور كما ينتظره `cycle`: التعدادُ تزايديّ — ما يدخل الحزمةَ بعده يُضاف ويُدقَّق وحده.
    """
    from .claims import load
    from .file_provider import verdicts, write_case
    out = out_dir or AUDITS
    d = provider or Path(os.environ.get("FIQHLAB_FILE_PROVIDER") or ROOT / "ops" / "file_provider")
    if not d.is_absolute():
        d = Path.cwd() / d
    given = pool
    pool = pool if pool is not None else audit.items(pack, base=base)
    leaves = leaves_index if leaves_index is not None else _leaves()
    titles = titles if titles is not None else _titles()
    ar = ar if ar is not None else (_arabic(load(base)) if base is not None else _arabic())
    if fetch is None:
        def fetch(a, lf):
            return fetch_leaf(a, lf, network=False)
    known = {src: _known(bp) for src, (_, bp) in leaves.items()}
    path = audit.census_path(pack, out)
    if path.exists():
        head, rows = read_sheet(path)
    else:
        head = {"_audit": pack, "kind": "census", "tool": TOOL, "forgery": FORGERY, "auditor": AUDITOR,
                "batch_size": CENSUS_BATCH, "forged_per_batch": 1, "threshold": "كلُّ دعوى correct من دفعةٍ موثوقة",
                "same_family_as_arbiter": same_family(base), "created": time.strftime("%Y-%m-%d"),
                "howto": "census ثم file_provider export ثم وكيلٌ لكلّ دفعة ثم import ثم census — ولا تُحرّر الورقة "
                         "بيدك ولا تقرأ حقل _forge قبل الحكم"}
        rows = []
    if not _census_machine(head):
        raise SystemExit(f"✗ ورقةُ التعداد {path.name} بآلةٍ أخرى ({head.get('tool')}/{head.get('forgery')}) — "
                         "لا تُخلط أحكامُ آلتين (D-128)")
    _require_current(head, rows)
    _upgrade_head(head)
    store = verdicts(d, expected_model=MODEL_TAG)
    stats = {"population": len(pool), "added": 0, "no_image": 0, "changed": 0, "settled_trusted": 0,
             "settled_untrusted": 0, "waiting_batches": 0, "legacy_reused": 0, "legacy_untrusted": 0,
             "new_batches": 0, "new_forged": 0, "cases_written": 0, "neighbor_stale": 0, "neighbor_refreshed": 0,
             "shown_rebuilt": 0, "shown_held": 0, "dup_leaf": 0}
    body = {src: _author_texts(bp) for src, (_, bp) in leaves.items()}
    supp = supp_index(leaves)

    # (١) صفوفُ دعاوى اليوم ومعرّفاتُ حالاتها الآن
    real = {r["claim"]: r for r in rows if not r.get("_forge")}
    now: dict[str, tuple] = {}
    for item in pool:
        r = real.get(item["claim"])
        if r is None:
            r = _census_row(item, leaves, known, body, supp)
            rows.append(r)
            real[item["claim"]] = r
            stats["added"] += 1
        elif (was := shown_drift(r, item, leaves, titles, ar)) is not None:
            # ⛔ D-156: ما يُعرض لهذا الصفّ اليوم غيرُ ما حُكم عليه ⇐ حالةٌ جديدة، ويطرح (٢ب) الحكمَ القديم أثراً.
            #    ولا ما عليه مراجعةٌ مفتوحة: يُعدّ ولا يُمسّ حتى تُسوّى.
            if audit.recheck_open(r):
                stats["shown_held"] += 1
            else:
                _rebuild(r, item, was, leaves, known, body, supp)
                stats["shown_rebuilt"] += 1
        elif r.get("_leaf") is not None and (nb := _census_neighbor(r, leaves, known, body, supp)) != r.get("_leaf2"):
            # ⛔ D-153: مجاورةٌ حُكم بها وتختار الآلةُ الحاضرةُ غيرَها — لا تُمسّ إلا بأمرٍ صريح، ولا ما عليه مراجعةٌ مفتوحة
            stats["neighbor_stale"] += 1
            if refresh_neighbors and not audit.recheck_open(r):
                r.setdefault("neighbor_was", []).append({"leaf2": r.get("_leaf2"), "tool": TOOL,
                                                         "date": time.strftime("%Y-%m-%d")})
                r["_leaf2"] = nb
                stats["neighbor_refreshed"] += 1
        if r.get("_leaf_dups"):
            stats["dup_leaf"] += 1     # ⛔ D-156: ورقتُه أولى نسخٍ مكرَّرةٍ في المسح — يُعلَم ولا يُخفى
        now[item["claim"]] = _case_of(r, leaves, titles, ar, fetch)

    # (٢) تسويةُ الدفعات المفتوحة
    groups: dict[str, list[dict]] = {}
    for r in rows:
        if r.get("batch_state") == "open":
            groups.setdefault(r["batch"], []).append(r)
    for label, members in sorted(groups.items()):
        got = [store.get(m.get("_case") or "") for m in members]
        if not all(got):
            stats["waiting_batches"] += 1
            continue
        for m, g in zip(members, got):
            m.update({"verdict": g["verdict"], "note": g.get("why", ""), "by": f"machine:{MODEL_TAG}",
                      "file_sha256": g.get("file_sha256")})
        ok = audit._batch_ok(members)
        for m in members:
            m["batch_state"] = "trusted" if ok else "untrusted"
        stats["settled_trusted" if ok else "settled_untrusted"] += 1
        if not ok:
            for m in members:
                if not m.get("_forge"):
                    _withdraw(m, f"الدفعةُ {label} غيرُ موثوقة: مرّت مزوّرتُها أو حكم فيها أكثرُ من ملفّ")

    # (٢ب) ما تغيّر نصُّه أو صورتُه بعد حكمه: الحكمُ على غير ما يُشحن ⇐ يُطرح
    for claim, (cid, _, _) in now.items():
        r = real[claim]
        if r.get("verdict") in VERDICTS and r.get("_cid") != cid:
            _withdraw(r, "تغيّرت الحالةُ (النصُّ أو الصورة) بعد الحكم"
                      + (" — المعروضُ اليوم من المدوّنة غيرُه (D-156)" if r.get("shown_was")
                         and r["shown_was"][-1].get("cid") == r.get("_cid") else ""))
            stats["changed"] += 1

    # (٣) الأحكامُ المخزّنةُ الموثوقة من الأوراق السابقة
    need = [c for c, (cid, _, _) in now.items() if cid and real[c].get("verdict") not in VERDICTS
            and real[c].get("batch_state") != "open"]
    if need:
        sheets = legacy_sheets if legacy_sheets is not None else sorted(out.glob(f"{pack}.v*.jsonl"))
        legacy, lstats = legacy_trust(d, sheets, leaves, titles, ar, fetch)
        stats["legacy_files"] = lstats
        for c in list(need):
            cid = now[c][0]
            if cid in legacy:
                lg = legacy[cid]
                real[c].update({"verdict": lg["verdict"], "note": lg["why"], "by": f"machine:{MODEL_TAG}",
                                "file_sha256": lg["file_sha256"], "legacy": lg["legacy"],
                                "batch": None, "batch_state": "legacy", "_cid": cid})
                stats["legacy_reused"] += 1
                stats[f"legacy_{lg['verdict']}"] = stats.get(f"legacy_{lg['verdict']}", 0) + 1
                need.remove(c)
            elif cid in store:
                stats["legacy_untrusted"] += 1

    # (٤) دفعاتٌ جديدة: أربعُ حقيقيّاتٍ ومزوّرةٌ جديدة
    for c, (cid, _, why) in now.items():
        if cid is None:
            real[c]["note"] = why
            stats["no_image"] += 1
    need = sorted(c for c in need if now[c][0])
    used_labels = [int(r["batch"][1:]) for r in rows if str(r.get("batch") or "").startswith("k")]
    for w in (w for r in rows for w in r.get("withdrawn") or []):
        if str(w.get("batch") or "").startswith("k"):
            used_labels.append(int(w["batch"][1:]))
    nxt = max(used_labels, default=0) + 1
    used_forge = {(r.get("forged_from"), r.get("_forge")) for r in rows if r.get("_forge")}
    if ctx is None:
        ctx = _forge_ctx(base) if given is None or base is not None else _pool_ctx(pool)
    ctx = {**ctx, "ar": ar, "page_text": _page_texts(real, leaves)}
    sources = [c for c in sorted(now) if now[c][0]]   # بنودٌ لها صورة: منها تُصنع المزوّرة
    writes: list[tuple[str, str, list[bytes], str]] = []
    # ⛔ D-274: الدفعةُ وسيطٌ واحد — صورٌ كلُّها أو نصوصٌ كلُّها، ومزوّرتُها من بنود وسيطها، فيُعايَر المدقّقُ على ما يحكم فيه.
    #    وبلا بندٍ نصّيّ تبقى الدفعاتُ كما كانت حرفاً (‏`need` مرتّبٌ والتقطيعُ نفسُه).
    textual = {c for c in now if real[c].get("evidence")}
    chunks: list[list[str]] = []
    for group in ([c for c in need if c not in textual], [c for c in need if c in textual]):
        chunks += [group[i:i + CENSUS_REAL] for i in range(0, len(group), CENSUS_REAL)]
    borrowed: dict[str, dict] | None = None
    for chunk in chunks:
        kind_src = [c for c in sources if (c in textual) == (chunk[0] in textual)]
        label = f"k{nxt:03d}"
        nxt += 1
        rnd = random.Random(f"census:{pack}:{label}")
        src_rows, src_ctx = real, ctx
        mas = {real[c].get("masala") for c in chunk}
        if chunk[0] in textual and not [c for c in kind_src if c not in chunk and real[c].get("masala") not in mas]:
            # D-295: دفعةٌ نصّيّةٌ لا بندَ نصّيّاً في حزمتها من غير مسائلها (كأوّل صفحةٍ من دلائل في الفرائض) ⇐ مزوّرتُها
            #   من بنود الوسيط نفسه **الموثوقة الصحيحة** في ورقة تعداد حزمةٍ أخرى (D-274: الوسيطُ واحدٌ في الدفعة)،
            #   ولا يُكتب في تلك الورقة شيء. وبلا ذلك تبقى الدفعاتُ كما كانت حرفاً.
            if borrowed is None:
                borrowed = _borrowed_textual(pack, out)
            src_rows = {**borrowed, **real}
            kind_src = sorted(c for c in borrowed if c not in real)
            src_ctx = {**ctx, "page_text": {**_page_texts(borrowed, leaves), **ctx["page_text"]}}
        forged = _forgery_for(chunk, src_rows, kind_src, rnd, nxt, used_forge, pool, src_ctx)
        if forged is None:
            raise SystemExit(f"✗ لم تُصنع مزوّرةٌ للدفعة {label} — دفعةٌ بلا معايرةٍ لا تُعرض، ووقفُها أسلم")
        fcid, fimg, fprompt = _case_of(forged, leaves, titles, ar, fetch)
        if fcid is None:
            raise SystemExit(f"✗ مزوّرةُ الدفعة {label} بلا صورة — لا تُعرض")
        forged["_cid"] = fcid
        members = [real[c] for c in chunk]
        members.insert(rnd.randrange(len(members) + 1), forged)
        rows.append(forged)
        for m in members:
            cid, img, prompt = (fcid, fimg, fprompt) if m is forged else now[m["claim"]]
            m.update({"batch": label, "batch_state": "open", "_cid": cid, "_case": census_case(label, cid)})
            writes.append((m["_case"], prompt, img, label))
        stats["new_batches"] += 1
        stats["new_forged"] += 1

    stats["cases_written"] = len(writes)
    if dry_run:
        print(f"تجربةٌ جافّة (لا كتابة) — {pack}: {json.dumps(stats, ensure_ascii=False)}")
        return stats
    for cid, prompt, img, label in writes:
        write_case(d, cid, prompt, img, batch=label)
    out.mkdir(parents=True, exist_ok=True)
    _write(path, head, rows)
    from .census_extension import manifest_path
    extension = manifest_path(pack, out)
    status_corpus = load(base or ROOT / "claims") if extension.exists() or extension.is_symlink() else None
    status = audit.census_status(pack, list(now), out, corpus=status_corpus)
    stats["status"] = status
    if status["complete"]:
        log = out / "log.jsonl"
        digest = audit.pool_digest(now)
        last = [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines() if x.strip()] if log.exists() else []
        last = [x for x in last if x.get("kind") == "census" and x.get("pack") == pack]
        if not last or last[-1].get("pool_sha256") != digest:
            with log.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps({"audit": pack, "pack": pack, "kind": "census", "machine": True,
                                     "audit_tag": "machine", "pass": True, "sheet": path.name,
                                     "population": len(now), "pool_sha256": digest,
                                     "same_family_as_arbiter": head.get("same_family_as_arbiter", False),
                                     "date": time.strftime("%Y-%m-%d")}, ensure_ascii=False) + "\n")
    print(f"✓ التعداد {path.name}: {json.dumps({k: v for k, v in stats.items() if k != 'status'}, ensure_ascii=False)}")
    print(f"  التقدّم: محكوم {status['judged']} · موثوق {status['trusted']} · خطأ {status['wrong']} · "
          f"مشتبه {status['unclear']} · بلا حكمٍ موثوق {status['unjudged']} من {status['population']}"
          + (" — ✅ مكتمل" if status["complete"] else ""))
    return stats


# ─────────────────────────────── مراجعةُ حكم التعداد (D-152) ───────────────────────────────
# ⛔⛔ التعدادُ يأخذ أوّلَ حكمٍ لكلّ حالة، ولا يُعاد سؤالُ حكمٍ من دفعةٍ موثوقة (لا تسوّقَ للأحكام). لكنّ المدقّق
# يخطئ، وقد يشهد نصُّ المخزن للدعوى بخلاف حكمه. فالمراجعةُ **بابٌ ضيّقٌ بأمرٍ صريحٍ وسببٍ مسجَّل**، لا تمحو الحكمَ
# الأوّل (يبقى في `rechecks[].prior` وفي `withdrawn` إن نُقض)، ولا تنقضه إلا **بحكمين مستقلّين متّفقين من دفعتين
# موثوقتين مختلفتين** (ملفّا أجوبةٍ مختلفان)؛ وإن اختلفا بقي الحكمُ الأوّل. ودفعتُها كدفعة التعداد: أربعُ حقيقيّاتٍ
# (الدعاوى المراجَعة ومعها «حشوٌ» من دعاوى حُكم لها `correct` موثوقاً، لا يُمسّ حكمُها) ومزوّرةٌ جديدة.
RECHECK_ROUNDS = audit.RECHECK_ROUNDS


def recheck_path(pack: str, out: Path | None = None) -> Path:
    """سجلُّ دفعات المراجعة: صفٌّ لكلّ حالةٍ فيها (المراجَعة · الحشو · المزوّرة بـ`_forge`) — ⛔ لا يُقرأ قبل الاستيراد."""
    return (out or AUDITS) / f"{pack}.recheck.jsonl"


def recheck_case(label: str, cid: str, forgery: int = FORGERY) -> str:
    """معرّفُ حالة المراجعة: الحالةُ نفسُها (التعليمةُ والصورةُ اللتان يراهما الوكيلُ لا تتغيّران) في دفعة مراجعةٍ
    بعينها — فلا يُعاد إليها حكمُ التعداد المخزّن (المزوّدُ يقبل أوّلَ حكمٍ لكلّ معرّف)."""
    return _versioned_case("recheck", label, cid, forgery)


def _settled(r: dict) -> bool:
    """حكمُ تعدادٍ مستقرّ: من دفعةٍ موثوقة، أو حكمٌ مخزّنٌ موثوق، أو مراجعةٌ مقبولة."""
    return r.get("verdict") in VERDICTS and r.get("batch_state") in ("trusted", "legacy", "recheck")


def census_recheck(pack: str, claims: list[str] | None = None, reason: str = "", restore: list[str] | None = None,
                   provider: Path | None = None, out_dir: Path | None = None, dry_run: bool = False,
                   pool: list[dict] | None = None, leaves_index: dict | None = None, fetch=None,
                   titles: dict | None = None, ar: dict | None = None, ctx: dict | None = None,
                   base: Path | None = None, rank: bool = True, build: bool = True,
                   refresh_neighbors: bool = False) -> dict:
    """مراجعةُ أحكام التعداد لدعاوى بعينها (D-152) — حتميّةٌ بلا نموذج، كلَّ مرّةٍ بالترتيب:

    (١) تُسوّى دفعاتُ المراجعة المفتوحة التي اكتملت أجوبتُها: موثوقةٌ إن حكم فيها ملفٌّ واحد وفيها مزوّرةٌ كُشفت؛
    (٢) مراجعةٌ لها دورتان موثوقتان (الأوليان): متّفقتان ⇐ **تُقبل** (يُنقض الحكمُ الأوّل أو يُثبت، والأوّلُ أثرٌ)،
        مختلفتان ⇐ **تُرفض** ويبقى الحكمُ الأوّل؛ ودورةٌ غيرُ موثوقة لا يُقبل منها شيءٌ وتُعوَّض بدفعةٍ جديدة؛
    (٣) `claims` تُطرح أحكامُها للمراجعة بـ`reason` (لازم)، ولا يُطرح إلا حكمٌ مستقرّ لا مراجعةَ مفتوحةً عليه؛
    (٤) لكلّ مراجعةٍ مفتوحة ما ينقصها من الدورات دفعاتٌ جديدة `rNNN`، وتُكتب حالاتُها موسومةً للمزوّد؛
        (و`build=False` ‏— `--open-only` — يطرح ولا يبني، لتُطرح دعاوى بأسبابٍ مختلفة ثم تُجمع في دفعاتٍ واحدة)؛
    (٥) `restore`: دعوى متقاعدةٌ قُبلت مراجعتُها `correct` ⇐ تعود `active` (وغيرُ ذلك يُرفض). ⛔ لا تعود دعوى
        بغير هذا الأمر الصريح، فلا تُشحن قبل حكمٍ موثوق: ما دامت متقاعدةً لا تدخل الحزمةَ بأيّ طريق (ولا العيّنة).
    و`refresh_neighbors` (‏`--refresh-neighbors` مع `--claims`، D-155): الدعوى التي تختار لها الآلةُ الحاضرةُ مجاورةً غيرَ التي
    حُكم بها (ورقةٌ مكمِّلةٌ سُجّلت بعد الحكم) تُفتح مراجعتُها **على الحالة الجديدة**: يُكتب `_leaf2` و`_cid` الجديدان، ويبقى
    القديمان في `rechecks[].neighbor` وفي `prior`؛ فإن قُبلت نُقض الحكمُ الأوّل بحكمين على الحالة الجديدة، وإن رُفضت **عادت
    المجاورةُ والحالةُ القديمتان** فبقي الحكمُ الأوّل على ما رآه مدقّقُه. وهو طريقُ دعوى خارج مجتمع التعداد (مسألتُها محجوبة)،
    فـ`census --refresh-neighbors` لا يبلغها.
    """
    from .claims import load
    from .file_provider import verdicts, write_case
    out = out_dir or AUDITS
    d = provider or Path(os.environ.get("FIQHLAB_FILE_PROVIDER") or ROOT / "ops" / "file_provider")
    if not d.is_absolute():
        d = Path.cwd() / d
    path = audit.census_path(pack, out)
    if not path.exists():
        raise SystemExit(f"✗ لا ورقةَ تعدادٍ {path.name} — المراجعةُ لحكمٍ قائم")
    head, rows = read_sheet(path)
    if not _census_machine(head):
        raise SystemExit(f"✗ ورقةُ التعداد {path.name} بآلةٍ أخرى — لا تُراجع بآلةٍ غير آلتها (D-128)")
    _require_current(head, rows)
    _upgrade_head(head)
    lpath = recheck_path(pack, out)
    if lpath.exists():
        lhead, ledger = read_sheet(lpath)
        _require_current(lhead, ledger)
        _upgrade_head(lhead)
    else:
        lhead = {"_audit": pack, "kind": "recheck", "tool": TOOL, "forgery": FORGERY, "auditor": AUDITOR,
                 "rounds": RECHECK_ROUNDS, "census": path.name, "created": time.strftime("%Y-%m-%d"),
                 "howto": "census-recheck ثم file_provider export --only r ثم وكيلٌ لكلّ دفعة ثم import ثم "
                          "census-recheck — ولا تقرأ هذا السجلَّ ولا حالاتِه قبل الاستيراد (فيه _forge)"}
        ledger = []
    store = verdicts(d, expected_model=MODEL_TAG)
    real = {r["claim"]: r for r in rows if not r.get("_forge")}
    today = time.strftime("%Y-%m-%d")
    stats = {"settled_trusted": 0, "settled_untrusted": 0, "waiting_batches": 0, "accepted": 0, "rejected": 0,
             "opened": 0, "new_batches": 0, "cases_written": 0, "restored": 0}

    # (١) تسويةُ دفعات المراجعة المفتوحة
    groups: dict[str, list[dict]] = {}
    for m in ledger:
        if m.get("state") == "open":
            groups.setdefault(m["batch"], []).append(m)
    for label, members in sorted(groups.items()):
        got = [store.get(m["_case"]) for m in members]
        if not all(got):
            stats["waiting_batches"] += 1
            continue
        for m, g in zip(members, got):
            m.update({"verdict": g["verdict"], "note": g.get("why", ""), "file_sha256": g.get("file_sha256")})
        ok = audit._batch_ok(members)
        forged = [m for m in members if m.get("_forge")]
        for m in members:
            m["state"] = "trusted" if ok else "untrusted"
        stats["settled_trusted" if ok else "settled_untrusted"] += 1
        for m in members:
            if m.get("role") != "target":
                continue
            rq = (real[m["claim"]].get("rechecks") or [None])[-1]
            for x in (rq or {}).get("rounds") or []:
                if x.get("batch") == label:
                    x.update({"state": m["state"], "verdict": m["verdict"], "note": m["note"],
                              "file_sha256": m["file_sha256"], "forged": len(forged),
                              "forged_caught": sum(1 for f in forged if f.get("verdict") == "wrong")})

    # (٢) حسمُ المراجعات التي اكتملت دورتاها الموثوقتان
    for c, r in sorted(real.items()):
        if not audit.recheck_open(r):
            continue
        rq = r["rechecks"][-1]
        good = [x for x in rq["rounds"] if x.get("state") == "trusted"][:RECHECK_ROUNDS]
        if len(good) < RECHECK_ROUNDS:
            continue
        vs = {x["verdict"] for x in good}
        rq["closed"] = today
        if len(vs) != 1 or len({x.get("file_sha256") for x in good}) != RECHECK_ROUNDS \
                or any(x.get("_cid") != r.get("_cid") for x in good):
            rq.update({"state": "rejected",
                       "why": "حكمان غيرُ متّفقين (أو ملفٌّ واحدٌ أو حالةٌ أخرى) من دفعتي المراجعة ⇒ يبقى الحكمُ الأوّل"})
            if rq.get("neighbor"):
                # ⛔ D-155: الحكمُ الأوّل باقٍ على الحالة التي رآها مدقّقُه، فتعود مجاورتُها ومعرّفُها
                r.update({"_leaf2": rq["neighbor"]["was"], "_cid": rq["neighbor"]["cid_was"]})
                if "page_was" in rq["neighbor"]:
                    r["page"] = rq["neighbor"]["page_was"]
                rq["neighbor"]["reverted"] = today
            stats["rejected"] += 1
            continue
        v = vs.pop()
        prior = rq["prior"]
        if v != prior.get("verdict"):
            r.setdefault("withdrawn", []).append(
                {k: prior.get(k) for k in ("batch", "batch_state", "verdict", "note", "file_sha256", "_case")}
                | {"reason": f"نقضته مراجعةُ التعداد (D-152) بحكمين متّفقين «{v}»: {rq['reason']}"})
        rq.update({"state": "accepted", "verdict": v})
        r.update({"verdict": v, "by": f"machine:{MODEL_TAG}", "batch_state": "recheck",
                  "note": " · ".join(x.get("note", "") for x in good)})
        stats["accepted"] += 1

    leaves = leaves_index if leaves_index is not None else _leaves()
    titles = titles if titles is not None else _titles()
    ar = ar if ar is not None else (_arabic(load(base)) if base is not None else _arabic())
    if fetch is None:
        def fetch(a, lf):
            return fetch_leaf(a, lf, network=False)
    if refresh_neighbors and not claims:
        raise SystemExit("✗ --refresh-neighbors في المراجعة لدعاوى مسمّاةٍ وحدها (--claims)")

    # (٣) طلباتُ المراجعة الجديدة
    for c in claims or []:
        r = real.get(c)
        if r is None:
            raise SystemExit(f"✗ {c} ليست في ورقة التعداد {path.name}")
        if not reason.strip():
            raise SystemExit("✗ لا مراجعةَ بلا سببٍ مسجَّل (--reason)")
        if audit.recheck_open(r):
            print(f"→ {c}: مراجعتُه مفتوحةٌ أصلاً — لا تُفتح ثانية")
            continue
        if not _settled(r):
            raise SystemExit(f"✗ {c}: لا حكمَ مستقرّاً يُراجع (الحكمُ {r.get('verdict')} · {r.get('batch_state')}) — "
                             "التعدادُ يُكمله أوّلاً")
        rq = {"state": "open", "reason": reason.strip(), "opened": today, "rounds": [],
              "prior": {k: r.get(k) for k in ("verdict", "note", "batch", "batch_state", "_case", "_cid", "file_sha256")}}
        if refresh_neighbors:
            known = {src: _known(bp) for src, (_, bp) in leaves.items()}
            body = {src: _author_texts(bp) for src, (_, bp) in leaves.items()}
            # ⛔ D-154: رقمُ الصفحة في صفّ التعداد ما عُرض يومَ الحكم؛ والحالةُ الجديدة تُعرض برقم موضعها اليوم (المطبوعِ في الورقة)
            page = _locus_page(c, base)
            new = {**r, "page": page} if page is not None else dict(r)
            nb = _census_neighbor(new, leaves, known, body, supp_index(leaves))
            if nb == r.get("_leaf2"):
                raise SystemExit(f"✗ {c}: مجاورتُه بالآلة الحاضرة هي التي حُكم بها ({nb}) — لا حاجةَ إلى --refresh-neighbors")
            cid, _, why = _case_of({**new, "_leaf2": nb}, leaves, titles, ar, fetch)
            if cid is None:
                raise SystemExit(f"✗ {c}: الحالةُ بالمجاورة الجديدة {nb} لا تُبنى ({why})")
            rq["neighbor"] = {"was": r.get("_leaf2"), "now": nb, "cid_was": r.get("_cid"), "tool": TOOL}
            if new.get("page") != r.get("page"):
                rq["neighbor"].update({"page_was": r.get("page"), "page_now": new["page"]})
            r.setdefault("neighbor_was", []).append({"leaf2": r.get("_leaf2"), "tool": TOOL, "date": today,
                                                     "via": "census-recheck"})
            r.update({"_leaf2": nb, "_cid": cid, "page": new.get("page")})
        r.setdefault("rechecks", []).append(rq)
        stats["opened"] += 1

    # (٤) دفعاتُ المراجعة الناقصة
    want: dict[str, int] = {}
    cases_now: dict[str, tuple] = {}
    for c, r in sorted(real.items()):
        if not build or not audit.recheck_open(r):
            continue
        live = [x for x in r["rechecks"][-1]["rounds"] if x.get("state") in ("open", "trusted")]
        if RECHECK_ROUNDS - len(live) > 0:
            cid, img, prompt = _case_of(r, leaves, titles, ar, fetch)
            if cid is None or cid != r.get("_cid"):
                raise SystemExit(f"✗ {c}: الحالةُ اليوم غيرُ التي حُكم فيها ({prompt if cid is None else cid}) — "
                                 "فالمراجعةُ لا تشهد لحكمها؛ يُعاد في التعداد لا هنا")
            want[c] = RECHECK_ROUNDS - len(live)
            cases_now[c] = (cid, img, prompt)
    writes: list[tuple[str, str, list[bytes], str]] = []
    if want:
        given = pool
        pool = pool if pool is not None else audit.items(pack, base=base)
        in_pool = {x["claim"] for x in pool}
        if ctx is None:
            ctx = _forge_ctx(base) if given is None or base is not None else _pool_ctx(pool)
        ctx = {**ctx, "ar": ar, "page_text": _page_texts(real, leaves)}
        # الحشوُ والمزوّراتُ من دعاوى الحزمة اليوم ذواتِ الصورة؛ والحشوُ محكومٌ `correct` موثوقاً، فلا يُستدلّ به على شيء
        sources = sorted(c for c in in_pool if c in real and not audit.recheck_open(real[c])
                         and _case_of(real[c], leaves, titles, ar, fetch)[0] == real[c].get("_cid"))
        used_forge = {(r.get("forged_from"), r.get("_forge")) for r in rows + ledger if r.get("_forge")}
        used_fill = {m["claim"] for m in ledger if m.get("role") == "filler"}
        labels = [int(m["batch"][1:]) for m in ledger if str(m.get("batch") or "").startswith("r")]
        nxt = max(labels, default=0) + 1
        while any(want.values()):
            targets = sorted(c for c, n in want.items() if n > 0)[:CENSUS_REAL]
            for c in targets:
                want[c] -= 1
            label = f"r{nxt:03d}"
            nxt += 1
            rnd = random.Random(f"recheck:{pack}:{label}")
            masalas = {real[c].get("masala") for c in targets}
            fill = [c for c in sources if c not in want and real[c].get("verdict") == "correct"
                    and _settled(real[c]) and real[c].get("masala") not in masalas and c not in used_fill]
            fillers = sorted(rnd.sample(fill, min(len(fill), CENSUS_REAL - len(targets))))
            used_fill.update(fillers)
            chunk = targets + fillers
            forged = _forgery_for(chunk, real, sources, rnd, nxt, used_forge, pool, ctx)
            if forged is None:
                raise SystemExit(f"✗ لم تُصنع مزوّرةٌ لدفعة المراجعة {label} — لا تُعرض دفعةٌ بلا معايرة")
            fcid, fimg, fprompt = _case_of(forged, leaves, titles, ar, fetch)
            if fcid is None:
                raise SystemExit(f"✗ مزوّرةُ دفعة المراجعة {label} بلا صورة — لا تُعرض")
            members = [{"batch": label, "role": "target" if c in targets else "filler", "claim": c,
                        "_cid": real[c]["_cid"]} for c in chunk]
            fm = {k: v for k, v in forged.items() if k not in ("batch", "batch_state", "_case")}
            fm.update({"batch": label, "role": "forged", "_cid": fcid})
            members.insert(rnd.randrange(len(members) + 1), fm)
            for m in members:
                m.update({"_case": recheck_case(label, m["_cid"]), "state": "open", "verdict": None,
                          "file_sha256": None})
                if m["role"] == "forged":
                    img, prompt = fimg, fprompt
                else:
                    _, img, prompt = cases_now.get(m["claim"]) or _case_of(real[m["claim"]], leaves, titles, ar, fetch)
                writes.append((m["_case"], prompt, img, label))
                if m["role"] == "target":
                    real[m["claim"]]["rechecks"][-1]["rounds"].append(
                        {"batch": label, "_case": m["_case"], "_cid": m["_cid"], "state": "open", "verdict": None})
            ledger += members
            stats["new_batches"] += 1
    stats["cases_written"] = len(writes)

    # (٥) الاستعادةُ الصريحة
    back: list[tuple[str, dict]] = []
    for c in restore or []:
        r = real.get(c)
        rq = ((r or {}).get("rechecks") or [None])[-1]
        if not r or not rq or rq.get("state") != "accepted" or r.get("verdict") != "correct" or not audit._recheck_ok(r):
            raise SystemExit(f"✗ {c}: لا تُستعاد — لا مراجعةَ مقبولةً بحكمين متّفقين «correct» من دفعتين موثوقتين")
        back.append((c, rq))

    if dry_run:
        print(f"تجربةٌ جافّة (لا كتابة) — مراجعة {pack}: {json.dumps(stats, ensure_ascii=False)}")
        return stats
    if back:
        stats["restored"] = _restore_claims(back, base, rank)
    for cid, prompt, img, label in writes:
        write_case(d, cid, prompt, img, batch=label)
    _write(path, head, rows)
    if ledger:
        _write(lpath, lhead, ledger)
    print(f"✓ مراجعةُ التعداد {path.name}: {json.dumps(stats, ensure_ascii=False)}")
    for c, r in sorted(real.items()):
        for rq in r.get("rechecks") or []:
            if rq["state"] == "open" or rq.get("closed") == today:
                done = sum(1 for x in rq["rounds"] if x.get("state") == "trusted")
                print(f"  {c}: {rq['state']} · الحكمُ الأوّل {rq['prior'].get('verdict')} · دوراتٌ موثوقة {done}/"
                      f"{RECHECK_ROUNDS} ({', '.join(x['batch'] + ':' + str(x.get('state')) for x in rq['rounds'])})"
                      + (f" ⇒ {rq.get('verdict')}" if rq["state"] == "accepted" else ""))
    return stats


def _locus_page(claim: str, base: Path | None = None):
    """صفحةُ الموضع الأوّل للدعوى في المدوّنة اليوم (ولو كانت مسألتُها محجوبة)، أو None إن لم تُعرف."""
    from .claims import load
    c = load(base or ROOT / "claims")
    k = c.entities.get(claim) or {}
    loc = c.entities.get((k.get("locus_ids") or [""])[0]) or {}
    return loc.get("page")


def _restore_claims(back: list[tuple[str, dict]], base: Path | None, rank: bool) -> int:
    """يعيد الدعاوى المتقاعدة إلى `active` بسطر تاريخٍ يسمّي المراجعة، ثم يُعاد احتسابُ الرتب (‏`trust.reindex`)."""
    root = base or ROOT / "claims"
    want = dict(back)
    done = 0
    for f in sorted(root.rglob("*.jsonl")):
        rows = [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines() if x.strip()]
        touched = False
        for e in rows:
            if e.get("entity") != "Claim" or e.get("id") not in want:
                continue
            if e.get("status") != "retired":
                print(f"→ {e['id']}: ليست متقاعدة ({e.get('status')}) — لا استعادة")
                continue
            rq = want[e["id"]]
            e["status"] = "active"
            e.setdefault("history", []).append(
                f"{time.strftime('%Y-%m-%d')} استُعيدت: مراجعةُ التعداد البصريّ (D-152) قبلت «correct» بحكمين متّفقين "
                f"من دفعتين موثوقتين ({', '.join(x['batch'] for x in rq['rounds'] if x.get('state') == 'trusted')}) "
                f"بدل الحكم الأوّل «{rq['prior'].get('verdict')}» ({rq['prior'].get('batch')}) — {rq['reason']}")
            touched = True
            done += 1
        if touched:
            f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    if done and rank:
        from .trust import reindex
        reindex(base)
    return done


MODEL_TAG = FILE_AUDITOR_MODEL


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    cmd, args = argv[0], argv[1:]
    opts = {a: b for a, b in zip(args, args[1:]) if a.startswith("--")}
    if cmd == "sample":
        sample(args[0], int(opts.get("--n", 0)), int(opts.get("--seed", 1)))
    elif cmd == "census":
        prov = opts.get("--provider")
        census(args[0], Path(prov) if prov else None, dry_run="--dry-run" in args,
               refresh_neighbors="--refresh-neighbors" in args)
    elif cmd == "census-recheck":
        prov = opts.get("--provider")
        ids = [x for x in (opts.get("--claims") or "").split(",") if x]
        back = [x for x in (opts.get("--restore") or "").split(",") if x]
        census_recheck(args[0], ids, opts.get("--reason", ""), back, Path(prov) if prov else None,
                       dry_run="--dry-run" in args, build="--open-only" not in args,
                       refresh_neighbors="--refresh-neighbors" in args)
    elif cmd == "cycle":
        # ⛔ لا يُرجع رمزَ فشلٍ حين لا تجتاز الورقة: عدمُ الاجتياز حكمٌ صحيح، والبوّابةُ
        # تمنع الشحنَ وحدَها. ولو أفشل الخطَّ اليوميّ لأوقف خطواتٍ لا علاقةَ لها بالتدقيق.
        cycle(args[0], int(opts.get("--limit", 0)), force="--force" in args)
    elif cmd == "leaves":
        need = leaves_needed(args[0])
        for x in need:
            shown = x["path"].relative_to(ROOT) if x["path"].is_relative_to(ROOT) else x["path"]
            print(f"{'✓' if x['have'] else '·'}\t{x['leaf']}\t{x['claims']}\t{shown}")
        have = sum(1 for x in need if x["have"])
        print(f"— {len(need)} ورقة مطلوبة لدعاوى {args[0]} النشطة: موجودٌ {have} وناقصٌ {len(need) - have}")
    elif cmd == "fetch-leaves":
        # D-293: ‏`--leaves`: أوراقٌ بعينها (انظر `named_leaves`) — وبلا حزمةٍ تُجلب هي وحدها
        pack = args[0] if args and not args[0].startswith("--") else None
        named = None
        if "--leaves" in opts:
            try:
                named = named_leaves(opts["--leaves"])
            except ValueError as e:
                print(f"✗ {e}")
                return 2
        if pack is None:
            if named is None:
                print(__doc__)
                return 2
            fetch_leaves("", int(opts.get("--workers", WORKERS)), int(opts.get("--timeout", 60)),
                         float(opts.get("--deadline", 600)), need=named)
            return 0
        # ‏`--held`: أوراقُ المسائل المحجوبة أيضاً (انظر `held_pool`) — للجلب وحده
        need = None
        if "--held" in args:
            need = leaves_needed(args[0])
            have = {(x["archive"], x["leaf"]) for x in need}
            need += [x for x in leaves_needed(args[0], pool=held_pool(args[0]))
                     if (x["archive"], x["leaf"]) not in have]
            # D-274: وعيّنةُ شاهد الترقيم بالصورة لكتب دلائل في الباب (جزءٌ لم يُقَس نصُّه) — للجلب وحده
            from .dalail_store import witness_leaves
            need += witness_leaves(args[0])
        if named:
            need = need if need is not None else leaves_needed(pack)
            have = {(x["archive"], x["path"]) for x in need}
            need += [x for x in named if (x["archive"], x["path"]) not in have]
        fetch_leaves(args[0], int(opts.get("--workers", WORKERS)), int(opts.get("--timeout", 60)),
                     float(opts.get("--deadline", 600)), need=need)
    elif cmd in ("run", "report"):
        p = Path(args[0])
        p = p if p.exists() else AUDITS / args[0]
        if cmd == "run":
            run(p, int(opts.get("--limit", 0)))
        else:
            return 0 if report(p, log="--read-only" not in args)["pass"] else 1
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
