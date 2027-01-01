
<div align="center"><img src="/assets/mascot.png" width=260 alt="Nano Bear"></div>
<br>
<p align=center>
Howdy! 👋<br>
This is my Nano Bear prompt. You will find presets for SillyTavern, Lumiverse and RisuAI, as well as presets for my Nanook frontend (here for reference). The primary goal of nanobear is to remain small and compact. Like a hamster. Or a shrew.
</p>

<p align=center><b><a href="https://cavecomputing.github.io/nanobear/">🐻 Visit the Nano Bear site</a></b><br>Downloads and the full text of each prompt.</p>

## Preset Templates

Grab whatever you need straight from the preset folders. Each one holds only the latest version.

- **SillyTavern (chat completion):** [`presets/sillytavern/`](/presets/sillytavern)
- **Lumiverse:** [`presets/lumiverse/`](/presets/lumiverse)
- **RisuAI:** [`presets/risuai/`](/presets/risuai)
- **Nanook:** [`presets/nanook/`](/presets/nanook)
- **Older versions:** [`presets/archive/`](/presets/archive)

<sub>Having problems importing or using? See <a href="docs/troubleshooting.md">troubleshooting</a>.</sub>

## How the files are made

`presets/nanook/` is the source of truth: each file holds the plain prompt text and its `type`, `roleplay` or `story`. Everything else is generated from it, so never edit the SillyTavern, Lumiverse or RisuAI files by hand.

The type decides how your persona is sent. A roleplay keeps it apart from the character, because you play it. A story lists it with the character, because the model writes everyone. The Nanook and SillyTavern files do this; the Lumiverse and RisuAI files still use the roleplay layout for both.

Betas live in `presets/beta/nanook/` and are only built for SillyTavern.

```
python3 scripts/build.py            # rebuild every format from presets/nanook
python3 scripts/build.py --check    # only report files that are out of date
python3 scripts/test_presets.py     # quick offline checks
scripts/verify/run.sh               # imports the files with the real Lumiverse and RisuAI code
```

`scripts/verify/run.sh` downloads the latest Lumiverse and RisuAI, loads each preset the same way the app does (file import), builds a prompt from a test character, persona and chat, and checks that the whole XML layout comes out in order, with nothing left over from the macros. Needs git, bun, node and pnpm.

For a new version: add the new file to `presets/nanook/`, move the old files of all four folders to `presets/archive/`, run `python3 scripts/build.py`, then the two test commands.

## Roleplay v4.1

The original Nano Bear. You play {{user}}, and the model plays {{char}} and everyone else, in replies of about 150-250 words.

## Story v4.1

Story mode is for story driven roleplay. I usually prefer to just let the LLM take over and I can read a story without having to participate. It writes better than what I can anyway...so this preset takes your input and treats it as stage direction instead of actual participation.

It is naturally heavier than normal nanobear since it needs more instructions on the writing style.

---
Big thankee to Marinara over [here](https://huggingface.co/MarinaraSpaghetti) for help with the original `Little Bear` prompt ([Little Bear](https://github.com/cavecomputing/littlebear)). ❤️

Thanks also to [Pyrxpia](https://github.com/Pyrxpia), whose [Sola](https://pyrxpia.github.io/sola-hub/) preset was the starting point for Story v4.0.
