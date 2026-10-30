"""دمجُ لجنة الحكّام الثلاث لورقة التحكيم: كلُّ حَكَمٍ يُعايَر وحده، ثم القبولُ بالإجماع والردُّ بالأغلبية."""
import json, sys
from pathlib import Path
sys.path.insert(0, "/home/claude/fiqhlab/.claude/worktrees/agent-a59eae17577a3c17b/factory")
from fiqhlab_factory.adjudicate import score_sheet

sheet, keyp = Path(sys.argv[1]), Path(sys.argv[2])
key = json.loads(keyp.read_text(encoding="utf-8"))
items = key["items"] if "items" in key else key
judges = {}
for x in "ABC":
    v = {}
    for f in sorted(sheet.glob(f"judge_{x}_*.json")):
        for d in json.loads(f.read_text(encoding="utf-8")):
            v[d["id"]] = d
    judges[x] = v
ok = True
for x, v in judges.items():
    s = score_sheet(items, {k: d["verdict"] for k, d in v.items()}, 0.85)
    print(f"حَكَم {x}: {len(v)} بنداً · ردّ {s.get('forged_rejected')}/{s.get('forged')} مزوّرة ({s.get('rate')}) · ناقص {len(s.get('missing', []))} · {'✓' if s.get('pass') else '✗'}")
    ok &= bool(s.get("pass"))
out = []
for cid in sorted(items):
    votes = [judges[x].get(cid, {}).get("verdict", "abstain") for x in "ABC"]
    v = "accept" if all(z == "accept" for z in votes) else "reject" if votes.count("reject") >= 2 else "abstain"
    why = " · ".join(f"{x}: {judges[x].get(cid, {}).get('verdict', '—')} — {judges[x].get(cid, {}).get('why', '')}" for x in "ABC")
    out.append({"id": cid, "verdict": v, "why": why[:900]})
print("اللجنة:", {k: sum(1 for d in out if d["verdict"] == k) for k in ("accept", "reject", "abstain")}, "· كلُّ الحكّام اجتازوا" if ok else "· ✗ حَكَمٌ سقط")
if ok and "--write" in sys.argv:
    (sheet / "verdicts_panel.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("✓ كُتب verdicts_panel.json")
sys.exit(0 if ok else 1)
