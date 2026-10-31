# كشف قفزات رقم الصفحة عن تسلسل الأوراق في المخزن (D-268)
import json, glob, sys, collections
root = sys.argv[1]
for f in sorted(glob.glob(f"{root}/factory/store/*.jsonl")):
    if f.endswith("llm_usage.jsonl"):
        continue
    seq = []
    for l in open(f):
        try:
            r = json.loads(l)
        except Exception:
            continue
        if "page" in r and "leaf" in r and isinstance(r["page"], int) and isinstance(r["leaf"], int):
            k = (r["leaf"], r["page"])
            if not seq or seq[-1] != k:
                seq.append(k)
    if not seq:
        print(f.split("/")[-1], "بلا leaf"); continue
    offs = collections.Counter(p - l for l, p in sorted(set(seq)))
    common = offs.most_common(1)[0][0]
    bad = sorted({(l, p) for l, p in seq if p - l != common})
    print(f.split("/")[-1], "الإزاحة الغالبة", common, "شاذّ", len(bad), bad[:30])
