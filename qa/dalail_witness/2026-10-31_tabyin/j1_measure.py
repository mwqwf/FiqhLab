"""D-274 · قياسُ ترقيم دلائل 23023 في **ج1** (كتاب الزكاة) بصور طبعة بولاق نفسها (`thkd1`) — بعد تنبيه المشرف أنّ ج6 لا يشهد لج1.

الطريق (حتميٌّ بعد القراءة):
1. قارئٌ مستقلّ (`claude -p --allowedTools Read`) **أعمى عن نصّ دلائل** يقرأ كلَّ ورقةٍ من `qa/audits/leaves/tabyin-al-haqaiq-j1/`
   ويعيد: رقمَ الصفحة المطبوع، وأوّلَ نحو 15 كلمةً من الشرح (أعلى الصفحة) وآخرَها، ولا يقرأ الحاشية. أجوبتُه الخامُ في `j1_reader/`.
2. هذا الملفّ يقيس ثلاثيّاتِ كلمات ما قرأه على **كلّ** صفحات الزكاة في المخزن (مقاطع دلائل `author`، ص251–311)، ويختار أعلاها:
   الورقةُ «مقيسة» إن بلغت الأعلى ≥20٪ من ثلاثيّاتها، و«مطابقة» إن كانت أعلى الصفحات وحدها هي **رقمُها المطبوع نفسه**.
   والقراءةُ المختلَقةُ لا تطابق صفحةً أصلاً فلا تشهد لشيء (لا تُحتسب مقيسة).
⛔ لا نصَّ من الشاملة في الناتج (INV-09): أرقامٌ ونِسَبٌ وحدها.
تشغيل: python qa/dalail_witness/2026-10-31_tabyin/j1_measure.py score   ⇐ j1_numbering.jsonl بجواره
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "factory"))
from fiqhlab_factory.arabic import normalize  # noqa: E402

MIN = 0.2


def grams(t: str) -> set:
    w = normalize(t).split()
    return {" ".join(w[i:i + 3]) for i in range(len(w) - 2)}


def pages() -> dict[int, set]:
    out: dict[int, set] = {}
    for ln in (ROOT / "factory" / "store" / "tabyin-al-haqaiq.jsonl").read_text(encoding="utf-8").splitlines():
        s = json.loads(ln)
        if s.get("vol") == 1 and s.get("dalail") and s.get("origin") == "author":
            out.setdefault(s["page"], set()).update(grams(s["text"]))
    return out


def answers() -> list[dict]:
    rows = []
    for f in sorted((HERE / "j1_reader").glob("*.json")):
        txt = f.read_text(encoding="utf-8").strip()
        txt = re.sub(r"^```(?:json)?|```$", "", txt).strip()
        rows += json.loads(txt)
    return rows


def score() -> list[dict]:
    pg = pages()
    out = []
    for a in sorted(answers(), key=lambda x: int(x["leaf"])):
        g = grams(f"{a.get('first', '')} {a.get('last', '')}")
        sims = {p: (len(g & s) / len(g) if g else 0.0) for p, s in pg.items()}
        best = max(sims.values()) if sims else 0.0
        top = sorted(p for p, v in sims.items() if v == best)
        printed = a.get("printed_page")
        printed = int(printed) if str(printed).isdigit() else None
        measured = best >= MIN
        out.append({"leaf": int(a["leaf"]), "printed_page": printed, "dalail_best": top, "best": round(best, 3),
                    "at_printed": round(sims.get(printed, 0.0), 3) if printed else None, "grams": len(g),
                    "measured": measured, "match": measured and top == [printed]})
    return out


if __name__ == "__main__":
    if sys.argv[1:] != ["score"]:
        print(__doc__)
        sys.exit(2)
    rows = score()
    (HERE / "j1_numbering.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                                             encoding="utf-8")
    m = [r for r in rows if r["measured"]]
    print(f"ج1: أوراق {len(rows)} · مقيسة {len(m)} · مطابقة {sum(r['match'] for r in m)} · "
          f"صفحاتٌ مطبوعة {sorted({r['printed_page'] for r in m if r['printed_page']})}")
