
<div align="center"><img src="/assets/mascot.png" width=260 alt="Nano Bear"></div>
<br>
<p align=center>
Howdy! 👋<br>
This is my Nano Bear prompt. You will find SillyTavern presets, as well as presets for my Cozy frontend (here for reference). The primary goal of nanobear is to remain small and compact. Like a hamster. Or a shrew.
</p>

<p align=center><b><a href="https://cavecomputing.github.io/nanobear/">🐻 Visit the Nano Bear site</a></b><br>Downloads and the full text of each prompt.</p>

## Preset Templates

Grab whatever you need straight from the preset folders. Each one holds only the latest version.

- **SillyTavern (chat completion):** [`presets/sillytavern/`](/presets/sillytavern)
- **Cozy:** [`presets/cozy/`](/presets/cozy)
- **Older versions:** [`presets/archive/`](/presets/archive)

### SillyTavern setup

The SillyTavern presets build the same prompt Cozy does: one system prompt up front, with the card, persona, lorebook and memory wrapped in the same XML tags, and nothing after the chat history. Import one under **AI Response Configuration → Chat Completion Presets → Import**. A few settings live outside the preset, so check these once:

- **Experimental Macro Engine** (User Settings) must be on. The presets use `{{if}}` so empty sections are left out, like Cozy does. It is on by default in recent versions, and SillyTavern offers to turn it on if it isn't.
- **Persona Description position** should stay on *In Story String / Prompt Manager*. The preset places your persona itself.
- **Author's Note**, if you use it: set *Insertion Frequency* to 0. The preset already puts the note in the system prompt.
- **Summarize**, if you use it: set *Injection Position* to *None (not injected)*. The preset places the summary itself.

## Roleplay v4.0

The original Nano Bear. You play {{user}}, and the model plays {{char}} and everyone else, in replies of about 150-250 words.

## Story v4.0

Story mode is for story driven roleplay. I usually prefer to just let the LLM take over and I can read a story without having to participate. It writes better than what I can anyway...so this preset takes your input and treats it as stage direction instead of actual participation.

It is naturally heavier than normal nanobear since it needs more instructions on the writing style.

---
Big thankee to Marinara over [here](https://huggingface.co/MarinaraSpaghetti) for help with the original `Little Bear` prompt ([Little Bear](https://github.com/cavecomputing/littlebear)). ❤️

Thanks also to [Pyrxpia](https://github.com/Pyrxpia), whose [Sola](https://pyrxpia.github.io/sola-hub/) preset was the starting point for Story v4.0.
