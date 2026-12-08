import Link from "next/link";
import { FeatureCard, MarketingSection } from "@/components/marketing";
import { buttonVariants } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { siteConfig, whatsappLink } from "@/config/site";

export const metadata = { title: "About" };

export default function AboutPage() {
  return (
    <>
      <MarketingSection eyebrow="About" title={`About ${siteConfig.name}`} description={siteConfig.description}>
        <div className="mt-10 grid gap-4 md:grid-cols-3">
          <FeatureCard title="Mission" description={siteConfig.mission} />
          <FeatureCard title="Vision" description={siteConfig.vision} />
          <FeatureCard title="Direction" description={siteConfig.direction} />
        </div>
      </MarketingSection>

      <MarketingSection eyebrow="Founder" title={siteConfig.founder.name} className="border-y border-border bg-card/20">
        <Card className="mt-6 max-w-3xl border-border/80 bg-card/60">
          <CardContent className="p-6">
            <p className="text-sm font-medium text-accent">{siteConfig.founder.role}</p>
            <p className="mt-1 text-sm text-muted-foreground">{siteConfig.founder.credentials}</p>
            <p className="mt-4 text-sm leading-6 text-muted-foreground">{siteConfig.founder.bio}</p>
          </CardContent>
        </Card>
      </MarketingSection>

      <MarketingSection eyebrow="Contact" title="Talk to 7T">
        <p className="mt-4 text-sm text-muted-foreground">Questions about products, accounts, or partnerships? Reach out directly.</p>
        <div className="mt-6 flex flex-wrap gap-3">
          <a href={whatsappLink("Hello 7T, I would like to learn more.")} target="_blank" rel="noreferrer" className={buttonVariants()}>
            WhatsApp {siteConfig.contact.whatsapp}
          </a>
          <a href={`mailto:${siteConfig.contact.email}`} className={buttonVariants({ variant: "outline" })}>
            Email us
          </a>
          <Link href="/help" className={buttonVariants({ variant: "ghost" })}>
            Help &amp; Support
          </Link>
        </div>
      </MarketingSection>
    </>
  );
}
