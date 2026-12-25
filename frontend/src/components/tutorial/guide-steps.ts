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
    { target: nav("/dashboard"), title: "Start here", text: "What needs doing today, today's lessons, and how the school is doing." },
    { target: nav("/schedule"), title: "Schedule", text: "Every lesson. Book, move or cancel one here." },
    { target: nav("/instructors"), title: "Team", text: "Instructors, their time off, and who can log in." },
    { target: nav("/reports"), title: "Reports", text: "Money in, money out, pay, and who did what." },
  ],
  STAFF: [
    { target: nav("/dashboard"), title: "Start here", text: "What needs doing today. Work down the list." },
    { target: nav("/crm"), title: "Enquiries", text: "New people who asked about lessons. Reply to the oldest first." },
    { target: nav("/schedule"), title: "Schedule", text: "Book, move or cancel a lesson for any learner." },
    { target: nav("/billing"), title: "Fees", text: "See who owes money and record a payment." },
  ],
  INSTRUCTOR: [
    { target: nav("/dashboard"), title: "Your day", text: "Today's lessons in order. Press the black button for the next step." },
    { target: nav("/crm/my-trials"), title: "Free trials", text: "Trial lessons you are teaching. Say how each one went." },
    { target: nav("/time-off"), title: "Time off", text: "Ask for leave or say you are sick. Your lessons are moved for you." },
  ],
  MECHANIC: [],
  LEARNER: [
    { target: nav("/schedule"), title: "Lessons", text: "Book a lesson, or cancel one you can't make." },
    { target: nav("/billing"), title: "Fees", text: "See what you owe and pay online." },
    { target: nav("/licences"), title: "Licence", text: "Your next licence step, and where to upload your ID." },
    { target: nav("/tracking"), title: "Where is my car?", text: "See the pickup car on a map before your lesson." },
  ],
  PARENT: [
    { target: nav("/schedule"), title: "Lessons", text: "Lessons coming up and lessons done." },
    { target: nav("/billing"), title: "Fees", text: "See what is owed and pay online." },
    { target: nav("/tracking"), title: "Where is the car?", text: "See the car on a map around pickup time." },
  ],
};
