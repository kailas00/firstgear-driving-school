"use client";

import { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { Check } from "lucide-react";
import { toast } from "sonner";
import { ApiError, apiFetch } from "@/lib/api";
import { useMe } from "@/lib/auth";
import { useT } from "@/lib/i18n";
import { Button } from "@/components/ui/button";

interface PublicCourse {
  id: string;
  name: string;
  vehicle_type: "CAR" | "SCOOTER";
  price_paise: number;
  pricing: "PER_COURSE" | "PER_LESSON";
}

function price(c: PublicCourse) {
  const rupees = new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(c.price_paise / 100);
  return c.pricing === "PER_LESSON" ? `${rupees} / hour` : rupees;
}

/**
 * A learner who signed up alone has no course yet, so there is nothing to book.
 * They pick a course here; the request lands in the staff Inbox with their name and
 * number, and staff add the course (and the first free trial) for them.
 */
export function ChooseCourseCard({ requested = "" }: { requested?: string }) {
  const t = useT();
  const { data: me } = useMe();
  const [sentFor, setSentFor] = useState<string | null>(requested || null);
  const courses = useQuery<PublicCourse[]>({
    queryKey: ["public-courses"],
    queryFn: () => apiFetch<PublicCourse[]>("/api/crm/public/courses"),
    // Full courses first by price; pay-by-the-hour last, as on the home page.
    select: (list) =>
      [...list].sort(
        (a, b) =>
          Number(a.pricing === "PER_LESSON") - Number(b.pricing === "PER_LESSON") ||
          a.price_paise - b.price_paise
      ),
  });
  const ask = useMutation({
    mutationFn: (course: PublicCourse) =>
      apiFetch("/api/crm/public/enquiry", {
        method: "POST",
        body: JSON.stringify({
          name: [me?.first_name, me?.last_name].filter(Boolean).join(" ") || me?.username,
          phone: me?.phone ?? "",
          course_id: course.id,
          consent: true,
          consent_version: "v1",
          website: "",
          src: "app",
        }),
      }),
    onSuccess: (_d, course) => setSentFor(course.name),
    onError: (err: ApiError) => toast.error(err.message),
  });

  if (sentFor) {
    return (
      <div className="rounded-2xl bg-accent/40 p-4 text-sm">
        <p className="flex items-center gap-2 font-medium">
          <Check className="size-4" /> {t("Request sent for")} {sentFor}
        </p>
        <p className="mt-1 text-muted-foreground">
          {t(
            "The school will call you to start the course and fix your free trial. Once your course is added, you can book times here."
          )}
        </p>
        <div className="mt-3 rounded-xl bg-background/70 p-3">
          <p className="font-medium">{t("What happens next")}</p>
          <p className="mt-1 text-muted-foreground">
            {t("The school calls you. Then your bill appears under Fees. You pay online, or at the school desk.")}
          </p>
          <Link
            href="/billing"
            className="mt-3 inline-flex items-center rounded-full bg-primary px-4 py-1.5 text-sm font-semibold text-primary-foreground hover:bg-primary/90"
          >
            {t("How paying works")}
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <p className="text-sm text-muted-foreground">
        {t("You haven't joined a course yet. Pick one and the school will call you to start. Your first lesson is a free trial.")}
      </p>
      <p className="text-xs text-muted-foreground">
        {t("You pay after the school sets up your course. Your bill appears under Fees.")}
      </p>
      <div className="grid gap-2 sm:grid-cols-2">
        {(courses.data ?? []).map((c) => (
          <div key={c.id} className="flex flex-col justify-between gap-2 rounded-2xl border p-3">
            <div>
              <p className="text-sm font-semibold">{c.name}</p>
              <p className="text-xs text-muted-foreground">
                {c.vehicle_type === "SCOOTER" ? t("Scooter") : t("Car")} · {price(c)}
              </p>
            </div>
            <Button
              size="sm"
              className="rounded-full"
              disabled={ask.isPending || !me?.phone}
              onClick={() => ask.mutate(c)}
            >
              {t("I want this course")}
            </Button>
          </div>
        ))}
      </div>
    </div>
  );
}
