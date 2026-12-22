import io
import json
import re
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import scrub_dataset
from verify_assets import ROOT


def row(text):
    return json.dumps({"messages": [{"role": "user", "content": text}]}, ensure_ascii=False)


class RuleTest(unittest.TestCase):
    def test_each_rule_matches_its_data(self):
        # Fragments are joined here so that this file never contains a complete match.
        cases = {
            "home_path": "/Users/" + "borja" + "fernandezangulo/x",
            "whatsapp_id": "340000" + "00000" + "@s.whatsapp.net",
            "personal_email": "someone" + "@gmail.com",
            "app_password": 'SMTP_PASSWORD"] = "' + " ".join(["abcd"] * 4) + '"',
            "spanish_id": "NIF: 0000" + "0000" + "T",
        }
        for name, text in cases.items():
            with self.subTest(name):
                self.assertEqual(scrub_dataset.reasons(row(text)), [name])

    def test_nie_and_group_ids_match(self):
        self.assertEqual(scrub_dataset.reasons(row("X000" + "0000" + "T")), ["spanish_id"])
        self.assertEqual(scrub_dataset.reasons(row("1203" + "00000000" + "@g.us")), ["whatsapp_id"])

    def test_escaped_text_and_nested_values_are_searched(self):
        text = json.dumps({"messages": [{"meta": {"to": ["someone" + "\u0040gmail.com"]}}]})
        self.assertEqual(scrub_dataset.reasons(text.replace("@", "\\u0040")), ["personal_email"])

    def test_lookalikes_are_kept(self):
        for text in ("00000000A", "user@gmail.com", "@pytest.fixture", "a1b2612345678c3", "PASSWORD='xxxx xxxx xxxx xxxx'"):
            with self.subTest(text):
                self.assertEqual(scrub_dataset.reasons(row(text)), [])


class RewriteTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "d.jsonl"
        # CI requires "OK" to be the last line of the run.
        output = redirect_stdout(io.StringIO())
        output.__enter__()
        self.addCleanup(output.__exit__, None, None, None)
        self.keep = ('{"a":  "ñ"}\n' + row("b") + "\n").encode()
        self.path.write_bytes(row("someone" + "@gmail.com").encode() + b"\n" + self.keep)

    def test_check_fails_and_leaves_the_file_alone(self):
        before = self.path.read_bytes()
        self.assertEqual(scrub_dataset.main(["--check", str(self.path)]), 1)
        self.assertEqual(self.path.read_bytes(), before)

    def test_write_keeps_other_rows_byte_for_byte(self):
        self.assertEqual(scrub_dataset.main(["--write", str(self.path)]), 0)
        self.assertEqual(self.path.read_bytes(), self.keep)
        self.assertEqual(scrub_dataset.main(["--check", str(self.path)]), 0)

    def test_extra_patterns_come_from_a_private_file(self):
        private = self.path.with_name("private.txt")
        private.write_text('"?ñ"?\n', encoding="utf-8")
        _, dropped = scrub_dataset.scan(self.path, (re.compile("ñ"),))
        self.assertEqual(dropped, {1: ["personal_email"], 2: ["extra"]})
        scrub_dataset.main(["--write", "--extra-patterns", str(private), str(self.path)])
        self.assertEqual(self.path.read_text(encoding="utf-8"), row("b") + "\n")

    def test_invalid_json_stops_the_run(self):
        self.path.write_text("{broken\n", encoding="utf-8")
        with self.assertRaises(json.JSONDecodeError):
            scrub_dataset.main(["--write", str(self.path)])


class CommittedDatasetTest(unittest.TestCase):
    def test_committed_datasets_break_no_rule(self):
        files = [*ROOT.glob("*.jsonl"), *(ROOT / "data_mlx").glob("*.jsonl")]
        self.assertGreaterEqual(len(files), 5)
        for path in files:
            with self.subTest(path.name):
                self.assertEqual(scrub_dataset.scan(path)[1], {})


if __name__ == "__main__":
    unittest.main()
