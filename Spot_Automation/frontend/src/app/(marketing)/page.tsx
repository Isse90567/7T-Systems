import type { Metadata } from "next";
import Link from "next/link";
import { ArrowRight, Check, ShieldCheck, Workflow } from "lucide-react";
import {
  FeatureCard,
  HeroPreview,
  MarketingSection,
  RiskDisclaimer,
  StepCard,
} from "@/components/marketing";
import { PublicPricingGrid } from "@/components/public-pricing";
import { buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { cn } from "@/lib/utils";

export const metadata: Metadata = {
  title: "Automated Spot Trading",
  description:
    "7T automates Binance Spot trading with predefined Buy Low & Sell High strategies across more than 10 cryptocurrencies.",
};

const benefits = [
  {
    title: "24/7 Automated Trading",
    description: "The system continuously monitors the market and operates automatically.",
  },
  {
    title: "10+ Supported Cryptocurrencies",
    description: "The platform supports more than 10 cryptocurrencies.",
  },
  {
    title: "Buy Low & Sell High",
    description: "The trading system follows its predefined trading approach.",
  },
  {
    title: "No Manual Trading Configuration",
    description: "Users do not need to select trading pairs, indicators, strategies, Stop Loss, or Take Profit settings.",
  },
  {
    title: "Binance Spot Integration",
    description: "Trading is executed through the user's connected Binance account.",
  },
  {
    title: "Less Manual Work",
    description: "Users do not need to continuously monitor charts or manually execute every trade.",
  },
];

const steps = [
  {
    title: "Create Your 7T Account",
    body: "Create an account on the 7T platform. Users can register and access their personal dashboard.",
  },
  {
    title: "Connect Your Binance Account",
    body: (
      <>
        Connect your Binance account using API credentials. This connection is mandatory because your funds remain in
        your Binance account, Binance executes the spot trading orders, and 7T communicates with Binance through its API.
        <strong className="mt-3 block font-medium text-foreground">
          Only enable the API permissions required for spot trading. Withdrawal permission must remain disabled.
        </strong>
      </>
    ),
  },
  {
    title: "Automated Trading",
    body: "Once the subscription is active and Binance is connected, 7T handles supported cryptocurrency selection, market monitoring, predefined trading strategies, Stop Loss and Take Profit, and trading execution. Users do not need to manually configure these trading settings.",
  },
];

const securityPoints = [
  "Binance account connection is required.",
  "API credentials are used for integration.",
  "Withdrawal permission is not required.",
  "Users retain control of their Binance accounts.",
];

export default function HomePage() {
  return (
    <>
      <section className="border-b border-border/70 bg-[radial-gradient(circle_at_top_left,rgba(37,99,235,0.12),transparent_38%),radial-gradient(circle_at_top_right,rgba(34,211,238,0.10),transparent_34%)]">
        <div className="mx-auto grid w-full max-w-6xl items-center gap-12 px-4 py-16 sm:px-6 md:py-24 lg:grid-cols-[1.05fr_0.95fr] lg:px-8">
          <div>
            <p className="mb-5 inline-flex items-center gap-2 rounded-full border border-primary/30 bg-primary/10 px-3 py-1 text-xs font-medium text-primary">
              <span className="h-1.5 w-1.5 rounded-full bg-primary motion-safe:animate-pulse" />
              Binance Spot automation
            </p>
            <h1 className="max-w-2xl text-4xl font-semibold tracking-tight md:text-6xl">
              Smarter Spot Trading. Automated 24/7.
            </h1>
            <p className="mt-5 text-xl font-medium text-accent">Let Technology Handle the Trading Process.</p>
            <p className="mt-5 max-w-xl text-base leading-7 text-muted-foreground md:text-lg">
              7T automates cryptocurrency spot trading through Binance, monitoring the market and executing predefined
              Buy Low &amp; Sell High strategies across more than 10 cryptocurrencies.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link href="/signup" className={cn(buttonVariants({ size: "lg" }))}>
                Get Started <ArrowRight className="h-4 w-4" />
              </Link>
              <Link href="/#how-it-works" className={cn(buttonVariants({ variant: "outline", size: "lg" }))}>
                Explore How It Works
              </Link>
            </div>
            <p className="mt-5 max-w-xl text-xs leading-5 text-muted-foreground">
              7T is an independent technology provider. It is not officially affiliated with or endorsed by Binance.
            </p>
          </div>
          <HeroPreview />
        </div>
      </section>

      <MarketingSection
        eyebrow="Product"
        title="Automated Trading Without the Daily Manual Work"
        description="7T helps users automate their spot trading process. Instead of constantly monitoring charts and manually managing trading configurations, users connect their Binance accounts and let the 7T system handle its predefined trading process."
      >
        <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {[
            "Automated market monitoring",
            "Automatic trading execution",
            "Predefined trading configurations",
            "Binance Spot integration",
            "Continuous operation",
          ].map((item) => (
            <div key={item} className="flex items-center gap-3 rounded-lg border border-border/70 bg-card/50 p-4 text-sm">
              <Check className="h-4 w-4 shrink-0 text-primary" />
              {item}
            </div>
          ))}
        </div>
      </MarketingSection>

      <MarketingSection
        className="border-y border-border/70 bg-card/30"
        eyebrow="Benefits"
        title="Built to Reduce Manual Trading Work"
        description="A focused set of capabilities designed around automated Binance Spot trading."
      >
        <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {benefits.map((benefit) => (
            <FeatureCard key={benefit.title} {...benefit} />
          ))}
        </div>
        <p className="mt-6 text-sm text-muted-foreground">Automated trading does not imply guaranteed profits or risk-free trading.</p>
      </MarketingSection>

      <MarketingSection
        id="how-it-works"
        eyebrow="How it works"
        title="Start Automated Trading in Three Simple Steps"
        description="The process keeps Binance connection and automatic configuration separate."
      >
        <div className="mt-10 grid gap-5 md:grid-cols-3">
          {steps.map((step, index) => (
            <StepCard key={step.title} number={index + 1} title={step.title}>
              {step.body}
            </StepCard>
          ))}
        </div>
      </MarketingSection>

      <MarketingSection
        className="border-y border-border/70 bg-card/30"
        eyebrow="Binance integration"
        title="Connected to Binance. Powered by 7T Automation."
        description="Binance is the exchange where users hold their funds and where spot trading orders are executed. 7T provides the automated trading system, which operates on 7T infrastructure and connects to Binance through API credentials."
      >
        <Card className="mt-10 border-border/80">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-lg">
              <Workflow className="h-5 w-5 text-primary" />
              Integration flow
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="rounded-lg border border-border bg-background/60 p-4 text-center text-sm font-medium leading-7 md:text-base">
              User&apos;s Binance Account → Binance API → 7T Trading System → Automated Spot Orders on Binance
            </p>
            <ul className="mt-6 grid gap-3 sm:grid-cols-2">
              {securityPoints.map((point) => (
                <li key={point} className="flex items-start gap-2 text-sm text-muted-foreground">
                  <Check className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
                  {point}
                </li>
              ))}
            </ul>
            <p className="mt-6 text-xs text-muted-foreground">
              7T is not officially partnered with or endorsed by Binance.
            </p>
          </CardContent>
        </Card>
      </MarketingSection>

      <MarketingSection
        eyebrow="Pricing"
        title="Simple and Transparent Pricing"
        description="Choose an access period. Payment currency is USDT. Payment instructions are provided during the subscription process."
      >
        <div className="mt-10">
          <PublicPricingGrid />
        </div>
      </MarketingSection>

      <MarketingSection
        className="border-y border-border/70 bg-card/30"
        eyebrow="Trust & security"
        title="Automation With Security in Mind"
        description="7T supports spot trading only. Users connect their own Binance accounts and keep control of their exchange accounts."
      >
        <div className="mt-10 grid gap-8 lg:grid-cols-[1fr_1fr]">
          <ul className="space-y-3 text-sm leading-6 text-muted-foreground">
            {[
              "Users connect their own Binance accounts.",
              "Trading takes place through Binance Spot.",
              "API permissions should be restricted to what is necessary.",
              "Withdrawal permission must remain disabled.",
              "Users retain control over their Binance accounts.",
            ].map((point) => (
              <li key={point} className="flex items-start gap-3">
                <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
                {point}
              </li>
            ))}
          </ul>
          <Card className="border-warning/30 bg-warning/5">
            <CardHeader>
              <CardTitle className="text-base">Risk disclosure</CardTitle>
            </CardHeader>
            <CardContent>
              <RiskDisclaimer />
              <p className="mt-3 text-sm leading-6 text-muted-foreground">
                7T supports spot trading only. It does not offer futures or leveraged trading.
              </p>
            </CardContent>
          </Card>
        </div>
      </MarketingSection>

      <MarketingSection className="text-center">
        <h2 className="mx-auto max-w-2xl text-3xl font-semibold tracking-tight md:text-4xl">
          Ready to Automate Your Spot Trading?
        </h2>
        <p className="mx-auto mt-4 max-w-2xl text-base leading-7 text-muted-foreground md:text-lg">
          Connect your Binance account and let 7T handle the automated trading process.
        </p>
        <div className="mt-8 flex flex-wrap justify-center gap-3">
          <Link href="/signup" className={cn(buttonVariants({ size: "lg" }))}>
            Create Your Account <ArrowRight className="h-4 w-4" />
          </Link>
          <Link href="/pricing" className={cn(buttonVariants({ variant: "outline", size: "lg" }))}>
            View Pricing
          </Link>
        </div>
      </MarketingSection>
    </>
  );
}
