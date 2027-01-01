// Runs NanoBear's RisuAI presets through RisuAI's own code:
//   1. importPreset(), the function behind Settings > Presets > Import
//   2. sendChat() in preview mode, the app's real prompt builder, with a real character and chat
// scripts/verify/run.sh copies this file into a fresh RisuAI checkout and runs it with vitest.
import { describe, expect, test, vi } from "vitest";
import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";

// Token counting needs a tokenizer model; the prompt text does not depend on it.
vi.mock("../tokenizer", async (original) => {
  const real: any = await original();
  return {
    ...real,
    tokenize: async (t: string) => t.length,
    tokenizeAccurate: async (t: string) => t.length,
    ChatTokenizer: class {
      async tokenizeChat(c: any) { return c.content?.length ?? 0; }
    },
  };
});

import "../parser/parser.svelte";
import { DBState, selectedCharID } from "../stores.svelte";
import { changeToPreset, importPreset, setDatabase } from "../storage/database.svelte";
import { createBlankChar } from "../characters";
import * as proc from "../process/index.svelte";
const doingChat = proc.doingChat;

const ROOT = process.env.NANOBEAR_ROOT!;
const DIR = process.env.PRESET_DIR ?? "risuai"; // another folder can be given, to prove the checks fail on files that are not Risu-ready
const files = readdirSync(join(ROOT, "presets", DIR)).filter((f) => f.endsWith(".json")).sort();

type Card = {
  description?: string; personality?: string; scenario?: string; example?: string;
  persona?: string; note?: string; lore?: string;
};

async function setup(file: string, card: Card) {
  DBState.db = {} as any;
  setDatabase(DBState.db);
  const bytes = readFileSync(join(ROOT, "presets", DIR, file));
  await importPreset({ name: file, data: new Uint8Array(bytes) });
  const db = DBState.db;
  db.botPresets = [db.botPresets[db.botPresets.length - 1]];
  changeToPreset(0, false);

  const c = createBlankChar() as any;
  c.name = "Mira";
  c.desc = card.description ?? "";
  c.personality = card.personality ?? "";
  c.scenario = card.scenario ?? "";
  c.exampleMessage = card.example ?? "";
  c.firstMessage = "Hello";
  c.chats = [{
    message: [{ role: "user", data: "Hello there.", time: 1 }],
    note: card.note ?? "", name: "chat", localLore: [], fmIndex: -1,
  }];
  c.chatPage = 0;
  if (card.lore) {
    c.globalLore = [{ key: "", comment: "lore", content: card.lore, mode: "normal", insertorder: 100, alwaysActive: true, secondkey: "", selective: false }];
  }
  db.characters = [c];
  db.username = "Jo";
  db.personaPrompt = card.persona ?? "";
  selectedCharID.set(0);
  return db;
}

/** The prompt Risu would send: [{role, content}, ...] */
async function build(file: string, card: Card) {
  await setup(file, card);
  doingChat.set(false); // a finished preview leaves the "busy" flag on
  expect(await proc.sendChat(-1, { preview: true })).toBe(true);
  return proc.previewFormated.map((m: any) => ({ role: m.role as string, content: m.content as string }));
}

const full: Card = {
  description: "Mira runs the lighthouse.",
  personality: "Dry humor, kind underneath.",
  scenario: "A storm is coming in.",
  example: "{{user}}: Hi\n{{char}}: Oh. It's you.",
  persona: "Jo is the new keeper.",
  note: "Keep it quiet and slow.",
  lore: "The lighthouse was built in 1890.",
};

for (const file of files) {
  describe(file, () => {
    const source = (JSON.parse(readFileSync(join(ROOT, "presets/nanook", file), "utf8")).content as string)
      .replaceAll("{{user}}", "Jo").replaceAll("{{char}}", "Mira");

    test("Risu's importer accepts the file and keeps the prompt items", async () => {
      const db = await setup(file, {});
      const preset: any = db.botPresets[0];
      const source = JSON.parse(readFileSync(join(ROOT, "presets", DIR, file), "utf8"));
      expect(preset.promptTemplate.map((i: any) => i.type)).toEqual(source.promptTemplate.map((i: any) => i.type));
      expect(db.promptTemplate.length).toBe(source.promptTemplate.length); // loaded as the active preset
      expect(db.maxResponse).toBe(source.maxResponse);
    });

    test("a full card gives the whole XML layout in order, with no raw macros left", async () => {
      const messages = await build(file, full);
      const text = messages.map((m) => m.content).join("\n=====\n");
      const order = [
        '<system_instructions status="enabled"',
        source.slice(0, 60),
        "</system_instructions>",
        '<character note="Who Mira is: background, looks and personality.">',
        "Mira runs the lighthouse.",
        "Dry humor, kind underneath.",
        "A storm is coming in.",
        "</character>",
        '<user note="Jo, the character the user plays.">',
        "Jo is the new keeper.",
        "</user>",
        "The lighthouse was built in 1890.",
        '<author_note note="The user\'s running notes on the story.">',
        "Keep it quiet and slow.",
        "</author_note>",
        "Hello there.",
      ];
      let at = 0;
      for (const piece of order) {
        const found = text.indexOf(piece, at);
        expect(found, `missing or out of order: ${piece}\n\n${text}`).toBeGreaterThanOrEqual(0);
        at = found;
      }
      expect(text).toContain(source);
      expect(text).not.toMatch(/\{\{|\}\}|#if|\{slot\}/);
      // Risu sends example dialogue as real chat turns (names removed), just before the history.
      const turns = messages.filter((m) => m.role !== "system").map((m) => `${m.role}: ${m.content}`);
      expect(turns).toEqual(["user: Hi", "assistant: Oh. It's you.", "assistant: Hello", "user: Hello there."]);
      expect(messages[0].role).toBe("system");
      expect(messages[messages.length - 1]).toEqual({ role: "user", content: "Hello there." });
      expect(text).not.toContain("[Start a new chat]"); // same as the SillyTavern preset: no separator line
    });

    test("empty parts leave no empty tags behind", async () => {
      const text = (await build(file, { description: "Mira runs the lighthouse." })).map((m) => m.content).join("\n");
      expect(text).toContain("<character note=");
      for (const tag of ["<user ", "<author_note", "<story_so_far", "<memory"]) {
        expect(text, tag).not.toContain(tag);
      }
      expect(text).not.toMatch(/\{\{|\}\}|#if|\{slot\}/);
    });

    test("card text that looks like a condition or a macro does not break the layout", async () => {
      for (const description of ["Likes tea > coffee, and 5 == 5.", "No", "false", "<START> a < b", "uses :: and a lone } in a sentence"]) {
        const text = (await build(file, { description, persona: description })).map((m) => m.content).join("\n");
        expect(text, description).toContain("<character note=");
        expect(text, description).toContain("<user note=");
        expect(text, description).toContain(description);
      }
    });
  });
}
