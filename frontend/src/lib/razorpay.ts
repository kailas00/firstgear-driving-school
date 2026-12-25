/** Opens Razorpay Checkout. The server creates the order and verifies the result. */

export interface RazorpayOrder {
  key_id: string;
  order_id: string;
  amount_paise: number;
  prefill: { name: string; email: string; contact: string };
}

export interface RazorpayReply {
  razorpay_payment_id: string;
  razorpay_order_id: string;
  razorpay_signature: string;
}

/** The payer closed the window: not an error, just nothing paid. */
export class PaymentClosed extends Error {}

type Constructor = new (options: Record<string, unknown>) => { open: () => void };

const SCRIPT = "https://checkout.razorpay.com/v1/checkout.js";

function loadScript(): Promise<Constructor> {
  const ready = () => (window as unknown as { Razorpay?: Constructor }).Razorpay;
  const existing = ready();
  if (existing) return Promise.resolve(existing);
  return new Promise((resolve, reject) => {
    const el = document.createElement("script");
    el.src = SCRIPT;
    el.onload = () => {
      const Razorpay = ready();
      if (Razorpay) resolve(Razorpay);
      else reject(new Error("The payment window didn't load. Please try again."));
    };
    el.onerror = () => {
      el.remove();
      reject(new Error("The payment window didn't load. Check your connection or ad blocker, then try again."));
    };
    document.head.append(el);
  });
}

export async function openRazorpay(order: RazorpayOrder, billNumber: string): Promise<RazorpayReply> {
  const Razorpay = await loadScript();
  return new Promise((resolve, reject) => {
    new Razorpay({
      key: order.key_id,
      order_id: order.order_id,
      amount: order.amount_paise,
      currency: "INR",
      name: "FirstGear Driving School",
      description: `Bill ${billNumber}`,
      prefill: order.prefill,
      handler: resolve,
      modal: { ondismiss: () => reject(new PaymentClosed("Payment window closed.")) },
    }).open();
  });
}
