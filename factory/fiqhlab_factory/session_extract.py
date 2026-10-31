"""الاستخراجُ بوكلاء الجلسة (D-266): مستخرجٌ اختياريٌّ `file:claude-session` لحزمٍ مسمّاة، بطورين: تصديرٌ واستيراد.

**لماذا:** لا مفتاحَ Gemini في الجلسة، وHugging Face وOllama محجوبان، فلا نموذجَ محلّيّاً. وفي الجلسة وكلاءُ `claude -p`.
فصار نداءُ المستخرج والمحقّق **ملفّاً** كما صار المدقّقُ البصريّ ملفّاً (D-108): `extract.run` يكتب الحالةَ ويُكمل
غيرَها، والوكلاءُ يجيبون، ثم يُستورد الجوابُ ويُعاد `run` فيقرؤه.

⛔ **الأدوارُ بالعائلة المسجَّلة على الدعوى لا بالثابت العامّ:** `llm.EXTRACTOR` و`llm.VERIFIER` لا يُمسّان، فحارسا الحَكَم
والمدقّق (`adjudicate._arbiter_client` · `ingest_sheet` · `audit_visual._auditor_client`) يقرآنهما كما كانا لكلّ حزمة.
والمستخرجُ هنا يُختار بمتغيّر بيئةٍ صريح (`FIQHLAB_EXTRACTOR=file:claude-session`) ولحزمةٍ في `CLAUDE_PACKS` وحدها،
ودعاواه موسومةٌ `extractor_family: "claude"` (‏`extract.claim_rows`). وعلى الوسم تقوم الحواجز:
  - `trust.compute_rank`: لا ترتفع فوق R1 ما دام كلُّ من وافق عليها من عائلتها نفسِها.
  - `adjudicate.ingest_sheet`: ما يولد R0 منها لا يُحسم إلا بلجنةٍ عمياء ثلاثيّة بمزوّرات (لا حَكَمٌ واحد).
  - `pack.audit_gate`: لا تُشحن حزمتُها إلا بتعدادٍ شاملٍ مكتمل (D-141)، ولا تكفي العيّنة.
  - البيانُ والتقاريرُ تحمل `same_family_as_arbiter` صراحةً.

الدورة (والأوامرُ في `docs/M11_SOURCES_PREP.md` §٣ج):
  FIQHLAB_EXTRACTOR=file:claude-session python -m fiqhlab_factory.extract sawm src:… 'كتاب الصيام' 2 --scope=siyam --leaves=200-225
  python -m fiqhlab_factory.session_extract export sawm         ⇐ ops/claude_extract/sawm/batches/bNNN/cases.json
  python -m fiqhlab_factory.session_extract agents sawm [--jobs 4] [--work <مجلدٌ خارج المستودع>]
  python -m fiqhlab_factory.session_extract import sawm         ⇐ يتحقّق من الأجوبة ويكتب answers.jsonl ببصماتها
  ثم يُعاد أمرُ الاستخراج (جولةُ التحقّق)، ثم export/agents/import، ثم الاستخراجُ ثالثةً فتُكتب القطع.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .claims import ROOT
from .llm import EXTRACTOR, VERIFIER, VERIFIER_FALLBACK, Client, Pending, parse_json

ENV = "FIQHLAB_EXTRACTOR"
MODEL = "file:claude-session"      # ⛔ اسمُ عائلةٍ عامّ لا معرّفُ نموذجٍ محدّد (كالمدقّق البصريّ)
FAMILY = "claude"
# ⛔ الحزمُ المسمّاة وحدها: ما سواها يُستخرج بالثابت العامّ (Gemini) أو لا يُستخرج — فلا تتسلّل العائلةُ إلى حزمةٍ قائمة
CLAUDE_PACKS = ("sawm", "hajj", "zakat")
# ⛔ D-274: والزكاةُ لمصدرٍ واحدٍ فيها: التبيين من نصّ دلائل (ج1) — فلا تتسلّل العائلةُ إلى «بداية المجتهد» المشحونة بـGemini
CLAUDE_SOURCES = {"zakat": ("src:tabyin-al-haqaiq",)}
DIR_ENV = "FIQHLAB_EXTRACT_DIR"
VERIFY_BATCH = 8
_LOCK = threading.Lock()

BRIEF = """أنت وكيلٌ مستقلّ في مصنع بيانات فقهية. أمامك حالاتٌ في JSON، لكلٍّ `id` و`prompt`.
نفّذ تعليمةَ كلّ `prompt` كما هي حرفاً، ومن النصّ المعطى فيها وحده: لا تضف شيئاً من علمك، ولا تخمّن ما لم يقله النصّ.
والمقتطفاتُ التي تُطلب منسوخةٌ من النصّ حرفاً كما هو.
أعد JSON فقط، بلا شرحٍ قبله ولا بعده، بهذا الشكل:
{"answers": [{"id": "<المعرّف>", "answer": <كائن JSON الذي تطلبه تعليمةُ الحالة>}, …]}
جوابٌ واحدٌ لكلّ حالة، بلا زيادة ولا نقص.

الحالات:
"""


def chosen(env: dict | None = None) -> str:
    """المستخرجُ المختار: "" للثابت العامّ (Gemini · كما كان)، أو `file:claude-session`. وأيُّ قيمةٍ أخرى تُرفض."""
    val = ((env if env is not None else os.environ).get(ENV) or "").strip()
    if val and val != MODEL:
        raise SystemExit(f"⛔ {ENV}={val!r} غيرُ معروف — المقبولُ `{MODEL}` وحده، أو بلا قيمة للمستخرج العامّ (D-266)")
    return val


def session_dir(pack: str, env: dict | None = None) -> Path:
    got = ((env if env is not None else os.environ).get(DIR_ENV) or "").strip()
    return Path(got) if got else ROOT / "ops" / "claude_extract" / pack


def clients(pack: str, env: dict | None = None, source_id: str | None = None):
    """(المستخرج، المحقّق) لحزمة. بلا `FIQHLAB_EXTRACTOR` هما `Client(EXTRACTOR)` و`Client(VERIFIER, …)` كما كانا حرفاً."""
    if not chosen(env):
        return Client(EXTRACTOR), Client(VERIFIER, fallback=VERIFIER_FALLBACK)
    if pack not in CLAUDE_PACKS:
        raise SystemExit(f"⛔ الاستخراجُ بعائلة {FAMILY} للحزم المسمّاة وحدها {CLAUDE_PACKS}، لا لـ{pack!r} (D-266)")
    if pack in CLAUDE_SOURCES and source_id not in CLAUDE_SOURCES[pack]:
        raise SystemExit(f"⛔ الاستخراجُ بعائلة {FAMILY} في {pack!r} لمصادرها المسمّاة وحدها {CLAUDE_SOURCES[pack]}، "
                         f"لا لـ{source_id!r} (D-274)")
    d = session_dir(pack, env)
    return SessionAsker(d, "extract"), SessionAsker(d, "verify")


class SessionAsker:
    """واجهةُ `Client.ask` نفسُها: جوابٌ مستورَدٌ لهذه الحالة، أو تُكتب الحالةُ ويُرفع `llm.Pending`.

    ⛔ لا يُخترع جوابٌ بحال: غيابُه انتظارٌ لا موافقةٌ ولا رفض. ومعرّفُ الحالة بصمةُ دورها ونصّها.
    """

    def __init__(self, d: Path, role: str):
        if role not in ("extract", "verify", "repair"):
            raise ValueError(role)
        self.d, self.role = Path(d), role

    def ask(self, prompt: str, json_mode: bool = True, tag: str = "", **_):
        cid = case_id(self.role, prompt)
        with _LOCK:
            got = answers(self.d).get(cid)
            if got is not None:
                return got["answer"], MODEL
            if cid not in cases(self.d):
                self.d.mkdir(parents=True, exist_ok=True)
                with (self.d / "cases.jsonl").open("a", encoding="utf-8") as f:
                    f.write(json.dumps({"id": cid, "role": self.role, "tag": tag, "prompt": prompt},
                                       ensure_ascii=False) + "\n")
        raise Pending(f"الحالة {cid} ({self.role}) تنتظر جوابَ وكيلٍ في {self.d}")


def case_id(role: str, prompt: str) -> str:
    return hashlib.sha256(f"{role}\n{prompt}".encode("utf-8")).hexdigest()[:16]


def _rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out = []
    for ln in path.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            try:
                out.append(json.loads(ln))
            except json.JSONDecodeError:
                continue
    return out


def cases(d: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for r in _rows(Path(d) / "cases.jsonl"):
        out.setdefault(r.get("id", ""), r)
    return out


def answers(d: Path) -> dict[str, dict]:
    """{المعرّف: الصفّ} — وأوّلُ جوابٍ لمعرّفٍ هو الجواب (لا يُكتب فوقه)."""
    out: dict[str, dict] = {}
    for r in _rows(Path(d) / "answers.jsonl"):
        out.setdefault(r.get("id", ""), r)
    return out


def valid(role: str, ans) -> str | None:
    """سببُ رفض الجواب، أو None إن كان بالشكل الذي يقرؤه `extract.run`."""
    if role == "extract":
        if not isinstance(ans, dict) or not isinstance(ans.get("masail"), list):
            return "جوابُ الاستخراج ليس {\"masail\": [...]}"
        return None
    if role == "repair":   # نصوصُ القيم أو اسمُ المتغيّر (‏`repair values`): كائنٌ يقرؤه الإصلاحُ بمفاتيحه
        return None if isinstance(ans, dict) and ans else "جوابُ الإصلاح ليس كائناً"
    if not isinstance(ans, dict):
        return "جوابُ التحقّق ليس كائناً"
    if isinstance(ans.get("verdicts"), list):
        bad = [v for v in ans["verdicts"] if not isinstance(v, dict) or "id" not in v or not isinstance(v.get("agree"), bool)]
        return "بندُ تحقّقٍ بلا id أو agree منطقيّ" if bad else None
    if not isinstance(ans.get("agree"), bool):
        return "جوابُ التحقّق بلا agree منطقيّ"
    return None


def export(pack: str, d: Path | None = None, verify_batch: int = VERIFY_BATCH) -> list[Path]:
    """دفعاتٌ لما لا جوابَ له: حالةُ استخراجٍ واحدةٌ لكلّ دفعة، وحالاتُ التحقّق دفعاتٍ من `verify_batch`.

    ⛔ لا تُخلط حالةُ استخراجٍ بحالة تحقّق في دفعة: الوكيلُ الذي استخرج لا يتحقّق (جلسةٌ أخرى لكلّ دور).
    """
    d = Path(d or session_dir(pack))
    done = answers(d)
    todo = [c for c in cases(d).values() if c["id"] not in done]
    out = d / "batches"
    if out.exists():
        shutil.rmtree(out)
    groups = [[c] for c in todo if c["role"] == "extract"]
    for role in ("verify", "repair"):
        ver = [c for c in todo if c["role"] == role]
        groups += [ver[i:i + verify_batch] for i in range(0, len(ver), verify_batch)]
    made = []
    for g in groups:
        b = out / f"b{len(made) + 1:03d}"
        b.mkdir(parents=True)
        (b / "cases.json").write_text(json.dumps({"batch": b.name, "role": g[0]["role"],
                                                  "cases": [{"id": c["id"], "prompt": c["prompt"]} for c in g]},
                                                 ensure_ascii=False, indent=1), encoding="utf-8")
        made.append(b)
    print(f"✓ {len(made)} دفعة في {out} — {len(todo)} حالة بلا جواب ({len(done)} مجابة)")
    return made


def agent_prompt(batch: Path) -> str:
    return BRIEF + (batch / "cases.json").read_text(encoding="utf-8")


def run_agents(pack: str, d: Path | None = None, jobs: int = 4, work: Path | None = None,
               cmd: list[str] | None = None, timeout: int = 1800) -> dict:
    """وكيلٌ `claude -p` مستقلٌّ لكلّ دفعة، في مجلّدٍ خارج المستودع (فلا يقرأ تعليمات المشروع ولا غيرَ دفعته).

    الجوابُ الخامُ يُحفظ كما هو في `batches/bNNN/answer.txt` بلا تحرير، ثم يُستورد بـ`import`.
    """
    d = Path(d or session_dir(pack))
    batches = sorted(p for p in (d / "batches").glob("b*") if (p / "cases.json").exists() and not (p / "answer.txt").exists())
    work = Path(work or os.environ.get("TMPDIR", "/tmp")) / f"fiqhlab_extract_{pack}"
    cmd = cmd or ["claude", "-p", "--output-format", "text"]
    stats = {"ok": 0, "failed": 0}

    def one(b: Path) -> None:
        wd = work / b.name
        wd.mkdir(parents=True, exist_ok=True)
        try:
            r = subprocess.run(cmd, input=agent_prompt(b), capture_output=True, text=True, cwd=wd, timeout=timeout)
            if r.returncode == 0 and r.stdout.strip():
                (b / "answer.txt").write_text(r.stdout, encoding="utf-8")
                stats["ok"] += 1
                return
            print(f"  ✗ {b.name}: رمز {r.returncode} {r.stderr[:200]}", flush=True)
        except subprocess.TimeoutExpired:
            print(f"  ✗ {b.name}: انقضت المهلة", flush=True)
        stats["failed"] += 1

    with ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:
        list(ex.map(one, batches))
    print(f"✓ الوكلاء: {stats} من {len(batches)} دفعة", flush=True)
    return stats


def import_(pack: str, d: Path | None = None, files: list[Path] | None = None) -> dict:
    """يتحقّق من الأجوبة ويكتبها: معرّفٌ معروف، وشكلٌ يقرؤه `run`. وما سوى ذلك يُرفض بسببه ويُعاد في تصديرٍ قادم.

    ويُحفظ كلُّ ملفٍّ خامٍّ في `answers/` ببصمته، ومع كلّ جوابٍ بصمةُ ملفّه (`file_sha256`) فيُطابَق به عند المراجعة.
    """
    d = Path(d or session_dir(pack))
    files = files if files is not None else sorted((d / "batches").glob("b*/answer.txt"))
    known, done = cases(d), answers(d)
    stats = {"accepted": 0, "rejected": 0, "duplicate": 0}
    reasons: list[str] = []
    new, log = [], []
    for f in files:
        raw = f.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        try:
            got = parse_json(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as e:
            got = None
            reasons.append(f"{f}: لا JSON ({e})")
        rows = got.get("answers") if isinstance(got, dict) else got if isinstance(got, list) else []
        acc = rej = 0
        for r in rows or []:
            cid = r.get("id") if isinstance(r, dict) else None
            why = None if cid in known else f"معرّفٌ غيرُ معروف {cid!r}"
            if not why:
                why = valid(known[cid]["role"], r.get("answer"))
            if why:
                reasons.append(f"{f.parent.name}: {why}")
                rej += 1
                continue
            if cid in done:
                stats["duplicate"] += 1
                continue
            row = {"id": cid, "role": known[cid]["role"], "answer": r["answer"], "by": MODEL,
                   "file_sha256": digest, "t": int(time.time())}
            done[cid] = row
            new.append(row)
            acc += 1
        stats["accepted"] += acc
        stats["rejected"] += rej
        if acc or rej:
            keep = d / "answers" / f"{f.parent.name}_{digest[:12]}.txt"
            keep.parent.mkdir(parents=True, exist_ok=True)
            keep.write_bytes(raw)
        log.append({"file": f.parent.name, "sha256": digest, "accepted": acc, "rejected": rej, "t": int(time.time())})
    d.mkdir(parents=True, exist_ok=True)
    if new:
        with (d / "answers.jsonl").open("a", encoding="utf-8") as fh:
            for r in new:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    with (d / "imports.jsonl").open("a", encoding="utf-8") as fh:
        for r in log:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    for m in reasons[:30]:
        print(f"  ✗ {m}")
    print(f"✓ استيراد: {stats}")
    stats["reasons"] = reasons
    return stats


def status(pack: str, d: Path | None = None) -> dict:
    d = Path(d or session_dir(pack))
    c, a = cases(d), answers(d)
    res = {r: {"cases": sum(1 for x in c.values() if x["role"] == r),
               "pending": sum(1 for k, x in c.items() if x["role"] == r and k not in a)} for r in ("extract", "verify", "repair")}
    print(f"استخراج الجلسة {d}: {res}")
    return res


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    cmd, pack, rest = argv[0], argv[1], argv[2:]
    opts = {a: b for a, b in zip(rest, rest[1:]) if a.startswith("--")}
    if cmd == "status":
        status(pack)
    elif cmd == "export":
        export(pack)
    elif cmd == "agents":
        st = run_agents(pack, jobs=int(opts.get("--jobs", 4)), work=Path(opts["--work"]) if "--work" in opts else None)
        return 0 if not st["failed"] else 1
    elif cmd == "import":
        files = [Path(a) for a in rest if not a.startswith("--")] or None
        return 0 if import_(pack, files=files)["rejected"] == 0 else 1
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
