# عيّنة D-268: 40 موضعاً من الدعاوى المشحونة (الصلاة والفرائض) وأقوال الصيام والحجّ
import json, random, glob, sys
root = sys.argv[1]
random.seed(268)

def graph(p):
    return [json.loads(l) for l in open(f"{root}/packs/{p}/graph.jsonl")]

def claims(p):
    rows = []
    for f in sorted(glob.glob(f"{root}/claims/{p}/*.jsonl")):
        rows += [json.loads(l) for l in open(f) if l.strip()]
    return rows

def loci_of(rows, live_only):
    L = {r["id"]: r for r in rows if r.get("entity") == "Locus"}
    used = set()
    for r in rows:
        if r.get("entity") == "Claim" and (not live_only or (r.get("status") == "active" and r.get("trust", "R0") != "R0")):
            used.update(r.get("locus_ids", []))
    return [L[i] for i in sorted(used) if i in L]

plan = [("salah", "graph", {"src:bidayat-al-mujtahid": 8, "src:zad-al-maad": 4}),
        ("faraid", "graph", {"src:bidayat-al-mujtahid": 3, "src:al-mughni": 4, "src:al-kharshi": 3,
                             "src:tabyin-al-haqaiq": 2, "src:al-muhadhdhab": 2}),
        ("sawm", "claims", {"src:bidayat-al-mujtahid": 7}),
        ("hajj", "claims", {"src:bidayat-al-mujtahid": 7})]
out = []
for pack, kind, quota in plan:
    rows = graph(pack) if kind == "graph" else claims(pack)
    loci = loci_of(rows, kind == "claims")
    for src, n in quota.items():
        pool = [l for l in loci if l["source_id"] == src and len(l["excerpt"]) >= 25]
        for l in random.sample(pool, n):
            out.append({"pack": pack, "id": l["id"], "src": src, "page": l["page"], "excerpt": l["excerpt"]})
for i, o in enumerate(out, 1):
    o["n"] = i
    print(json.dumps(o, ensure_ascii=False))
