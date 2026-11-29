"use client";

import { Suspense, useState, FormEvent } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";
import AuthLayout from "@/components/AuthLayout";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { api, ApiError } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { Field, MotionForm, SubmitButton } from "@/components/motion-form";
import { clearMe } from "@/lib/me";

export default function LoginPage() {
  // useSearchParams needs a Suspense boundary for the page to be prerendered.
  return (
    <Suspense>
      <LoginForm />
    </Suspense>
  );
}

function LoginForm() {
  const router = useRouter();
  const asTeacher = useSearchParams().get("role") === "teacher";
  const { login } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [needsVerification, setNeedsVerification] = useState(false);
  const [loading, setLoading] = useState(false);
  const [resendLoading, setResendLoading] = useState(false);
  const [resendMessage, setResendMessage] = useState<string | null>(null);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setNeedsVerification(false);
    setResendMessage(null);
    setLoading(true);
    try {
      // The server refuses a teacher account on the student login and the other way round.
      const data = await api.post<{ access_token: string }>("/auth/login", {
        email,
        password,
        role: asTeacher ? "teacher" : "student",
      });
      login(data.access_token);
      clearMe();
      router.push(asTeacher ? "/lectures" : "/dashboard");
    } catch (err) {
      if (err instanceof ApiError && err.status === 403) {
        setNeedsVerification(true);
        setError(err.detail);
      } else {
        setError(err instanceof ApiError ? err.detail : "Something went wrong. Please try again.");
      }
    } finally {
      setLoading(false);
    }
  }

  async function handleResend() {
    setResendLoading(true);
    setResendMessage(null);
    try {
      await api.post("/auth/resend-verification", { email });
      setResendMessage("If that account exists and isn't verified, we've sent a new link.");
    } finally {
      setResendLoading(false);
    }
  }

  return (
    <AuthLayout
      title={asTeacher ? "Teacher login" : "Welcome back"}
      subtitle={asTeacher ? "Log in to prepare and teach your lectures." : "Log in to continue chatting with your documents."}
    >
      <div className="grid grid-cols-2 gap-1 rounded-xl bg-neutral-100 p-1 mb-5" role="tablist" aria-label="Account type">
        {[
          ["Student", "/login", !asTeacher],
          ["Teacher", "/login?role=teacher", asTeacher],
        ].map(([label, href, active]) => (
          <Link
            key={label as string}
            href={href as string}
            role="tab"
            aria-selected={active as boolean}
            onClick={() => setError(null)}
            className={`rounded-lg py-2 text-center text-sm font-medium transition-colors ${
              active ? "bg-white text-neutral-900 shadow-sm" : "text-neutral-500 hover:text-neutral-800"
            }`}
          >
            {label as string} login
          </Link>
        ))}
      </div>
      <MotionForm onSubmit={handleSubmit} className="space-y-4">
        <Field>
          <Label htmlFor="email">Email</Label>
          <Input id="email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
        </Field>
        <Field>
          <div className="flex items-center justify-between">
            <Label htmlFor="password">Password</Label>
            <Link href="/forgot-password" className="text-xs font-medium underline underline-offset-4 text-neutral-900">
              Forgot password?
            </Link>
          </div>
          <Input
            id="password"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </Field>
        <AnimatePresence mode="wait">
          {error && (
            <motion.div
              key={error}
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: "auto" }}
              exit={{ opacity: 0, height: 0 }}
              className="text-sm text-red-600 space-y-2"
            >
              <p>{error}</p>
              {needsVerification && (
                <Button type="button" variant="outline" size="sm" onClick={handleResend} disabled={resendLoading}>
                  {resendLoading ? "Sending..." : "Resend verification email"}
                </Button>
              )}
              {resendMessage && <p className="text-neutral-500">{resendMessage}</p>}
            </motion.div>
          )}
        </AnimatePresence>
        <SubmitButton loading={loading} loadingText="Logging in...">
          Log in
        </SubmitButton>
      </MotionForm>
      <p className="text-sm text-neutral-500 mt-6 text-center">
        Don&apos;t have an account?{" "}
        <Link href={asTeacher ? "/signup?role=teacher" : "/signup"} className="font-medium underline underline-offset-4 text-neutral-900">
          Sign up
        </Link>
      </p>

    </AuthLayout>
  );
}
