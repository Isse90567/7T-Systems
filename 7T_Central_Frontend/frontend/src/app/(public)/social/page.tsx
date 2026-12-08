import { MarketingSection } from "@/components/marketing";
import { Card, CardContent } from "@/components/ui/card";
import { siteConfig, whatsappLink } from "@/config/site";

export const metadata = { title: "Social" };

export default function SocialPage() {
  return (
    <MarketingSection
      eyebrow="Social"
      title="Follow 7T"
      description="Product updates, engineering notes, and announcements live on our social channels."
    >
      <div className="mt-10 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {siteConfig.social.map((channel) => (
          <a key={channel.label} href={channel.href} target="_blank" rel="noreferrer" className="block">
            <Card className="border-border/80 bg-card/60 transition-colors hover:border-primary/40">
              <CardContent className="flex items-center justify-between p-5">
                <span className="font-medium">{channel.label}</span>
                <span className="text-sm text-muted-foreground">Open</span>
              </CardContent>
            </Card>
          </a>
        ))}
      </div>
      <div className="mt-8">
        <a href={whatsappLink("Hello 7T, I found you on social media.")} target="_blank" rel="noreferrer" className="text-sm text-accent hover:underline">
          Prefer to chat? Message us on WhatsApp → {siteConfig.contact.whatsapp}
        </a>
      </div>
    </MarketingSection>
  );
}
