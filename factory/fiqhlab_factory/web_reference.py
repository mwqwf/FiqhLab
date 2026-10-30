"""☁️ M8 (P-010): مرجعٌ ساكن على الويب يُولَّد من الحزمة المبنيّة، وصفحتا MC.8 (الهبوط والخصوصية).

الأمران:
  python -m fiqhlab_factory.web_reference build <مجلد_الحزمة> <مجلد_المخرج> [--allow-dev]
  python -m fiqhlab_factory.web_reference pages [<مجلد_المخرج>] [--release]

المبدأ: **الموقع حكايةٌ لما في الحزمة لا أكثر** — يقرأ `manifest.json` و`graph.jsonl` وحدهما
(مخرجَ `pack.py`)، ولا يلمس المدوّنة ولا المخزن ولا نموذجاً. وقواعدُ الثقة فيه حرّاسٌ لا تجميل:
  - لا قولَ R0، ولا قولَ بلا موضعٍ من دعوى نشطة (INV-01)، ولا سببَ خلافٍ دعاواه غير متحقَّقة.
  - الشاراتُ بمسمّيات TRUST_MODEL (من جدول نصوص الواجهة نفسه `scripts/gen_strings.py`)،
    والعرضُ حكايةٌ قبل الدعوى (INV-03): «حكاه س» لـR1، و«كما في س وص» لـR2، و«في المذهب بحسب س» لـR3.
  - «لسنا جهة إفتاء» على كل صفحة، ووسمُ التدقيق الصادق من البيان (`audit: machine` ⇒
    «دُقّق آلياً ولم يراجعه بشر»).
  - حزمةُ `dev` تُرفض إلا بـ`--allow-dev`، وحينها تُطبع لافتة «معاينة داخلية» على كل صفحة مع `noindex`.
  - لا مقتطفَ من مصدرٍ ليس `shippable_text` (INV-09) ولو بقي في الحزمة خطأً.
  - ⛔ INV-14: كلُّ حقلٍ من الحزمة يُعرض (المقتطف، وعناوينُ مساره، وأجسامُ النصوص) يُعاد فحصُه هنا على المرجع
    المثبَّت البصمة (`quran_guard.check_value`): كلُّ ﴿…﴾ يساوي آيتَه حرفاً وإحالةً، ولا لفظَ قرآنيٌّ خارج
    العلامات — وإلا رُفض التوليدُ كلُّه قبل كتابة ملفّ. ويُلفّ النصُّ القرآنيُّ في `<span class="ayah">`.
  - ⛔ INV-02: لا يُعرض من نصوص الحزمة إلا ما هو حكايةٌ أو تسمية (`TEXT_KINDS`: عنوانٌ وسؤالٌ واسمٌ ومتنُ
    الدليل كما ساقه المؤلف)؛ والشروحُ المولَّدة (`explain_*`) لا تُعرض أصلاً، والحكمُ من رمزه لا من نصّ.
  - الأدلّةُ مرآةُ `citedAdilla` في التطبيق: استدلالٌ له دعوى `dalil` نشطةٌ وافق عليها محقّقٌ بموضعٍ قائم.
والمخرجُ حتميّ (ترتيبٌ بالمعرّفات، بلا وقتٍ ولا عشوائية)، وبلا JavaScript، وبلا موردٍ خارجيّ،
ويُفحص بعد كتابته: كلُّ رابطٍ داخليّ يشير إلى ملفٍّ موجود وإلا فشل التوليد.

⛔ لا يَنشر شيئاً: يكتب إلى مجلدٍ محلّيّ، والنشرُ (MC.8) قرارٌ منفصلٌ بعد حزمةٍ مدقَّقة (D-046).
"""
from __future__ import annotations

import hashlib
import html
import importlib.util
import json
import re
import shutil
import sys
from pathlib import Path

from . import quran_guard

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "site"
MARKER = ".fiqhlab-web-reference"          # شاهدُ أنّ المجلد من صنع المولّد فيجوز مسحُه
LANGS = ("ar", "en")
LEVELS = ["student", "simple", "advanced", "expert"]
SHOWN_RANKS = ("R1", "R2", "R3", "R3+", "R4")   # R0 لا يُشحن ولا يُعرض (TRUST_MODEL)
# ⛔ INV-02: أنواعُ النصوص التي يجوز عرضُها — حكايةٌ وتسميةٌ لا شرحٌ مولَّد
TEXT_KINDS = frozenset({"title", "question", "name", "wajh"})
PLACEHOLDERS = ("developer_name", "contact_email", "issues_url", "effective_date")

CSS = """
:root{color-scheme:light dark;--fg:#1b1b1b;--bg:#fdfcf8;--mute:#5d5d5d;--line:#d9d4c7;--card:#fff;--accent:#2f5d50}
@media (prefers-color-scheme:dark){:root{--fg:#ecebe6;--bg:#161615;--mute:#a9a8a2;--line:#3a3934;--card:#1f1f1d;--accent:#8cc7b3}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:17px/1.75 "Amiri","Noto Naskh Arabic",system-ui,"Segoe UI",serif}
main,header,footer{max-width:46rem;margin:0 auto;padding:0 16px}header{padding-top:16px}
a{color:var(--accent)}h1{font-size:1.6rem;line-height:1.3}h2{font-size:1.2rem;margin-top:2rem}
nav{display:flex;gap:1rem;flex-wrap:wrap;font-size:.95rem}
.banner{background:#8a1c1c;color:#fff;padding:.6rem 16px;font-weight:700;text-align:center}
.draft{background:#7a5b00}
.qawl{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:.8rem 1rem;margin:.8rem 0}
.badge{display:inline-block;border:1px solid var(--accent);color:var(--accent);border-radius:999px;padding:0 .6rem;font-size:.85rem;margin-inline-start:.4rem}
.meta,.cond,.loc{color:var(--mute);font-size:.92rem}
blockquote{margin:.4rem 0;padding:.3rem .8rem;border-inline-start:3px solid var(--line);font-family:"Amiri","Noto Naskh Arabic",serif}
footer{margin-top:3rem;padding-bottom:2rem;border-top:1px solid var(--line);color:var(--mute);font-size:.9rem}
.notice{font-weight:700;color:var(--fg)}ul{padding-inline-start:1.4rem}
""".strip()
# صفحاتُ المرجع وحدها (فلا تتغيّر صفحتا MC.8 المودعتان): الآيةُ بخطّها، والدليلُ بفسحته
REF_CSS = CSS + '\n.ayah{font-family:"Amiri Quran","Amiri","Noto Naskh Arabic",serif}.dalil{margin-top:.6rem}'


class WebError(ValueError):
    """رفضٌ صريحٌ للتوليد بسببه (حزمة dev، أو بصمةٌ لا تطابق، أو رابطٌ مكسور…)."""


# ───────────────────────────── النصوص ─────────────────────────────

def _app_strings() -> dict[str, dict[str, str]]:
    """نصوصُ الواجهة L5 من جدولها الواحد (`scripts/gen_strings.py`) — فالشارةُ على الويب هي شارةُ التطبيق."""
    spec = importlib.util.spec_from_file_location("fiqhlab_gen_strings", ROOT / "scripts" / "gen_strings.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return {k: {"ar": ar, "en": en} for k, ar, en in mod.S}


def _web_strings() -> dict[str, dict[str, str]]:
    return json.loads((SITE / "strings.json").read_text(encoding="utf-8"))


class L10n:
    def __init__(self) -> None:
        self.app = _app_strings()
        self.web = _web_strings()

    def w(self, key: str, lang: str, **kw: object) -> str:
        return self.web[key][lang].format(**kw)

    def a(self, key: str, lang: str, *args: str) -> str:
        """نصّ الواجهة بوسائط Android (`%1$s`)."""
        s = self.app[key][lang].replace("\\'", "'")
        for i, v in enumerate(args, 1):
            s = s.replace(f"%{i}$s", v).replace(f"%{i}$d", v)
        return s

    def trust(self, rank: str, lang: str) -> str:
        return self.a("trust_" + rank.replace("+", "_plus"), lang)


def esc(s: object) -> str:
    return html.escape(str(s), quote=True)


# ───────────────────────────── الحزمة ─────────────────────────────

def load_pack(pack_dir: Path) -> tuple[dict, list[dict]]:
    """يقرأ البيان والرسم ويتحقّق من البصمة: لا يُولَّد موقعٌ من رسمٍ غير الذي وقّعه البيان."""
    man_p, graph_p = pack_dir / "manifest.json", pack_dir / "graph.jsonl"
    if not man_p.exists() or not graph_p.exists():
        raise WebError(f"{pack_dir}: ليست حزمةً مبنيّة (يلزم manifest.json وgraph.jsonl من pack.py)")
    manifest = json.loads(man_p.read_text(encoding="utf-8"))
    body = graph_p.read_bytes()
    if hashlib.sha256(body).hexdigest() != manifest.get("sha256"):
        raise WebError(f"{pack_dir}: بصمة graph.jsonl لا تطابق البيان — الحزمة معدَّلة بعد بنائها")
    rows = [json.loads(ln) for ln in body.decode("utf-8").splitlines() if ln.strip()]
    return manifest, rows


class QuranCheck:
    """INV-14 على ما يُعرض فعلاً: يفحص كلَّ حقلٍ يُقرأ من الحزمة للعرض على المرجع المثبَّت، ويجمع الأخطاء.

    المرجعُ يُحمَّل مرّةً عند أوّل حقلٍ (≈0.7 ث)؛ والحقلُ الواحدُ لا يُفحص مرّتين.
    """

    def __init__(self) -> None:
        self._ref: quran_guard.Reference | None = None
        self._seen: set[tuple[str, str]] = set()
        self.errors: list[str] = []
        self.ayat = 0

    def __call__(self, e: dict, fld: str, value: str) -> str:
        key = (e.get("id") or json.dumps(e, ensure_ascii=False, sort_keys=True), fld)
        if key in self._seen:
            return value
        self._seen.add(key)
        if self._ref is None:
            self._ref = quran_guard.reference()
        recs = [r for r in e.get("quran_spans", []) if r.get("field") == fld]
        self.errors += [f"{key[0]} [{fld}]: {x} (INV-14)" for x in quran_guard.check_value(value, recs, self._ref)]
        self.ayat += sum(r.get("status") == "replaced" for r in recs)
        return value


AYAH = re.compile(r"﴿[^﴿﴾<>\s][^﴿﴾<>]*﴾(?: \[[^\[\]<>]*\])?")   # لا «﴿ ﴾» الفارغين في سطر الإسناد


def wrap_ayat(body_html: str) -> str:
    """يلفّ كلَّ ﴿…﴾ [السورة: الآية] في `span.ayah` — بعد الهروب (القوسان المزهّران والمعقوفان لا تُهرَّب)."""
    return AYAH.sub(lambda m: f'<span class="ayah" lang="ar" dir="rtl">{m.group(0)}</span>', body_html)


class Graph:
    def __init__(self, rows: list[dict], quran: QuranCheck | None = None) -> None:
        self.quran = quran or QuranCheck()
        self.by_id: dict[str, dict] = {}
        self.by_type: dict[str, list[dict]] = {}
        self.texts: dict[str, list[dict]] = {}
        for e in rows:
            self.by_type.setdefault(e["entity"], []).append(e)
            if "id" in e:
                self.by_id[e["id"]] = e
            if e["entity"] == "Text":
                self.texts.setdefault(e["key"], []).append(e)
        for es in self.by_type.values():
            es.sort(key=lambda e: e.get("id") or json.dumps(e, ensure_ascii=False, sort_keys=True))

    def of(self, t: str) -> list[dict]:
        return self.by_type.get(t, [])

    def text(self, key: str | None, lang: str) -> str | None:
        """النصّ بالمفتاح واللغة، نزولاً إلى أقرب مستوى، ثم العربيّ بديلاً دائماً (كالمحرك).

        ⛔ INV-02: نوعٌ خارج `TEXT_KINDS` (شرحٌ مولَّد) لا يُعاد أبداً؛ ⛔ INV-14: الجسمُ يُفحص قبل عرضه.
        """
        cands = [t for t in self.texts.get(key or "", []) if t.get("kind") in TEXT_KINDS]
        for lg in (lang, "ar"):
            for lv in LEVELS:
                for t in cands:
                    if t["lang"] == lg and t["level"] == lv:
                        return self.quran(t, "body", t["body"])
        return None

    def term(self, id_: str, lang: str) -> str:
        t = self.by_id.get(id_)
        if not t:
            return id_.rsplit(".", 1)[-1]
        return t["ar"] if lang == "ar" else t.get("gloss", {}).get(lang, t["ar"])


# ───────────────────────────── نموذج العرض ─────────────────────────────

def _active_claims(g: Graph, ids: list[str]) -> list[dict]:
    return [g.by_id[i] for i in ids if i in g.by_id and g.by_id[i].get("status") == "active"]


def qawl_loci(g: Graph, q: dict) -> list[dict]:
    """مواضعُ القول من دعاواه النشطة الموافَق عليها — بلا تكرارٍ وبترتيبٍ ثابت."""
    seen: dict[str, dict] = {}
    for c in _active_claims(g, q.get("claims", [])):
        if c.get("trust") == "R0" or not c.get("verifier", {}).get("agree", True):
            continue
        for li in c.get("locus_ids", []):
            if li in g.by_id:
                seen.setdefault(li, g.by_id[li])
    return [seen[k] for k in sorted(seen)]


def shown_qawls(g: Graph, masala_id: str) -> list[tuple[dict, list[dict]]]:
    out = []
    for q in g.of("Qawl"):
        if q.get("masala_id") != masala_id or q.get("status") == "retired":
            continue
        if q.get("trust") not in SHOWN_RANKS:          # ⛔ R0 لا يُعرض أبداً
            continue
        loci = qawl_loci(g, q)
        if not loci:                                    # ⛔ لا دعوى بلا موضع (INV-01)
            continue
        out.append((q, loci))
    out.sort(key=lambda p: (p[0].get("madhhab", ""), p[0]["id"]))
    return out


def shown_sabab(g: Graph, masala_id: str) -> list[dict]:
    """سببُ الخلاف دعوى كغيره: يُعرض إن كانت له دعاوى وكلُّها نشطةٌ متحقَّقة، وإلا سُكت عنه (INV-06)."""
    out = []
    for s in g.of("Sabab"):
        if s.get("masala_id") != masala_id or not s.get("claims"):
            continue
        cs = [g.by_id.get(c) for c in s["claims"]]
        if all(c and c.get("status") == "active" and c.get("trust") not in (None, "R0") for c in cs):
            out.append(s)
    return out


def shown_adilla(g: Graph, qawl_id: str) -> list[tuple[dict, dict]]:
    """مرآةُ `citedAdilla` (Screens.kt · D-175): كلُّ `Istidlal` للقول له دعوى نشطةٌ وافق عليها محقّقٌ صراحةً
    ولها موضعٌ قائم — يعيد (الاستدلال، أوّلَ موضعٍ قائمٍ لتلك الدعوى) بترتيب المعرّف."""
    out = []
    for i in g.of("Istidlal"):
        if i.get("qawl_id") != qawl_id:
            continue
        proof = next((c for c in (g.by_id.get(x) for x in i.get("claims", []))
                      if c and c.get("status") == "active" and c.get("trust") != "R0"
                      and (c.get("verifier") or {}).get("agree") is True
                      and any(li in g.by_id for li in c.get("locus_ids", []))), None)
        if proof:
            out.append((i, next(g.by_id[li] for li in proof["locus_ids"] if li in g.by_id)))
    return out


def similar(g: Graph, masala_id: str, shown: set[str]) -> list[str]:
    """«مسائل مشابهة»: الحافّة المحسوبة بنيويّةٌ فتكفي، والمحكيّة تلزمها دعاوى متحقَّقة."""
    out: set[str] = set()
    for e in g.of("Edge"):
        if e.get("type") != "similar_to" or masala_id not in (e.get("from"), e.get("to")):
            continue
        if e.get("origin") != "computed":
            cs = [g.by_id.get(c) for c in e.get("claims", [])]
            if not cs or not all(c and c.get("status") == "active" and c.get("trust") != "R0" for c in cs):
                continue
        other = e["to"] if e.get("from") == masala_id else e["from"]
        if other in shown and other != masala_id:
            out.add(other)
    return sorted(out)


def cond_text(g: Graph, L: L10n, e: object, lang: str) -> str:
    """نصُّ الشرط من رمزه، منقولاً عن `Texts.conditions` في المحرك — فلا يُعرض حكمٌ مجرّداً من قيده."""
    if not isinstance(e, dict):
        return ""
    if "all" in e:
        return f" {L.a('w_and', lang)} ".join(x for x in (cond_text(g, L, i, lang) for i in e["all"]) if x)
    if "any" in e:
        return "(" + f" {L.a('w_or', lang)} ".join(cond_text(g, L, i, lang) for i in e["any"]) + ")"
    if "not" in e:
        return f"{L.a('w_not', lang)} (" + cond_text(g, L, e["not"], lang) + ")"
    if "const" in e:
        return ""
    var = g.by_id.get(e.get("var", ""), {})
    name = g.text(var.get("name_key"), lang) or e.get("var", "")

    def enum_label(v: object) -> str:
        return (g.text(f"{var['name_key']}.value.{v}", lang) if var.get("name_key") else None) or str(v)

    v = e.get("value")
    if v is True:
        value = L.a("yes", lang)
    elif v is False:
        value = L.a("no", lang)
    elif isinstance(v, list):
        value = "/".join(enum_label(x) for x in v)
    else:
        value = enum_label(v)
    op = {"eq": ":", "ne": " ≠", "in": " ∈", "has": " ∋", "lt": " <", "le": " ≤", "gt": " >"}.get(e.get("op"), " ≥")
    return f"{name}{op} {value}"


# ───────────────────────────── القوالب ─────────────────────────────

def page(lang: str, title: str, body: str, *, banner: str = "", noindex: bool = False,
         canonical: str = "", banner_cls: str = "banner", reference: bool = False) -> str:
    """`reference=True` لصفحات المرجع: أنماطُ الآية، ولفُّ كلّ ﴿…﴾ في `span.ayah`."""
    d = "rtl" if lang == "ar" else "ltr"
    head = [
        '<!doctype html>', f'<html lang="{lang}" dir="{d}">', '<head>', '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f'<title>{esc(title)}</title>',
    ]
    if noindex:
        head.append('<meta name="robots" content="noindex, nofollow">')
    if canonical:
        head.append(f'<link rel="canonical" href="{esc(canonical)}">')
    head += [f"<style>{REF_CSS if reference else CSS}</style>", "</head>", "<body>"]
    if banner:
        head.append(f'<div class="{banner_cls}" role="alert">{esc(banner)}</div>')
    return "\n".join(head + [wrap_ayat(body) if reference else body, "</body>", "</html>"]) + "\n"


def _rel(depth: int) -> str:
    return "../" * depth


def _masala_slug(mid: str) -> str:
    slug = mid.split(":", 1)[1]
    if not re.fullmatch(r"[a-z0-9._-]+", slug):
        raise WebError(f"{mid}: معرّفٌ لا يصلح اسمَ ملف")
    return slug


def _lang_root(lang: str) -> str:
    return "" if lang == "ar" else "en/"


def _footer(L: L10n, lang: str, manifest: dict) -> str:
    audit = manifest.get("audit", "none")
    audit_key = {"machine": "audit_machine", "human": "audit_human"}.get(audit, "audit_none")
    return "\n".join([
        "<footer>",
        f'<p class="notice">{esc(L.w("not_fatwa_site", lang))}</p>',
        f"<p>{esc(L.a('audit_label', lang, L.a(audit_key, lang)))}</p>",
        f"<p>{esc(L.w('trust_note', lang))}</p>",
        # INV-14 · MD.0: إسنادُ نصّ القرآن الذي تشترطه رخصتُه (النسبةُ والرابط) — من جدول نصوص التطبيق نفسه
        f"<p>{esc(L.a('quran_attribution', lang))}</p>",
        f"<p>{esc(L.w('footer_pack', lang, id=manifest['id'], version=manifest.get('version', ''), sha=manifest['sha256'][:12]))}</p>",
        "</footer>",
    ])


def _source_label(g: Graph, L: L10n, src_id: str, lang: str) -> str:
    s = g.by_id.get(src_id, {})
    return L.w("source_by", lang, title=s.get("title", src_id), author=s.get("author", "")) if s else src_id


def _rank_line(g: Graph, L: L10n, q: dict, loci: list[dict], lang: str) -> str:
    """الحكاية قبل الدعوى (INV-03): صيغةُ النسبة تتبع الرتبة، ولا يُقال «مذهب ص» إلا بنصّ المذهب."""
    names = sorted({g.by_id.get(l["source_id"], {}).get("title", l["source_id"]) for l in loci})
    sources = (" و" if lang == "ar" else ", ").join(names)
    key = {"R1": "r1_line", "R3": "r3_line", "R3+": "r3_line"}.get(q["trust"], "r2_line")
    return L.w(key, lang, sources=sources)


def _locus_html(g: Graph, L: L10n, loc: dict, lang: str) -> str:
    src = g.by_id.get(loc["source_id"], {})
    # عناوينُ المسار مقروءةٌ آلياً من الطبعة كالمقتطف: تُفحص على المرجع (INV-14)
    where = " › ".join(g.quran(loc, f"path.{i}", x) for i, x in enumerate(loc.get("path", [])))
    if loc.get("vol") is not None and loc.get("page") is not None:
        where += " — " + L.w("vol_page", lang, vol=loc["vol"], page=loc["page"])
    elif loc.get("page") is not None:
        where += " — " + L.w("page", lang, page=loc["page"])
    parts = [f'<p class="loc"><bdi lang="ar">{esc(_source_label(g, L, loc["source_id"], lang))}</bdi>: '
             f'<bdi lang="ar">{esc(where)}</bdi></p>']
    if src.get("edition"):
        parts.append(f'<p class="loc">{esc(L.w("edition", lang, edition=""))}<bdi lang="ar">{esc(src["edition"])}</bdi></p>')
    # ⛔ INV-09: المقتطف لا يُنشر إلا من مصدرٍ مسموحٍ شحنُ نصّه — ولو بقي في الحزمة خطأً
    if src.get("shippable_text") is True and loc.get("excerpt"):
        parts.append(f'<blockquote lang="ar" dir="rtl">{esc(g.quran(loc, "excerpt", loc["excerpt"]))}</blockquote>')
    else:
        parts.append(f'<p class="loc">{esc(L.w("excerpt_withheld", lang))}</p>')
    return "\n".join(parts)


def _masala_title(g: Graph, m: dict, lang: str) -> str:
    return g.text(m.get("title_key"), lang) or g.text(m.get("question_key"), lang) or m["id"]


def render_masala(g: Graph, L: L10n, manifest: dict, m: dict, qawls: list[tuple[dict, list[dict]]],
                  shown: set[str], lang: str, banner: str) -> str:
    slug = _masala_slug(m["id"])
    other = "en" if lang == "ar" else "ar"
    up = _rel(1 if lang == "ar" else 2)
    other_href = f"{up}{_lang_root(other)}masala/{slug}.html"
    title = _masala_title(g, m, lang)
    b = ["<header>", "<nav>", f'<a href="{_rel(1)}index.html">{esc(L.w("back_index", lang))}</a>',
         f'<a href="{other_href}" lang="{other}">{esc(L.w("other_lang", lang))}</a>', "</nav>", "</header>",
         "<main>", f"<h1>{esc(title)}</h1>"]
    q_text = g.text(m.get("question_key"), lang)
    if q_text:
        b.append(f"<h2>{esc(L.w('question', lang))}</h2>\n<p>{esc(q_text)}</p>")
    b.append(f"<h2>{esc(L.a('opinions', lang))}</h2>")
    for q, loci in qawls:
        madhhab = g.term(f"term:madhhab.{q.get('madhhab', '')}", lang)
        hukm = g.term(f"term:hukm.{str(q.get('ruling', {}).get('hukm', 'unknown')).lower()}", lang)
        who = f"<strong>{esc(madhhab)}</strong>"
        if q.get("holder"):
            who += f' — <bdi lang="ar">{esc(q["holder"])}</bdi>'
        b.append(f'<section class="qawl" id="{esc(q["id"].split(":", 1)[1])}">')
        b.append(f'<p>{who}: <strong>{esc(hukm)}</strong>'
                 f'<span class="badge" title="{esc(q["trust"])}">{esc(q["trust"])} · {esc(L.trust(q["trust"], lang))}</span></p>')
        cond = cond_text(g, L, q.get("ruling", {}).get("conditions"), lang)
        if cond:
            b.append(f'<p class="cond">{esc(L.a("when_cond", lang, cond))}</p>')
        b.append(f'<p class="meta">{esc(_rank_line(g, L, q, loci, lang))}</p>')
        # MH (D-175): ما ساقه المؤلفُ للقول آيةً أو حديثاً، بموضعه — حكايةٌ عن الكتاب لا حكمٌ على الدليل
        for ist, loc in shown_adilla(g, q["id"]):
            matn = g.text(ist.get("wajh_key"), lang)
            if not matn:
                continue
            cited = esc(L.a("dalil_cited", lang, "\x00")).replace("\x00", f'<bdi lang="ar">{esc(matn)}</bdi>')
            b += ['<div class="dalil">', f"<p>{cited}</p>", _locus_html(g, L, loc, lang), "</div>"]
        b.append(f"<h3>{esc(L.a('loci', lang))}</h3>")
        b += [_locus_html(g, L, loc, lang) for loc in loci]
        b.append("</section>")
    # ⛔ مسألةٌ أُسقط منها قولٌ لم يُصَغ (`unformulated:`): ما فوق ليس حصراً للأقوال — يُقال صراحةً (INV-12)
    if any(str(t).startswith("unformulated:") for t in (m.get("tags") or [])):
        b.append(f'<p class="note">{esc(L.a("khilaf_unformulated", lang))}</p>')
    sabab = shown_sabab(g, m["id"])
    if sabab:
        b.append("<ul>" + "".join(f"<li>{esc(L.a('sabab', lang, L.a('sabab_' + s['type'], lang)))}</li>" for s in sabab) + "</ul>")
    sim = similar(g, m["id"], shown)
    if sim:
        b.append(f"<h2>{esc(L.w('similar', lang))}</h2>\n<ul>")
        b += [f'<li><a href="{_masala_slug(o)}.html">{esc(_masala_title(g, g.by_id[o], lang))}</a></li>' for o in sim]
        b.append("</ul>")
    b.append("</main>")
    b.append(_footer(L, lang, manifest))
    return page(lang, f"{title} — {L.w('ref_title', lang)}", "\n".join(b), banner=banner, noindex=bool(banner),
                reference=True)


def render_index(g: Graph, L: L10n, manifest: dict, shown: list[dict], lang: str, banner: str) -> str:
    other = "en" if lang == "ar" else "ar"
    other_href = "en/index.html" if lang == "ar" else "../index.html"
    b = ["<header>", "<nav>", f'<a href="{other_href}" lang="{other}">{esc(L.w("other_lang", lang))}</a>',
         "</nav>", "</header>", "<main>", f"<h1>{esc(L.w('ref_title', lang))}</h1>",
         f"<p>{esc(L.w('index_intro', lang))}</p>",
         f"<p class=\"meta\">{esc(L.w('count_line', lang, n=len(shown)))}</p>"]
    if not shown:
        b.append(f"<p>{esc(L.w('empty_index', lang))}</p>")
    by_bab: dict[str, list[dict]] = {}
    for m in shown:
        by_bab.setdefault(m.get("bab_id", ""), []).append(m)
    for bab_id in sorted(by_bab):
        bab = g.by_id.get(bab_id, {})
        b.append(f"<h2>{esc(g.text(bab.get('name_key'), lang) or bab_id)}</h2>\n<ul>")
        b += [f'<li><a href="masala/{_masala_slug(m["id"])}.html">{esc(_masala_title(g, m, lang))}</a></li>'
              for m in by_bab[bab_id]]
        b.append("</ul>")
    b.append(f"<h2>{esc(L.w('trust_heading', lang))}</h2>\n<ul>")
    b += [f"<li><strong>{r}</strong> · {esc(L.trust(r, lang))}</li>" for r in SHOWN_RANKS[:4]]
    b.append("</ul>")
    b.append("</main>")
    b.append(_footer(L, lang, manifest))
    return page(lang, L.w("ref_title", lang), "\n".join(b), banner=banner, noindex=bool(banner), reference=True)


# ───────────────────────────── الكتابة والفحص ─────────────────────────────

def _prepare_out(out: Path) -> None:
    """لا يُمسح إلا مجلدٌ صنعه المولّد نفسه (شاهدُه MARKER) أو مجلدٌ فارغ — فلا يُمحى عملُ أحد."""
    if out.exists():
        if (out / MARKER).exists():
            shutil.rmtree(out)
        elif any(out.iterdir()):
            raise WebError(f"{out}: مجلدٌ غير فارغ ولم يصنعه المولّد — اختر مجلداً آخر")
    out.mkdir(parents=True, exist_ok=True)
    (out / MARKER).write_text("fiqhlab web_reference\n", encoding="utf-8")


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


HREF = re.compile(r'\b(?:href|src)="([^"]*)"')


def broken_links(out: Path) -> list[str]:
    """كلُّ رابطٍ نسبيّ في كل صفحة يشير إلى ملفٍّ موجود؛ ولا موردَ خارجيّاً يُحمَّل (`src` أو ورقة أنماط)."""
    errs = []
    for f in sorted(out.rglob("*.html")):
        text = f.read_text(encoding="utf-8")
        if re.search(r"<script\b", text, re.I):
            errs.append(f"{f.relative_to(out)}: فيها JavaScript")
        if re.search(r'<link\b[^>]*rel="stylesheet"', text) or re.search(r'\bsrc="(?:https?:)?//', text):
            errs.append(f"{f.relative_to(out)}: موردٌ خارجيّ")
        for h in HREF.findall(text):
            if re.match(r"^(?:https?:|mailto:)", h):
                continue
            target = h.split("#", 1)[0]
            if not target:
                continue
            if not (f.parent / target).resolve().is_file():
                errs.append(f"{f.relative_to(out)}: رابطٌ مكسور {h}")
    return errs


def build_reference(pack_dir: Path, out: Path, allow_dev: bool = False) -> dict:
    """يولّد المرجع الساكن من حزمةٍ مبنيّة. يعيد ملخّصاً للتقرير والاختبار."""
    manifest, rows = load_pack(pack_dir)
    dev = bool(manifest.get("dev"))
    if dev and not allow_dev:
        raise WebError(f"{manifest['id']}: حزمة تطوير (dev) لا يُولَّد منها موقع — لمعاينةٍ داخلية مرّر --allow-dev")
    if not dev and manifest.get("audit") not in ("machine", "human"):
        raise WebError(f"{manifest['id']}: حزمةٌ بلا تدقيقٍ مجتاز (audit={manifest.get('audit')}) — D-050")
    if manifest.get("license_ok") is not True:
        raise WebError(f"{manifest['id']}: البيان لا يشهد بسلامة الرخص (INV-09)")
    g, L = Graph(rows), L10n()
    shown_q = {m["id"]: shown_qawls(g, m["id"]) for m in g.of("Masala") if m.get("status", "active") == "active"}
    shown = [m for m in g.of("Masala") if shown_q.get(m["id"])]
    shown_ids = {m["id"] for m in shown}
    # تُبنى الصفحاتُ في الذاكرة أوّلاً: رفضُ INV-14 لا يترك نصفَ موقعٍ ولا يمسح مخرجاً سابقاً
    files: dict[str, str] = {}
    for lang in LANGS:
        banner = L.w("preview_banner", lang) if dev else ""
        root = _lang_root(lang)
        files[root + "index.html"] = render_index(g, L, manifest, shown, lang, banner)
        for m in shown:
            files[f"{root}masala/{_masala_slug(m['id'])}.html"] = render_masala(
                g, L, manifest, m, shown_q[m["id"]], shown_ids, lang, banner)
    if g.quran.errors:
        raise WebError("⛔ INV-14 — لفظٌ قرآنيٌّ لا يطابق المرجع المثبَّت أو غيرُ معلَّم:\n" + "\n".join(g.quran.errors))
    _prepare_out(out)
    for rel, text in sorted(files.items()):
        _write(out / rel, text)
    errs = broken_links(out)
    if errs:
        raise WebError("\n".join(errs))
    hidden = sorted(q["id"] for q in g.of("Qawl") if q.get("trust") not in SHOWN_RANKS)
    return {"pack": manifest["id"], "dev": dev, "masail": len(shown),
            "qawls": sum(len(v) for v in shown_q.values()), "hidden_r0": len(hidden),
            "adilla": sum(len(shown_adilla(g, q["id"])) for v in shown_q.values() for q, _ in v),
            "ayat": g.quran.ayat,
            "pages": len(list(out.rglob("*.html")))}


# ───────────────────────────── صفحتا MC.8 ─────────────────────────────

INLINE = [
    (re.compile(r"\[([^\]]+)\]\(((?:https://|mailto:)[^)\s]+|[a-z0-9._-]+\.html)\)"),
     lambda m: f'<a href="{m.group(2)}">{m.group(1)}</a>'),
    (re.compile(r"\*\*(.+?)\*\*"), lambda m: f"<strong>{m.group(1)}</strong>"),
    (re.compile(r"`([^`]+)`"), lambda m: f"<code>{m.group(1)}</code>"),
]


def _inline(s: str) -> str:
    s = html.escape(s, quote=False)
    for rx, fn in INLINE:
        s = rx.sub(fn, s)
    return s


def md_blocks(md: str, lang: str) -> str:
    """ما بين `<!-- publish:<lang> -->` و`<!-- /publish -->` وحده، بعد حذف الملاحظات الداخلية (`>`)."""
    parts = re.findall(rf"<!-- publish:{lang} -->\n(.*?)<!-- /publish -->", md, re.S)
    if not parts:
        raise WebError(f"لا نصّ منشوراً بلغة {lang} (علامات publish مفقودة)")
    return "\n\n".join(parts)


def md_to_html(md: str) -> str:
    """مُحوِّلٌ صغيرٌ حتميّ لما تستعمله الوثيقتان: عناوين، وقوائم، وفقرات، وخطٌّ عريض، وروابط، وشيفرة."""
    out: list[str] = []
    para: list[str] = []
    lst: str | None = None

    def flush() -> None:
        nonlocal lst
        if para:
            out.append("<p>" + _inline(" ".join(para)) + "</p>")
            para.clear()
        if lst:
            out.append(f"</{lst}>")
            lst = None

    for raw in md.splitlines():
        line = raw.rstrip()
        if not line.strip() or line.lstrip().startswith(">"):
            flush()
            continue
        h = re.match(r"^(#{1,4})\s+(.*)$", line)
        item = re.match(r"^\s*(?:(-)|(\d+)\.)\s+(.*)$", line)
        if h:
            flush()
            n = len(h.group(1))
            out.append(f"<h{n}>{_inline(h.group(2))}</h{n}>")
        elif item:
            kind = "ul" if item.group(1) else "ol"
            if para:
                out.append("<p>" + _inline(" ".join(para)) + "</p>")
                para.clear()
            if lst != kind:
                if lst:
                    out.append(f"</{lst}>")
                out.append(f"<{kind}>")
                lst = kind
            out.append(f"<li>{_inline(item.group(3))}</li>")
        else:
            if lst:
                out.append(f"</{lst}>")
                lst = None
            para.append(line.strip())
    flush()
    return "\n".join(out)


def site_config() -> dict:
    return json.loads((SITE / "site.json").read_text(encoding="utf-8"))


def privacy_url(cfg: dict | None = None) -> str:
    return (cfg or site_config())["base_url"] + "privacy.html"


def missing_fields(cfg: dict) -> list[str]:
    """ما يمنع صفحةَ النشر. ⭐ البريدُ **أو** صفحةُ البلاغات العامّة تكفي وسيلةَ تواصل (O-13 · D-108):
    سياسةُ بيانات المستخدم في Play تشترط «نقطةَ اتصالٍ أو آليةً للاستفسار» لا بريداً بعينه، فلا يُنشر
    بريدُ المالك من عندنا. ⛔ أمّا اسمُ المطوّر فلا بديلَ عنه: يطابق حسابَ Play حرفاً ولا يُخترع."""
    miss = [k for k in ("developer_name", "effective_date") if not cfg.get(k)]
    if not (cfg.get("contact_email") or cfg.get("issues_url")):
        miss.append("contact_email|issues_url")
    return miss


def _fill(md: str, cfg: dict) -> str:
    vals = {k: (cfg.get(k) or f"⟨{k}⟩") for k in PLACEHOLDERS}
    if cfg.get("issues_url"):
        vals["issues_url"] = f"[{cfg['issues_url']}]({cfg['issues_url']})"
    if cfg.get("contact_email"):
        vals["contact_email"] = f"[{cfg['contact_email']}](mailto:{cfg['contact_email']})"
    elif cfg.get("issues_url"):
        # بلا بريد: تُحذف جملةُ البريد وتبقى صفحةُ البلاغات وحدها وسيلةَ التواصل
        md = md.replace("راسلنا على **{contact_email}**، أو اكتب لنا", "اكتب لنا")
        md = md.replace("email **{contact_email}**, or write to us", "write to us")
    for k, v in vals.items():
        md = md.replace("{" + k + "}", v)
    return md


def render_pages(out: Path | None = None, release: bool = False) -> dict:
    """`index.html` من `docs/LANDING_COPY.md` و`privacy.html` من `docs/PRIVACY_POLICY.md`، ثنائيّتا اللغة.

    ⛔ `--release` يرفض إن بقي حقلٌ من `site/site.json` فارغاً (اسمُ المطوّر · بريدُ التواصل…):
    سياسة Play تشترط أن تسمّي الصفحةُ الجهةَ المطابقة لصفحة المتجر وأن تذكر وسيلةَ تواصل.
    وبلا `--release` تُكتب مسوّدةً بلافتةٍ ظاهرة، فلا تُنشر خطأً على أنها تامّة.
    """
    out = out or SITE
    cfg, L = site_config(), L10n()
    miss = missing_fields(cfg)
    if release and miss:
        raise WebError("لا تُبنى صفحتا النشر وفي site/site.json حقولٌ فارغة: " + " · ".join(miss))
    banner = " · ".join(L.w("draft_banner", lg, fields="، ".join(miss) if lg == "ar" else ", ".join(miss))
                        for lg in LANGS) if miss else ""
    landing = (ROOT / "docs" / "LANDING_COPY.md").read_text(encoding="utf-8")
    policy = _fill((ROOT / "docs" / "PRIVACY_POLICY.md").read_text(encoding="utf-8"), cfg)

    def footer() -> str:
        return "<footer>" + "".join(
            f'<p lang="{lg}" dir="{"rtl" if lg == "ar" else "ltr"}" class="notice">{esc(L.w("not_fatwa_site", lg))}</p>'
            for lg in LANGS) + "</footer>"

    def section(lg: str, body: str) -> str:
        return f'<section lang="{lg}" dir="{"rtl" if lg == "ar" else "ltr"}">\n{body}\n</section>'

    nav_index = ('<header><nav><a href="privacy.html">' + esc(L.w("privacy", "ar")) + '</a>'
                 '<a href="privacy.html" lang="en">' + esc(L.w("privacy", "en")) + "</a></nav></header>")
    idx_body = "\n".join([
        nav_index, "<main>", f"<h1>{esc(L.w('landing_title', 'ar'))}</h1>",
        section("ar", md_to_html(md_blocks(landing, "ar"))),
        section("en", f"<h2>{esc(L.w('landing_title', 'en'))}</h2>\n" + md_to_html(md_blocks(landing, "en"))),
        "</main>", footer()])
    nav_priv = ('<header><nav><a href="index.html">' + esc(L.w("home", "ar")) + '</a>'
                '<a href="index.html" lang="en">' + esc(L.w("home", "en")) + "</a></nav></header>")
    priv_body = "\n".join([
        nav_priv, "<main>", section("ar", md_to_html(md_blocks(policy, "ar"))),
        section("en", md_to_html(md_blocks(policy, "en"))), "</main>", footer()])
    out.mkdir(parents=True, exist_ok=True)
    kw = {"banner": banner, "noindex": bool(miss), "banner_cls": "banner draft"}
    _write(out / "index.html", page("ar", L.w("landing_title", "ar"), idx_body, canonical=cfg["base_url"], **kw))
    _write(out / "privacy.html", page("ar", f"{L.w('privacy', 'ar')} — لباب العلم", priv_body,
                                      canonical=privacy_url(cfg), **kw))
    return {"out": str(out), "draft": bool(miss), "missing": miss, "privacy_url": privacy_url(cfg)}


# ───────────────────────────── الأمر ─────────────────────────────

def main(argv: list[str]) -> int:
    try:
        if argv[:1] == ["build"] and len(argv) >= 3:
            s = build_reference(Path(argv[1]), Path(argv[2]), allow_dev="--allow-dev" in argv)
            flag = " · ⚠️ معاينة داخلية (dev)" if s["dev"] else ""
            print(f"✓ مرجع {s['pack']}: {s['masail']} مسألة · {s['qawls']} قولاً · {s['pages']} صفحة"
                  f" · {s['adilla']} دليلاً · {s['ayat']} مقطعاً قرآنياً من المرجع المثبَّت"
                  f" · حُجب {s['hidden_r0']} قولاً غير متحقَّق{flag}")
            return 0
        if argv[:1] == ["pages"]:
            rest = [a for a in argv[1:] if not a.startswith("--")]
            s = render_pages(Path(rest[0]) if rest else None, release="--release" in argv)
            state = f"مسوّدة (ناقص: {'، '.join(s['missing'])})" if s["draft"] else "جاهزة للنشر"
            print(f"✓ صفحتا MC.8 في {s['out']}: {state} · رابط الخصوصية {s['privacy_url']}")
            return 0
    except WebError as e:
        print(f"✗ {e}", file=sys.stderr)
        return 2
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
