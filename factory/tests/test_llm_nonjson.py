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
    def setUp(self):
        # الاختبارُ لا يتّكئ على مفاتيح البيئة: شوطُ بناء التطبيق بلا GITHUB_TOKEN فيفشل Client بـExhausted
        p = mock.patch.object(llm, "provider_keys", return_value=["K"])
        p.start()
        self.addCleanup(p.stop)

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


if __name__ == "__main__":
    unittest.main()
