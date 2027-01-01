# Having problems importing or using?

Find your app below. Every app has its own file, so start by checking you downloaded the right one from the [Nano Bear site](https://cavecomputing.github.io/nanobear/) or the matching folder in [`presets/`](../presets).

- [SillyTavern](#sillytavern)
- [Lumiverse](#lumiverse)
- [RisuAI](#risuai)
- [Nanook](#nanook)

## SillyTavern

**To import:** open **API Connections** and set the API to **Chat Completion**. Then go to **AI Response Configuration → Chat Completion Presets → Import preset**. There is no Text Completion version.

| Problem | Fix |
| --- | --- |
| It says `Invalid file` | The download isn't the preset itself (a saved web page, for example). Download it again. |
| `{{if` or `{{#if` shows up in the prompt | Turn on **Experimental Macro Engine** in **User Settings**. |
| Your persona shows up twice | In **Persona Management**, set the description position to **In Story String / Prompt Manager**. |
| Your Author's Note shows up twice | In **Author's Note**, set **Insertion Frequency** to 0. The preset already includes the note. |
| Your summary shows up twice | In **Summarize**, set **Injection Position** to **None (not injected)**. The preset already includes the summary. |

## Lumiverse

**To import:** in the **Loom** preset editor, choose **Import** and pick the file.

| Problem | Fix |
| --- | --- |
| `{{summary}}` or `{{authorsNote}}` shows up in the prompt, or there are empty tags | You imported the SillyTavern file. Import the Lumiverse one. |
| Temperature or reply length didn't change | Lumiverse doesn't import sampler settings. Set them yourself: temperature 1, top-p 0.95, min-p 0.05, and a reply of 1,024 tokens (Roleplay) or 3,072 (Story). |
| Your Author's Note has no `<author_note>` tag | That's expected. Lumiverse adds the note itself as plain text. |

The summary comes from Loom's summary. Lorebook entries are probably sent without a `<world_info>` tag (not tested).

## RisuAI

**To import:** in RisuAI's preset list, choose **Import** and pick the file.

| Problem | Fix |
| --- | --- |
| Your model changed to Gemini | Selecting the preset switches to RisuAI's default model. Pick yours again. |
| Your character or persona is missing from the prompt | Check that you imported the RisuAI file and not the SillyTavern one. |
| There's no `<world_info>` or `<example_dialogue>` tag | That's expected. RisuAI puts personality and scenario inside `<character>` under its own labels, and sends example dialogue as real chat turns. |

## Nanook

Nanook was called Cozy before v2.0.0.

**To import:** open **Settings → Prompt**, click the **…** button at the right end of the title line, then **Import**, and pick the file. Nanook already comes with NanoBear, so you only need this for a version it doesn't have yet.

| Problem | Fix |
| --- | --- |
| A Story preset came in as **Roleplay** | Set **Preset type**, under the editor, to **Story**. |
| It says a prompt with that name already exists | Nanook names a preset after its file. Rename the file, or the preset you imported before, then import again. |
