export interface PurchaseOption {
  course_id: string;
  code: string;
  name: string;
  vehicle_type: "CAR" | "SCOOTER";
  pricing: "PER_COURSE" | "PER_LESSON";
  hours: number | null;
  price_paise: number | null;
  per_hour_paise: number | null;
  gst_rate_bp: number;
  total_with_gst_paise: number | null;
}

export interface PendingPurchase {
  enrollment_id: string;
  course_name: string;
  plan: "FULL" | "TWO_PART";
  invoice_id: string;
  invoice_number: string;
  total_paise: number;
  paid_paise: number;
  due_now_paise: number;
  instalments: {
    label: string;
    amount_paise: number;
    due_stage: string;
    due_date: string | null;
    is_paid: boolean;
  }[];
}

export interface PurchaseState {
  options: PurchaseOption[];
  pending: PendingPurchase | null;
  has_active_course: boolean;
}

export const PURCHASE_KEY = ["learner-purchase"] as const;
