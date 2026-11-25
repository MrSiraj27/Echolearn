import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";
import type { Options } from "react-markdown";

// Shared plugins for every ReactMarkdown in the app: tables/lists (GFM) plus LaTeX math via KaTeX.
export const remarkPlugins: Options["remarkPlugins"] = [remarkGfm, remarkMath];
export const rehypePlugins: Options["rehypePlugins"] = [[rehypeKatex, { throwOnError: false, strict: false }]];

// The model often writes LaTeX with \[ ... \] and \( ... \). Markdown treats "\[" as an escaped
// bracket, so the backslash disappears and the raw formula shows as "[ D(\boldsymbol...) ]".
// remark-math only understands $...$ and $$...$$, so rewrite the other delimiters first.
// Fenced and inline code is left untouched.
export function normalizeMath(text: string): string {
  if (!text || !text.includes("\\")) return text;
  return text
    .split(/(```[\s\S]*?(?:```|$)|`[^`\n]*`)/g)
    .map((part, i) => {
      if (i % 2 === 1) return part; // code
      return part
        .replace(/\\\[([\s\S]+?)\\\]/g, (_, m: string) => `\n$$\n${m.trim()}\n$$\n`)
        .replace(/\\\(([\s\S]+?)\\\)/g, (_, m: string) => `$$${m.trim()}$$`);
    })
    .join("");
}
