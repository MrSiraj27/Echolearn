"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";

export interface Me {
  id: string;
  name: string;
  email: string;
  plan_name: string | null;
  is_admin: boolean;
  is_teacher?: boolean;
}

// One request per page load, shared by every component that asks (shell, dashboard).
let cached: Promise<Me | null> | null = null;

const CHANGED = "echolearn:me-changed";

export function clearMe() {
  cached = null;
}

/** Fetch the profile again everywhere. */
export function refreshMe() {
  cached = null;
  window.dispatchEvent(new Event(CHANGED));
}

export function useMe(): Me | null {
  const [me, setMe] = useState<Me | null>(null);
  useEffect(() => {
    let alive = true;
    const load = () => {
      if (!cached) cached = api.get<Me>("/users/me", { auth: true }).catch(() => null);
      cached.then((m) => alive && setMe(m));
    };
    load();
    window.addEventListener(CHANGED, load);
    return () => {
      alive = false;
      window.removeEventListener(CHANGED, load);
    };
  }, []);
  return me;
}

export function firstName(name: string | undefined | null): string {
  return (name || "").trim().split(/\s+/)[0] || "there";
}

export function initial(name: string | undefined | null): string {
  return ((name || "").trim()[0] || "?").toUpperCase();
}
