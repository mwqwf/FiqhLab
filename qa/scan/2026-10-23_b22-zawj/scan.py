# مسحٌ حتميٌّ (قراءةٌ فقط) لنمط b22-zawj: متغيّرٌ منطقيٌّ قيدُ أقواله يناقض مثالَ صفحتها.
# ثلاث إشارات، كلٌّ بمعيارٍ مكتوبٍ قبل التشغيل:
#   (أ) الاسم: معرّفُ المتغيّر وعنوانُه العربيّ مختلفا القطبية (أحدهما نفيٌ «عدم/غياب/no_/adam_» والآخر إثبات).
#   (ب) المقتطف: ورقةُ «X: لا» (eq false أو ne true) والمقتطفُ نفسُه (جملةُ المثال) يذكر X وارثاً
#       («للزوج»، «الزوج»…)، أو «X: نعم» وعنوانُ المتغيّر نفيٌ لِما في المقتطف.
#   (ج) التدقيق: حالةٌ حقيقيّة (لا مزوّرة) من أوراق التدقيق البصريّ حُكم عليها بغير `correct`
#       وملاحظتُها تذكر اسمَ المتغيّر.
# الخرج: findings.json بجوار هذا الملف. لا يكتب في المدوّنة شيئاً.
import collections
import glob
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "factory"))
from fiqhlab_factory.arabic import normalize  # noqa: E402

E, FILE = {}, {}
for f in sorted(glob.glob(str(ROOT / "claims" / "faraid" / "*.jsonl"))):
    for i, ln in enumerate(open(f, encoding="utf-8")):
        if ln.strip():
            d = json.loads(ln)
            k = d.get("id") or f"_{f}_{i}"
            E[k] = d
            FILE[k] = Path(f).name
AR = {d["key"]: d["body"] for d in E.values() if d.get("entity") == "Text" and d.get("lang") == "ar"}
VARS = {d["id"]: d for d in E.values() if d.get("entity") == "Variable"}

NEG_ID = re.compile(r"(^|[._])(no|not|without|absence|absent|adam|ghiyab|faqd|la|bila|lack)(_|$)")
NEG_AR = re.compile(r"(^|\s)(عدم|غياب|فقد|فقدان|انعدام|انتفاء|بلا|بدون|ليس|لا)\s")
STRIP = re.compile(r"^(وجود|عدد|هل|كون|حضور|بقاء)\s+")


def leaves(node, weak=False):
    """أوراقُ الشجرة (var/op/value)، و`weak` لما تحت «أو» أو «ليس»."""
    if not isinstance(node, dict):
        return
    for op in ("all", "any"):
        if isinstance(node.get(op), list):
            for k in node[op]:
                yield from leaves(k, weak or op == "any")
            return
    if isinstance(node.get("not"), dict):
        yield from leaves(node["not"], True)
        return
    if {"var", "op", "value"} <= set(node):
        yield node, weak


def says_false(lf):
    return (lf["op"] == "eq" and lf["value"] is False) or (lf["op"] == "ne" and lf["value"] is True)


def says_true(lf):
    return (lf["op"] == "eq" and lf["value"] is True) or (lf["op"] == "ne" and lf["value"] is False)


def noun_forms(name):
    n = normalize(STRIP.sub("", NEG_AR.sub(" ", " " + name).strip()))
    n = re.sub(r"\(.*?\)", "", n).strip()
    if not n or len(n) < 3:
        return []
    head = n.split()[0]
    bare = head[2:] if head.startswith("ال") else head
    forms = {head, "ل" + head, "لل" + bare, bare + " "} if len(bare) >= 3 else {head}
    return sorted(forms)


# حالاتُ التدقيق الحقيقيّة غيرُ الصحيحة
AUD = collections.defaultdict(list)
for f in sorted(glob.glob(str(ROOT / "qa" / "audits" / "faraid.*.jsonl"))):
    for ln in open(f, encoding="utf-8"):
        try:
            d = json.loads(ln)
        except ValueError:
            continue
        if d.get("_forge") or d.get("forged_from") or d.get("verdict") in (None, "correct"):
            continue
        AUD[d.get("claim")].append({"file": Path(f).name, "batch": d.get("batch"),
                                     "verdict": d.get("verdict"), "note": d.get("note", "")})

out = {"name_polarity": [], "excerpt_contradiction": [], "audit_note": [], "stats": {}}
n_leaf = 0
for q in E.values():
    if q.get("entity") != "Qawl":
        continue
    m = E.get(q.get("masala_id"))
    if not m or m.get("status") != "active":
        continue
    cond = (q.get("ruling") or {}).get("conditions")
    claims = [E[c] for c in q.get("claims", []) if c in E and E[c].get("status") == "active"]
    excerpts = [(E[li].get("source_id"), E[li].get("page"), E[li].get("excerpt", ""))
                for c in claims for li in c.get("locus_ids", []) if li in E]
    for lf, weak in leaves(cond):
        v = VARS.get(lf["var"])
        if not v or v.get("type") != "bool":
            continue
        n_leaf += 1
        name = AR.get(v.get("name_key"), "")
        base = {"masala": m["id"], "qawl": q["id"], "holder": q.get("holder"), "var": lf["var"],
                "name": name, "op": lf["op"], "value": lf["value"], "weak": weak}
        id_neg = bool(NEG_ID.search(lf["var"].rsplit(".", 1)[-1]))
        ar_neg = bool(NEG_AR.search(" " + name + " "))
        if id_neg != ar_neg:
            out["name_polarity"].append(base | {"id_negative": id_neg, "name_negative": ar_neg})
        forms = noun_forms(name)
        if forms and not ar_neg and says_false(lf):
            for src, page, ex in excerpts:
                nx = normalize(ex) + " "
                hit = [w for w in forms if w in nx]
                if hit:
                    out["excerpt_contradiction"].append(base | {"source": src, "page": page,
                                                                "hit": hit, "excerpt": ex})
        if forms and ar_neg and says_true(lf):
            for src, page, ex in excerpts:
                nx = normalize(ex) + " "
                hit = [w for w in forms if w in nx]
                if hit:
                    out["excerpt_contradiction"].append(base | {"source": src, "page": page,
                                                                "hit": hit, "excerpt": ex,
                                                                "negated_name": True})
        nn = normalize(STRIP.sub("", name))
        for c in claims:
            for a in AUD.get(c["id"], []):
                if nn and (nn in normalize(a["note"]) or normalize(name) in normalize(a["note"])):
                    out["audit_note"].append(base | {"claim": c["id"]} | a)

out["stats"] = {"bool_leaves": n_leaf, "bool_vars": sum(1 for v in VARS.values() if v.get("type") == "bool"),
                "name_polarity": len(out["name_polarity"]),
                "excerpt_contradiction": len(out["excerpt_contradiction"]),
                "audit_note": len(out["audit_note"])}
(HERE / "findings.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(json.dumps(out["stats"], ensure_ascii=False))
