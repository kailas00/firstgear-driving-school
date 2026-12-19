import type { Role } from "@/lib/types";
import type { GuideStep } from "./first-visit-guide";

const nav = (href: string) => `[data-nav-href="${href}"]`;

export const PUBLIC_STEPS: GuideStep[] = [
  {
    target: '[data-guide="book-trial"]',
    title: "Start here",
    text: "Book one free lesson. No payment. We call you to fix the time.",
  },
  {
    target: '[data-guide="courses"]',
    title: "Courses and prices",
    text: "Every course and what it costs, all in one list.",
  },
  {
    target: '[data-guide="login"]',
    title: "Already learning with us?",
    text: "Log in here to see your lessons, fees and test dates.",
  },
];

export const ROLE_STEPS: Record<Role, GuideStep[]> = {
  OWNER: [
    { target: nav("/dashboard"), title: "Your home", text: "Money in, new enquiries and pass rate, at a glance." },
    { target: nav("/crm"), title: "Enquiries", text: "People who asked about lessons. Call them back from here." },
    { target: nav("/schedule"), title: "Lessons", text: "Every booked lesson. Book a new one on the right." },
    { target: nav("/billing"), title: "Fees", text: "Who has paid and who still owes money." },
    { target: nav("/reports"), title: "Reports", text: "Monthly money, car costs and staff pay." },
  ],
  STAFF: [
    { target: nav("/crm"), title: "Enquiries", text: "New people who asked about lessons. Reply to the oldest first." },
    { target: nav("/schedule"), title: "Lessons", text: "Book, move or cancel lessons for any learner." },
    { target: nav("/learners"), title: "Learners", text: "Find a learner by name or phone number." },
    { target: nav("/billing"), title: "Fees", text: "Send a payment link or record a payment." },
  ],
  INSTRUCTOR: [
    { target: nav("/today"), title: "Today", text: "Your lessons for today. Start the pickup and mark skills here." },
    { target: nav("/crm/my-trials"), title: "Free trials", text: "Trial lessons you are teaching. Say how each one went." },
    { target: nav("/vehicles"), title: "Cars", text: "Report a breakdown or problem with your car." },
  ],
  MECHANIC: [
    { target: nav("/maintenance"), title: "Service due", text: "Cars that need a service soon, most urgent first." },
    { target: nav("/vehicles"), title: "Cars", text: "Every car and scooter, and whether it can be used." },
    { target: nav("/recovery"), title: "Breakdowns", text: "Lessons moved because a car broke down." },
  ],
  LEARNER: [
    { target: nav("/schedule"), title: "Your lessons", text: "Book a lesson or cancel one you cannot make." },
    { target: nav("/billing"), title: "Fees", text: "See what you owe and pay online." },
    { target: nav("/practice"), title: "Test practice", text: "Practice questions for the licence test." },
    { target: nav("/tracking"), title: "Where is my car?", text: "See the pickup car on a map before your lesson." },
    { target: nav("/documents"), title: "Your papers", text: "Upload your ID and photos safely. Only the school can see them." },
  ],
  PARENT: [
    { target: nav("/schedule"), title: "Lessons", text: "Your child's lessons, past and coming up." },
    { target: nav("/billing"), title: "Fees", text: "See what is owed and pay online." },
    { target: nav("/tracking"), title: "Where is the car?", text: "See the car on a map during a lesson." },
  ],
};
