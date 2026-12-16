import { describe, expect, it } from "vitest";

// Guard: English is the only UI language. Code comments are ignored; string
// literals and JSX text in application source must not contain Romanian.
const sources = import.meta.glob(["/src/**/*.{ts,tsx}", "!/src/test/**"], {
  query: "?raw",
  import: "default",
  eager: true,
}) as Record<string, string>;

const ROMANIAN_DIACRITICS = /[ăâîșțşţĂÂÎȘȚŞŢ]/;
// Romanian UI words that previously appeared without diacritics.
const ROMANIAN_WORDS = /\b(S-a atins|abonament\w*|plat[aă]|Adaug[aă]|Istoric|Introdu|Completeaz[aă]|investit)\b/i;

function stripComments(source: string): string {
  return source
    .replace(/\/\*[\s\S]*?\*\//g, (comment) => comment.replace(/[^\n]/g, ""))
    .replace(/(^|[^:"'`\\])\/\/.*$/gm, "$1");
}

describe("English-only UI text", () => {
  it("finds application source files to check", () => {
    expect(Object.keys(sources).length).toBeGreaterThan(10);
  });

  it("contains no Romanian text outside code comments", () => {
    const offenders: string[] = [];
    for (const [file, source] of Object.entries(sources)) {
      stripComments(source)
        .split("\n")
        .forEach((line, index) => {
          if (ROMANIAN_DIACRITICS.test(line) || ROMANIAN_WORDS.test(line)) {
            offenders.push(`${file}:${index + 1}: ${line.trim()}`);
          }
        });
    }
    expect(offenders).toEqual([]);
  });
});
