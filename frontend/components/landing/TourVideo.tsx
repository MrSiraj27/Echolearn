"use client";

import { useEffect, useRef } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { X } from "lucide-react";

// The 52-second product tour (upload, ask with citations, Urdu, reader, tutor, quiz, flashcards,
// study plan, papers and sheets, analytics). Served from /public so it plays without the backend.
export const TOUR_SRC = "/videos/echolearn-tour.mp4";
export const TOUR_POSTER = "/videos/echolearn-tour-poster.jpg";
const TOUR_LABEL = "EchoLearn tour: every feature in 52 seconds";

// Inline player shown on the landing page.
export function TourPlayer({ className = "" }: { className?: string }) {
  return (
    <div
      className={`overflow-hidden rounded-[28px] border border-neutral-200 bg-neutral-950 shadow-[0_30px_80px_-30px_rgba(24,23,21,0.45)] dark:border-neutral-800 ${className}`}
    >
      <video
        className="block aspect-video h-auto w-full"
        src={TOUR_SRC}
        poster={TOUR_POSTER}
        controls
        playsInline
        preload="none"
        aria-label={TOUR_LABEL}
      />
    </div>
  );
}

// Full-screen dialog that plays the tour, opened from the hero's "See How It Works" button.
export function TourModal({ open, onClose }: { open: boolean; onClose: () => void }) {
  const closeRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!open) return;
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    closeRef.current?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => {
      document.body.style.overflow = prev;
      window.removeEventListener("keydown", onKey);
    };
  }, [open, onClose]);

  return (
    <AnimatePresence>
      {open && (
        <motion.div
          className="fixed inset-0 z-[100] flex items-center justify-center bg-neutral-950/80 p-4 backdrop-blur-sm sm:p-8"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          onClick={onClose}
          role="dialog"
          aria-modal="true"
          aria-label={TOUR_LABEL}
        >
          <motion.div
            className="relative w-full max-w-5xl"
            initial={{ opacity: 0, y: 24, scale: 0.96 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 16, scale: 0.97 }}
            transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1] }}
            onClick={(e) => e.stopPropagation()}
          >
            <button
              ref={closeRef}
              type="button"
              onClick={onClose}
              aria-label="Close video"
              className="absolute -top-12 right-0 grid h-10 w-10 place-items-center rounded-full bg-neutral-50 text-neutral-950 transition hover:bg-white focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-coral"
            >
              <X className="h-5 w-5" />
            </button>
            <div className="overflow-hidden rounded-2xl bg-black shadow-2xl">
              <video className="block aspect-video h-auto w-full" src={TOUR_SRC} poster={TOUR_POSTER} controls autoPlay playsInline />
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
