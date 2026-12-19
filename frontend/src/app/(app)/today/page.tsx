"use client";

import { RequireRole } from "@/lib/auth";
import { InstructorHome } from "@/components/instructor-home";

export default function TodayPage() {
  return (
    <RequireRole roles={["INSTRUCTOR"]}>
      <InstructorHome mode="today" />
    </RequireRole>
  );
}
