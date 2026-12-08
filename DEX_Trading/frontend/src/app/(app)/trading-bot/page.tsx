import type { Metadata } from "next";
import { TradingBotView } from "@/features/trading-bot/trading-bot-view";

export const metadata: Metadata = { title: "Trading Bot" };

export default function Page() {
  return <TradingBotView />;
}
