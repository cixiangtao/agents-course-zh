import json
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from sync import sync
from translation import needs_translation


class IncrementalSyncTest(unittest.TestCase):
    def test_changed_prose_quiz_and_rename(self):
        with TemporaryDirectory() as tmp:
            upstream = Path(tmp) / "upstream"
            root = upstream / "units/en"
            out = Path(tmp) / "out"
            (root / "unit1").mkdir(parents=True)

            def git(*args):
                subprocess.run(
                    ["git", "-C", str(upstream), *args], check=True, capture_output=True
                )

            git("init", "-q")

            def checkpoint():
                git("add", ".")
                git(
                    "-c",
                    "user.name=Test",
                    "-c",
                    "user.email=test@example.com",
                    "commit",
                    "-qm",
                    "fixture",
                )

            def toc(name):
                (root / "_toctree.yml").write_text(
                    f"- title: Unit\n  sections:\n  - local: unit1/{name}\n    title: Guide\n"
                )

            toc("guide")
            source = root / "unit1/guide.mdx"
            original = '# Guide [[old-anchor]]\n\nRead this.\n\n```python\nprint("unchanged")\n```\n\n<Question choices={[{text:"One",explain:"Reason",correct:true},{text:"Two",explain:"Other"}]} />\n'
            source.write_text(original)
            checkpoint()
            calls = []

            def translate(strings, memory, save):
                pending = sorted(
                    v for v in strings if v not in memory and needs_translation(v)
                )
                calls.append(pending)
                memory.update({v: "译" + v for v in pending})
                return len(pending)

            with patch("sync.fill_memory", side_effect=translate):
                sync(upstream, out)
                seen = (out / "pages/unit1/guide.json").read_bytes()
                sync(upstream, out)
                self.assertEqual(calls[-1], [])
                self.assertEqual(seen, (out / "pages/unit1/guide.json").read_bytes())
                source.write_text(original.replace('"Reason"', '"New explanation"'))
                source.rename(root / "unit1/renamed.mdx")
                toc("renamed")
                checkpoint()
                sync(upstream, out)
                self.assertEqual(calls[-1], ["New explanation"])
                self.assertFalse((out / "pages/unit1/guide.json").exists())
                page = json.loads((out / "pages/unit1/renamed.json").read_text())
                self.assertIn('print("unchanged")', page["html"])
                self.assertIn("正确", page["html"])
                self.assertIn("old-anchor", page["html"])
                self.assertEqual(page["description"], "译Read this.")
                self.assertEqual(
                    json.loads((out / "navigation.json").read_text())[0]["items"][0][
                        "slug"
                    ],
                    "unit1/renamed",
                )

            state = (out / "state.json").read_bytes()
            content = (out / "pages/unit1/renamed.json").read_bytes()
            renamed = root / "unit1/renamed.mdx"
            renamed.write_text(renamed.read_text() + "\nAnother paragraph.\n")
            checkpoint()
            with (
                patch("sync.fill_memory", side_effect=ConnectionError("unavailable")),
                self.assertRaises(ConnectionError),
            ):
                sync(upstream, out)
            self.assertEqual(state, (out / "state.json").read_bytes())
            self.assertEqual(content, (out / "pages/unit1/renamed.json").read_bytes())
