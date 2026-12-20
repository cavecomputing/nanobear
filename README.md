
<div align="center"><img src="/assets/mascot.png" width=260 alt="Nano Bear"></div>
<br>
<p align=center>
Howdy! 👋<br>
This is my Nano Bear prompt. You will find presets for SillyTavern, Lumiverse and RisuAI, as well as presets for my Cozy frontend (here for reference). The primary goal of nanobear is to remain small and compact. Like a hamster. Or a shrew.
</p>

<p align=center><b><a href="https://cavecomputing.github.io/nanobear/">🐻 Visit the Nano Bear site</a></b><br>Downloads and the full text of each prompt.</p>

## Preset Templates

Grab whatever you need straight from the preset folders. Each one holds only the latest version.

- **SillyTavern (chat completion):** [`presets/sillytavern/`](/presets/sillytavern)
- **Lumiverse:** [`presets/lumiverse/`](/presets/lumiverse)
- **RisuAI:** [`presets/risuai/`](/presets/risuai)
- **Cozy:** [`presets/cozy/`](/presets/cozy)
- **Older versions:** [`presets/archive/`](/presets/archive)

### SillyTavern setup

The SillyTavern presets build the same prompt Cozy does: one system prompt up front, with the card, persona, lorebook and memory wrapped in the same XML tags, and nothing after the chat history. Import one under **AI Response Configuration → Chat Completion Presets → Import**. A few settings live outside the preset, so check these once:

- **Experimental Macro Engine** (User Settings) must be on. The presets use `{{if}}` so empty sections are left out, like Cozy does. It is on by default in recent versions, and SillyTavern offers to turn it on if it isn't.
- **Persona Description position** should stay on *In Story String / Prompt Manager*. The preset places your persona itself.
- **Author's Note**, if you use it: set *Insertion Frequency* to 0. The preset already puts the note in the system prompt.
- **Summarize**, if you use it: set *Injection Position* to *None (not injected)*. The preset places the summary itself.

### Lumiverse setup

In the **Loom** preset editor choose **Import** and pick the file. Lumiverse reads it with its SillyTavern importer, so it asks for nothing special. Two differences from SillyTavern:

- Sampler settings (temperature, top-p, reply length) are not imported. Set them in Lumiverse. The SillyTavern file uses temperature 1, top-p 0.95, min-p 0.05 and a 1,024 (Roleplay) or 3,072 (Story) token reply.
- Your **Author's Note** still works, but Lumiverse adds it itself as plain text, so it has no `<author_note>` tag. The chat summary comes from Loom's summary. Lorebook entries are probably sent without a `<world_info>` tag (not tested).

### RisuAI setup

In RisuAI's preset list, choose **Import** and pick the file. A few things differ because RisuAI builds its prompt in its own way:

- Selecting the preset also switches the model to RisuAI's default (Gemini). Pick your model afterwards.
- The description item also carries the personality and scenario, under RisuAI's own labels, inside `<character>`. There is no separate `<world_info>` tag.
- Example dialogue is sent by RisuAI as real chat turns, so it has no `<example_dialogue>` tag. The memory and Author's Note items get their own `<story_so_far>` and `<author_note>` tags.

## How the files are made

`presets/cozy/` is the source of truth: each file holds the plain prompt text. Everything else is generated from it, so never edit the SillyTavern, Lumiverse or RisuAI files by hand.

```
python3 scripts/build.py            # rebuild every format from presets/cozy
python3 scripts/build.py --check    # only report files that are out of date
python3 scripts/test_presets.py     # quick offline checks
scripts/verify/run.sh               # imports the files with the real Lumiverse and RisuAI code
```

`scripts/verify/run.sh` downloads the latest Lumiverse and RisuAI, loads each preset the same way the app does (file import), builds a prompt from a test character, persona and chat, and checks that the whole XML layout comes out in order, with nothing left over from the macros. Needs git, bun, node and pnpm.

For a new version: add the new file to `presets/cozy/`, move the old files of all four folders to `presets/archive/`, run `python3 scripts/build.py`, then the two test commands.

## Roleplay v4.1

The original Nano Bear. You play {{user}}, and the model plays {{char}} and everyone else, in replies of about 150-250 words.

## Story v4.1

Story mode is for story driven roleplay. I usually prefer to just let the LLM take over and I can read a story without having to participate. It writes better than what I can anyway...so this preset takes your input and treats it as stage direction instead of actual participation.

It is naturally heavier than normal nanobear since it needs more instructions on the writing style.

---
Big thankee to Marinara over [here](https://huggingface.co/MarinaraSpaghetti) for help with the original `Little Bear` prompt ([Little Bear](https://github.com/cavecomputing/littlebear)). ❤️

Thanks also to [Pyrxpia](https://github.com/Pyrxpia), whose [Sola](https://pyrxpia.github.io/sola-hub/) preset was the starting point for Story v4.0.
