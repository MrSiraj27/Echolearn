"use client";

import { GraduationCap, Presentation } from "lucide-react";

export type Role = "student" | "teacher";

const OPTIONS: { value: Role; title: string; text: string; icon: typeof GraduationCap }[] = [
  { value: "student", title: "I'm a student", text: "Study, quizzes, tutor and revision", icon: GraduationCap },
  { value: "teacher", title: "I'm a teacher", text: "Turn notes into ready-to-teach lectures", icon: Presentation },
];

/** Student or teacher, chosen once at sign-up. The two are separate accounts with separate tools. */
export default function RolePicker({ value, onChange }: { value: Role; onChange: (role: Role) => void }) {
  return (
    <fieldset>
      <legend className="text-sm font-medium text-neutral-900 mb-2">I&apos;m signing up as</legend>
      <div className="grid grid-cols-2 gap-2" role="radiogroup">
        {OPTIONS.map(({ value: v, title, text, icon: Icon }) => {
          const on = value === v;
          return (
            <button
              key={v}
              type="button"
              role="radio"
              aria-checked={on}
              onClick={() => onChange(v)}
              className={`rounded-xl border px-3 py-3 text-left transition-colors ${
                on ? "border-neutral-900 bg-neutral-900 text-white" : "border-neutral-200 bg-white text-neutral-900 hover:border-neutral-400"
              }`}
            >
              <Icon className="h-5 w-5 mb-1.5" strokeWidth={1.8} />
              <span className="block text-sm font-semibold">{title}</span>
              <span className={`block text-xs mt-0.5 ${on ? "text-neutral-300" : "text-neutral-500"}`}>{text}</span>
            </button>
          );
        })}
      </div>
      <p className="text-xs text-neutral-500 mt-2">
        Student and teacher accounts are separate and can&apos;t be switched later. Use a different email for each.
      </p>
    </fieldset>
  );
}
