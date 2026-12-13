export interface Tier {
  name: "Starter" | "Pro" | "Advanced";
  description: string;
  features: string[];
  priceId: { month: string; year: string };
}

export const PRICING_TIERS: Tier[] = [
  {
    name: "Starter",
    description: "Essential admission enquiry & daily attendance tracking for single-branch institutes.",
    features: [
      "Up to 250 active student enquiries",
      "50m GPS + Wi-Fi attendance verification",
      "UPI Autopay & Institute QR payments",
      "7-day free trial included",
    ],
    priceId: {
      month: "pri_01m9g4etbg2567vjrte8g2awp9",
      year: "pri_01m9g4etq80chbby6sy0b33e50",
    },
  },
  {
    name: "Pro",
    description: "Full admission CRM, Parent Portal, and staff operations for growing coaching centers.",
    features: [
      "Unlimited admission enquiries & demo classes",
      "Dedicated Parent Portal with student lock & OTP",
      "Owner-approved holiday fee exclusions",
      "7-day free trial included",
    ],
    priceId: {
      month: "pri_01m9g4evgecnja0hr62wqx149c",
      year: "pri_01m9g4evvd1xdkmhgbw5hndcrf",
    },
  },
  {
    name: "Advanced",
    description: "Multi-branch governance, MFA security, audit logs, and priority onboarding.",
    features: [
      "Multi-admin appointments & role permissions",
      "PostgreSQL Row-Level Security & audit trails",
      "24/7 Face Attendance webhook integration",
      "7-day free trial included",
    ],
    priceId: {
      month: "pri_01m9g4exjc0552vrmk5mvhyxgt",
      year: "pri_01m9g4exxgxax3581dwhmfakcr",
    },
  },
];
