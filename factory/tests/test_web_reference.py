"""☁️ M8 (P-010) وMC.8: المرجع الساكن يُولَّد من الحزمة بقواعد الثقة، وصفحتا النشر مطابقتان لمصادرهما.

كلُّ اختبارٍ يبني حزمة معاينةٍ من المثبّتات (`preview_corpus`/`dev_corpus`) في مجلدٍ مؤقّت، ثم يولّد منها
الموقع، ثم يحكم على المخرَج نفسه لا على الشيفرة: غيابُ R0، واللافتة، والروابط، والحتميّة بايتاً.
"""
import hashlib
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import web_reference as W
from fiqhlab_factory.claims import ROOT
from fiqhlab_factory.pack import build, dev_corpus, preview_corpus

PRO = ROOT / "app/src/main/kotlin/app/fiqhlab/ProScreen.kt"
R0_HOLDER = "قائلٌ_مرفوضٌ_للاختبار"


def _pages(out: Path) -> dict[str, bytes]:
    return {str(p.relative_to(out)): p.read_bytes() for p in sorted(out.rglob("*")) if p.is_file()}


def _html(out: Path) -> dict[str, str]:
    return {k: v.decode("utf-8") for k, v in _pages(out).items() if k.endswith(".html")}


def _rewrite(pack: Path, fn) -> None:
    """يعدّل الرسم ثم يعيد توقيع البيان — كما لو بناه `pack.py` بهذا المحتوى."""
    rows = [json.loads(ln) for ln in (pack / "graph.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    rows = fn(rows)
    body = "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows)
    (pack / "graph.jsonl").write_text(body, encoding="utf-8", newline="\n")
    man = json.loads((pack / "manifest.json").read_text(encoding="utf-8"))
    man["sha256"] = hashlib.sha256(body.encode("utf-8")).hexdigest()
    (pack / "manifest.json").write_text(json.dumps(man, ensure_ascii=False), encoding="utf-8")


def _manifest(pack: Path, **kw) -> None:
    man = json.loads((pack / "manifest.json").read_text(encoding="utf-8"))
    man.update(kw)
    (pack / "manifest.json").write_text(json.dumps(man, ensure_ascii=False), encoding="utf-8")


class WebReferenceTest(unittest.TestCase):
    def setUp(self):
        if not (ROOT / "claims" / "faraid").exists():
            self.skipTest("لا باب مستخرَج بعد")
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.pack = self.dir / "pack"
        build("faraid_preview", preview_corpus("faraid"), self.pack, dev=True)

    def tearDown(self):
        self.tmp.cleanup()

    def gen(self, name="site", **kw):
        out = self.dir / name
        return out, W.build_reference(self.pack, out, **kw)

    # ── حزمة التطوير ──
    def test_dev_pack_refused_without_explicit_flag(self):
        with self.assertRaises(W.WebError) as e:
            self.gen()
        self.assertIn("--allow-dev", str(e.exception))
        self.assertFalse((self.dir / "site" / "index.html").exists(), "لا يُكتب شيءٌ قبل الرفض")

    def test_preview_banner_and_noindex_on_every_page(self):
        out, s = self.gen(allow_dev=True)
        pages = _html(out)
        self.assertGreaterEqual(s["masail"], 1)
        self.assertEqual(len(pages), 2 * (s["masail"] + 1), "فهرسٌ وصفحةٌ لكل مسألة، بلغتين")
        for name, text in pages.items():
            self.assertIn("معاينة داخلية" if not name.startswith("en/") else "Internal preview", text, name)
            self.assertIn('name="robots" content="noindex', text, name)

    # ── قواعد الثقة ──
    def test_r0_opinion_is_never_rendered(self):
        victim = {}

        def add_r0(rows):
            q = next(r for r in rows if r["entity"] == "Qawl")
            victim.update(q, id=q["id"] + ".r0test", trust="R0", holder=R0_HOLDER)
            return rows + [dict(victim)]

        out0, s0 = self.gen("before", allow_dev=True)
        _rewrite(self.pack, add_r0)
        out, s = self.gen(allow_dev=True)
        self.assertEqual(s0["qawls"], s["qawls"], "القول R0 لم يُضف إلى المعروض")
        self.assertEqual(1, s["hidden_r0"])
        for name, text in _html(out).items():
            self.assertNotIn(R0_HOLDER, text, name)
            self.assertNotIn(victim["id"].split(":", 1)[1], text, name)

    def test_unformulated_masala_says_the_list_is_not_exhaustive(self):
        """مسألةٌ أُسقط منها قولٌ لم يُصَغ: ملاحظةُ «ليس ما هنا حصراً» بلغتيها في صفحتها وحدها (INV-12)."""
        L = W.L10n()
        note = {lg: W.esc(L.a("khilaf_unformulated", lg)) for lg in ("ar", "en")}
        out0, _ = self.gen("before", allow_dev=True)
        # ما وُسم في المدوّنة من قبل (حجبٌ حقيقيّ) يحمل الملاحظةَ أصلاً؛ والمقيسُ هنا ما يضيفه الوسمُ الجديد وحده
        before = {k for k, v in _html(out0).items() if note["ar"] in v or note["en"] in v}
        target = {}

        def tag(rows):
            m = next(r for r in rows if r["entity"] == "Masala" and r["id"] in {
                q["masala_id"] for q in rows if q["entity"] == "Qawl"}
                and not any(str(t).startswith("unformulated:") for t in r.get("tags") or []))
            m["tags"] = ["unformulated:qawl:x"]
            target["slug"] = W._masala_slug(m["id"])
            return rows

        _rewrite(self.pack, tag)
        out, _ = self.gen(allow_dev=True)
        pages = _html(out)
        hits = {k for k, v in pages.items() if note["ar"] in v or note["en"] in v}
        self.assertEqual({f"masala/{target['slug']}.html", f"en/masala/{target['slug']}.html"}, hits - before)
        self.assertNotIn(f"masala/{target['slug']}.html", before)
        self.assertIn(note["en"], pages[f"en/masala/{target['slug']}.html"])

    def test_badges_use_trust_model_names_and_inv03_wording(self):
        out, _ = self.gen(allow_dev=True)
        ar = "\n".join(t for n, t in _html(out).items() if n.startswith("masala/"))
        ranks = set(re.findall(r'class="badge" title="(R[0-9+]+)"', ar))
        self.assertTrue(ranks and "R0" not in ranks)
        names = {"R1": "محكيّ عن مصدر واحد", "R2": "متعاضد من مصدرين", "R3": "منصوص في المذهب",
                 "R3+": "مُرجَّح في المذهب"}
        for r in ranks:
            self.assertIn(f"{r} · {names[r]}", ar)
        if "R3" in ranks:
            self.assertIn("في المذهب بحسب", ar, "R3 يُعرض «في المذهب (بحسب المتن)» — INV-03")

    def test_not_fatwa_and_honest_audit_tag_on_every_page(self):
        _manifest(self.pack, dev=False, audit="machine")
        out, s = self.gen()
        self.assertFalse(s["dev"])
        for name, text in _html(out).items():
            en = name.startswith("en/")
            self.assertIn("We are not a fatwa authority" if en else "لسنا جهة إفتاء", text, name)
            self.assertIn("Machine-audited; no human has reviewed it" if en else "دُقّق آلياً ولم يراجعه بشر", text, name)
            self.assertNotIn("معاينة داخلية", text, name)
            self.assertNotIn("noindex", text, name)

    def test_non_dev_pack_without_passed_audit_refused(self):
        _manifest(self.pack, dev=False, audit="none")
        with self.assertRaises(W.WebError):
            self.gen()

    def test_excerpt_of_non_shippable_source_is_withheld(self):
        out0, _ = self.gen("before", allow_dev=True)
        excerpts = re.findall(r'<blockquote lang="ar" dir="rtl">(.*?)</blockquote>', "".join(_html(out0).values()))
        self.assertTrue(excerpts, "المعاينة تعرض مقتطفاتٍ من مصدرٍ مسموح")

        def forbid(rows):
            for r in rows:
                if r["entity"] == "Source":
                    r["shippable_text"] = False
            return rows

        _rewrite(self.pack, forbid)
        out, _ = self.gen(allow_dev=True)
        text = "".join(_html(out).values())
        self.assertNotIn("<blockquote", text)
        for ex in excerpts:
            self.assertNotIn(ex, text, "INV-09: لا نصّ مصدرٍ غير مسموح شحنه")
        self.assertIn("غير مسموح نشره", text)

    def test_opinion_without_locus_is_not_rendered(self):
        def strip(rows):
            for r in rows:
                if r["entity"] == "Claim":
                    r["locus_ids"] = []
            return rows

        _rewrite(self.pack, strip)
        _, s = self.gen(allow_dev=True)
        self.assertEqual(0, s["qawls"], "INV-01: لا قول بلا موضع")

    def test_tampered_graph_refused(self):
        with open(self.pack / "graph.jsonl", "a", encoding="utf-8") as f:
            f.write("\n")
        with self.assertRaises(W.WebError):
            self.gen(allow_dev=True)

    def test_dev_fixture_pack_shows_nothing_unverified(self):
        pack = self.dir / "dev"
        build("dev", dev_corpus(), pack, dev=True)
        out = self.dir / "devsite"
        s = W.build_reference(pack, out, allow_dev=True)
        self.assertEqual(0, s["masail"], "مثبّتات التطوير كلُّها R0 فلا يُعرض منها قول")
        self.assertGreater(s["hidden_r0"], 0)
        self.assertEqual([], W.broken_links(out))

    # ── البنية ──
    def test_internal_links_resolve_and_no_js_or_external_resources(self):
        def add_edge(rows):
            ms = sorted(r["id"] for r in rows if r["entity"] == "Masala")
            return rows + [{"entity": "Edge", "from": ms[0], "to": ms[1], "type": "similar_to",
                            "origin": "computed", "why": "variables", "claims": []}]

        _rewrite(self.pack, add_edge)
        out, _ = self.gen(allow_dev=True)
        self.assertEqual([], W.broken_links(out))
        pages = _html(out)
        links = sum(len(W.HREF.findall(t)) for t in pages.values())
        self.assertGreater(links, 10)
        self.assertTrue(any("مسائل مشابهة" in t for t in pages.values()), "المسائل المشابهة تُعرض وتُربط")
        for name, text in pages.items():
            self.assertNotRegex(text, r"(?i)<script\b", name)
            self.assertNotRegex(text, r'(?:src|href)="(?:https?:)?//', name)
            self.assertIn('dir="rtl"' if not name.startswith("en/") else 'dir="ltr"', text.split("\n")[1], name)

    def test_broken_link_detector_catches_a_break(self):
        out, _ = self.gen(allow_dev=True)
        next(out.glob("masala/*.html")).unlink()
        self.assertTrue(W.broken_links(out))

    def test_output_is_byte_identical_across_builds(self):
        a, _ = self.gen("a", allow_dev=True)
        b, _ = self.gen("b", allow_dev=True)
        self.assertEqual(_pages(a), _pages(b))
        c, _ = self.gen("a", allow_dev=True)   # إعادة البناء فوق المخرج نفسه
        self.assertEqual(_pages(b), _pages(c))

    def test_refuses_to_wipe_a_foreign_folder(self):
        foreign = self.dir / "foreign"
        foreign.mkdir()
        (foreign / "keep.txt").write_text("x", encoding="utf-8")
        with self.assertRaises(W.WebError):
            W.build_reference(self.pack, foreign, allow_dev=True)
        self.assertTrue((foreign / "keep.txt").exists())


AYAH_RAW = "لقوله تعالى للذكر مثل حظ الانثيين"     # كما يقرؤه الحاسوب من الورق: بلا تشكيلٍ ولا علامات


class QuranAndTextKindsTest(unittest.TestCase):
    """D-265: INV-14 يُعاد فحصُه على ما يُعرض فعلاً، وINV-02 يقصر النصوصَ المعروضة على الحكاية والتسمية."""

    def setUp(self):
        if not (ROOT / "claims" / "faraid").exists():
            self.skipTest("لا باب مستخرَج بعد")
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.pack = self.dir / "pack"
        build("faraid_preview", preview_corpus("faraid"), self.pack, dev=True)

    def tearDown(self):
        self.tmp.cleanup()

    def _question_text(self, rows):
        """نصُّ السؤال العربيّ لأوّل مسألةٍ معروضة (لها قولٌ في المعاينة)."""
        g = W.Graph(rows)
        m = next(m for m in g.of("Masala") if W.shown_qawls(g, m["id"]) and g.texts.get(m.get("question_key") or ""))
        return m, next(r for r in rows if r["entity"] == "Text" and r["key"] == m["question_key"] and r["lang"] == "ar")

    def _with_ayah(self, rows, tamper=None, marked=True):
        m, t = self._question_text(rows)
        if marked:
            from fiqhlab_factory.quran_guard import transform
            body, recs, seen = transform(t["body"] + " " + AYAH_RAW, "body")
            self.assertTrue(seen and seen[0].status == "replaced")
            from fiqhlab_factory.quran_guard import reference
            ref = reference()
            self.ayah = "".join(ref.render(r) for r in seen[0].refs[:1])   # نصُّ الآية من المرجع المثبَّت نفسه
            self.label = ref.label(seen[0].refs)
            t["body"] = tamper(body) if tamper else body
            t["quran_spans"] = recs
        else:
            t["body"] += " " + AYAH_RAW
        self.slug = W._masala_slug(m["id"])
        return rows

    def test_ayah_is_rendered_from_pinned_reference_and_marked(self):
        _rewrite(self.pack, self._with_ayah)
        out = self.dir / "site"
        s = W.build_reference(self.pack, out, allow_dev=True)
        self.assertGreaterEqual(s["ayat"], 1)
        text = (out / "masala" / f"{self.slug}.html").read_text(encoding="utf-8")
        self.assertEqual("النساء: 11، 176", self.label)
        self.assertIn(f'<span class="ayah" lang="ar" dir="rtl">﴿{self.ayah}﴾ [{self.label}]</span>', text)
        self.assertNotIn("حظ الانثيين", text, "لا يبقى من قراءة الورق حرفٌ قرآنيّ")

    def test_tampered_ayah_refuses_the_whole_build_before_writing(self):
        # «حظ الاثنين» مكان «الأنثيين»: العطبُ الذي قِيس فعلاً في الحزمة (P-013)
        _rewrite(self.pack, lambda rows: self._with_ayah(rows, tamper=lambda b: b.replace(
            self.ayah, " ".join(self.ayah.split()[:-1] + ["ٱلِاثْنَيْنِ"]))))
        out = self.dir / "site"
        with self.assertRaises(W.WebError) as e:
            W.build_reference(self.pack, out, allow_dev=True)
        self.assertIn("INV-14", str(e.exception))
        self.assertFalse(out.exists(), "لا تُكتب صفحةٌ واحدة قبل الرفض")

    def test_unmarked_quranic_wording_is_refused(self):
        _rewrite(self.pack, lambda rows: self._with_ayah(rows, marked=False))
        with self.assertRaises(W.WebError) as e:
            W.build_reference(self.pack, self.dir / "site", allow_dev=True)
        self.assertIn("غيرُ معلَّم", str(e.exception))

    def test_generated_explanation_text_is_never_rendered(self):
        mark = "شرحٌ_مولَّدٌ_للاختبار"

        def explain(rows):
            m, t = self._question_text(rows)
            rows.append(dict(t, id=t["id"] + ".x", kind="explain_simple", body=mark, level="student"))
            t["kind"] = "explain_expert"          # والسؤالُ نفسُه إن وُسم شرحاً لا يُعرض
            t["body"] = mark
            return rows

        _rewrite(self.pack, explain)
        out = self.dir / "site"
        W.build_reference(self.pack, out, allow_dev=True)
        for name, text in _html(out).items():
            self.assertNotIn(mark, text, f"INV-02: {name}")


class RealPacksTest(unittest.TestCase):
    """المولّدُ على الحزم المبنيّة فعلاً: الفرائض والزكاة المودعتان، والصلاة معاينةً داخلية (لم تجتز التدقيق بعد)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def _copy(self, pack_id: str) -> Path:
        src = ROOT / "packs" / pack_id
        if not (src / "manifest.json").exists():
            self.skipTest(f"لا حزمة {pack_id} مبنيّة")
        dst = self.dir / pack_id
        dst.mkdir()
        for n in ("manifest.json", "graph.jsonl"):
            (dst / n).write_bytes((src / n).read_bytes())
        return dst

    def _assert_site(self, out: Path, s: dict, dev: bool) -> dict[str, str]:
        pages = _html(out)
        self.assertEqual(s["pages"], len(pages))
        self.assertEqual(2 * (s["masail"] + 1), len(pages))
        self.assertEqual([], W.broken_links(out))
        for name, text in pages.items():
            en = name.startswith("en/")
            self.assertIn('dir="ltr"' if en else 'dir="rtl"', text.split("\n")[1], name)
            self.assertIn("We are not a fatwa authority" if en else "لسنا جهة إفتاء", text, name)
            self.assertEqual(dev, 'content="noindex' in text, name)
            self.assertNotRegex(text, r"(?i)<script\b", name)
        return pages

    def test_faraid_pack_cites_verified_adilla_like_the_app(self):
        pack = self._copy("faraid")
        out = self.dir / "site"
        s = W.build_reference(pack, out)
        pages = self._assert_site(out, s, dev=False)
        ar = "".join(t for n, t in pages.items() if not n.startswith("en/"))
        self.assertGreater(s["adilla"], 0)
        self.assertEqual(s["adilla"], ar.count("الدليل كما ساقه المؤلف"))
        self.assertGreater(s["ayat"], 0)
        self.assertIn('<span class="ayah"', ar)
        # كلُّ موضعٍ معروض يحمل صفحتَه، وكلُّ قولٍ رتبتَه
        self.assertEqual(ar.count('class="qawl"'), ar.count('class="badge"'))

        def unverify(rows):
            for r in rows:
                if r["entity"] == "Claim" and r.get("kind") == "dalil":
                    r["verifier"] = dict(r.get("verifier") or {}, agree=False)
            return rows

        _rewrite(pack, unverify)
        s2 = W.build_reference(pack, out)
        self.assertEqual(0, s2["adilla"], "دليلٌ لم يوافق عليه محقّقٌ لا يُعرض (مرآة citedAdilla)")
        self.assertNotIn("الدليل كما ساقه المؤلف", "".join(_html(out).values()))

    def test_zakat_pack_builds(self):
        pack = self._copy("zakat")
        out = self.dir / "site"
        s = W.build_reference(pack, out)
        self.assertGreater(s["masail"], 0)
        self._assert_site(out, s, dev=False)

    def test_salah_builds_as_internal_preview_only(self):
        if not (ROOT / "claims" / "salah").exists():
            self.skipTest("لا باب صلاة")
        from fiqhlab_factory.pack import pack_corpus
        pack = self.dir / "salah"
        build("salah", pack_corpus("salah"), pack, dev=True)
        with self.assertRaises(W.WebError):
            W.build_reference(pack, self.dir / "refused")
        out = self.dir / "site"
        s = W.build_reference(pack, out, allow_dev=True)
        self.assertGreater(s["masail"], 0)
        pages = self._assert_site(out, s, dev=True)
        self.assertTrue(all("معاينة داخلية" in t for n, t in pages.items() if not n.startswith("en/")))


class Mc8PagesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_privacy_url_is_one_convention_everywhere(self):
        url = W.privacy_url()
        self.assertEqual("https://mwqwf.github.io/fiqhlab-packs/privacy.html", url)
        app = re.search(r'PRIVACY_URL\s*=\s*"([^"]+)"', PRO.read_text(encoding="utf-8")).group(1)
        self.assertEqual(url, app, "رابط التطبيق = رابط الموقع المولَّد")
        self.assertIn('Uri.parse(PRIVACY_URL)', PRO.read_text(encoding="utf-8"), "الرابط متاحٌ داخل التطبيق")
        listing = (ROOT / "docs/STORE_LISTING.md").read_text(encoding="utf-8")
        self.assertIn(url, listing, "رابط قائمة المتجر = رابط الموقع المولَّد")
        W.render_pages(self.out)
        self.assertTrue((self.out / url.rsplit("/", 1)[1]).is_file(), "المسار المعلن موجودٌ في المخرج")

    def test_committed_site_pages_are_fresh(self):
        W.render_pages(self.out)
        for name in ("index.html", "privacy.html"):
            self.assertEqual((self.out / name).read_bytes(), (W.SITE / name).read_bytes(),
                             f"site/{name} قديم — شغّل: python -m fiqhlab_factory.web_reference pages")

    def test_pages_have_no_js_no_external_resources_and_links_resolve(self):
        W.render_pages(self.out)
        self.assertEqual([], W.broken_links(self.out))
        idx = (self.out / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="privacy.html"', idx)
        for name in ("index.html", "privacy.html"):
            text = (self.out / name).read_text(encoding="utf-8")
            self.assertIn("لسنا جهة إفتاء", text)
            self.assertIn("We are not a fatwa authority", text)
            self.assertNotIn("المالك", text, "لا ملاحظةَ داخلية في صفحةٍ عامّة")
            self.assertNotIn("حالة هذا الملف", text)
            self.assertNotIn("<!--", text)

    def test_release_requires_developer_identity_and_contact(self):
        cfg = W.site_config()
        if W.missing_fields(cfg):
            with self.assertRaises(W.WebError):
                W.render_pages(self.out, release=True)
            draft = (W.SITE / "privacy.html").read_text(encoding="utf-8")
            self.assertIn("مسوّدة غير منشورة", draft, "المسوّدة ظاهرةٌ لا تُنشر خطأً")
        full = dict(cfg, developer_name="مطوّر تجريبي", contact_email="privacy@example.org")
        with mock.patch.object(W, "site_config", return_value=full):
            s = W.render_pages(self.out, release=True)
        self.assertFalse(s["draft"])
        text = (self.out / "privacy.html").read_text(encoding="utf-8")
        self.assertNotIn("⟨", text)
        self.assertNotIn("مسوّدة", text)
        self.assertIn('href="mailto:privacy@example.org"', text)

    def test_issues_page_is_enough_contact_but_developer_name_is_not_optional(self):
        # O-13 · D-108: صفحةُ البلاغات العامّة تكفي وسيلةَ تواصل بلا نشر بريد المالك؛ والاسمُ لا بديلَ عنه
        cfg = dict(W.site_config(), contact_email=None, issues_url="https://github.com/x/y/issues")
        self.assertEqual(["developer_name"], W.missing_fields(dict(cfg, developer_name=None)))
        named = dict(cfg, developer_name="مطوّر تجريبي")
        self.assertEqual([], W.missing_fields(named))
        with mock.patch.object(W, "site_config", return_value=named):
            W.render_pages(self.out, release=True)
        text = (self.out / "privacy.html").read_text(encoding="utf-8")
        self.assertNotIn("mailto:", text)
        self.assertNotIn("⟨", text)
        self.assertIn("https://github.com/x/y/issues", text)
        self.assertIn("contact_email|issues_url",
                      W.missing_fields(dict(named, issues_url=None)))
        self.assertIn("مطوّر تجريبي", text)

    def test_privacy_policy_covers_what_google_play_requires(self):
        W.render_pages(self.out)
        text = (self.out / "privacy.html").read_text(encoding="utf-8")
        ar, en = text.split('<section lang="en"', 1)
        must = {
            "ar": ["لا نجمع", "نظام الفوترة في Google Play", "يتجدّد تلقائياً حتى تلغيه", "حذفها",
                   "الأطفال", "GitHub", "عنوانَ IP", "التواصل", "تاريخ السريان", "com.ali.fiqhlab", "الأذونات"],
            "en": ["do not collect", "Google Play's billing system", "renew automatically until you cancel",
                   "deletion", "Children", "GitHub", "IP address", "Contact", "Effective date", "com.ali.fiqhlab",
                   "Permissions"],
        }
        for lang, part in (("ar", ar), ("en", en)):
            for m in must[lang]:
                self.assertIn(m, part, f"{lang}: السياسة لا تذكر «{m}»")


if __name__ == "__main__":
    unittest.main()
