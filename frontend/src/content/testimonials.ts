export interface Testimonial {
  name: string;
  course: string;
  quote: string;
}

// Sample testimonials for demo display (fictional first names only).
export const SAMPLE_TESTIMONIALS: Testimonial[] = [
  {
    name: "Ananya",
    course: "Car + Licence",
    quote:
      "Calm instructors, clear lesson countdown, and I passed my Pune RTO test on the first attempt.",
  },
  {
    name: "Rohan",
    course: "Refresher",
    quote:
      "Three evening sessions around Karve Road gave me my confidence back in rush-hour traffic.",
  },
  {
    name: "Meera",
    course: "Two-Wheeler",
    quote:
      "Pickup tracking and WhatsApp updates made scheduling around college effortless.",
  },
];
