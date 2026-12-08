import Link from "next/link";
import { ArrowRight, CheckCircle2 } from "lucide-react";
import { FeatureCard, MarketingSection } from "@/components/marketing";
import { buttonVariants } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { siteConfig, whatsappLink } from "@/config/site";

const principles = [
  { title: "One shared identity", description: "Create a single 7T account and use it across every 7T product. No duplicate logins." },
  { title: "Central management", description: "See your products, subscriptions, and payments together in one secure portal." },
  { title: "Independent products", description: "Each product runs its own logic and data, so the suite stays reliable as it grows." },
  { title: "Built by engineers", description: "Practical software engineering, AI, and automation — shipped and maintained." },
];

const highlights = [
  "Single account across all 7T products",
  "Server-verified payments",
  "Clear subscription status and history",
  "Direct WhatsApp support",
];

export default function HomePage() {
  return (
    <>
      <section className="relative overflow-hidden border-b border-border">
        <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_top,rgba(56,189,248,0.12),transparent_60%)]" />
        <div className="mx-auto grid w-full max-w-6xl gap-10 px-4 py-20 sm:px-6 md:py-28 lg:grid-cols-[1.2fr_0.8fr] lg:px-8">
          <div>
            <p className="mb-4 inline-flex items-center gap-2 rounded-full border border-primary/30 bg-primary/10 px-3 py-1 text-xs font-medium text-primary">
              7T — Somalia Tech
            </p>
            <h1 className="max-w-2xl text-4xl font-semibold tracking-tight sm:text-5xl">
              One account. Every 7T product.
            </h1>
            <p className="mt-5 max-w-xl text-base leading-7 text-muted-foreground sm:text-lg">
              {siteConfig.description}
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link href="/signup" className={buttonVariants({ size: "lg" })}>
                Create your account <ArrowRight className="h-4 w-4" />
              </Link>
              <Link href="/products" className={buttonVariants({ variant: "outline", size: "lg" })}>
                Explore products
              </Link>
            </div>
            <ul className="mt-8 grid gap-2 text-sm text-muted-foreground sm:grid-cols-2">
              {highlights.map((item) => (
                <li key={item} className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-accent" /> {item}
                </li>
              ))}
            </ul>
          </div>
          <Card className="self-start border-border/80 bg-card/60">
            <CardContent className="p-6">
              <p className="text-sm font-medium text-muted-foreground">Your 7T account</p>
              <div className="mt-4 space-y-3">
                {["Identity", "Products", "Subscriptions", "Payments", "Profile"].map((row) => (
                  <div key={row} className="flex items-center justify-between rounded-lg border border-border bg-background/60 px-4 py-3 text-sm">
                    <span>{row}</span>
                    <span className="text-xs text-muted-foreground">one place</span>
                  </div>
                ))}
              </div>
              <p className="mt-4 text-xs text-muted-foreground">
                Powered by the 7T Core API and a shared Supabase identity.
              </p>
            </CardContent>
          </Card>
        </div>
      </section>

      <MarketingSection
        eyebrow="Why 7T"
        title="Focused products, one connected experience"
        description="7T builds practical tools and connects them through a shared identity so users manage everything without friction."
      >
        <div className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {principles.map((item) => (
            <FeatureCard key={item.title} title={item.title} description={item.description} />
          ))}
        </div>
      </MarketingSection>

      <MarketingSection
        eyebrow="Products"
        title="Start with the tools we build today"
        description="Browse current 7T products and their plans. Subscription management happens in your central portal."
        className="border-y border-border bg-card/20"
      >
        <div className="mt-8">
          <Link href="/products" className={buttonVariants({ variant: "outline" })}>
            View all products <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </MarketingSection>

      <MarketingSection eyebrow="Founder" title={siteConfig.founder.name}>
        <Card className="mt-6 max-w-3xl border-border/80 bg-card/60">
          <CardContent className="p-6">
            <p className="text-sm font-medium text-accent">{siteConfig.founder.role}</p>
            <p className="mt-1 text-sm text-muted-foreground">{siteConfig.founder.credentials}</p>
            <p className="mt-4 text-sm leading-6 text-muted-foreground">{siteConfig.founder.bio}</p>
          </CardContent>
        </Card>
      </MarketingSection>

      <MarketingSection
        eyebrow="Support"
        title="Need help getting started?"
        description="Reach out directly on WhatsApp for account, product, or subscription questions."
        className="border-t border-border"
      >
        <div className="mt-6 flex flex-wrap gap-3">
          <a href={whatsappLink("Hello 7T, I need help with my account.")} target="_blank" rel="noreferrer" className={buttonVariants()}>
            Chat on WhatsApp
          </a>
          <Link href="/help" className={buttonVariants({ variant: "outline" })}>
            Help &amp; Support
          </Link>
        </div>
      </MarketingSection>
    </>
  );
}
