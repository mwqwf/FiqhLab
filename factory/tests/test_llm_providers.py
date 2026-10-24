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


class GitHubModelsTest(unittest.TestCase):
    """الحَكَم على GitHub Models (D-108): رمزُ الشوط، والمضيفُ المسجَّل وحده."""

    shape = RequestShapeTest.shape

    def test_github_models_endpoint_and_bearer(self):
        s = self.shape("github:openai/gpt-4.1-mini", "", GITHUB_MODELS_TOKEN="M")
        self.assertEqual("https://models.github.ai/inference/chat/completions", s["url"])
        self.assertEqual("Bearer M", s["headers"]["authorization"])
        self.assertEqual("openai/gpt-4.1-mini", s["body"]["model"])
        self.assertIn("response_format", s["body"])

    def test_github_token_is_the_fallback_key(self):
        with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "T"}, clear=True):
            self.assertEqual(["T"], llm.provider_keys("github"))
        with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "T", "GITHUB_MODELS_TOKEN": "M"}, clear=True):
            self.assertEqual(["M"], llm.provider_keys("github"), "رمزُ Models المخصّص أوّلاً")

    def test_non_openai_github_models_get_no_response_format(self):
        s = self.shape("github:mistral-ai/mistral-small-2503", "", GITHUB_MODELS_TOKEN="M")
        self.assertNotIn("response_format", s["body"], "رفضُه 400 يُميت النموذجَ للشوط")

    def refused(self, url: str):
        spec = dict(llm.PROVIDERS["github"], url=lambda m, k: url)
        with mock.patch.dict(llm.PROVIDERS, {"github": spec}), \
             mock.patch.dict(os.environ, {"GITHUB_MODELS_TOKEN": "M"}, clear=True), \
             mock.patch.object(llm.urllib.request, "urlopen", side_effect=AssertionError("اتّصل!")), \
             mock.patch.object(llm, "USAGE", llm.Path(os.devnull)):
            with self.assertRaises(llm.HostRefused):
                llm.Client(["github:openai/gpt-4.1-mini"]).ask("س")

    def test_another_host_is_refused_before_any_connection(self):
        self.refused("https://evil.example.com/chat/completions")

    def test_the_old_azure_host_and_lookalikes_are_refused_too(self):
        self.refused("https://models.inference.ai.azure.com/chat/completions")
        self.refused("https://models.github.ai.evil.example/inference/chat/completions")


class FallbackTierTest(unittest.TestCase):
    def run_with(self, dead: set):
        calls = []

        def fake_call(self, model, key, parts, json_mode):
            calls.append(model)
            if model in dead:
                raise urllib.error.HTTPError("u", 429, "quota", {}, None)
            return '{"ok":1}', {}

        with mock.patch.dict(os.environ, {"GITHUB_MODELS_TOKEN": "M", "GROQ_API_KEY": "G"}, clear=True), \
             mock.patch.object(llm.Client, "_call", fake_call), \
             mock.patch.object(llm, "THROTTLE_SLEEP", 0.0), mock.patch.object(llm, "THROTTLE_ROUND_SLEEP", 0.0), \
             mock.patch.object(llm, "USAGE", llm.Path(os.devnull)):
            c = llm.Client(["github:openai/a", "github:mistral-ai/b"], fallback=["groq:openai/gpt-oss-120b"])
            used = [c.ask("س")[1] for _ in range(4)]
        return used, calls

    def test_the_fallback_is_not_asked_while_a_primary_lives(self):
        used, calls = self.run_with(set())
        self.assertNotIn("groq:openai/gpt-oss-120b", calls)
        self.assertEqual({"github:openai/a", "github:mistral-ai/b"}, set(used), "التدويرُ بين الأساسيّات")

    def test_the_fallback_answers_when_all_primaries_die(self):
        used, _ = self.run_with({"github:openai/a", "github:mistral-ai/b"})
        self.assertEqual(["groq:openai/gpt-oss-120b"] * 4, used)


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
             mock.patch.object(llm, "THROTTLE_SLEEP", 0.0), mock.patch.object(llm, "THROTTLE_ROUND_SLEEP", 0.0), \
             mock.patch.object(llm, "USAGE", llm.Path(os.devnull)):
            c = llm.Client(["gemini-3.6-flash", "groq:llama"])
            got, used = c.ask("س")
        self.assertEqual("groq:llama", used, "نفادُ حصّة Gemini يُكمل عند مزوّدٍ آخر — وهذا عينُ M3.11")
        self.assertTrue(any(m.startswith("gemini") for m, _ in calls))


if __name__ == "__main__":
    unittest.main()


class ThrottleTest(unittest.TestCase):
    """429 تمهّلٌ لا موت (2026-10-24): حدٌّ دقيقيٌّ عابر يُعاد بعده النداءُ على المفتاح نفسه، والنفادُ الدائم يُميته."""

    def test_transient_429_is_retried_on_the_same_key(self):
        calls = []

        def fake_call(self, model, key, parts, json_mode):
            calls.append(key)
            if len(calls) <= 2:
                raise urllib.error.HTTPError("u", 429, "rate", {}, None)
            return '{"ok":1}', {}

        with mock.patch.dict(os.environ, {}, clear=True), mock.patch.object(llm, "KEYS_ENV", "K1"), \
             mock.patch.object(llm.Client, "_call", fake_call), mock.patch.object(llm, "THROTTLE_SLEEP", 0.0), mock.patch.object(llm, "THROTTLE_ROUND_SLEEP", 0.0), \
             mock.patch.object(llm, "THROTTLE_ROUNDS", 3), mock.patch.object(llm, "USAGE", llm.Path(os.devnull)):
            c = llm.Client(["gemini-3.6-flash"])
            got, used = c.ask("س")
        self.assertEqual({"ok": 1}, got)
        self.assertEqual(3, len(calls), "نداءان مُمهَلان ثم نجاح على المفتاح نفسه")
        self.assertFalse(c.dead)

    def test_persistent_429_ends_in_exhausted_after_bounded_rounds(self):
        def fake_call(self, model, key, parts, json_mode):
            raise urllib.error.HTTPError("u", 429, "quota", {}, None)

        with mock.patch.dict(os.environ, {}, clear=True), mock.patch.object(llm, "KEYS_ENV", "K1"), \
             mock.patch.object(llm.Client, "_call", fake_call), mock.patch.object(llm, "THROTTLE_SLEEP", 0.0), mock.patch.object(llm, "THROTTLE_ROUND_SLEEP", 0.0), \
             mock.patch.object(llm, "USAGE", llm.Path(os.devnull)):
            c = llm.Client(["gemini-3.6-flash"])
            with self.assertRaises(llm.Exhausted):
                c.ask("س")
        self.assertEqual(llm.THROTTLE_ROUNDS, c.throttled[(0, "gemini-3.6-flash")], "جولاتٌ محدودة لا نومٌ بلا سقف")


class ExhaustedNamesTheCauseTest(unittest.TestCase):
    """الشوط 36683592890: «نفدت الحصة» بعد صفر نداءٍ ناجح لا يقول شيئاً — والسببُ يُذكر بلا مفتاح."""

    def test_every_dead_model_names_its_http_cause_without_the_key(self):
        import io
        import urllib.error

        def boom(self, model, key, parts, json_mode):
            body = io.BytesIO(f'{{"error":"unknown model {model}", "key":"{key}"}}'.encode())
            raise urllib.error.HTTPError("https://x", 404, "nf", {}, body)

        with mock.patch.dict(os.environ, {"GITHUB_MODELS_TOKEN": "SECRET-TOKEN"}, clear=True), \
             mock.patch.object(llm.Client, "_call", boom):
            c = llm.Client(["github:openai/gpt-4.1-mini"])
            with self.assertRaises(llm.Exhausted) as cm:
                c.ask("س")
        msg = str(cm.exception)
        self.assertIn("github:openai/gpt-4.1-mini: HTTP 404", msg)
        self.assertIn("unknown model", msg)
        self.assertNotIn("SECRET-TOKEN", msg, "المفتاحُ لا يُطبع في سجلٍّ يُودَع")
