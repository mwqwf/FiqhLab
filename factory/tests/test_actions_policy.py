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


class ActionsCostPolicyTest(unittest.TestCase):
    def test_workflows_are_manual_only(self):
        for name in WORKFLOWS:
            with self.subTest(workflow=name):
                text = (ROOT / ".github/workflows" / name).read_text(encoding="utf-8")
                self.assertEqual(
                    {"workflow_dispatch"},
                    active_events(text),
                    f"{name}: ظهر زناد غير يدوي قد ينفق بمجرد الدفع",
                )

    def test_every_workflow_has_budget_gate(self):
        gate = "vars.FIQHLAB_ACTIONS_BUDGET == 'ok'"
        for name in WORKFLOWS:
            with self.subTest(workflow=name):
                text = (ROOT / ".github/workflows" / name).read_text(encoding="utf-8")
                self.assertIn(gate, text, f"{name}: لا توجد بوابة الإنفاق")


if __name__ == "__main__":
    unittest.main()
