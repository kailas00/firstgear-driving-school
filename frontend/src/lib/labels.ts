/** Plain words for the codes the server sends. One place, so every screen says the same thing. */

const STATUS: Record<string, string> = {
  // fees
  ISSUED: "Not paid",
  PARTIALLY_PAID: "Part paid",
  PAID: "Paid",
  DRAFT: "Draft",
  VOID: "Cancelled",
  // lessons
  SCHEDULED: "Booked",
  LATE_CANCELLED: "Cancelled late",
  CANCELLED: "Cancelled",
  COMPLETED: "Done",
  NO_SHOW: "Missed",
  // enquiries
  NEW: "New",
  CONTACTED: "Talked to them",
  TRIAL_REQUESTED: "Wants a trial",
  TRIAL_BOOKED: "Trial booked",
  TRIAL_DONE: "Trial done",
  ENROLLED: "Joined",
  PENDING_PAYMENT: "Waiting for first payment",
  CONVERTED: "Joined",
  LOST: "Not interested",
  // cars
  OUT_OF_SERVICE: "Not in use",
  BREAKDOWN: "Broken down",
  BROKEN_DOWN: "Broken down",
  BREAKDOWN_AFFECTED: "Stopped, car broke down",
  SCHOOL_CANCELLED: "Cancelled by the school",
  APPROVED: "Approved",
  AVAILABLE: "Ready",
};

const SOURCE: Record<string, string> = {
  CALL: "Phone call",
  MISSED_CALL: "Missed call",
  WALK_IN: "Walked in",
  WHATSAPP: "WhatsApp",
  WEBSITE: "Website",
  GOOGLE: "Google",
  REFERRAL: "Friend's referral",
};

const LOST_REASON: Record<string, string> = {
  PRICE: "Too expensive",
  TIMING: "Times didn't suit",
  DISTANCE: "Too far",
  OTHER_SCHOOL: "Chose another school",
  NOT_ELIGIBLE: "Not eligible",
  NO_RESPONSE: "Stopped replying",
  OTHER: "Other",
};

const LESSON_KIND: Record<string, string> = {
  REGULAR: "Course lesson",
  EXTRA: "Extra hours",
  TRIAL: "Free trial",
};

export function lessonKind(code: string): string {
  return LESSON_KIND[code] ?? codeLabel(code);
}

/** "MISSED_CALL" -> "Missed call" for anything without a hand-written label. */
export function codeLabel(code: string): string {
  const words = code.replace(/_/g, " ").toLowerCase().trim();
  return words.charAt(0).toUpperCase() + words.slice(1);
}

export function statusLabel(code: string): string {
  return STATUS[code.toUpperCase()] ?? codeLabel(code);
}

export function sourceLabel(code: string): string {
  return SOURCE[code.toUpperCase()] ?? codeLabel(code);
}

export function lostReasonLabel(code: string): string {
  return LOST_REASON[code.toUpperCase()] ?? codeLabel(code);
}

/** What the button says when it moves an enquiry to this status. */
export const ENQUIRY_ACTION: Record<string, string> = {
  CONTACTED: "I've talked to them",
  TRIAL_REQUESTED: "They want a free trial",
  TRIAL_BOOKED: "Trial is booked",
  TRIAL_DONE: "Trial is done",
  NEW: "Move back to new",
};

/** The usual order an enquiry moves through, used to pick the one main next step. */
export const ENQUIRY_ORDER = ["NEW", "CONTACTED", "TRIAL_REQUESTED", "TRIAL_BOOKED", "TRIAL_DONE", "ENROLLED"];
