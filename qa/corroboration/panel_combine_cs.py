"""دمجُ لجنة التعاضد (D-200): كلُّ حَكَمٍ يُعايَر وحده بمسطرة `score_verdicts`، ثم same بالإجماع وdifferent بالأغلبية."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "factory"))
from fiqhlab_factory.corroborate_sheet import score_verdicts

sheet, keyp = Path(sys.argv[1]), Path(sys.argv[2])
items = json.loads(keyp.read_text(encoding="utf-8"))["items"]
J = {}
for x in "ABC":
    J[x] = {d["id"]: d for f in sorted(sheet.glob(f"judge_{x}_*.json")) for d in json.loads(f.read_text(encoding="utf-8"))}
ok = True
for x, v in J.items():
    s = score_verdicts(items, {k: d["verdict"] for k, d in v.items()}, 0.85)
    print(f"  حَكَم {x}: {s.get('forged_rejected')}/{s.get('forged')} ({s.get('rate')}) {'✓' if s.get('pass') else '✗'}")
    ok &= bool(s.get("pass"))
out = []
for cid in sorted(items):
    votes = [J[x].get(cid, {}).get("verdict", "abstain") for x in "ABC"]
    v = "same" if all(z == "same" for z in votes) else "different" if votes.count("different") >= 2 else "abstain"
    out.append({"id": cid, "verdict": v, "why": " · ".join(f"{x}: {J[x].get(cid, {}).get('why', '')}" for x in "ABC")[:900]})
print("  اللجنة:", {k: sum(1 for d in out if d["verdict"] == k) for k in ("same", "different", "abstain")})
if ok and "--write" in sys.argv:
    (sheet / "verdicts_panel.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
sys.exit(0 if ok else 1)
