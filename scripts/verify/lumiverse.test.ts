// Runs NanoBear's Lumiverse presets through Lumiverse's own code:
//   1. the preset importer the Loom editor uses when you pick a .json file
//   2. a real prompt assembly (in-memory database, a real character, persona and chat)
// scripts/verify/run.sh copies this file into a fresh Lumiverse checkout and runs it with bun.
import { afterEach, beforeEach, describe, expect, test } from "bun:test";
import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { closeDatabase, initDatabase } from "../db/connection";
import { CustomProvider } from "../llm/providers/custom";
import { createCharacter } from "./characters.service";
import { createChat, createMessage } from "./chats.service";
import { createPersona } from "./personas.service";
import { createPreset } from "./presets.service";
import { assemblePrompt } from "./prompt-assembly.service";
import {
  detectImportedPresetKind,
} from "../../frontend/src/lib/loom/service";
import {
  assertRenderableLoomPreset,
  marshalImportedPresetForEditor,
  unmarshalPresetForEditor,
} from "../../frontend/src/lib/loom/preset-validation";

const ROOT = process.env.NANOBEAR_ROOT!;
const USER = "nanobear-verify";
// PRESET_DIR lets the checker be pointed at another folder, to prove it fails on files that are not Lumiverse-ready.
const DIR = process.env.PRESET_DIR ?? "lumiverse";
const files = readdirSync(join(ROOT, "presets", DIR)).filter((f) => f.endsWith(".json")).sort();

function load(dir: string, file: string) {
  return JSON.parse(readFileSync(join(ROOT, "presets", dir, file), "utf8"));
}

beforeEach(async () => {
  closeDatabase();
  const db = initDatabase(":memory:");
  db.run("PRAGMA foreign_keys = OFF");
  db.run(await Bun.file(join(import.meta.dir, "../db/baseline.sql")).text());
});
afterEach(closeDatabase);

type Card = {
  description?: string; personality?: string; scenario?: string; mes_example?: string;
  persona?: string; summary?: string;
};

/** Import the file the way the Loom editor does, then assemble a prompt with it. Returns the system text. */
async function assemble(file: string, card: Card): Promise<string> {
  const imported = marshalImportedPresetForEditor(load(DIR, file), file.replace(/\.json$/, ""));
  const preset = createPreset(USER, imported);
  const character = createCharacter(USER, {
    name: "Mira",
    description: card.description ?? "",
    personality: card.personality ?? "",
    scenario: card.scenario ?? "",
    mes_example: card.mes_example ?? "",
  });
  createPersona(USER, { name: "Jo", description: card.persona ?? "", is_default: true });
  const chat = createChat(USER, {
    character_id: character.id,
    metadata: card.summary ? { loom_summary: card.summary } : {},
  });
  createMessage(chat.id, { is_user: true, name: "Jo", content: "Hello there." }, USER);
  const result = await assemblePrompt({
    userId: USER, chatId: chat.id, presetOverride: preset, generationType: "normal", macroCommit: false,
  });
  const messages = new CustomProvider().serializeMessages(result.messages);
  return messages.filter((m: any) => m.role === "system").map((m: any) => m.content).join("\n");
}

const full: Card = {
  description: "Mira runs the lighthouse.",
  personality: "Dry humor, kind underneath.",
  scenario: "A storm is coming in.",
  mes_example: "{{user}}: Hi\n{{char}}: Oh. It's you.",
  persona: "Jo is the new keeper.",
  summary: "Jo arrived on the evening ferry.",
};

for (const file of files) {
  describe(file, () => {
    // The prompt text as the model should receive it: {{user}} and {{char}} filled in.
    const source = (JSON.parse(readFileSync(join(ROOT, "presets/nanook", file), "utf8")).content as string)
      .replaceAll("{{user}}", "Jo").replaceAll("{{char}}", "Mira");

    test("Lumiverse recognises the file as a SillyTavern-format preset and imports it", () => {
      const data = load(DIR, file);
      expect(detectImportedPresetKind(data)).toBe("legacy");
      const imported = marshalImportedPresetForEditor(data, "x");
      const names = imported.prompt_order.map((b: any) => b.marker ?? b.name);
      expect(names).toContain("main_prompt");
      expect(names).toContain("chat_history");
      assertRenderableLoomPreset(unmarshalPresetForEditor({ ...createPreset(USER, imported) } as any));
    });

    test("a full card gives the whole XML layout in order, with no raw macros left", async () => {
      const text = await assemble(file, full);
      const order = [
        '<system_instructions status="enabled"',
        source.slice(0, 60),
        "</system_instructions>",
        '<character note="Who Mira is: background, looks and personality.">',
        "Mira runs the lighthouse.",
        "Dry humor, kind underneath.",
        '<example_dialogue note="How Mira talks and acts.',
        "Jo: Hi",
        "Mira: Oh. It's you.",
        "</example_dialogue>",
        "</character>",
        '<user note="Jo, the character the user plays.">',
        "Jo is the new keeper.",
        "</user>",
        '<world_info note="Facts about the setting.',
        "A storm is coming in.",
        "</world_info>",
        '<memory note="From earlier in this chat.',
        '<story_so_far note="What happened earlier in this chat, summarized.">',
        "Jo arrived on the evening ferry.",
        "</story_so_far>",
        "</memory>",
      ];
      let at = 0;
      for (const piece of order) {
        const found = text.indexOf(piece, at);
        expect(found, `missing or out of order: ${piece}\n\n${text}`).toBeGreaterThanOrEqual(0);
        at = found;
      }
      expect(text).toContain(source); // the prompt text itself arrives untouched
      expect(text).not.toMatch(/\{\{|\}\}|#if|::/);
    });

    test("empty parts leave no empty tags behind", async () => {
      const text = await assemble(file, { description: "Mira runs the lighthouse." });
      expect(text).toContain('<character note=');
      for (const tag of ["<example_dialogue", "<user ", "<world_info", "<memory", "<story_so_far"]) {
        expect(text, tag).not.toContain(tag);
      }
      expect(text).not.toMatch(/\{\{|\}\}|#if/);
      expect(text).not.toMatch(/\n{3,}/);

      const bare = await assemble(file, {});
      expect(bare).not.toContain("<character");
      expect(bare).toContain("<system_instructions");
    });

    test("card text that looks like a condition or a macro does not break the layout", async () => {
      const nasty = [
        "Likes tea > coffee, and 5 == 5.",
        "No",
        "false",
        "<START> a < b",
        "uses :: and a lone } in a sentence",
      ];
      for (const description of nasty) {
        const text = await assemble(file, { description, personality: description, persona: description });
        expect(text, description).toContain('<character note=');
        expect(text, description).toContain('<user note=');
        expect(text, description).toContain(description);
      }
    });
  });
}
