#!/usr/bin/env python3
"""Build every NanoBear preset format from the Cozy files.

presets/cozy/NanoBear <Mode> v<version>.json is the source of truth: it holds
the plain prompt text and nothing else. This script wraps that text in the XML
layout and writes the other formats:

    presets/sillytavern/  SillyTavern chat completion preset
    presets/lumiverse/    SillyTavern-format file with Lumiverse macros
                          (Lumiverse imports it through its own ST importer)
    presets/risuai/       RisuAI preset (plain .json, imported as-is)

Usage:
    python3 scripts/build.py           write the files
    python3 scripts/build.py --check   write nothing, exit 1 if a file is stale

Standard library only. Tests: scripts/test_presets.py (offline) and
scripts/verify/run.sh (runs the real Lumiverse and RisuAI import code).
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PRESETS = ROOT / "presets"
COZY_NAME = re.compile(r"^NanoBear (Roleplay|Story) v(\d+(?:\.\d+)*)\.json$")

# Per-mode generation settings (max tokens of one reply).
MAX_TOKENS = {"Roleplay": 1024, "Story": 3072}
CONTEXT = 32768

# ---------------------------------------------------------------------------
# Shared wording. Every format builds its XML tags from these, so a note is
# reworded in exactly one place.
# ---------------------------------------------------------------------------
MAIN_OPEN = '<system_instructions status="enabled" note="How to tell this story. Follow it throughout.">'
MAIN_CLOSE = "</system_instructions>"
NOTE_CHARACTER = "Who {{char}} is: background, looks and personality."
NOTE_EXAMPLES = "How {{char}} talks and acts. A style reference, not events in this story."
NOTE_USER = "{{user}}, the character the user plays."
NOTE_WORLD = "Facts about the setting. True unless the story changes them."
NOTE_MEMORY = "From earlier in this chat. For reference; not all of it applies now."
NOTE_AUTHOR = "The user's running notes on the story."
NOTE_SUMMARY = "What happened earlier in this chat, summarized."


def main_prompt(cozy_content):
    return f"{MAIN_OPEN}\n{cozy_content}\n{MAIN_CLOSE}"


def has(macro):
    """Lumiverse condition: true when the macro's text is not empty.

    `{{if::{{macro}}}}` on its own would evaluate the text itself, so a card
    containing "a > b" or the word "No" would count as false. Testing the
    length avoids that.
    """
    return "{{if::{{length::{{%s}}}} > 0}}" % macro


# ---------------------------------------------------------------------------
# SillyTavern (chat completion)
# ---------------------------------------------------------------------------
ST_CHARACTER = (
    "{{#if description}}\n"
    f'<character note="{NOTE_CHARACTER}">\n'
    "{{description}}{{#if personality}}\n\n{{personality}}{{/if}}"
    "{{#if mesExamplesRaw}}\n\n"
    f'<example_dialogue note="{NOTE_EXAMPLES}">\n'
    "{{mesExamplesRaw}}\n</example_dialogue>{{/if}}\n"
    "</character>{{/if}}"
)
ST_USER = (
    "{{#if persona}}\n"
    f'<user note="{NOTE_USER}">\n'
    "{{persona}}\n</user>{{/if}}"
)
ST_SCENARIO = (
    "{{#if scenario}}\n"
    f'<world_info note="{NOTE_WORLD}">\n'
    "{{scenario}}\n</world_info>{{/if}}"
)
ST_MEMORY = (
    "{{#if authorsNote}}\n"
    f'<memory note="{NOTE_MEMORY}">\n'
    f'<author_note note="{NOTE_AUTHOR}">\n'
    "{{authorsNote}}\n</author_note>"
    "{{#if summary}}\n\n"
    f'<story_so_far note="{NOTE_SUMMARY}">\n'
    "{{summary}}\n</story_so_far>{{/if}}\n"
    "</memory>{{/if}}"
    "{{#if !authorsNote}}{{#if summary}}\n"
    f'<memory note="{NOTE_MEMORY}">\n'
    f'<story_so_far note="{NOTE_SUMMARY}">\n'
    "{{summary}}\n</story_so_far>\n"
    "</memory>{{/if}}{{/if}}"
)

# Lumiverse: same layout, Lumiverse macro syntax. Differences from ST:
#  - `{{#if x}}` is not understood, conditionals are `{{if::...}}`.
#  - There is no {{summary}} (Loom's stored summary is {{loomSummary}}) and no
#    {{authorsNote}} macro: Lumiverse injects the Author's Note itself, as
#    plain text at the depth the user picked, so it has no <author_note> tag.
LUMI_CHARACTER = (
    has("description") + "\n"
    f'<character note="{NOTE_CHARACTER}">\n'
    "{{description}}" + has("personality") + "\n\n{{personality}}{{/if}}"
    + has("mesExamplesRaw") + "\n\n"
    f'<example_dialogue note="{NOTE_EXAMPLES}">\n'
    "{{mesExamplesRaw}}\n</example_dialogue>{{/if}}\n"
    "</character>{{/if}}"
)
LUMI_USER = (
    has("persona") + "\n"
    f'<user note="{NOTE_USER}">\n'
    "{{persona}}\n</user>{{/if}}"
)
LUMI_SCENARIO = (
    has("scenario") + "\n"
    f'<world_info note="{NOTE_WORLD}">\n'
    "{{scenario}}\n</world_info>{{/if}}"
)
LUMI_MEMORY = (
    has("loomSummary") + "\n"
    f'<memory note="{NOTE_MEMORY}">\n'
    f'<story_so_far note="{NOTE_SUMMARY}">\n'
    "{{loomSummary}}\n</story_so_far>\n"
    "</memory>{{/if}}"
)


def st_custom_prompt(identifier, name, content):
    return {
        "identifier": identifier,
        "name": name,
        "role": "system",
        "content": content,
        "system_prompt": False,
        "marker": False,
        "enabled": True,
        "injection_position": 0,
        "injection_depth": 4,
        "injection_order": 100,
        "injection_trigger": [],
        "forbid_overrides": False,
    }


def st_marker(identifier, name):
    return {"identifier": identifier, "name": name, "system_prompt": True, "marker": True}


def st_format(mode, cozy_content, character, user, scenario, memory):
    """A SillyTavern chat completion preset (also what Lumiverse imports)."""
    prompts = [
        {
            "identifier": "main",
            "name": "<system_instructions>",
            "system_prompt": True,
            "role": "system",
            "content": main_prompt(cozy_content),
            "forbid_overrides": True,
        },
        st_custom_prompt("nanobearCharacter", "<character>", character),
        st_custom_prompt("nanobearUser", "<user>", user),
        st_marker("worldInfoBefore", "<world_info> lorebook (before)"),
        st_marker("worldInfoAfter", "<world_info> lorebook (after)"),
        st_custom_prompt("nanobearScenario", "<world_info> scenario", scenario),
        st_custom_prompt("nanobearMemory", "<memory>", memory),
        st_marker("chatHistory", "Chat History"),
        {"identifier": "nsfw", "name": "Auxiliary Prompt", "system_prompt": True, "role": "system", "content": ""},
        {"identifier": "enhanceDefinitions", "name": "Enhance Definitions", "system_prompt": True,
         "role": "system", "content": "", "marker": False},
        {"identifier": "jailbreak", "name": "Post-History Instructions", "system_prompt": True,
         "role": "system", "content": "", "forbid_overrides": True},
        st_marker("dialogueExamples", "Chat Examples"),
        st_marker("charDescription", "Char Description"),
        st_marker("charPersonality", "Char Personality"),
        st_marker("scenario", "Scenario"),
        st_marker("personaDescription", "Persona Description"),
    ]
    enabled = ["main", "nanobearCharacter", "nanobearUser", "worldInfoBefore", "worldInfoAfter",
               "nanobearScenario", "nanobearMemory", "chatHistory"]
    disabled = ["jailbreak", "nsfw", "enhanceDefinitions", "dialogueExamples", "charDescription",
                "charPersonality", "scenario", "personaDescription"]
    order = [{"identifier": i, "enabled": True} for i in enabled] + [
        {"identifier": i, "enabled": False} for i in disabled]
    return {
        "temperature": 1,
        "frequency_penalty": 0,
        "presence_penalty": 0,
        "top_p": 0.95,
        "top_k": 0,
        "top_a": 0,
        "min_p": 0.05,
        "repetition_penalty": 1,
        "openai_max_context": CONTEXT,
        "max_context_unlocked": False,
        "openai_max_tokens": MAX_TOKENS[mode],
        "names_behavior": 0,
        "send_if_empty": "",
        "impersonation_prompt": "[Write your next reply from the point of view of {{user}}, using the chat history so far as a guideline for the writing style of {{user}}. Don't write as {{char}} or system. Don't describe actions of {{char}}.]",
        "new_chat_prompt": "",
        "new_group_chat_prompt": "",
        "new_example_chat_prompt": "",
        "continue_nudge_prompt": "[Continue your last message without repeating its original content.]",
        "bias_preset_selected": "Default (none)",
        "wi_format": f'\n<world_info note="{NOTE_WORLD}">\n{{0}}\n</world_info>',
        "scenario_format": "{{scenario}}",
        "personality_format": "{{personality}}",
        "group_nudge_prompt": "[Write the next reply only as {{char}}.]",
        "stream_openai": True,
        "prompts": prompts,
        "prompt_order": [
            {"character_id": 100000, "order": json.loads(json.dumps(order))},
            {"character_id": 100001, "order": json.loads(json.dumps(order))},
        ],
        "assistant_prefill": "",
        "assistant_impersonation": "",
        "use_sysprompt": True,
        "squash_system_messages": True,
        "media_inlining": True,
        "inline_image_quality": "auto",
        "continue_prefill": False,
        "continue_postfix": " ",
        "function_calling": False,
        "show_thoughts": True,
        "reasoning_effort": "auto",
        "verbosity": "auto",
        "enable_web_search": False,
        "seed": -1,
        "n": 1,
        "request_images": False,
        "extensions": {},
    }


def build_sillytavern(mode, version, cozy_content):
    return st_format(mode, cozy_content, ST_CHARACTER, ST_USER, ST_SCENARIO, ST_MEMORY)


def build_lumiverse(mode, version, cozy_content):
    return st_format(mode, cozy_content, LUMI_CHARACTER, LUMI_USER, LUMI_SCENARIO, LUMI_MEMORY)


# ---------------------------------------------------------------------------
# RisuAI
# ---------------------------------------------------------------------------
def build_risuai(mode, version, cozy_content):
    """A RisuAI preset (botPreset). Risu imports a plain .json file as-is.

    Risu's conditional syntax only accepts the values 1 and true, so instead
    of `{{#if}}` this uses Risu's own prompt items (description, persona,
    lorebook, memory, author's note). Each one is skipped when it has nothing
    in it, and `{{slot}}` marks where its text goes inside the wrapper.
    """
    def item(kind, wrapper):
        return {"type": kind, "innerFormat": wrapper, "role2": "system"}

    template = [
        {"type": "plain", "type2": "main", "text": main_prompt(cozy_content), "role": "system"},
        item("description", f'<character note="{NOTE_CHARACTER}">\n{{{{slot}}}}\n</character>'),
        item("persona", f'<user note="{NOTE_USER}">\n{{{{slot}}}}\n</user>'),
        {"type": "lorebook"},
        item("memory", f'<story_so_far note="{NOTE_SUMMARY}">\n{{{{slot}}}}\n</story_so_far>'),
        item("authornote", f'<author_note note="{NOTE_AUTHOR}">\n{{{{slot}}}}\n</author_note>'),
        {"type": "chat", "rangeStart": 0, "rangeEnd": "end"},
    ]
    return {
        "name": f"NanoBear {mode} v{version}",
        "mainPrompt": "",
        "jailbreak": "",
        "globalNote": "",
        "temperature": 100,
        "maxContext": CONTEXT,
        "maxResponse": MAX_TOKENS[mode],
        "frequencyPenalty": 0,
        "PresensePenalty": 0,
        "top_p": 0.95,
        "top_k": 0,
        "min_p": 0.05,
        "promptPreprocess": False,
        "promptTemplate": template,
        "promptSettings": {
            "assistantPrefill": "",
            "postEndInnerFormat": "",
            "sendChatAsSystem": False,
            "sendName": False,
            "utilOverride": False,
            "customChainOfThought": False,
            "maxThoughtTagDepth": -1,
            # Risu adds "[Start a new chat]" after the example messages unless
            # this is on. The ST preset has the same line switched off.
            "trimStartNewChat": True,
        },
    }


# ---------------------------------------------------------------------------
TARGETS = {
    "sillytavern": (build_sillytavern, 4),
    "lumiverse": (build_lumiverse, 4),
    "risuai": (build_risuai, 2),
}


def render(data, indent):
    return json.dumps(data, indent=indent, ensure_ascii=False) + "\n"


def cozy_sources():
    files = []
    for path in sorted((PRESETS / "cozy").glob("*.json")):
        match = COZY_NAME.match(path.name)
        if not match:
            sys.exit(f"Unexpected file name in presets/cozy: {path.name}")
        files.append((path, match.group(1), match.group(2)))
    if not files:
        sys.exit("No Cozy presets found in presets/cozy")
    return files


def expected_outputs():
    """Map of output path -> text, for every target and every Cozy file."""
    outputs = {}
    for path, mode, version in cozy_sources():
        content = json.loads(path.read_text(encoding="utf-8"))["content"]
        for folder, (build, indent) in TARGETS.items():
            outputs[PRESETS / folder / path.name] = render(build(mode, version, content), indent)
    return outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--check", action="store_true", help="write nothing; exit 1 if a file is stale")
    args = parser.parse_args()
    stale = []
    for path, text in expected_outputs().items():
        current = path.read_text(encoding="utf-8") if path.exists() else None
        if current == text:
            continue
        stale.append(path)
        if not args.check:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
    shown = "stale" if args.check else "wrote"
    for path in stale:
        print(f"{shown}: {path.relative_to(ROOT)}")
    if args.check and stale:
        sys.exit(1)
    if not stale:
        print("everything is up to date")


if __name__ == "__main__":
    main()
