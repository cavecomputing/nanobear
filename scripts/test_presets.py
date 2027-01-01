#!/usr/bin/env python3
"""Offline checks on the preset files (no app needed). Run: python3 scripts/test_presets.py

The real import tests live in scripts/verify/ and need the apps; these are the quick ones.
"""
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402

PRESETS = build.PRESETS
SOURCES = build.nanook_sources()
BETAS = build.nanook_sources(build.BETA / "nanook")
FOLDERS = list(build.TARGETS)


def load(folder, path):
    return json.loads((PRESETS / folder / path.name).read_text(encoding="utf-8"))


class OutputsMatchSource(unittest.TestCase):
    def test_every_generated_file_is_up_to_date(self):
        for path, text in build.expected_outputs().items():
            self.assertTrue(path.exists(), f"missing {path.relative_to(build.ROOT)} (run scripts/build.py)")
            self.assertEqual(path.read_text(encoding="utf-8"), text,
                             f"{path.relative_to(build.ROOT)} is stale (run scripts/build.py)")

    def test_no_stray_files(self):
        wanted = {p.name for p, _, _ in SOURCES}
        for folder in ["nanook"] + FOLDERS:
            have = {p.name for p in (PRESETS / folder).glob("*.json")}
            self.assertEqual(have, wanted, f"presets/{folder} should hold exactly the latest version")
        have = {p.name for p in (build.BETA / "sillytavern").glob("*.json")}
        self.assertEqual(have, {p.name for p, _, _ in BETAS}, "every beta needs a SillyTavern file")

    def test_nanook_files_are_plain_prompt_text(self):
        for path, mode, _ in SOURCES + BETAS:
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(set(data), {"content", "post_history_content", "type"})
            self.assertEqual(data["type"], mode.lower())
            self.assertNotIn("<system_instructions", data["content"])  # wrapping is added by the build


class PromptTextIsIdentical(unittest.TestCase):
    """The prompt text must reach every format unchanged."""

    def test_main_prompt_in_every_format(self):
        for path, mode, version in SOURCES:
            prompt = json.loads(path.read_text(encoding="utf-8"))["content"]
            wrapped = build.main_prompt(prompt)
            for folder in ("sillytavern", "lumiverse"):
                main = next(p for p in load(folder, path)["prompts"] if p["identifier"] == "main")
                self.assertEqual(main["content"], wrapped, f"{folder} {path.name}")
            risu = load("risuai", path)["promptTemplate"][0]
            self.assertEqual(risu["text"], wrapped)


class PeopleLayout(unittest.TestCase):
    """SillyTavern lays out the people by type, as Nanook does."""

    def test_sillytavern_follows_the_type(self):
        for path, mode, _ in SOURCES + BETAS:
            data = json.loads((path.parent.parent / "sillytavern" / path.name).read_text(encoding="utf-8"))
            ids = [p["identifier"] for p in data["prompts"]]
            story = mode == "Story"
            self.assertEqual("nanobearCharacters" in ids, story, path.name)
            self.assertEqual("nanobearUser" in ids, not story, path.name)
            self.assertEqual(data["names_behavior"], -1 if story else 0, path.name)
            for listed in data["prompt_order"]:
                order = [p["identifier"] for p in listed["order"]]
                self.assertEqual(sorted(order), sorted(ids), path.name)


class NoLeftoverSyntax(unittest.TestCase):
    def texts(self, folder, path):
        data = load(folder, path)
        if folder == "risuai":
            return [i.get("text", "") + i.get("innerFormat", "") for i in data["promptTemplate"]]
        return [p.get("content", "") for p in data["prompts"] if p["identifier"] != "main"]

    def test_lumiverse_has_no_sillytavern_macros(self):
        for path, _, _ in SOURCES:
            for text in self.texts("lumiverse", path):
                self.assertNotIn("{{#if", text)
                self.assertNotIn("{{summary}}", text)
                self.assertNotIn("{{authorsNote}}", text)
                # every {{if::...}} must be closed, and none may test the card text itself
                self.assertEqual(text.count("{{if::"), text.count("{{/if}}"))
                for cond in re.findall(r"\{\{if::(.*?)\}\}(?=[\s\S])", text):
                    self.assertTrue(cond.startswith("{{length::"), cond)

    def test_risu_has_no_conditionals(self):
        for path, _, _ in SOURCES:
            for text in self.texts("risuai", path):
                self.assertNotRegex(text, r"\{\{[#/]?(if|when)\b")

    def test_xml_tags_balance(self):
        for path, _, _ in SOURCES:
            for folder in FOLDERS:
                for text in self.texts(folder, path):
                    for tag in set(re.findall(r"</?([a-z_]+)[ >]", text)):
                        opens = len(re.findall(rf"<{tag}[ >]", text))
                        closes = len(re.findall(rf"</{tag}>", text))
                        self.assertEqual(opens, closes, f"{folder} {path.name}: <{tag}>")


class SharedWording(unittest.TestCase):
    """Every note attribute in every format comes from the shared wording in build.py."""

    def test_notes_match_everywhere(self):
        for path, _, _ in SOURCES:
            blobs = {f: "\n".join(self_texts(f, path)) for f in FOLDERS}
            for folder, blob in blobs.items():
                for note in re.findall(r'note="([^"]*)"', blob):
                    known = {build.NOTE_CHARACTER, build.NOTE_EXAMPLES, build.NOTE_USER, build.NOTE_CHARACTERS,
                             build.NOTE_WORLD,
                             build.NOTE_MEMORY, build.NOTE_AUTHOR, build.NOTE_SUMMARY,
                             re.search(r'note="([^"]*)"', build.MAIN_OPEN).group(1)}
                    self.assertIn(note, known, f"{folder}: unexpected note {note!r}")


def self_texts(folder, path):
    data = load(folder, path)
    if folder == "risuai":
        return [i.get("text", "") + i.get("innerFormat", "") for i in data["promptTemplate"]]
    return [p.get("content", "") for p in data["prompts"]] + [data.get("wi_format", "")]


class Settings(unittest.TestCase):
    def test_reply_length_matches_mode(self):
        for path, mode, _ in SOURCES:
            want = build.MAX_TOKENS[mode]
            self.assertEqual(load("sillytavern", path)["openai_max_tokens"], want)
            self.assertEqual(load("lumiverse", path)["openai_max_tokens"], want)
            self.assertEqual(load("risuai", path)["maxResponse"], want)

    def test_risu_preset_is_importable_json(self):
        for path, _, _ in SOURCES:
            data = load("risuai", path)
            kinds = {"plain", "description", "persona", "lorebook", "memory", "authornote", "chat"}
            for item in data["promptTemplate"]:
                self.assertIn(item["type"], kinds)
                if "innerFormat" in item:
                    self.assertEqual(item["innerFormat"].count("{{slot}}"), 1)
            self.assertEqual(data["promptTemplate"][-1]["type"], "chat")


if __name__ == "__main__":
    unittest.main(verbosity=2)
