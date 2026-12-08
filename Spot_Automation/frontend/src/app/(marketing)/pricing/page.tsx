import type { Metadata } from "next";
import Link from "next/link";
import { ArrowRight, Check } from "lucide-react";
import { MarketingSection, RiskDisclaimer } from "@/components/marketing";
import { PublicPricingGrid } from "@/components/public-pricing";
import { buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { paymentCurrency, paymentInstructionsMessage } from "@/config/pricing";
import { cn } from "@/lib/utils";

export const metadata: Metadata = {
  title: "Pricing",
  description: "7T subscription plans: 10 days for $5 USDT, 20 days for $10 USDT, and 30 days for $15 USDT.",
};

export default function PricingPage() {
  return (
    <>
      <MarketingSection
        eyebrow="Pricing"
        title="Simple and Transparent Pricing"
        description="Choose the access period that fits your needs. Every plan includes automated spot trading, Binance integration, and predefined trading configuration."
      >
        <div className="mt-10">
          <PublicPricingGrid />
        </div>
        <p className="mt-6 text-sm text-muted-foreground">
          Payment currency: {paymentCurrency}. {paymentInstructionsMessage}
        </p>
      </MarketingSection>

      <MarketingSection className="border-y border-border/70 bg-card/30" eyebrow="Before you start">
        <div className="grid gap-6 lg:grid-cols-2">
          <Card className="border-border/80">
            <CardHeader>
              <CardTitle className="text-lg">Binance connection is required</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3 text-sm leading-6 text-muted-foreground">
              <p className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
                Users connect their own Binance accounts using API credentials.
              </p>
              <p className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
                Funds remain in the user&apos;s Binance account.
              </p>
              <p className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
                Withdrawal permission must remain disabled.
              </p>
            </CardContent>
          </Card>
          <Card className="border-border/80">
            <CardHeader>
              <CardTitle className="text-lg">Trading configuration is automatic</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3 text-sm leading-6 text-muted-foreground">
              <p>
                Users do not manually configure trading pairs, strategies, indicators, Stop Loss, Take Profit, or
                execution settings. 7T manages the predefined configuration.
              </p>
              <Link href="/#how-it-works" className={cn(buttonVariants({ variant: "outline", size: "sm" }))}>
                See How It Works <ArrowRight className="h-4 w-4" />
              </Link>
            </CardContent>
          </Card>
        </div>
      </MarketingSection>

      <MarketingSection eyebrow="Risk disclosure" title="Understand the Risk">
        <Card className="border-warning/30 bg-warning/5">
          <CardContent className="pt-6">
            <RiskDisclaimer />
            <p className="mt-3 text-sm leading-6 text-muted-foreground">7T supports spot trading only.</p>
          </CardContent>
        </Card>
      </MarketingSection>
    </>
  );
}
