"use client";

import ReactMarkdown, { Components } from "react-markdown";
import { normalizeMath, rehypePlugins, remarkPlugins } from "@/lib/markdown";

// Paragraphs become plain inline text, for short fields such as a key point or a term's meaning.
const inlineComponents: Components = { p: ({ children }) => <>{children}</> };

// AI text with Markdown (bold, lists) and LaTeX math rendered properly instead of raw ** and \(...\).
export default function Markdown({ text, inline = false }: { text: string; inline?: boolean }) {
  return (
    <ReactMarkdown
      remarkPlugins={remarkPlugins}
      rehypePlugins={rehypePlugins}
      components={inline ? inlineComponents : undefined}
    >
      {normalizeMath(text)}
    </ReactMarkdown>
  );
}
