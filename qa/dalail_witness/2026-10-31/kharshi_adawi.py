# تقدير ما في مواضع الخرشي المشحونة من كلام العدوي: أقرب علامةٍ قبل المقتطف في نصّ صفحته (D-268)
import json, re, collections, sys
root = sys.argv[1]
rows = [json.loads(l) for l in open(f"{root}/factory/store/al-kharshi.jsonl")]

def norm(s):
    return re.sub(r"\s+", " ", s.replace("/", " ")).strip()

store = collections.defaultdict(list)
for r in rows:
    store[r["page"]].append((r["origin"], norm(r["text"])))
g = [json.loads(l) for l in open(f"{root}/packs/faraid/graph.jsonl")]
res = collections.Counter(); out = []
for x in g:
    if x.get("entity") != "Locus" or x["source_id"] != "src:al-kharshi":
        continue
    e = norm(x["excerpt"]); verdict = "غير موجود"
    for o, t in store.get(x["page"], []):
        i = t.find(e)
        if i < 0:
            continue
        before = t[:i]
        q = before.rfind("(قوله"); s = max(before.rfind("(ش)"), before.rfind("(ص)"))
        if q < 0 and s < 0:
            verdict = "بلا علامة قبله"
        elif q > s:
            verdict = "بعد (قوله) ⇐ العدوي غالباً"
        else:
            verdict = "بعد (ش)/(ص) ⇐ الخرشي غالباً"
        break
    res[verdict] += 1
    out.append((x["page"], verdict, x["id"]))
print(dict(res))
for p, v, i in sorted(out):
    print(p, v, i)
