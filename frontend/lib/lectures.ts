import { authFetch } from "./api";

export type LectureStatus = "drafting" | "outline_ready" | "building" | "ready" | "failed";
export type LectureLanguage = "en" | "ur" | "roman_ur";
export type SlideKind =
  | "title"
  | "objectives"
  | "hook"
  | "concept"
  | "example"
  | "diagram"
  | "check"
  | "mistakes"
  | "summary"
  | "homework";

export interface SlideSource {
  id: string;
  filename: string;
  ref: string;
  doc_id: string;
  page: number | null;
  time: number | null;
}

export interface DiagramItem {
  label: string;
  detail: string;
}

export interface DiagramSide {
  label: string;
  points: string[];
}

export type Diagram =
  | { type: "flow" | "cycle" | "timeline"; items: DiagramItem[] }
  | { type: "compare"; left: DiagramSide; right: DiagramSide }
  | { type: "venn"; left: DiagramSide; right: DiagramSide; both: string[] }
  | { type: "tree"; root: string; children: { label: string; children: { label: string }[] }[] }
  | { type: "mindmap"; center: string; branches: DiagramItem[] }
  | { type: "cause_effect"; causes: DiagramItem[]; effect: DiagramItem }
  | { type: "ipo"; inputs: string[]; process: string; outputs: string[] }
  | { type: "table"; columns: string[]; rows: string[][] }
  | { type: "chart"; chart: "bar" | "line"; title: string; labels: string[]; values: number[]; unit: string };

export const DIAGRAM_NAMES: Record<Diagram["type"], string> = {
  flow: "Process",
  cycle: "Cycle",
  timeline: "Timeline",
  compare: "Comparison",
  venn: "Venn diagram",
  tree: "Tree",
  mindmap: "Mind map",
  cause_effect: "Cause and effect",
  ipo: "Input → process → output",
  table: "Table",
  chart: "Chart",
};

/** How many clicks build this slide up in presenter mode (0 = shown at once). Matches the PowerPoint. */
export function revealSteps(slide: Slide): number {
  if (slide.kind === "check") return slide.check ? 1 : 0;
  if (slide.kind === "diagram" && slide.diagram) {
    const d = slide.diagram;
    switch (d.type) {
      case "flow":
      case "timeline":
        return d.items.length;
      case "cycle":
        return d.items.length + 1;
      case "compare":
        return 2;
      case "venn":
      case "ipo":
        return 3;
      case "tree":
        return 1 + d.children.length;
      case "mindmap":
        return 1 + d.branches.length;
      case "cause_effect":
        return d.causes.length + 1;
      case "chart":
        return 1;
      default:
        return 0;
    }
  }
  if (slide.kind === "title" || slide.kind === "hook") return 0;
  return slide.bullets.length + (slide.example ? 1 : 0);
}

export interface QuickCheck {
  question: string;
  options: string[];
  answer_index: number;
  explanation: string;
  slide?: string;
}

export interface Slide {
  id: string;
  kind: SlideKind;
  title: string;
  subtitle?: string;
  bullets: string[];
  example?: string;
  diagram?: Diagram;
  check?: QuickCheck;
  notes: { say: string; minutes: number; questions: { q: string; a: string }[] };
  source_ids: string[];
  sources?: SlideSource[];
  section?: string;
  check_result?: { status: "ok" | "review" | "skip"; reason?: string; dismissed?: boolean };
}

export interface LessonPlanRow {
  start: string;
  end: string;
  minutes: number;
  activity: string;
  slides: number[];
  students: string;
}

export interface LectureContent {
  title: string;
  objectives: string[];
  slides: Slide[];
  quiz: QuickCheck[];
  homework: { task: string; marks: number; guide: string }[];
  takeaways: string[];
  terms: { term: string; meaning: string }[];
  lesson_plan: LessonPlanRow[];
  handout: {
    title: string;
    objectives: string[];
    sections: { title: string; points: string[] }[];
    terms: { term: string; meaning: string }[];
    takeaways: string[];
  };
  warnings: string[];
  review_count: number;
}

export interface OutlineSection {
  id: string;
  title: string;
  points: string[];
  minutes: number;
  source_ids?: string[];
  sources?: { filename: string; ref: string }[];
}

export interface LectureOutline {
  title: string;
  objectives: string[];
  hook: string;
  sections: OutlineSection[];
  material_count: number;
}

export interface LectureDetail {
  id: string;
  title: string;
  subject: string | null;
  level: string;
  level_label: string;
  duration_minutes: number;
  language: LectureLanguage;
  topics: string[];
  document_ids: string[];
  status: LectureStatus;
  progress: number;
  progress_label: string | null;
  error_message: string | null;
  outline: LectureOutline | null;
  content: LectureContent | null;
  created_at: string;
  updated_at: string;
}

export interface LectureListItem {
  id: string;
  title: string;
  subject: string | null;
  level_label: string;
  duration_minutes: number;
  language: LectureLanguage;
  status: LectureStatus;
  slide_count: number;
  updated_at: string;
}

export const LEVELS: { value: string; label: string }[] = [
  { value: "primary", label: "Primary (ages 6–10)" },
  { value: "middle", label: "Middle school (11–13)" },
  { value: "secondary", label: "Secondary (Matric / O level)" },
  { value: "intermediate", label: "Intermediate (FSc / A level)" },
  { value: "university", label: "University" },
  { value: "professional", label: "Professional training" },
];

export const DURATIONS = [30, 45, 60, 90];

export const LANGUAGES: { value: LectureLanguage; label: string }[] = [
  { value: "en", label: "English" },
  { value: "ur", label: "اردو" },
  { value: "roman_ur", label: "Roman Urdu" },
];

export const KIND_LABELS: Record<SlideKind, string> = {
  title: "Title",
  objectives: "Objectives",
  hook: "Opening question",
  concept: "Concept",
  example: "Example",
  diagram: "Diagram",
  check: "Quick check",
  mistakes: "Common mistakes",
  summary: "Summary",
  homework: "Homework",
};

export const STATUS_LABELS: Record<LectureStatus, string> = {
  drafting: "Planning…",
  outline_ready: "Outline to approve",
  building: "Writing slides…",
  ready: "Ready",
  failed: "Failed",
};

const URDU_LETTERS = ["الف", "ب", "ج", "د", "ہ"];

/** "A." for option 0, or "الف۔" on Urdu slides (Latin letters get reordered in right-to-left text). */
export function optionLetter(i: number, language: LectureLanguage): string {
  return language === "ur" ? `${URDU_LETTERS[i]}۔` : `${"ABCDE"[i]}.`;
}

export function needsReview(slide: Slide): boolean {
  return slide.check_result?.status === "review" && !slide.check_result.dismissed;
}

export function sourceLabel(s: { filename: string; ref: string }): string {
  return [s.filename, s.ref].filter(Boolean).join(" · ");
}

/** "notes.pdf · p.3; notes.pdf · p.7", each place once. */
export function sourceList(sources: { filename: string; ref: string }[]): string {
  return [...new Set(sources.map(sourceLabel))].join("; ");
}

/** Download a lecture export. It needs the login token, so fetch it and hand the bytes to the browser. */
export async function downloadLecture(
  lectureId: string,
  kind: "pptx" | "teacher-pack" | "handout",
  title: string,
  animate = true
): Promise<void> {
  const res = await authFetch(`/lectures/${lectureId}/export/${kind}${kind === "pptx" && !animate ? "?animate=false" : ""}`);
  if (!res.ok) {
    const detail = await res
      .json()
      .then((d) => d.detail)
      .catch(() => null);
    throw new Error(detail || "Couldn't download the file.");
  }
  // The server's file name header isn't readable across origins, so name the file here.
  const stem = title.replace(/[^A-Za-z0-9._-]+/g, "_").replace(/^_+|_+$/g, "").slice(0, 60) || "lecture";
  const name = kind === "pptx" ? `${stem}.pptx` : `${stem}_${kind === "handout" ? "student_handout" : "teacher_pack"}.docx`;
  const url = URL.createObjectURL(await res.blob());
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
}
