import type { Metadata } from "next";
import { PurchasedTokensView } from "@/features/purchased-tokens/purchased-view";

export const metadata: Metadata = { title: "Purchased Tokens" };

export default function Page() {
  return <PurchasedTokensView />;
}
