export interface FaqItem {
  question: string;
  answer: string;
}

export const FAQ_ITEMS: FaqItem[] = [
  {
    question: "How do I book my first lesson or trial?",
    answer:
      "Request a trial online at /enquire without creating an account. A coordinator confirms your time window within 30 working minutes.",
  },
  {
    question: "Do you offer female instructors?",
    answer:
      "Yes. You can mark the female-instructor preference when enquiring or in your learner profile and scheduling will strictly match it.",
  },
  {
    question: "What happens if I need to cancel a lesson?",
    answer:
      "Cancel at least 3 hours before the lesson start time and your credit is released immediately back to your balance. Late cancellations or no-shows forfeit one credit.",
  },
  {
    question: "What if a school car breaks down before my class?",
    answer:
      "School-side cancellations never count against your balance. Your credit is automatically restored and our team sends alternative slots.",
  },
  {
    question: "Do you provide RTO learner and permanent licence help?",
    answer:
      "Our Car + Licence package covers document checklists, 30-day wait tracking, mock theory tests, and test-day coordination in Pune.",
  },
  {
    question: "Can parents track progress and pickup location?",
    answer:
      "Learners control parent/guardian view permissions and WhatsApp updates at any time from their Guardians page.",
  },
];
