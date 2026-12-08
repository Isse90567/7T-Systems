export interface PublicPlan {
  id: string;
  name: string;
  durationDays: number;
  priceUsdt: number;
  features: string[];
  popular?: boolean;
}

export const publicPlans: PublicPlan[] = [
  {
    id: "10-day",
    name: "10-Day Plan",
    durationDays: 10,
    priceUsdt: 5,
    features: [
      "10 days of access",
      "Automated spot trading",
      "Binance integration",
      "Predefined trading configuration",
    ],
  },
  {
    id: "20-day",
    name: "20-Day Plan",
    durationDays: 20,
    priceUsdt: 10,
    features: [
      "20 days of access",
      "Automated spot trading",
      "Binance integration",
      "Predefined trading configuration",
    ],
    popular: true,
  },
  {
    id: "30-day",
    name: "30-Day Plan",
    durationDays: 30,
    priceUsdt: 15,
    features: [
      "30 days of access",
      "Automated spot trading",
      "Binance integration",
      "Predefined trading configuration",
    ],
  },
];

export const paymentCurrency = "USDT";

export const paymentInstructionsMessage =
  "Payment instructions will be provided during the subscription process.";

export function getPublicPlans(): PublicPlan[] {
  return publicPlans;
}
