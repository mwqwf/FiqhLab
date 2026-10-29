"""D-215: كتبُ الاختيار — جزمُ المؤلّف أو ترجيحُه قولٌ له، ونقلُه عن «شيخنا/شيخ الإسلام» قولٌ لشيخه (INV-03 · D-135).

- مصدرٌ دورُه `ikhtiyar` وليس `madhhab_text` («زاد المعاد») يُلحق بموجّه استخراجه نصٌّ مشروط، وكلُّ مصدرٍ سواه موجّهاه
  بايتاً بايتاً كما كانا (بصماتُ القوالب والموجّهات المنتَجة قيست على `extract.py` قبل التعديل، 2026-10-28)؛
- والقائلُ يُطبَّع بأيّ رسمٍ أعاده النموذج إلى قائلٍ ثابتٍ ومعرّفِ عالِم، ولا يُطبَّع ما ليس صوتاً؛
- والمدقّقُ يُسأل عن الصوتين سؤالَهما في الاستخراج والإصلاح وإعادة الاستخراج؛
- والقولُ `other` لا يتجاوز R2، وحارسُ الاتّساق يرى تناقضَ القائل الثابت ولا يرى بين الصوتين تناقضاً؛
- ومدخلُ «زاد المعاد» في `books.json` بنطاق `ikhtiyar` وحده، ولا يُوسم منجزاً إلا وقطعُ نطاقه كلُّها مكتوبة.

النماذجُ عملاءُ زائفون: لا شبكة، ونتحقّق ممّا سُئل عنه فعلاً.
"""
import copy
import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import books, extract, lint_claims, trust
from fiqhlab_factory.claims import ROOT, load
from fiqhlab_factory.trust import GENERIC_HOLDER, compute_rank, load_store, verified_loci
from fiqhlab_factory.arabic import normalize

# بصماتٌ قيست على `extract.py` قبل D-215: القوالبُ الستّة، والموجّهاتُ المنتَجة لكلّ صنفٍ قائم (نسبةٌ · تقريرٌ لكلّ مذهب)،
# ونداءاتُ المحقّق المجمَّعة لمسألةٍ مختلطة (نسبةٌ وتقرير) — فكلُّ مصدرٍ سوى كتب الاختيار يسأل ما كان يسأله حرفاً
FROZEN_TEMPLATES = {
    "EXTRACT_PROMPT": "0e577a434a5bcd04aeb3e3fa49b887a2f380e2d48f4ad0f527fb302313a3a0bf",
    "VERIFY_PROMPT": "4669ac52d2e35141dd2e7def72607661411b48792e544b336d94a4f19a74c37f",
    "VERIFY_BATCH_PROMPT": "37a92657c48c01e70448d14e45faf74e27e542680cceea9251c8b7876b85dd05",
    "TAQRIR_NOTE": "d4f371a15668343e9453a736b9e0bb0e2d11113f2277716f4e39f9b165452f0e",
    "VERIFY_TAQRIR_PROMPT": "45bd59867a7c68c4f21b9961e0c10448468ffdeb6e7e32bb087cf313d6a74861",
    "VERIFY_TAQRIR_BATCH_PROMPT": "ec4a34d9312f5ef8bf084db4fc14bbe76199c12de94e2294e183b1f355fd5daf",
}
FROZEN_EXTRACT = {  # extract_prompt(title="ك", text="ن {x}", taqrir=…)
    "": "1d97c4049c34dd26d9c26e5be17b63ca14183b2a85d4ea24b42a7009f5d300e3",
    "hanafi": "f3f858a59960bb4fd1538cf167003a523c631e046be60e489a70857aefa193c9",
    "maliki": "e63ac448246697c3d528e73aa11e5d6fc5137c5b13de947271c0d3f3dc33cf15",
    "shafii": "7a3d580329f7e79ddea1b19cb2943336a4638d4fdee22b0935d244446b47b63a",
    "hanbali": "c03d4380d64037a3b8a002b77b858638d2d4bfd1ac338f650164aa8ce972af43",
}
FROZEN_VERIFY = {"": "636cb5f39f8628649bab95dccfc132776953287f94fe0180f5c94e910eda6db2",
                 "maliki": "98b843972ec4c351b0ea99e8b7d90ee4f68f327dc1911efd56d7ba6e9a942915"}
FROZEN_BATCH_CALLS = "1dd33b33b23651301a321dac58d1eb8a42ff4d2e478804a63c93e4a9ea68215b"

KW = dict(title="ك", excerpt="مقتطف", who="مالك", question="س؟", hukm="WAJIB", cond="ولا قيد مع هذا القول.")
ZAD_ID = "src:zad-al-maad"
KITAB = "كتاب الطهارة والصلاة"
OWN_HOLDER = "ابن القيّم (زاد المعاد)"
SHAYKH_HOLDER = "ابن تيمية (زاد المعاد)"

ZAD = {"entity": "Source", "id": ZAD_ID, "title": "زاد المعاد في هدي خير العباد", "author": "ابن قيم الجوزية",
       "death_ah": 751, "role": ["ikhtiyar", "comparative", "dalil"], "edition": "ط", "text_origin": "author",
       "license": "public-domain", "shippable_text": True}
BIDAYA = {"entity": "Source", "id": "src:bidayat-al-mujtahid", "title": "بداية المجتهد", "author": "ابن رشد",
          "role": ["comparative"], "edition": "ط", "text_origin": "author", "license": "public-domain",
          "shippable_text": True}


def _name(alim, ar, en):
    key = f"text:alim.{alim.split(':', 1)[1]}"
    return [{"entity": "Text", "id": f"{key}.{lang}", "key": key, "owner_ref": alim, "kind": "name", "lang": lang,
             "level": "student", "body": body, "provenance": "human", "source_lang": "ar"}
            for lang, body in (("ar", ar), ("en", en))]


ALIMS = ([{"entity": "Alim", "id": "alim:ibn-al-qayyim", "name_key": "text:alim.ibn-al-qayyim", "era": "mutaqaddim",
           "death_ah": 751, "affiliation": "hanbali"}] + _name("alim:ibn-al-qayyim", "ابن قيم الجوزية", "Ibn al-Qayyim")
         + [{"entity": "Alim", "id": "alim:ibn-taymiyya", "name_key": "text:alim.ibn-taymiyya", "era": "mutaqaddim",
             "death_ah": 728, "affiliation": "hanbali"}] + _name("alim:ibn-taymiyya", "ابن تيمية", "Ibn Taymiyya"))
BAB = [{"entity": "Bab", "id": "bab:salah", "name_key": "text:bab.salah"},
       {"entity": "Text", "id": "text:bab.salah.ar", "key": "text:bab.salah", "owner_ref": "bab:salah", "kind": "name",
        "lang": "ar", "level": "student", "body": "الصلاة", "provenance": "human", "source_lang": "ar"}]

# جملٌ على نسق «زاد المعاد» ص50 (حكايةُ أحمد والنقلُ عن «شيخنا» ووصفُ الهدي من نصّها، وجملتا الجزم على أسلوبه)
AHMAD_EX = "قال الامام أحمد من قال ان التيمم الى المرفقين فانما هو شيء زاده من عنده"
OWN_EX = "والصواب أن المسح على الخفين أفضل لمن كانت قدماه في الخف"
OWN2_EX = "والصحيح أنه لا ينزع الخف ليغسل قدميه بل يمسح عليه"
SHAYKH_EX = "وان كانت مكشوفتين غسل القدمين ولم يلبس الخف ليمسح عليه وهذا أعدل الأقوال قاله شيخنا"
SHAYKH2_EX = "وقال شيخ الإسلام ابن تيمية لا يستحب لبس الخف ليمسح عليه"
HADY_EX = "كان صلى الله عليه وسلم يتيمم بضربة واحدة للوجه والكفين"
PAGE = " * ".join(["فصل في هديه صلى الله عليه وسلم في المسح على الخفين", AHMAD_EX, OWN_EX, OWN2_EX, SHAYKH_EX,
                   SHAYKH2_EX, HADY_EX])
Q_AR = "هل المسح على الخفين أفضل من غسل القدمين؟"
QADAM = {"key": "qadam", "type": "enum", "values": ["khuff", "makshuf"], "ar": "حال القدمين", "en": "Feet",
         "values_ar": {"khuff": "في الخف", "makshuf": "مكشوفتان"}, "values_en": {"khuff": "in socks", "makshuf": "bare"}}


def qawl(ex, holder, hukm="MANDUB", madhhab="other", cond=None):
    return {"madhhab": madhhab, "holder": holder, "hukm": hukm, "conditions": cond or {"const": True}, "excerpt": ex,
            "page": 50}


def masala(key, aqwal, variables=None):
    return {"key": key, "title_ar": "الأفضل من المسح والغسل", "question_ar": Q_AR, "variables": variables or [],
            "aqwal": aqwal}


def _sha(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def _write(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def _rows(path: Path) -> list[dict]:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


def _registry() -> dict[str, dict]:
    return {r["id"]: r for r in _rows(ROOT / "claims" / "common" / "sources.jsonl")}


class FakeExt:
    def __init__(self, masail):
        self.masail, self.prompts = masail, []

    def ask(self, prompt, tag=""):
        self.prompts.append(prompt)
        return {"masail": copy.deepcopy(self.masail)}, "fake-extractor"


class FakeVer:
    """يوافق على كلّ قولٍ يُسأل عنه وحده؛ والدفعةُ تردّ فارغةً فيُسأل عن كلّ بندٍ منفرداً (المسارُ القديم)."""

    def __init__(self):
        self.asked: list[tuple[str, str]] = []

    def ask(self, prompt, tag=""):
        self.asked.append((tag, prompt))
        if "batch" in tag:
            return {"verdicts": []}, "fake-verifier"
        return {"agree": True, "condition_supported": None, "why": "نعم"}, "fake-verifier"


class Workspace:
    """جذرٌ مؤقّت فيه سجلُّ المصادر والعالِمَين ومخزنُ «زاد المعاد» (ص50)، ويشغّل `extract.run` بعميلين زائفين."""

    def __init__(self, case: unittest.TestCase, source=ZAD):
        tmp = tempfile.TemporaryDirectory()
        case.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.set_source(source)
        self.segs = [{"path": [KITAB], "page": 50, "leaf": 50, "origin": "author", "text": PAGE}]
        _write(self.root / "store" / "zad-al-maad.jsonl", self.segs)

    def set_source(self, source):
        self.source = source
        _write(self.root / "claims" / "common" / "sources.jsonl", [source] + ALIMS + BAB)

    def run(self, masail, scope=extract.IKHTIYAR_SCOPE):
        ext, ver = FakeExt(masail), FakeVer()
        with mock.patch.object(extract, "ROOT", self.root), \
                mock.patch.object(extract, "load_store", lambda sid: self.segs), \
                mock.patch.object(extract, "Client",
                                  lambda models, **kw: ext if models is extract.EXTRACTOR else ver):
            stats = extract.run("salah", ZAD_ID, KITAB, scope=scope)
        return stats, ext, ver

    def chunk_path(self, scope=extract.IKHTIYAR_SCOPE) -> Path:
        return self.root / "claims" / "salah" / f"{extract.part_name(ZAD_ID, 50, scope)}.jsonl"

    def qawls(self, scope=extract.IKHTIYAR_SCOPE) -> dict[str, dict]:
        return {r["id"]: r for r in _rows(self.chunk_path(scope)) if r["entity"] == "Qawl"}

    def corpus(self):
        return load(self.root / "claims")

    def dup_log(self):
        p = self.root / "qa" / extract.DUPLICATES_LOG
        return _rows(p) if p.exists() else []


def zad_voices():
    return extract.ikhtiyar_voices(ZAD)


# ═══ ١. غيرُ كتب الاختيار بايتاً بايتاً ═══════════════════════════════════════════════════════════════════════

class OtherSourcesByteForByte(unittest.TestCase):
    def test_six_templates_unchanged(self):
        for name, digest in FROZEN_TEMPLATES.items():
            self.assertEqual(digest, _sha(getattr(extract, name)), name)

    def test_produced_prompts_unchanged(self):
        for taq, digest in FROZEN_EXTRACT.items():
            self.assertEqual(digest, _sha(extract.extract_prompt(title="ك", text="ن {x}", taqrir=taq)), taq)
            self.assertEqual(digest, _sha(extract.extract_prompt(title="ك", text="ن {x}", taqrir=taq, ikhtiyar=None)))
        for taq, digest in FROZEN_VERIFY.items():
            self.assertEqual(digest, _sha(extract.verify_prompt(**KW, taqrir=taq)), taq)
            self.assertEqual(digest, _sha(extract.verify_prompt(**KW, taqrir=taq, ikhtiyar="")), taq)

    def test_batch_calls_unchanged_for_plain_and_taqrir(self):
        def item(q, t=""):
            return {"qid": q, "shown": "نص " + q, "who": "مالك", "hukm": "WAJIB", "cond_line": "ولا قيد مع هذا القول.",
                    "taqrir": t}
        ver = FakeVer()
        extract.batch_verdicts(ver, title="ك", question="س؟", tag="t",
                               items=[item("qawl:p.a.maliki"), item("qawl:p.a.shafii"), item("qawl:p.a.maliki.2", "maliki"),
                                      item("qawl:p.a.maliki.3", "maliki")])
        self.assertEqual(FROZEN_BATCH_CALLS, _sha(json.dumps(ver.asked, ensure_ascii=False)))

    def test_every_registry_source_but_the_ikhtiyar_books_asks_as_before(self):
        """كلُّ مصدرٍ في السجلّ الحقيقيّ: الموجّهُ الذي يبنيه `run` = بصمةُ صنفه قبل D-215 (نسبةٌ أو تقريرُ مذهبه)."""
        for sid, src in _registry().items():
            if src.get("entity") != "Source" or extract.is_ikhtiyar_source(src):
                continue
            got = extract.extract_prompt(title="ك", text="ن {x}", taqrir=extract.taqrir_madhhab(src),
                                         ikhtiyar=extract.ikhtiyar_voices(src))
            self.assertEqual(FROZEN_EXTRACT[extract.taqrir_madhhab(src)], _sha(got), sid)
            self.assertIsNone(extract.ikhtiyar_voices(src), sid)


# ═══ ٢. أيُّ المصادر كتبُ اختيار، وقائلاها الثابتان مشتقّان من السجلّ ═════════════════════════════════════════

class WhichSourcesAreIkhtiyarBooks(unittest.TestCase):
    def test_role_rule(self):
        self.assertTrue(extract.is_ikhtiyar_source(ZAD))
        self.assertFalse(extract.is_ikhtiyar_source({**ZAD, "role": ["ikhtiyar", "madhhab_text"]}))  # كالإنصاف: تقرير
        self.assertFalse(extract.is_ikhtiyar_source(BIDAYA))
        self.assertFalse(extract.is_ikhtiyar_source(None))
        self.assertIsNone(extract.ikhtiyar_voices(BIDAYA))
        self.assertIsNone(extract.ikhtiyar_voices({**ZAD, "id": "src:x"}))   # كتابُ اختيارٍ بلا صوت: لا يُخمَّن

    def test_repo_registry(self):
        """السجلّ الحقيقيّ (2026-10-28): أربعةُ كتب اختيار، و«زاد المعاد» وحده بصوتين؛ و«الإنصاف» كتابُ مذهبٍ (تقرير)."""
        reg = {sid: s for sid, s in _registry().items() if s.get("entity") == "Source"}
        self.assertEqual({"src:zad-al-maad", "src:al-ikhtiyarat-al-fiqhiyya", "src:majmuat-fatawa-ibn-taymiyya",
                          "src:ilam-al-muwaqqiin"}, {sid for sid, s in reg.items() if extract.is_ikhtiyar_source(s)})
        self.assertEqual({ZAD_ID}, {sid for sid, s in reg.items() if extract.ikhtiyar_voices(s)})
        self.assertEqual("hanbali", extract.taqrir_madhhab(reg["src:al-insaf"]))
        self.assertFalse(extract.is_ikhtiyar_source(reg["src:al-insaf"]))

    def test_fixed_holders_derive_from_the_registry(self):
        """صاحبُ الاختيار هو مؤلّفُ المصدر: اسمُ عالِمه في السجلّ = `Source.author`، والعالِمان كيانا `Alim`، والكتابُ صدرُ عنوانه."""
        reg = _registry()
        names = {r["owner_ref"]: r["body"] for r in reg.values()
                 if r.get("entity") == "Text" and r.get("kind") == "name" and r.get("lang") == "ar"}
        for sid, voices in extract.IKHTIYAR_VOICES.items():
            src = reg[sid]
            self.assertTrue(extract.is_ikhtiyar_source(src), sid)
            own = voices["own"]
            self.assertEqual(src["author"], names[own.alim], sid)
            self.assertTrue(normalize(src["title"]).startswith(normalize(own.book)), sid)
            for v in voices.values():
                self.assertEqual("Alim", reg[v.alim]["entity"], v.alim)
                self.assertEqual(f"{v.name} ({v.book})", v.holder)
                self.assertIs(v, extract.ikhtiyar_holder(v.holder, voices))   # القائلُ الثابت يُطبَّع إلى نفسه
                self.assertIs(v, extract.VOICE_OF_HOLDER[v.holder])
                self.assertIsNone(GENERIC_HOLDER.match(normalize(v.holder)))   # قائلٌ معيَّن لا «قيل»
        self.assertEqual((OWN_HOLDER, "alim:ibn-al-qayyim"), (zad_voices()["own"].holder, zad_voices()["own"].alim))
        self.assertEqual((SHAYKH_HOLDER, "alim:ibn-taymiyya"),
                         (zad_voices()["shaykh"].holder, zad_voices()["shaykh"].alim))


# ═══ ٣. موجّهُ الاستخراج لكتاب الاختيار ═════════════════════════════════════════════════════════════════════

class ZadExtractPrompt(unittest.TestCase):
    def plain(self, title="ك", text="ن"):
        return extract.EXTRACT_PROMPT.format(title=title, madhhabs="|".join(extract.MADHHABS),
                                             hukms="|".join(extract.HUKMS), sababs="|".join(extract.SABABS), text=text)

    def test_note_inserted_before_the_answer_line_and_nothing_else_changes(self):
        p = extract.extract_prompt(title="ك", text="ن", ikhtiyar=zad_voices())
        note = extract.ikhtiyar_note(zad_voices())
        self.assertIn(note, p)
        self.assertEqual(self.plain(), p.replace(note, "", 1))         # الباقي هو القالبُ القديم حرفاً
        self.assertLess(p.index(note), p.index("أعد JSON فقط"))
        self.assertIn("لا تضع مذهباً إلا إذا سمّى النص إمامه نفسه", p)  # القيدُ العامّ باقٍ لما يحكيه عن غيره
        for must in (f'holder = "{OWN_HOLDER}"', f'holder = "{SHAYKH_HOLDER}"', 'madhhab = "other"', "«شيخنا»",
                     "«شيخ الإسلام»", "«والصواب…»", "«قلت…»", "«والذي نختاره…»", "وصفُ هدي النبيّ ﷺ", "دليلٌ لا قول",
                     "رتّب عليه المؤلّفُ حكماً جازماً", "يبقى على القيد أعلاه", "حرفيٌّ", "ابن القيّم"):
            self.assertIn(must, note)

    def test_braces_in_the_text_survive(self):
        self.assertTrue(extract.extract_prompt(title="ك", text="{a}", ikhtiyar=zad_voices()).rstrip().endswith("{a}"))

    def test_book_without_a_shaykh(self):
        voices = {"own": extract.Voice("own", "فلان", "فلان (كتاب)", "alim:x", "كتاب", "فلان", "")}
        note = extract.ikhtiyar_note(voices)
        self.assertIn('holder = "فلان (كتاب)"', note)
        self.assertNotIn("شيخنا", note)
        self.assertNotIn("شيخه", note)


# ═══ ٤. تطبيعُ القائل ════════════════════════════════════════════════════════════════════════════════════════

# الرسومُ المقيسة في قطع «زاد المعاد» الاثنتين والعشرين بالموجّه العامّ (main ‏d01fe6c): ثلاثةُ أقوالٍ للمؤلّف بقائلين،
# وثمانيةٌ لشيخه بستّة — من 144 قولاً في 68 مسألة
MEASURED_OWN = ("المصنف (ابن القيم)", "ابن القيم (بيان السنة النبوية)")
MEASURED_SHAYKH = ("شيخنا", "شيخنا (ابن تيمية)", "أبو العباس بن تيمية", "ابن تيمية", "شيخ الإسلام ابن تيمية",
                   "شيخ الإسلام ابن تيمية (شيخنا)")
OWN_SPELLINGS = ("ابن القيم", "ابن القيّم", "ابنُ القَيِّم", "ابن قيم الجوزية", "ابن القيم الجوزية", "شمس الدين ابن القيم",
                 "الإمام ابن القيم رحمه الله", "العلامة ابن قيم الجوزية", "المصنف", "المصنّف رحمه الله", "المؤلف",
                 "المؤلف ابن القيم", "قلت", "«قلت»", "صاحب زاد المعاد", "صاحب الكتاب", OWN_HOLDER) + MEASURED_OWN
SHAYKH_SPELLINGS = ("شيخ الإسلام", "ابن تيمية", "أبو العباس ابن تيمية", "شيخنا أبو العباس", "شيخنا شيخ الإسلام",
                    "شيخ الإسلام تقي الدين", "قاله شيخنا", "وقال شيخ الإسلام", "وشيخنا", "شيخنا رحمه الله",
                    "شيخ الإسلام ابن تيمية قدّس الله روحه", "الشيخ ابن تيمية", "ابن تيمية (الاختيارات للبعلي)",
                    SHAYKH_HOLDER) + MEASURED_SHAYKH
# ما ليس صوتاً يبقى كما أعاده النموذج: حكايةٌ عن غيره، وشيخٌ آخر، وكنيةٌ يشترك فيها غيرُه، وقائلان معاً
NOT_A_VOICE = ("الشافعي", "أحمد", "الإمام أحمد", "أصحاب أحمد", "قيل", "الجمهور", "", None, "تقرير المؤلف في المذهب",
               "شيخنا أبو الحجاج المزي", "شيخ الإسلام الهروي", "أبو العباس بن سريج", "أبو العباس", "تقي الدين",
               "الشيخ", "المصنف وشيخه", "ابن القيم وشيخه ابن تيمية")


class HolderNormalization(unittest.TestCase):
    def test_author_by_any_spelling(self):
        for s in OWN_SPELLINGS:
            v = extract.ikhtiyar_holder(s, zad_voices())
            self.assertEqual(("own", OWN_HOLDER, "alim:ibn-al-qayyim"), (v and v.role, v and v.holder, v and v.alim), s)

    def test_shaykh_and_shaykh_al_islam_are_ibn_taymiyya(self):
        for s in SHAYKH_SPELLINGS:
            v = extract.ikhtiyar_holder(s, zad_voices())
            self.assertEqual(("shaykh", SHAYKH_HOLDER, "alim:ibn-taymiyya"), (v and v.role, v and v.holder, v and v.alim), s)

    def test_others_are_left_as_returned(self):
        for s in NOT_A_VOICE:
            self.assertIsNone(extract.ikhtiyar_holder(s, zad_voices()), s)

    def test_no_voices_outside_ikhtiyar_books(self):
        for s in OWN_SPELLINGS + SHAYKH_SPELLINGS:
            self.assertIsNone(extract.ikhtiyar_holder(s, None), s)
            self.assertIsNone(extract.ikhtiyar_holder(s, extract.ikhtiyar_voices(BIDAYA)), s)

    def test_exact_lookup_for_queue_items(self):
        """الإصلاحُ وإعادةُ الاستخراج يقرآن القائلَ الثابت حرفاً (طبّعه الاستخراجُ قبل أن يقيّد البند)."""
        self.assertEqual("own", extract.voice_of(OWN_HOLDER, zad_voices()).role)
        self.assertIsNone(extract.voice_of("شيخنا", zad_voices()))
        self.assertIsNone(extract.voice_of(OWN_HOLDER, None))


# ═══ ٥. سؤالُ المدقّق ════════════════════════════════════════════════════════════════════════════════════════

class VerifierQuestion(unittest.TestCase):
    def test_own_voice(self):
        p = extract.verify_prompt(**KW, ikhtiyar=OWN_HOLDER)
        for must in ("كتابُ اختيار", "يختار المؤلّفُ (ابن القيّم)", "اختياراً للمؤلّف نفسه", "بلا نسبةٍ إلى غيره",
                     "لا تشترط أن يسمّي المقتطفُ المؤلّفَ", "وصفاً لهدي النبيّ ﷺ", "شيخِه أو إمامٍ", "ابن تيمية"):
            self.assertIn(must, p)
        self.assertNotIn("ينسب الكتاب إلى", p)

    def test_shaykh_voice(self):
        p = extract.verify_prompt(**KW, ikhtiyar=SHAYKH_HOLDER)
        for must in ("ينقل المؤلّفُ عن شيخه (ابن تيمية)", "نقلاً عن شيخ المؤلّف (ابن تيمية: «شيخنا» أو «شيخ الإسلام»)",
                     "المؤلّفِ نفسِه أو إمامٍ"):
            self.assertIn(must, p)
        self.assertNotIn("ينسب الكتاب إلى", p)

    def test_unknown_fixed_holder_is_loud(self):
        with self.assertRaises(KeyError):
            extract.verify_prompt(**KW, ikhtiyar="شيخنا")

    def item(self, qid, ikh=""):
        return {"qid": qid, "shown": "نص " + qid, "who": "x", "hukm": "MANDUB", "cond_line": "ولا قيد مع هذا القول.",
                "taqrir": "", "ikhtiyar": ikh}

    def test_mixed_masala_plain_calls_unchanged_then_ikhtiyar_batch(self):
        ver = FakeVer()
        plain = [self.item("qawl:p.a.shafii"), self.item("qawl:p.a.hanbali")]
        extract.batch_verdicts(ver, title="ك", question="س؟", tag="t",
                               items=plain + [self.item("qawl:p.a.other", OWN_HOLDER),
                                              self.item("qawl:p.a.other.2", SHAYKH_HOLDER)])
        self.assertEqual(["verify-batch:qawl:p.a", "verify:qawl:p.a.shafii", "verify:qawl:p.a.hanbali",
                          "verify-ikhtiyar-batch:qawl:p.a", "verify-ikhtiyar:qawl:p.a.other",
                          "verify-ikhtiyar:qawl:p.a.other.2"], [t for t, _ in ver.asked])
        old_listed = "\n".join(f"[{it['qid']}] المقتطف: «{it['shown']}» — الدعوى: ينسب الكتاب إلى «{it['who']}» أن الحكم: "
                               f"{it['hukm']}. {it['cond_line']}" for it in plain)
        self.assertEqual(extract.VERIFY_BATCH_PROMPT.format(title="ك", question="س؟", items=old_listed), ver.asked[0][1])
        batch = ver.asked[3][1]
        self.assertIn("[qawl:p.a.other] المقتطف: «نص qawl:p.a.other» — الدعوى: يختار المؤلّفُ (ابن القيّم) أن الحكم: MANDUB",
                      batch)
        self.assertIn("الدعوى: ينقل المؤلّفُ عن شيخه (ابن تيمية) أن الحكم", batch)
        self.assertIn("أو كان اختياراً للمؤلّف والدعوى تنسبه إلى شيخه أو العكس", batch)
        self.assertIn("اختياراً للمؤلّف نفسه", ver.asked[4][1])
        self.assertIn("نقلاً عن شيخ المؤلّف", ver.asked[5][1])

    def test_masala_without_voices_makes_the_same_calls(self):
        ver = FakeVer()
        extract.batch_verdicts(ver, title="ك", question="س؟", items=[self.item("qawl:p.a.shafii")], tag="t")
        self.assertEqual([("verify:qawl:p.a.shafii", extract.VERIFY_PROMPT.format(
            title="ك", excerpt="نص qawl:p.a.shafii", who="x", question="س؟", hukm="MANDUB",
            cond="ولا قيد مع هذا القول."))], ver.asked)


# ═══ ٦. شوطٌ بنموذجين زائفين على صفحةٍ من «زاد المعاد» ════════════════════════════════════════════════════════

class ZadRun(unittest.TestCase):
    """أحمدُ محكيٌّ كما كان، و«ابن القيم» (والنموذجُ وسمه حنبليّاً) قولٌ للمؤلّف، و«شيخنا (ابن تيمية)» قولٌ لشيخه."""

    def setUp(self):
        self.ws = Workspace(self)
        self.stats, self.ext, self.ver = self.ws.run([masala("masah", [
            qawl(AHMAD_EX, "الإمام أحمد", "MUNTAFI", "hanbali"),
            qawl(OWN_EX, "ابن القيم", "MANDUB", "hanbali"),
            qawl(SHAYKH_EX, "شيخنا (ابن تيمية)", "MANDUB")])])
        self.qawls = self.ws.qawls()
        self.rows = _rows(self.ws.chunk_path())

    def test_extract_prompt_carries_the_note(self):
        self.assertIn(extract.ikhtiyar_note(zad_voices()), self.ext.prompts[0])

    def test_chunk_name_and_ids_carry_the_scope(self):
        self.assertEqual("zad_al_maad.p50ikhtiyar.jsonl", self.ws.chunk_path().name)
        self.assertEqual({"qawl:salah.b50ikhtiyar.masah.hanbali", "qawl:salah.b50ikhtiyar.masah.other",
                          "qawl:salah.b50ikhtiyar.masah.other.2"}, set(self.qawls))

    def test_voices_get_fixed_holders_alim_and_other(self):
        own, sh = self.qawls["qawl:salah.b50ikhtiyar.masah.other"], self.qawls["qawl:salah.b50ikhtiyar.masah.other.2"]
        self.assertEqual(("other", OWN_HOLDER, "alim:ibn-al-qayyim", "MANDUB", "R1"),
                         (own["madhhab"], own["holder"], own["alim_id"], own["ruling"]["hukm"], own["trust"]))
        self.assertEqual(("other", SHAYKH_HOLDER, "alim:ibn-taymiyya"), (sh["madhhab"], sh["holder"], sh["alim_id"]))
        (k,) = [r for r in self.rows if r["entity"] == "Claim" and r["subject_ref"] == own["id"]]
        (loc,) = [r for r in self.rows if r["entity"] == "Locus" and r["id"] in k["locus_ids"]]
        self.assertEqual(OWN_EX, loc["excerpt"])                         # المقتطفُ حرفيٌّ من نصّ المخزن (INV-01)
        self.assertEqual(f"{OWN_HOLDER}: MANDUB", k["statement"])
        self.assertEqual(2, self.stats["ikhtiyar"])

    def test_hikaya_unchanged(self):
        q = self.qawls["qawl:salah.b50ikhtiyar.masah.hanbali"]
        self.assertEqual(("hanbali", "الإمام أحمد"), (q["madhhab"], q["holder"]))
        self.assertNotIn("alim_id", q)

    def test_verifier_asked_the_right_question_for_each(self):
        by_tag = dict(self.ver.asked)
        self.assertIn("ينسب الكتاب إلى «الإمام أحمد»", by_tag["verify:qawl:salah.b50ikhtiyar.masah.hanbali"])
        self.assertIn("اختياراً للمؤلّف نفسه", by_tag["verify-ikhtiyar:qawl:salah.b50ikhtiyar.masah.other"])
        self.assertIn("نقلاً عن شيخ المؤلّف", by_tag["verify-ikhtiyar:qawl:salah.b50ikhtiyar.masah.other.2"])
        self.assertIn("verify-ikhtiyar-batch:qawl:salah.b50ikhtiyar.masah", by_tag)

    def test_corpus_guards_pass_and_rank_never_exceeds_r2(self):
        c = self.ws.corpus()
        self.assertEqual([], c.errors)
        self.assertEqual([], trust.guard(c, self.ws.root / "store"))   # المواضع والرتب والاتّساق وحرّاس العلماء
        ok = verified_loci(c, self.ws.root / "store")
        for qid in ("qawl:salah.b50ikhtiyar.masah.other", "qawl:salah.b50ikhtiyar.masah.other.2"):
            self.assertEqual("R1", compute_rank(c, c.entities[qid], ok), qid)


class RankAndConsistency(unittest.TestCase):
    """`trust`: قولُ الاختيار other لا يتجاوز R2 (D-135)، وحارسُ الاتّساق يعدّ القائلَ الثابتَ قائلاً واحداً — بحقّ."""

    def run_masail(self, aqwal, variables=None, source=ZAD):
        ws = Workspace(self, source=source)
        ws.run([masala("masah", aqwal, variables)], scope=extract.IKHTIYAR_SCOPE if source is ZAD else "")
        return ws, ws.corpus()

    def test_second_author_lifts_to_r2_and_never_r3(self):
        ws, _ = self.run_masail([qawl(OWN_EX, "ابن القيم")])
        qid = "qawl:salah.b50ikhtiyar.masah.other"
        bseg = {"path": ["كتاب الطهارة"], "page": 7, "origin": "author", "text": "وقيل " + OWN_EX}
        _write(ws.root / "store" / "bidayat-al-mujtahid.jsonl", [bseg])
        loc, claim = extract.claim_rows(qid=qid, mid="masala:salah.b50ikhtiyar.masah", madhhab="other",
                                        holder=OWN_HOLDER, hukm="MANDUB", cond={"const": True}, excerpt=OWN_EX, page=7,
                                        seg=bseg, source_id=BIDAYA["id"], model="m", run="r", vmodel="v",
                                        verdict={"agree": True})[:2]
        chunk = ws.chunk_path()
        rows = _rows(chunk)
        for r in rows:
            if r.get("id") == qid:
                r["claims"].append(claim["id"])
        _write(chunk, rows + [loc, claim])
        _write(ws.root / "claims" / "common" / "sources.jsonl", [ZAD, BIDAYA] + ALIMS + BAB)
        c = ws.corpus()
        self.assertEqual([], c.errors)
        ok = verified_loci(c, ws.root / "store")
        self.assertEqual("R2", compute_rank(c, c.entities[qid], ok))   # مؤلّفان: ابنُ القيّم وابنُ رشد
        # ولو سُجّل «زاد المعاد» خطأً كتابَ مذهبٍ مذهبُه other: قولُ الاختيار لا يبلغ R3 «بحسب كتاب مذهبه» (D-135)
        c.entities[ZAD_ID] = {**c.entities[ZAD_ID], "role": ["madhhab_text", "ikhtiyar"], "madhhab": "other"}
        self.assertEqual("R2", compute_rank(c, c.entities[qid], ok))
        c.entities[qid] = {**c.entities[qid], "trust": "R3"}
        from fiqhlab_factory.ulama import guard as ulama_guard
        self.assertTrue(any(qid in e and "R3" in e for e in ulama_guard(c)))

    def test_one_fixed_holder_contradicting_itself_is_reported(self):
        _, c = self.run_masail([qawl(OWN_EX, "ابن القيم", "MANDUB"), qawl(OWN2_EX, "المصنف", "HARAM")])
        errs = trust.consistency(c)
        self.assertEqual(1, len(errs), errs)
        self.assertIn(f"«{OWN_HOLDER}»", errs[0])

    def test_two_spellings_of_the_shaykh_are_one_holder(self):
        """«شيخنا» و«شيخ الإسلام ابن تيمية» قائلٌ واحد: تناقضُهما يُرى بعد التطبيع، وكان يمرّ صامتاً قبله."""
        aqwal = [qawl(SHAYKH_EX, "شيخنا", "MANDUB"), qawl(SHAYKH2_EX, "شيخ الإسلام ابن تيمية", "MAKRUH")]
        _, c = self.run_masail(copy.deepcopy(aqwal))
        errs = trust.consistency(c)
        self.assertEqual(1, len(errs), errs)
        self.assertIn(f"«{SHAYKH_HOLDER}»", errs[0])
        _, before = self.run_masail(copy.deepcopy(aqwal), source={**ZAD, "role": ["comparative", "dalil"]})
        self.assertEqual([], trust.consistency(before))

    def test_author_and_shaykh_are_two_holders(self):
        _, c = self.run_masail([qawl(OWN_EX, "ابن القيم", "MANDUB"), qawl(SHAYKH2_EX, "شيخنا", "MAKRUH")])
        self.assertEqual([], trust.consistency(c))

    def test_different_conditions_are_not_a_contradiction(self):
        _, c = self.run_masail([qawl(OWN_EX, "ابن القيم", "MANDUB", cond={"var": "qadam", "op": "eq", "value": "khuff"}),
                                qawl(OWN2_EX, "ابن القيم", "HARAM", cond={"var": "qadam", "op": "eq", "value": "makshuf"})],
                               variables=[QADAM])
        self.assertEqual([], trust.consistency(c))


class HolderLint(unittest.TestCase):
    """حارسُ القائل (D-134): صوتُ المؤلّف بمعرّفه يُثبته كتابُه، وصوتُ الشيخ لقبُه في صفحته — وإلا عُلّم كغيره."""

    OWN, SHAYKH = "qawl:salah.b50ikhtiyar.masah.other", "qawl:salah.b50ikhtiyar.masah.other.2"

    def setUp(self):
        self.ws = Workspace(self)
        self.ws.run([masala("masah", [qawl(OWN_EX, "ابن القيم"), qawl(SHAYKH_EX, "شيخنا", "MAKRUH")])])
        self.c = self.ws.corpus()

    def holders(self, text=PAGE):
        return [h["qawl"] for h in lint_claims.holders(self.c, {("zad-al-maad", 50): [normalize(text)]}, "salah")]

    def test_both_voices_attested(self):
        self.assertEqual([], self.holders())

    def test_shaykh_needs_his_title_or_name_on_the_page(self):
        self.assertEqual([self.SHAYKH], self.holders(" * ".join([AHMAD_EX, OWN_EX])))
        self.assertEqual([], self.holders(" * ".join([OWN_EX, "وهذا اختيار شيخ الإسلام"])))
        self.assertEqual([self.SHAYKH], self.holders(" * ".join([OWN_EX, "قال أبو العباس بن سريج"])))  # كنيةٌ مشتركة

    def test_fixed_holder_without_its_alim_or_book_is_not_attested(self):
        own = self.c.entities[self.OWN]
        self.c.entities[self.OWN] = {k: v for k, v in own.items() if k != "alim_id"}
        self.assertIn(self.OWN, self.holders())
        self.c.entities[self.OWN] = {**own, "alim_id": "alim:ibn-taymiyya"}       # عالِمٌ آخر بقائل المؤلّف
        self.assertIn(self.OWN, self.holders())


# ═══ ٧. النطاقُ الجديد والتكرارُ والقطعُ القديمة ═══════════════════════════════════════════════════════════════

class NewScopeBesideOldChunks(unittest.TestCase):
    def test_rescope_writes_beside_the_old_chunk_and_dedupes_by_attribution_key(self):
        """القطعةُ القديمة بالموجّه العامّ («شيخنا» كما أعاده النموذج) لا تُمسّ؛ ومسألةٌ أقوالُها كلُّها قائمةٌ لا تُكتب؛
        ومسألةٌ أتت بقائلٍ ثابتٍ جديد تُكتب كاملةً وتُسجَّل مرشّحةً للدمج (D-202)."""
        ws = Workspace(self, source={**ZAD, "role": ["comparative", "dalil"]})   # قبل D-215: كتابٌ بلا صوت
        ws.run([masala("tayammum", [qawl(AHMAD_EX, "الإمام أحمد", "MUNTAFI", "hanbali")]),
                masala("masah", [qawl(SHAYKH_EX, "شيخنا", "MANDUB")])], scope="")
        old = ws.chunk_path("").read_bytes()
        self.assertEqual("شيخنا", ws.qawls("")["qawl:salah.b50.masah.other"]["holder"])
        ws.set_source(ZAD)
        stats, _, _ = ws.run([masala("tayammum", [qawl(AHMAD_EX, "الإمام أحمد", "MUNTAFI", "hanbali")]),
                              masala("masah", [qawl(SHAYKH_EX, "شيخنا", "MANDUB")])])
        self.assertEqual(old, ws.chunk_path("").read_bytes())                    # INV-08: القديمُ بايتاً بايتاً
        self.assertEqual({"qawl:salah.b50ikhtiyar.masah.other"}, set(ws.qawls()))
        self.assertEqual(SHAYKH_HOLDER, ws.qawls()["qawl:salah.b50ikhtiyar.masah.other"]["holder"])
        self.assertEqual(1, stats["known_masail"])
        known, overlap = ws.dup_log()
        self.assertEqual([["qawl:salah.b50.tayammum.hanbali", "masala:salah.b50.tayammum"]], known["existing"])
        # «شيخنا» القديم ليس «قائماً» (لكُتب القائلُ المجهول وحده)، لكنّ مسألتَه مرشّحةٌ للدمج بالجديدة
        self.assertEqual("masala:salah.b50ikhtiyar.masah", overlap["masala"])
        self.assertEqual([["qawl:salah.b50.masah.other", "masala:salah.b50.masah"]], overlap["existing"])
        self.assertEqual(overlap["existing"], overlap["renamed"])
        self.assertEqual([], ws.corpus().errors)

    def test_ikhtiyar_book_without_voices_is_refused_before_any_model_call(self):
        ws = Workspace(self, source={**ZAD, "id": "src:zad-al-maad"})
        with mock.patch.dict(extract.IKHTIYAR_VOICES, clear=True), \
                mock.patch.object(extract, "ROOT", ws.root), \
                mock.patch.object(extract, "load_store", lambda sid: ws.segs), \
                mock.patch.object(extract, "Client", side_effect=AssertionError("نداءُ نموذج")):
            with self.assertRaises(SystemExit) as e:
                extract.run("salah", ZAD_ID, KITAB, scope=extract.IKHTIYAR_SCOPE)
        self.assertIn("D-215", str(e.exception))


# ═══ ٨. الإصلاحُ وإعادةُ الاستخراج يسألان السؤالَ نفسه ويكتبان العالِم ════════════════════════════════════════

class RepairAndReextractAskTheSameQuestion(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: shutil.rmtree(self.root, ignore_errors=True))
        _write(self.root / "claims" / "common" / "sources.jsonl", [ZAD])
        self.chunk = self.root / "claims" / "salah" / "zad_al_maad.p50ikhtiyar.jsonl"
        _write(self.chunk, [{"entity": "Masala", "id": "masala:salah.b50ikhtiyar.masah", "bab_id": "bab:salah",
                             "title_key": "text:salah.b50ikhtiyar.masah.title",
                             "question_key": "text:salah.b50ikhtiyar.masah.q", "status": "active", "variables": []}])
        self.segs = [{"path": [KITAB], "page": 50, "origin": "author", "text": PAGE}]
        self.q = self.root / "qa" / "review_queue.jsonl"

    def clients(self, ext_answer):
        asked = []

        class Ext:
            def ask(self, prompt, tag=""):
                return dict(ext_answer), "e"

        class Ver:
            def ask(self, prompt, tag=""):
                asked.append((tag, prompt))
                return {"agree": True}, "v"
        return iter([Ext(), Ver()]), asked

    def written(self, qid):
        return next(r for r in _rows(self.chunk) if r.get("id") == qid)

    def test_repair(self):
        from fiqhlab_factory import repair
        qid = "qawl:salah.b50ikhtiyar.masah.other"
        _write(self.q, [{"why": "شرط يقرأ متغيّراً ليس من المسألة", "qawl": qid,
                         "stray_vars": ["var:salah.b50ikhtiyar.qadam"],
                         "draft": qawl(OWN_EX, OWN_HOLDER, cond={"var": "qadam", "op": "eq", "value": "khuff"})}])
        clients, asked = self.clients({"variables": [dict(QADAM)]})
        with mock.patch.object(repair, "ROOT", self.root), mock.patch.object(repair, "load_store", lambda sid: self.segs), \
                mock.patch.object(repair, "Client", lambda models, **kw: next(clients)):
            repair.repair("salah", KITAB)
        (tag, prompt), = asked
        self.assertEqual(f"verify-ikhtiyar:{qid}", tag)
        self.assertIn("اختياراً للمؤلّف نفسه", prompt)
        self.assertEqual(("alim:ibn-al-qayyim", OWN_HOLDER), (self.written(qid)["alim_id"], self.written(qid)["holder"]))

    def test_reextract(self):
        from fiqhlab_factory import reextract
        qid = "qawl:salah.b50ikhtiyar.masah.other"
        _write(self.q, [{"why": "مقتطف غير موجود في النص (INV-01)", "qawl": qid,
                         "draft": qawl("وهذا أعدل الأقوال في مسألة الأفضل قاله شيخنا", SHAYKH_HOLDER)}])
        clients, asked = self.clients({"found": True, "segment": 0, "excerpt": SHAYKH_EX})
        with mock.patch.object(reextract, "ROOT", self.root), \
                mock.patch.object(reextract, "load_store", lambda sid: self.segs), \
                mock.patch.object(reextract, "Client", lambda models, **kw: next(clients)):
            reextract.reextract("salah", KITAB)
        (tag, prompt), = asked
        self.assertIn("نقلاً عن شيخ المؤلّف", prompt)
        self.assertNotIn("ينسب الكتاب إلى", prompt)
        self.assertEqual("alim:ibn-taymiyya", self.written(qid)["alim_id"])


# ═══ ٩. مدخلُ «زاد المعاد» في خطّ الكتب ══════════════════════════════════════════════════════════════════════

class ZadBooksEntry(unittest.TestCase):
    def zad(self, cfg=None):
        [b] = [b for b in (cfg or books.load())["books"] if b["source_id"] == ZAD_ID]
        return b

    def test_chain_extracts_with_the_new_scope_only(self):
        """السلسلةُ الجارية تلتقط المدخلَ المعلّق (D-180) فتمرّر نطاقَه إلى الاستخراج وعدِّ القطع (`books_pipeline.sh`)."""
        zad = self.zad()
        self.assertEqual((extract.IKHTIYAR_SCOPE, "salah", KITAB), (zad.get("scope"), zad["pack"], zad["kitab"]))
        for b in books.pending(books.load()):
            if b["source_id"] == ZAD_ID:
                self.assertEqual(extract.IKHTIYAR_SCOPE, b["scope"])

    def test_done_only_when_every_ikhtiyar_chunk_is_written(self):
        zad = self.zad()
        if not zad.get("done"):
            return
        if not load_store(ZAD_ID):
            self.skipTest("مخزن «زاد المعاد» غير موجود")
        self.assertEqual(0, extract.remaining("salah", ZAD_ID, KITAB, books.BOOK_CHUNK, extract.IKHTIYAR_SCOPE))

    def test_new_chunk_names_never_collide_with_the_old(self):
        if not load_store(ZAD_ID):
            self.skipTest("مخزن «زاد المعاد» غير موجود")
        pages = extract.chunk_pages(ZAD_ID, KITAB, books.BOOK_CHUNK, None)
        new = {extract.part_name(ZAD_ID, c[0], extract.IKHTIYAR_SCOPE) for c in pages}
        old = {p.stem for p in (ROOT / "claims" / "salah").glob("zad_al_maad.p*.jsonl")
               if not p.stem.endswith(extract.IKHTIYAR_SCOPE)}
        self.assertEqual(22, len(pages))
        self.assertFalse(new & old)

    def test_books_check_guards_the_scope(self):
        cfg, ids, rows = books.load(), books.source_ids(), books.source_rows()
        self.assertEqual([], books.check(cfg, ids, rows))

        def errs(mutate):
            c = copy.deepcopy(cfg)
            for b in c["books"]:
                mutate(b)
            return books.check(c, ids, rows)
        # كتابُ اختيارٍ معلّقٌ بلا النطاق ⇐ بالموجّه العامّ تُسمّى قطعُه كالقديمة
        # (يُرفع وسمُ «منجز» لأن الحارسَ للمعلَّق وحده، و«زاد المعاد» وُسم منجزاً 2026-10-28 فسقط الاختبارُ بلا عيب)
        self.assertTrue(any("يُستخرج بنطاق" in e for e in errs(
            lambda b: (b.pop("scope", None), b.pop("done", None)) if b["source_id"] == ZAD_ID else None)))
        # النطاقُ لكتابٍ ليس كتابَ اختيار
        self.assertTrue(any("ليس كتابَ اختيار" in e for e in errs(
            lambda b: b.update(scope=extract.IKHTIYAR_SCOPE) if b["source_id"] == "src:bidayat-al-mujtahid" else None)))
        # كتابُ اختيارٍ معلّقٌ بلا صوتين («الاختيارات» للبعليّ)
        self.assertTrue(any("بلا صوتين" in e for e in errs(
            lambda b: (b.pop("done", None), b.update(scope=extract.IKHTIYAR_SCOPE))
            if b["source_id"] == "src:al-ikhtiyarat-al-fiqhiyya" else None)))
        # وسمُ «منجز» مع قطعٍ ناقصة (شوطٌ قديمٌ دمج وسمَه مع النطاق الجديد) ⇐ لا يعود إليه الخطّ أبداً
        if load_store(ZAD_ID) and extract.remaining("salah", ZAD_ID, KITAB, books.BOOK_CHUNK, extract.IKHTIYAR_SCOPE):
            self.assertTrue(any("موسومٌ منجزاً وبقيت" in e for e in errs(
                lambda b: b.update(done=True) if b["source_id"] == ZAD_ID else None)))


if __name__ == "__main__":
    unittest.main()
