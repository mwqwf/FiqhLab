"""D-197: ردٌّ ناجحٌ غيرُ JSON من المزوّد يُسمّى برمزه ونوعه وأوّله، لا «JSONDecodeError char 0» صامتاً."""
import io
import unittest
from unittest import mock

from fiqhlab_factory import llm


class _Resp(io.BytesIO):
    status = 200
    headers = {"Content-Type": "text/html"}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class NonJsonResponseTest(unittest.TestCase):
    def test_empty_or_html_body_is_named(self):
        c = llm.Client(["github:openai/gpt-4.1-mini"])
        for body, want in ((b"", "‹فارغ›"), (b"<html>maintenance SECRETKEY</html>", "maintenance")):
            with self.subTest(body=body), mock.patch("urllib.request.urlopen", return_value=_Resp(body)):
                with self.assertRaises(ValueError) as cm:
                    c._call("github:openai/gpt-4.1-mini", "SECRETKEY", [{"text": "س"}], True)
                msg = str(cm.exception)
                self.assertIn("HTTP 200", msg)
                self.assertIn("text/html", msg)
                self.assertIn(want, msg)
                self.assertNotIn("SECRETKEY", msg)       # المفتاحُ لا يظهر في السجلّ

    def test_redirect_and_github_headers_d198(self):
        """D-198: ترويستا GitHub الموثّقتان تُرسلان، والتحويلُ الصامت يُسمّى بمضيفه."""
        c = llm.Client(["github:openai/gpt-4.1-mini"])
        resp = _Resp(b"OK")
        resp.url = "https://github.com/health"
        with mock.patch("urllib.request.urlopen", return_value=resp) as op:
            with self.assertRaises(ValueError) as cm:
                c._call("github:openai/gpt-4.1-mini", "K", [{"text": "س"}], True)
        req = op.call_args[0][0]
        self.assertEqual(req.get_header("Accept"), "application/vnd.github+json")
        self.assertEqual(req.get_header("X-github-api-version"), "2022-11-28")
        self.assertIn("حُوِّل إلى github.com/health", str(cm.exception))


    def test_ghazure_fallback_when_github_says_ok_d198(self):
        """D-198: «200 OK» من `models.github.ai` يُميت الطبقةَ الأولى فيُسأل احتياطُ النقطة الأقدم بالرمز نفسه."""
        import json, os
        ok = _Resp(json.dumps({"choices": [{"message": {"content": '{"x": 1}'}}]}).encode())
        ok.headers = {"Content-Type": "application/json"}
        hosts = []

        def fake(req, timeout=0):
            hosts.append(req.full_url.split("/")[2])
            return _Resp(b"OK") if "models.github.ai" in req.full_url else ok

        with mock.patch.dict(os.environ, {"GITHUB_MODELS_TOKEN": "T"}), \
                mock.patch("urllib.request.urlopen", side_effect=fake), \
                mock.patch.object(llm, "USAGE", llm.Path(os.devnull)):
            c = llm.Client(["github:openai/gpt-4.1-mini"], fallback=["ghazure:gpt-4.1-mini"])
            out, model = c.ask("س")
        self.assertEqual((out, model), ({"x": 1}, "ghazure:gpt-4.1-mini"))
        self.assertEqual(hosts, ["models.github.ai", "models.inference.ai.azure.com"])


if __name__ == "__main__":
    unittest.main()
