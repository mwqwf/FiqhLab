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


if __name__ == "__main__":
    unittest.main()
