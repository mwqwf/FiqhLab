"""مزوّدون مجانيّون متعدّدون (M3.11 · D-052): اختيارُ المزوّد، وشكلُ طلبه، والتدوير عند النفاد.

⛔ ولا شبكةَ هنا: `_call` يُستبدل بمزيَّفٍ يسجّل ما كان سيُرسَل — فالمقيسُ **الطلبُ لا الجواب**.
"""
import os
import unittest
import urllib.error
from unittest import mock

from fiqhlab_factory import llm


class SplitTest(unittest.TestCase):
    def test_bare_name_stays_gemini_so_nothing_written_before_breaks(self):
        self.assertEqual(("gemini", "gemini-3.6-flash"), llm.split_model("gemini-3.6-flash"))
        self.assertEqual(("gemini", "gemma-4-31b-it"), llm.split_model("gemma-4-31b-it"))

    def test_known_prefix_selects_its_provider(self):
        for p in ("groq", "github", "openrouter", "cloudflare"):
            self.assertEqual((p, "m"), llm.split_model(f"{p}:m"))

    def test_unknown_prefix_is_not_silently_a_provider(self):
        self.assertEqual(("gemini", "nope:m"), llm.split_model("nope:m"))


class KeysTest(unittest.TestCase):
    def test_gemini_keys_accept_a_value_not_only_a_path(self):
        """O-10: الجلسةُ السحابية تضع المفاتيح **قيمةً** في FIQHLAB_KEYS لا مساراً."""
        with mock.patch.object(llm, "KEYS_ENV", "k1,k2 k3"):
            self.assertEqual(["k1", "k2", "k3"], llm.provider_keys("gemini"))

    def test_a_provider_without_keys_is_skipped_silently(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual([], llm.provider_keys("groq"))

    def test_a_provider_with_keys_is_usable(self):
        with mock.patch.dict(os.environ, {"GROQ_API_KEY": "g1"}, clear=True):
            c = llm.Client(["groq:llama", "openrouter:x"])
            self.assertEqual(["groq:llama"], c.usable, "لا يُحاوَل مزوّدٌ بلا مفتاح")

    def test_no_keys_at_all_says_what_to_do_instead_of_crashing(self):
        with mock.patch.dict(os.environ, {}, clear=True), \
             mock.patch.object(llm, "KEYS_ENV", ""), \
             mock.patch.object(llm, "DEFAULT_KEYS_FILE", llm.Path("/لا/يوجد")):
            with self.assertRaises(llm.Exhausted) as e:
                llm.Client(["groq:llama"])
            self.assertIn("cloud_run.sh", str(e.exception))


class RequestShapeTest(unittest.TestCase):
    def shape(self, model: str, key: str, **env):
        """يلتقط (العنوان، الترويسات، الجسم) الذي كان سيُرسَل لهذا النموذج."""
        seen = {}

        class Resp:
            def __enter__(s): return s
            def __exit__(s, *a): return False
            def read(s):
                if llm.PROVIDERS[llm.split_model(model)[0]]["kind"] == "gemini":
                    return b'{"candidates":[{"content":{"parts":[{"text":"{\\"ok\\":1}"}]}}]}'
                return b'{"choices":[{"message":{"content":"{\\"ok\\":1}"}}],"usage":{"prompt_tokens":3}}'

        def fake_urlopen(req, timeout=0):
            seen["url"] = req.full_url
            seen["headers"] = {k.lower(): v for k, v in req.headers.items()}
            seen["body"] = __import__("json").loads(req.data)
            return Resp()

        with mock.patch.dict(os.environ, env, clear=True), \
             mock.patch.object(llm, "KEYS_ENV", key if model.startswith("gemini") else ""), \
             mock.patch.object(llm.urllib.request, "urlopen", fake_urlopen), \
             mock.patch.object(llm, "USAGE", llm.Path(os.devnull)):
            got, used = llm.Client([model]).ask("سؤال", tag="t")
        self.assertEqual({"ok": 1}, got)
        return seen

    def test_gemini_keeps_its_native_shape_and_key_in_the_url(self):
        s = self.shape("gemini-3.6-flash", "KEY")
        self.assertIn("generativelanguage.googleapis.com", s["url"])
        self.assertIn("contents", s["body"])
        self.assertNotIn("authorization", s["headers"])

    def test_openai_compatible_providers_send_bearer_and_messages(self):
        s = self.shape("groq:llama-3.3", "", GROQ_API_KEY="G")
        self.assertIn("api.groq.com", s["url"])
        self.assertEqual("Bearer G", s["headers"]["authorization"])
        self.assertEqual("llama-3.3", s["body"]["model"], "⛔ البادئةُ عنوانٌ لا جزءٌ من اسم النموذج")
        self.assertEqual("سؤال", s["body"]["messages"][0]["content"])

    def test_cloudflare_url_carries_the_account(self):
        s = self.shape("cloudflare:@cf/x", "", CLOUDFLARE_API_TOKEN="T", CLOUDFLARE_ACCOUNT_ID="ACC")
        self.assertIn("/accounts/ACC/ai/v1/chat/completions", s["url"])


class RotationTest(unittest.TestCase):
    def test_a_dead_key_at_one_provider_does_not_kill_another(self):
        calls = []

        def fake_call(self, model, key, parts, json_mode):
            calls.append((model, key))
            if model.startswith("gemini"):
                raise urllib.error.HTTPError("u", 429, "quota", {}, None)
            return '{"ok":1}', {}

        with mock.patch.dict(os.environ, {"GROQ_API_KEY": "G"}, clear=True), \
             mock.patch.object(llm, "KEYS_ENV", "K1 K2"), \
             mock.patch.object(llm.Client, "_call", fake_call), \
             mock.patch.object(llm, "USAGE", llm.Path(os.devnull)):
            c = llm.Client(["gemini-3.6-flash", "groq:llama"])
            got, used = c.ask("س")
        self.assertEqual("groq:llama", used, "نفادُ حصّة Gemini يُكمل عند مزوّدٍ آخر — وهذا عينُ M3.11")
        self.assertTrue(any(m.startswith("gemini") for m, _ in calls))


if __name__ == "__main__":
    unittest.main()
