"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowUpRight, Check } from "lucide-react";
import { ApiError, apiFetch } from "@/lib/api";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

interface PublicCourse {
  id: string;
  name: string;
}

/** Short enquiry form for the landing page. The full form lives at /enquire. */
export function QuickEnquiry() {
  const [courses, setCourses] = useState<PublicCourse[]>([]);
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [course, setCourse] = useState("");
  const [consent, setConsent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<PublicCourse[]>("/api/crm/public/courses")
      .then(setCourses)
      .catch(() => setCourses([]));
  }, []);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (!name.trim() || !phone.trim()) {
      setError("Please enter your name and mobile number.");
      return;
    }
    if (!consent) {
      setError("Please tick the consent box so we can contact you.");
      return;
    }
    setBusy(true);
    try {
      await apiFetch("/api/auth/csrf");
      const res = await apiFetch<{ detail: string }>("/api/crm/public/enquiry", {
        method: "POST",
        body: JSON.stringify({
          name: name.trim(),
          phone: phone.trim(),
          ...(course ? { course_id: course } : {}),
          for_whom: "SELF",
          learner_name: "",
          learner_date_of_birth: null,
          preferred_time: "",
          pickup_address: "",
          tags: [],
          consent: true,
          consent_version: "v1",
          website: "",
          src: "landing",
        }),
      });
      setDone(res.detail);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  if (done) {
    return (
      <div className="space-y-3 rounded-3xl border bg-card p-8 text-center">
        <div className="mx-auto flex size-12 items-center justify-center rounded-full bg-accent text-accent-foreground">
          <Check className="size-6" />
        </div>
        <h3 className="text-xl font-semibold">Thank you. We have your enquiry.</h3>
        <p className="text-sm text-muted-foreground">{done}</p>
        <p className="mx-auto inline-flex rounded-full bg-accent px-4 py-1 text-xs font-semibold text-accent-foreground">
          Your trial lesson is free: nothing to pay.
        </p>
      </div>
    );
  }

  return (
    <form onSubmit={submit} className="space-y-4 rounded-3xl border bg-card p-6 sm:p-8">
      <div className="grid gap-4 sm:grid-cols-2">
        <div className="space-y-1.5">
          <Label htmlFor="qe-name">Your name</Label>
          <Input id="qe-name" value={name} onChange={(e) => setName(e.target.value)} autoComplete="name" />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="qe-phone">Mobile number</Label>
          <Input
            id="qe-phone"
            inputMode="tel"
            placeholder="98765 43210"
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
            autoComplete="tel"
          />
        </div>
      </div>
      <div className="space-y-1.5">
        <Label htmlFor="qe-course">Course</Label>
        <select
          id="qe-course"
          value={course}
          onChange={(e) => setCourse(e.target.value)}
          className="h-10 w-full rounded-full border border-input bg-background px-4 text-sm"
        >
          <option value="">Not sure yet</option>
          {courses.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </select>
      </div>
      <label className="flex items-start gap-2 text-xs text-muted-foreground">
        <input
          type="checkbox"
          checked={consent}
          onChange={(e) => setConsent(e.target.checked)}
          className="mt-0.5"
        />
        <span>I agree that FirstGear may contact me about this enquiry.</span>
      </label>
      {error && <p className="text-sm text-destructive">{error}</p>}
      <div className="flex flex-wrap items-center gap-3">
        <button
          type="submit"
          disabled={busy}
          className="inline-flex items-center gap-3 rounded-full bg-primary py-3 pl-6 pr-3 text-sm font-semibold text-primary-foreground transition-colors hover:bg-primary/90 disabled:opacity-60"
        >
          <span>{busy ? "Sending..." : "Send enquiry"}</span>
          <span className="inline-flex size-7 items-center justify-center rounded-full bg-white text-primary">
            <ArrowUpRight className="size-4" />
          </span>
        </button>
        <Link href="/enquire" className="text-sm text-muted-foreground underline">
          Want a trial slot? Use the full form
        </Link>
      </div>
    </form>
  );
}
