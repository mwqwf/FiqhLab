"""⛔ أمر المالك 2026-09-29 (D-096): لا يستعمل المختبرُ نماذجَ مصنع الأفلام ولا Gemini 3.8.

المفاتيحُ مشتركة والحصّةُ لكلّ نموذج، فنداءٌ واحدٌ منّا ينقص من صوت الأفلام. والاختبارُ يقرأ
كلَّ قوائم النماذج الفعلية، ويثبت أنّ العميل يرفض المحرَّم قبل أيّ نداء.
"""
import re
import unittest
from pathlib import Path

from fiqhlab_factory import adjudicate, audit_visual, llm, ocr_gemini

PKG = Path(llm.__file__).resolve().parent
FILM = ["gemini-3.8-flash", "gemini-3.8-flash-tts", "gemini-3.5-flash", "gemini-3.5-flash-lite",
        "gemini-2.5-flash", "gemini-2.5-flash-preview-tts", "gemini-flash-latest", "gemini-flash-lite-latest",
        "gemini-3.1-flash-tts-preview"]


class FilmModelsForbiddenTest(unittest.TestCase):
    def test_film_models_are_forbidden(self):
        for m in FILM:
            self.assertTrue(llm.forbidden_model(m), m)

    def test_other_models_stay_allowed(self):
        for m in ("gemini-3.6-flash", "gemini-3.1-flash", "gemma-4-31b-it", "groq:qwen/qwen3.8-27b",
                  "groq:openai/gpt-oss-120b"):
            self.assertFalse(llm.forbidden_model(m), m)

    def test_every_model_list_is_clean(self):
        for name, models in (("EXTRACTOR", llm.EXTRACTOR), ("VERIFIER", llm.VERIFIER),
                             ("ARBITER", adjudicate.ARBITER), ("ARBITER_FALLBACK", adjudicate.ARBITER_FALLBACK),
                             ("AUDITOR", audit_visual.AUDITOR),
                             ("OCR", ocr_gemini.MODELS)):
            self.assertEqual([], [m for m in models if llm.forbidden_model(m)], name)

    def test_no_forbidden_literal_hides_in_code(self):
        # اسمٌ محرَّم مكتوبٌ في أيّ وحدة (خارج قائمة الحظر نفسها) قد يُنادى من طريقٍ لا تمرّ بالحارس
        hits = []
        for f in PKG.glob("*.py"):
            for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                if "FORBIDDEN_GEMINI" in line:
                    continue
                for m in re.findall(r'"(gemini-[0-9a-z.\-]+)"', line):
                    if llm.forbidden_model(m):
                        hits.append(f"{f.name}:{n}: {m}")
        self.assertEqual([], hits)

    def test_client_refuses_before_any_call(self):
        with self.assertRaises(ValueError):
            llm.Client(["gemini-3.6-flash", "gemini-3.8-flash"], keys=["k"])


if __name__ == "__main__":
    unittest.main()
