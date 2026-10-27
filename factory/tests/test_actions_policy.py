"""حارس كلفة Actions: لا زناد تلقائياً، وكل وظيفة وراء بوابة الميزانية."""
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = (
    "factory-daily.yml",
    "app-build.yml",
    "journey.yml",
    "release.yml",
)


def active_events(text: str) -> set[str]:
    """اقرأ مفاتيح كتلة ``on`` ذات المسافة البادئة من دون تبعية YAML."""
    events: set[str] = set()
    in_on = False
    for line in text.splitlines():
        if line == "on:":
            in_on = True
            continue
        if not in_on:
            continue
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line and not line[0].isspace():
            break
        match = re.match(r"^  ([a-z_]+):", line)
        if match:
            events.add(match.group(1))
    return events


# ما يُجاز لكلّ مسارٍ بعينه. `repository_dispatch` لا يُطلقه دفعٌ ولا طلبُ دمج، بل نداءٌ صريحٌ مُوثَّق
# من واجهة GitHub — فهو يدويٌّ بالمعنى الذي يحرسه هذا الاختبار. أضافه cb2a576 للرفع السحابيّ إلى Play
# (فاحمرّ main بهذا الاختبار)، ويُجاز لـ`release.yml` وحده، مقيّداً بنوعه ووراء بوابة الإنفاق (D-122).
ALLOWED = {name: {"workflow_dispatch"} for name in WORKFLOWS}
ALLOWED["release.yml"] = {"workflow_dispatch", "repository_dispatch", "push"}
# و`push` لـ`release.yml` وحده (2026-10-01): تكاملُ الجلسات السحابية يُرَدّ بـ403 على النداءين،
# فطلبُها الصريح تعديلُ `ops/release-request.json` — ولا يُطلقه دفعٌ سواه (يُختبر أدناه).


class ActionsCostPolicyTest(unittest.TestCase):
    def test_workflows_are_manual_only(self):
        for name in WORKFLOWS:
            with self.subTest(workflow=name):
                text = (ROOT / ".github/workflows" / name).read_text(encoding="utf-8")
                self.assertEqual(
                    ALLOWED[name],
                    active_events(text),
                    f"{name}: ظهر زناد غير يدوي قد ينفق بمجرد الدفع",
                )

    def test_release_dispatch_is_typed_and_behind_the_gate(self):
        text = (ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8")
        self.assertRegex(text, r"(?m)^  repository_dispatch:\n    types: \[fiqhlab-release\]$",
                         "النداءُ مقيّدٌ بنوعه لا بأيّ حدث")
        jobs = text[text.index("\njobs:\n"):]
        heads = re.findall(r"(?m)^  ([a-z_-]+):\n    if: (.+)$", jobs)
        names = re.findall(r"(?m)^  ([a-z_-]+):$", jobs)
        self.assertEqual(sorted(names), sorted(n for n, _ in heads), "كلُّ وظيفةٍ لها شرطُ بدء")
        for n, cond in heads:
            self.assertIn("vars.FIQHLAB_ACTIONS_BUDGET == 'ok'", cond, f"{n}: وظيفةٌ بلا بوابة الإنفاق")

    def test_release_push_is_one_request_file_on_main(self):
        text = (ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8")
        self.assertRegex(text, r"(?m)^  push:\n    branches: \[main\]\n    paths: \['ops/release-request\.json'\]$",
                         "الدفعُ يُطلق الرفعَ من ملفّ الطلب في main وحده، لا من أيّ دفع")

    def test_every_workflow_has_budget_gate(self):
        gate = "vars.FIQHLAB_ACTIONS_BUDGET == 'ok'"
        for name in WORKFLOWS:
            with self.subTest(workflow=name):
                text = (ROOT / ".github/workflows" / name).read_text(encoding="utf-8")
                self.assertIn(gate, text, f"{name}: لا توجد بوابة الإنفاق")


class CriticalStepTest(unittest.TestCase):
    """خطوةُ `critical` المركّبة (D-108): خيارٌ يدويٌّ لا محفّزٌ جديد، وتعرفها السكربتاتُ الثلاث."""

    def test_critical_is_a_dispatch_option_not_a_trigger(self):
        text = (ROOT / ".github/workflows/factory-daily.yml").read_text(encoding="utf-8")
        self.assertEqual({"workflow_dispatch"}, active_events(text))
        options = re.search(r"options: \[([^\]]+)\]", text).group(1)
        self.assertIn("critical", [o.strip() for o in options.split(",")])
        self.assertIn("|critical|", text, "خطوةُ المسار تقبلها في `case`")

    def test_scripts_know_the_critical_step(self):
        for name in ("scripts/factory_daily.sh", "scripts/cloud_run.sh"):
            with self.subTest(script=name):
                text = (ROOT / name).read_text(encoding="utf-8")
                self.assertRegex(text, r"\|critical\|")

    def test_critical_runs_the_fixed_order(self):
        text = (ROOT / "scripts/factory_daily.sh").read_text(encoding="utf-8")
        block = text[text.index('if [ "$STEP" = critical ]'):]
        block = block[:block.index("\nfi\n")]
        order = ["fiqhlab_factory.adjudicate \"$PACK\"", "fiqhlab_factory.trust --reindex",
                 "fiqhlab_factory.corroborate", "fiqhlab_factory.sabab verify",
                 "fiqhlab_factory.edges_harvest verify", "fiqhlab_factory.claims --lock",
                 "audit_visual fetch-leaves"]
        pos = [block.index(k) for k in order]
        self.assertEqual(sorted(pos), pos, "الترتيبُ ثابت")
        self.assertIn("--deadline", block, "مهلةٌ داخليّة دون سقف الوظيفة")

    def test_models_permission_and_token_without_new_secret(self):
        text = (ROOT / ".github/workflows/factory-daily.yml").read_text(encoding="utf-8")
        self.assertRegex(text, r"(?m)^  models: read$")
        self.assertIn("GITHUB_MODELS_TOKEN: ${{ secrets.GITHUB_TOKEN }}", text)
        self.assertIn("timeout-minutes: 55", text, "⛔ السقفُ لا يُرفع بلا إذن (D-058 ← D-195 بأمر المالك)")


class FactoryRunSafetyTest(unittest.TestCase):
    """دروسُ الشوط 36683592890 (2026-09-30)."""

    wf = (ROOT / ".github" / "workflows" / "factory-daily.yml").read_text(encoding="utf-8")

    def test_manual_default_is_the_narrow_step_not_the_whole_line(self):
        self.assertRegex(self.wf, r"default:\s*critical\b",
                         "ضغطُ «Run workflow» بلا اختيارٍ شغّل الخطّ كلّه فأنفق 25 دقيقة على غير المقصود")

    def test_commit_step_locks_ids_before_committing(self):
        step = self.wf[self.wf.index("إيداعُ ما أنتجه الخطّ ودفعُه"):]
        step = step[:step.index("git commit")]
        self.assertIn("claims --lock", step, "شوطٌ مقطوعٌ عند السقف أودع دعاوى بلا قفل فاحمرّ main")



class ScreenshotRecordIsExplicitTest(unittest.TestCase):
    """إعادةُ تسجيل اللقطات تُطمس الحارس لو كانت افتراضاً — فهي بمُدخَلٍ يدويٍّ صريح وحده."""

    def test_record_only_by_explicit_input(self):
        wf = (ROOT / ".github" / "workflows" / "app-build.yml").read_text(encoding="utf-8")
        self.assertIn("FIQHLAB_RECORD: ${{ inputs.record && '1' || '' }}", wf)
        self.assertRegex(wf, r"record:\n(?:.*\n){0,3}\s+default: false")
        self.assertIn("if: success() && inputs.record", wf, "لا يُودَع شيءٌ إلا في شوط التسجيل")


if __name__ == "__main__":
    unittest.main()


class ChainPolicyTest(unittest.TestCase):
    """D-178: السلسلةُ الذاتيّة محكومةٌ بعدّادٍ افتراضيُّه صفر، وملفٍّ لا يكتبه إلا الاستخراج، وبوّابة الإنفاق."""

    def setUp(self):
        self.wf = (ROOT / ".github" / "workflows" / "factory-daily.yml").read_text(encoding="utf-8")
        self.sh = (ROOT / "scripts" / "factory_daily.sh").read_text(encoding="utf-8")

    def test_chain_input_defaults_to_zero(self):
        block = re.search(r"\n      chain:\n((?:        .*\n)+)", self.wf).group(1)
        self.assertIn("default: '0'", block)

    def test_chain_step_is_guarded_and_decrements(self):
        step = self.wf[self.wf.index("الشوطُ التالي في السلسلة"):]
        step = step[:step.index("سجلُّ الشوط أثراً")]
        self.assertIn("inputs.chain != '0'", step)
        self.assertIn("chain.env", step)
        self.assertIn("next=$((CHAIN - 1))", step)
        self.assertIn("-f chain=\"$next\"", step)
        self.assertIn("-f step=extract", step)
        self.assertIn("-f step=books -f chain=", step)   # D-180: والكتبُ بعد انتهاء الاستخراج
        self.assertIn("-f step=repair -f pack=", step)   # D-182: والإصلاحُ بينهما
        self.assertIn("-f step=critical -f pack=", step) # D-190: والمسارُ الحرج بعد الكتب حتى يصفو الطابور — لا خطوةَ خامسة
        self.assertEqual(4, step.count("gh workflow run factory-daily.yml"))
        self.assertIn("actions: write", self.wf)

    def test_script_writes_chain_only_from_extract_with_deadline(self):
        x = self.sh[self.sh.index("if want extract"):self.sh.index("# (1ب)")]
        self.assertIn("--deadline=${FIQHLAB_X_DEADLINE:-2280}", x)
        self.assertIn('repair values "$X_PACK"', x)          # الأسماءُ والقيمُ الناقصة تُلحَق في الشوط نفسه
        self.assertIn("books next", x)
        self.assertEqual(2, x.count("books next"))            # قبل الاستخراج (احتياطاً للقطع) وبعده (طازجاً)
        self.assertIn('timeout --signal=INT --kill-after=20 "$X_HARD"', x)
        self.assertEqual(4, self.sh.count("chain.env\""))     # يكتبه الاستخراجُ والإصلاحُ وخطُّ الكتب والمسارُ الحرج (D-180/D-182/D-190) لا غيرُها
        self.assertIn("raw/chain.env", (ROOT / "factory" / "store" / ".gitignore").read_text(encoding="utf-8"))

    def test_checkout_uses_main_head_at_run_time(self):
        # D-179: شوطٌ مصطفٌّ يُجلَب على رأس main وقتَ التشغيل لا وقتَ الإطلاق، وإلا أعاد كتابةَ قطعِ سابقه
        step = self.wf[self.wf.index("uses: actions/checkout@v7"):self.wf.index("uses: actions/setup-python")]
        self.assertIn("ref: main", step)

    def test_books_step_is_capped_and_chains_while_pending(self):
        b = self.sh[self.sh.index("if want books"):]
        b = b[:b.index("\nfi\n")]
        # D-185: قاطعُ الكتب مستقلٌّ (960ث) لأنّ القراءةَ البصريّة تستهلكه كلَّه، وبعده ~6 دقائق مقيسة (قفل+فحص+إيداع)
        self.assertIn('export FIQHLAB_B_HARD="${FIQHLAB_B_HARD:-2400}"', b)
        self.assertIn('timeout --signal=INT --kill-after=20 "$FIQHLAB_B_HARD" bash', b)
        self.assertNotIn('"${FIQHLAB_X_HARD:-2520}" bash', b)
        self.assertLessEqual(2400 + 7 * 60 + 300, 55 * 60)   # القاطع + ما بعده + هامش ≤ سقف الوظيفة
        self.assertIn("printf 'step=books\\n' > \"$chain_env\"", b)
        pipe = (ROOT / "scripts" / "books_pipeline.sh").read_text(encoding="utf-8")
        self.assertIn("books mark-done", pipe)
        # D-187: شوطٌ بلا ورقةٍ جديدة يترك علامةَ تعثّرٍ مودَعة، وتعثّران متتاليان يوقفان السلسلة (لا chain.env)
        self.assertIn('> store/raw/books.stall.json', pipe)
        self.assertIn('rm -f store/raw/books.stall.json', pipe)
        self.assertIn('if [ -n "$stalled_before" ] && [ -f "$stall" ]; then', b)
        self.assertLess(b.index('[ -f "$stall" ]; then'), b.index("printf 'step=books"))
        self.assertNotIn("books.stall.json", (ROOT / "factory" / "store" / ".gitignore").read_text(encoding="utf-8"))

    def test_books_end_hands_over_to_critical_and_critical_loops_until_the_queue_is_clear(self):
        # D-190: انتهاءُ الكتب ⇐ `critical` للحزمة التي ينتظر طابورُها؛ و`critical` يعيد نفسَه ما بقي بند؛ وسيرُ العمل يعرفه
        b = self.sh[self.sh.index("if want books"):]
        b = b[:b.index("\nfi\n")]
        self.assertIn("adjudicate pending", b)
        # D-196: قبل التحكيم يُستخرج ما بقي من الحزم التالية في خطّ Gemini (الزكاة أوّلاً)
        self.assertIn("${FIQHLAB_EXTRACT_PACKS:-zakat}", b)
        self.assertLess(b.index("FIQHLAB_EXTRACT_PACKS"), b.index("adjudicate pending"))
        self.assertIn("printf 'step=critical\\npack=%s\\n'", b)
        c = self.sh[self.sh.index('if [ "$STEP" = critical ]'):]
        c = c[:c.index("\n  exit 0\nfi\n")]
        self.assertIn('adjudicate pending "$PACK"', c)
        self.assertIn("printf 'step=critical\\npack=%s\\n'", c)
        self.assertLess(c.index("audit_visual leaves"), c.index('left=$(cd'))   # العدُّ بعد المسار كلّه
        # D-197: لا تُطلق السلسلةُ شوطَ تحكيمٍ تالياً إن لم ينقص الطابور
        self.assertLess(c.index("before_q=$("), c.index("python -m fiqhlab_factory.adjudicate \"$PACK\" --deadline"))
        self.assertIn('[ "${left:-0}" -ge "${before_q:-0}" ]', c)
        wf = self.wf[self.wf.index("case \"$(val step)\" in"):]
        self.assertIn("critical)", wf)
        self.assertIn('-f step=critical -f pack="$(val pack)" -f chain="$next"', wf)

    def test_two_lanes_and_push_retry(self):
        # D-195: التحكيمُ مسارٌ متزامنٌ مستقلّ، والدفعُ يُعاد عند السباق، والملفّاتُ الإلحاقيّة تُدمج بالاتّحاد
        # D-206: ومسارٌ ثالثٌ لنطاق `taqrir`
        self.assertIn("group: factory-daily-${{ inputs.step == 'critical' && 'critical' || "
                      "(inputs.scope == 'taqrir' && 'taqrir' || 'main') }}", self.wf)
        self.assertIn("for try in 1 2 3 4; do", self.wf)
        attrs = (ROOT / ".gitattributes").read_text(encoding="utf-8")
        for f in ("qa/review_queue.jsonl merge=union", "claims/ids.lock merge=union",
                  "factory/store/llm_usage.jsonl merge=union"):
            self.assertIn(f, attrs)

    def test_queue_reconciled_after_extraction_d212(self):
        # D-212: كلُّ شوط استخراجٍ يصالح طابورَ حزمته قبل القفل، فلا يبقى بندٌ يتيمٌ يُحمّر main
        x = self.sh[self.sh.index("if want extract"):self.sh.index("# (1ب)")]
        self.assertIn('run python -m fiqhlab_factory.review reconcile "$X_PACK"', x)
        self.assertLess(x.index('curate autorank "$X_PACK"'), x.index('review reconcile "$X_PACK"'))
        b = self.sh[self.sh.index("if want books"):]
        b = b[:b.index('chain_env="$root/factory/store/raw/chain.env"')]
        self.assertLess(b.index('curate autorank "$ap"'), b.index('review reconcile "$ap"'))
        self.assertIn("FIQHLAB_EXTRACT_PACKS:-zakat", b)  # كتبُ الزكاة في books.json تُصالَح أيضاً

    def test_parallel_shards_and_taqrir_lane_stops_d206(self):
        # D-206: ثلاثةُ أشطارٍ افتراضاً (الإيقاعُ مدّةُ الردّ لا الحدّ)، وسلسلةُ taqrir لا تنتقل إلى مسار main
        self.assertIn('N_SHARDS="${FIQHLAB_SHARDS:-3}"', self.sh)
        tail = self.sh[self.sh.index('if [ -s "$chain_env" ]; then\n  note "الشوطُ التالي في السلسلة'):]
        self.assertLess(tail.index('"${FIQHLAB_SCOPE:-}" = taqrir'), tail.index("step=repair"))
        self.assertLess(tail.index('"${FIQHLAB_SCOPE:-}" = taqrir'), tail.index("step=books"))

    def test_repair_step_has_deadline_and_chains(self):
        b = self.sh[self.sh.index("if want repair"):]
        b = b[:b.index("\nfi\n")]
        self.assertIn('"--deadline=${FIQHLAB_R_DEADLINE:-2100}"', b)
        self.assertIn('timeout --signal=INT --kill-after=20 "${FIQHLAB_X_HARD:-2520}" python -m fiqhlab_factory.repair', b)
        self.assertIn("printf 'step=repair\\npack=%s\\n'", b)

