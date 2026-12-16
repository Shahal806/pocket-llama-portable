import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from pocket import MODEL, Window, application, check_model, history_for, parse_event


class PocketTests(unittest.TestCase):
    def test_corrupt_files(self):
        with TemporaryDirectory() as folder:
            p = Path(folder) / MODEL
            with self.assertRaises(FileNotFoundError):
                check_model(p)
            p.write_bytes(b"GGUF")
            with self.assertRaises(ValueError):
                check_model(p)

    def test_session(self):
        turns = [("word" * 500, "answer" * 180)] * 4
        history = history_for(turns, "test")
        self.assertEqual(history[-1], dict(role="user", content="test"))
        self.assertEqual(history[0]["role"], "system")
        self.assertLess(len(history), 9)
        self.assertEqual(len(history) % 2, 0)
        self.assertEqual(len(turns), 4)

    def test_stream(self):
        self.assertEqual(
            parse_event(b'data: {"choices":[{"delta":{"content":"hi"}}]}'), "hi"
        )
        self.assertIsNone(parse_event(b"data: [DONE]"))
        self.assertEqual(parse_event(b": ping"), "")
        with self.assertRaises(ValueError):
            parse_event(b'data: {"error":"failed"}')

    def test_desktop(self):
        app = application()
        w = Window()
        w.resize(384, 500)
        w.show()
        app.processEvents()
        self.assertEqual(w.width(), 384)
        self.assertFalse(w.send.isEnabled())
        w.ready()
        w.entry.setPlainText("First line\nsecond line")
        self.assertTrue(w.send.isEnabled())
        w.begin()
        w.append_answer("<b>literal</b>")
        w.finish()
        self.assertIn("<b>literal</b>", w.transcript())
        self.assertIn("second line", w.transcript())
        w.clear_chat()
        self.assertEqual(w.transcript(), "")
        w.close()
