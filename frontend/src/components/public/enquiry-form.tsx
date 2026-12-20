"use client";

import { useEffect, useState, type FormEvent } from "react";
import { useSearchParams } from "next/navigation";
import { ArrowUpRight, Check } from "lucide-react";
import { ApiError, apiFetch } from "@/lib/api";
import type { EnquiryTag, ForWhom } from "@/lib/types";
import { TrialSlotPicker } from "@/components/public/trial-slot-picker";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { cn } from "@/lib/utils";

interface PublicCourse {
  id: string;
  code: string;
  name: string;
  vehicle_type: "CAR" | "SCOOTER";
  price_paise: number;
  pricing: "PER_COURSE" | "PER_LESSON";
}

function coursePrice(course: PublicCourse): string {
  const rupees = new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(course.price_paise / 100);
  return course.pricing === "PER_LESSON" ? `${rupees} / hour` : rupees;
}

const TAG_OPTIONS: readonly { value: EnquiryTag; label: string }[] = [
  { value: "FIRST_TIMER", label: "I've never driven" },
  { value: "NERVOUS", label: "I'm nervous in traffic" },
  { value: "FEMALE_INSTRUCTOR", label: "I'd like a woman instructor" },
  { value: "EARLY_MORNING", label: "Early mornings work best" },
  { value: "WEEKEND_ONLY", label: "Weekends only" },
  { value: "LICENCE_HOLDER", label: "I already have a licence" },
  { value: "NEEDS_PICKUP", label: "I need pickup from home" },
];

export function PublicEnquiryForm() {
  const searchParams = useSearchParams();
  const src = searchParams.get("src") ?? "";

  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [email, setEmail] = useState("");
  const [courses, setCourses] = useState<PublicCourse[] | null>(null);
  const [coursesError, setCoursesError] = useState(false);
  const [selectedCourse, setSelectedCourse] = useState<string | null>(null);
  const [forWhom, setForWhom] = useState<ForWhom>("SELF");
  const [learnerName, setLearnerName] = useState("");
  const [learnerDob, setLearnerDob] = useState("");
  const [preferredTime, setPreferredTime] = useState("");
  const [pickupAddress, setPickupAddress] = useState("");
  const [query, setQuery] = useState("");
  const [tags, setTags] = useState<EnquiryTag[]>([]);
  const [trialSlot, setTrialSlot] = useState<{
    window_id: string;
    date: string;
  } | null>(null);
  const [consent, setConsent] = useState(false);
  const [website, setWebsite] = useState("");

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const [sentEmail, setSentEmail] = useState("");

  useEffect(() => {
    let cancelled = false;
    apiFetch<PublicCourse[]>("/api/crm/public/courses")
      .then((list) => {
        if (cancelled) return;
        // Same order as the home page: full courses by price, pay-by-the-hour last.
        const ordered = [...list].sort(
          (a, b) =>
            Number(a.pricing === "PER_LESSON") - Number(b.pricing === "PER_LESSON") ||
            a.price_paise - b.price_paise
        );
        setCourses(ordered);
      })
      .catch(() => {
        if (!cancelled) setCoursesError(true);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const courseObj = courses?.find((c) => c.id === selectedCourse) ?? null;
  const trialVehicleType = courseObj?.vehicle_type ?? "CAR";

  function toggleTag(tag: EnquiryTag) {
    setTags((prev) =>
      prev.includes(tag) ? prev.filter((t) => t !== tag) : [...prev, tag]
    );
  }

  async function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError(null);

    if (!consent) {
      setError("Please tick the box so we can contact you.");
      return;
    }

    setSubmitting(true);
    try {
      const payload = {
        name: name.trim(),
        phone: phone.trim(),
        ...(email.trim() ? { email: email.trim() } : {}),
        ...(selectedCourse ? { course_id: selectedCourse } : {}),
        for_whom: forWhom,
        learner_name: forWhom === "CHILD" ? learnerName.trim() : "",
        learner_date_of_birth:
          forWhom === "CHILD" && learnerDob ? learnerDob : null,
        preferred_time: preferredTime.trim(),
        pickup_address: pickupAddress.trim(),
        notes: query.trim(),
        tags,
        consent: true,
        consent_version: "v1",
        website,
        src,
        ...(trialSlot
          ? { window_id: trialSlot.window_id, date: trialSlot.date }
          : {}),
      };
      const res = await apiFetch<{ detail: string }>("/api/crm/public/enquiry", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      setSentEmail(email.trim());
      setSuccessMessage(res.detail);
    } catch (err) {
      if (err instanceof ApiError) {
        if (err.status === 409) {
          setTrialSlot(null);
          setError("Sorry, that time is taken. Please pick another.");
        } else {
          setError(err.message);
        }
      } else {
        setError("We could not send your message. Please try again.");
      }
    } finally {
      setSubmitting(false);
    }
  }

  if (successMessage) {
    return (
      <div className="space-y-4 rounded-3xl border bg-card p-8 text-center">
        <div className="mx-auto flex size-12 items-center justify-center rounded-full bg-accent text-accent-foreground">
          <Check className="size-6" />
        </div>
        <h2 className="text-2xl font-semibold tracking-tight">
          Thanks, we got your message
        </h2>
        <p className="mx-auto max-w-md text-sm text-muted-foreground">
          {successMessage}
        </p>
        {sentEmail && (
          <p className="mx-auto max-w-md text-sm text-muted-foreground">
            We sent a confirmation to {sentEmail}.
          </p>
        )}
        <p className="mx-auto inline-flex rounded-full bg-accent px-4 py-1 text-xs font-semibold text-accent-foreground">
          Your trial lesson is free: nothing to pay.
        </p>
        <p className="mx-auto max-w-md text-sm text-muted-foreground">
          You pay after we set up your course. We will call you first.
        </p>
        <button
          type="button"
          onClick={() => {
            setSuccessMessage(null);
            setTrialSlot(null);
            setQuery("");
          }}
          className="inline-flex items-center rounded-full border border-border px-5 py-2 text-sm font-medium hover:bg-muted"
        >
          Send another message
        </button>
      </div>
    );
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="space-y-6 rounded-3xl border bg-card p-6 sm:p-8"
    >
      {/* Honeypot field: hidden from real people */}
      <div className="sr-only" aria-hidden="true">
        <label htmlFor="pub-website">Website</label>
        <input
          id="pub-website"
          name="website"
          type="text"
          tabIndex={-1}
          autoComplete="off"
          value={website}
          onChange={(e) => setWebsite(e.target.value)}
        />
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <div className="space-y-1.5">
          <Label htmlFor="pub-name">Your name</Label>
          <Input
            id="pub-name"
            required
            placeholder="e.g. Aarav Deshmukh"
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="h-11 rounded-xl"
          />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="pub-phone">Mobile number</Label>
          <Input
            id="pub-phone"
            required
            inputMode="tel"
            placeholder="98765 43210"
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
            className="h-11 rounded-xl"
          />
        </div>
        <div className="space-y-1.5 sm:col-span-2">
          <Label htmlFor="pub-email">Email (we will send your confirmation)</Label>
          <Input
            id="pub-email"
            type="email"
            autoComplete="email"
            placeholder="you@example.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="h-11 rounded-xl"
          />
        </div>
      </div>

      <div className="space-y-2">
        <Label>Which course? (you can change it later)</Label>
        {courses === null && !coursesError && (
          <p className="text-sm text-muted-foreground">Loading courses...</p>
        )}
        {coursesError && (
          <p className="text-sm text-muted-foreground">
            We couldn&apos;t load the course list. You can still send your
            enquiry and our team will help you choose.
          </p>
        )}
        <div className="grid gap-2.5 sm:grid-cols-2">
          {(courses ?? []).map((course) => {
            const active = selectedCourse === course.id;
            return (
              <button
                key={course.id}
                type="button"
                onClick={() => {
                  setSelectedCourse(course.id);
                  setTrialSlot(null);
                }}
                className={cn(
                  "flex flex-col items-start gap-0.5 rounded-2xl border p-3.5 text-left transition-colors",
                  active
                    ? "border-primary bg-primary text-primary-foreground"
                    : "border-border bg-background hover:border-foreground/30"
                )}
              >
                <span className="flex w-full items-center justify-between text-sm font-semibold">
                  <span>{course.name}</span>
                  <span className={active ? "text-accent" : "text-brand-olive"}>
                    {coursePrice(course)}
                  </span>
                </span>
                <span
                  className={cn(
                    "text-xs",
                    active ? "text-primary-foreground/75" : "text-muted-foreground"
                  )}
                >
                  {course.vehicle_type === "SCOOTER" ? "Scooter" : "Car"}
                </span>
              </button>
            );
          })}
        </div>
      </div>

      <div className="space-y-1.5">
        <Label htmlFor="pub-query">Your question or query (optional)</Label>
        <textarea
          id="pub-query"
          rows={3}
          maxLength={2000}
          placeholder="Ask about timings, fees, pickup, licence rules, or anything else..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          className="w-full rounded-xl border border-input bg-background px-3 py-2.5 text-sm outline-none transition-colors placeholder:text-muted-foreground focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50"
        />
      </div>

      <div className="space-y-2 rounded-2xl border bg-background p-4">
        <div>
          <p className="text-sm font-semibold">
            Pick a time for your free trial (optional)
          </p>
          <p className="text-xs text-muted-foreground">
            No payment. We call you to confirm.
          </p>
        </div>
        <TrialSlotPicker
          vehicleType={trialVehicleType}
          selected={trialSlot}
          onSelect={setTrialSlot}
        />
      </div>

      <details className="group rounded-2xl border bg-background p-4">
        <summary className="cursor-pointer list-none text-sm font-semibold">
          <span className="group-open:hidden">+ Add more details (optional)</span>
          <span className="hidden group-open:inline">− Hide extra details</span>
        </summary>
        <div className="mt-4 space-y-6">
        <div className="space-y-2">
          <Label>Who is learning?</Label>
          <div className="flex gap-2">
            {(["SELF", "CHILD"] as const).map((option) => (
              <button
                key={option}
                type="button"
                onClick={() => setForWhom(option)}
                className={cn(
                  "rounded-full border px-4 py-2 text-sm font-medium transition-colors",
                  forWhom === option
                    ? "border-primary bg-primary text-primary-foreground"
                    : "border-border bg-background hover:bg-muted"
                )}
              >
                {option === "SELF" ? "For myself" : "For my child"}
              </button>
            ))}
          </div>
        </div>

        {forWhom === "CHILD" && (
          <div className="grid gap-4 rounded-2xl bg-muted/50 p-4 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label htmlFor="pub-child-name">Learner&apos;s name</Label>
              <Input
                id="pub-child-name"
                placeholder="e.g. Diya Deshmukh"
                value={learnerName}
                onChange={(e) => setLearnerName(e.target.value)}
                className="h-11 rounded-xl bg-card"
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="pub-child-dob">Date of birth</Label>
              <Input
                id="pub-child-dob"
                type="date"
                value={learnerDob}
                onChange={(e) => setLearnerDob(e.target.value)}
                className="h-11 rounded-xl bg-card"
              />
            </div>
          </div>
        )}

        <div className="grid gap-4 sm:grid-cols-2">
          <div className="space-y-1.5">
            <Label htmlFor="pub-time">Preferred time</Label>
            <Input
              id="pub-time"
              placeholder="e.g. Morning 7–9 AM"
              value={preferredTime}
              onChange={(e) => setPreferredTime(e.target.value)}
              className="h-11 rounded-xl"
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="pub-pickup">Your area or a nearby landmark</Label>
            <Input
              id="pub-pickup"
              placeholder="e.g. Baner, near Balewadi High St"
              value={pickupAddress}
              onChange={(e) => setPickupAddress(e.target.value)}
              className="h-11 rounded-xl"
            />
          </div>
        </div>

        <div className="space-y-2">
          <Label>Anything we should know? (optional)</Label>
          <div className="flex flex-wrap gap-2">
            {TAG_OPTIONS.map((tag) => {
              const active = tags.includes(tag.value);
              return (
                <button
                  key={tag.value}
                  type="button"
                  onClick={() => toggleTag(tag.value)}
                  className={cn(
                    "rounded-full border px-3.5 py-1.5 text-xs font-medium transition-colors",
                    active
                      ? "border-brand-olive bg-accent text-accent-foreground"
                      : "border-border bg-background text-muted-foreground hover:text-foreground"
                  )}
                >
                  {tag.label}
                </button>
              );
            })}
          </div>
        </div>
        </div>
      </details>

      <label className="flex items-start gap-2.5 text-sm text-muted-foreground">
        <input
          type="checkbox"
          checked={consent}
          onChange={(e) => setConsent(e.target.checked)}
          className="mt-0.5 size-4 rounded border-input accent-primary"
        />
        <span>
          I agree to FirstGear contacting me by phone or email about driving
          lessons and trial availability.
        </span>
      </label>

      {error && (
        <p
          role="alert"
          className="rounded-2xl border border-destructive/30 bg-destructive/10 px-4 py-3 text-sm text-destructive"
        >
          {error}
        </p>
      )}

      <button
        type="submit"
        disabled={submitting}
        className="inline-flex w-full items-center justify-center gap-3 rounded-full bg-primary py-3.5 pl-6 pr-3 text-sm font-semibold text-primary-foreground transition-colors hover:bg-primary/90 disabled:opacity-60 sm:w-auto"
      >
        <span>
          {submitting
            ? "Sending..."
            : trialSlot
              ? "Book my free trial"
              : "Send message"}
        </span>
        <span className="inline-flex size-7 items-center justify-center rounded-full bg-white text-primary">
          <ArrowUpRight className="size-4" />
        </span>
      </button>
    </form>
  );
}
