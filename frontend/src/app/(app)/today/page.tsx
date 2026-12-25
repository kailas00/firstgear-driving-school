import { redirect } from "next/navigation";

/** Old address. The instructor's day is the home page now. */
export default function TodayPage() {
  redirect("/dashboard");
}
