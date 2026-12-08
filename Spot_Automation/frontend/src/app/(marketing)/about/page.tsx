import type { Metadata } from "next";
import { MarketingSection } from "@/components/marketing";
import { FeatureCard } from "@/components/marketing";
import { Card, CardContent } from "@/components/ui/card";
import { siteConfig } from "@/config/site";

export const metadata: Metadata = {
  title: "About",
  description: "Learn about 7T, its technology focus, and its founder.",
};

const focusAreas = [
  {
    title: "Software Engineering",
    description: "Practical software products built with clear engineering discipline.",
  },
  {
    title: "AI and Automation",
    description: "Automated systems that reduce repetitive manual work.",
  },
  {
    title: "Practical Technology Products",
    description: "Products focused on real operational needs rather than speculation.",
  },
  {
    title: "Automated Systems",
    description: "Systems designed to run continuously and follow predefined rules.",
  },
];

export default function AboutPage() {
  return (
    <>
      <MarketingSection
        eyebrow="About 7T"
        title="Building Practical Technology Through Software and Automation"
        description="7T is a technology company focused on building practical software products through engineering and automation. Its automated spot trading platform combines software engineering and trading automation to simplify systematic cryptocurrency trading."
      />

      <MarketingSection
        className="border-y border-border/70 bg-card/30"
        eyebrow="What we build"
        title="Technology With a Practical Purpose"
      >
        <div className="mt-10 grid gap-5 sm:grid-cols-2">
          {focusAreas.map((area) => (
            <FeatureCard key={area.title} {...area} />
          ))}
        </div>
      </MarketingSection>

      <MarketingSection eyebrow="Founder" title="Founder & Developer">
        <Card className="mt-10 overflow-hidden border-border/80">
          <CardContent className="grid gap-8 p-6 md:grid-cols-[180px_1fr] md:p-8">
            <div className="grid h-44 w-full place-items-center rounded-lg border border-primary/30 bg-primary/10 text-5xl font-semibold text-primary md:h-auto md:min-h-48">
              7T
            </div>
            <div>
              <h2 className="text-2xl font-semibold">{siteConfig.founder.name}</h2>
              <p className="mt-1 text-sm font-medium text-primary">{siteConfig.founder.role}</p>
              <p className="mt-2 text-sm text-muted-foreground">{siteConfig.founder.credentials}</p>
              <p className="mt-5 max-w-2xl text-base leading-7 text-muted-foreground">{siteConfig.founder.bio}</p>
            </div>
          </CardContent>
        </Card>
      </MarketingSection>
    </>
  );
}
