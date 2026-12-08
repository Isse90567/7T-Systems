import type { Metadata } from "next";
import { Mail, MessageCircle } from "lucide-react";
import { MarketingSection } from "@/components/marketing";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { siteConfig } from "@/config/site";

export const metadata: Metadata = {
  title: "Contact",
  description: "Contact 7T founder Abdullahi Isse by WhatsApp or email.",
};

const whatsappHref = `https://wa.me/${siteConfig.contact.whatsapp.replace(/^\+/, "")}`;

export default function ContactPage() {
  return (
    <MarketingSection
      eyebrow="Contact"
      title="Get in Touch"
      description="For questions about 7T, automated spot trading, or subscriptions, contact the founder directly."
    >
      <div className="mt-10 grid gap-6 md:grid-cols-2">
        <Card className="border-border/80">
          <CardHeader>
            <CardTitle className="text-lg">Founder</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-base font-medium">{siteConfig.founder.name}</p>
            <p className="mt-1 text-sm text-muted-foreground">{siteConfig.founder.role}</p>
          </CardContent>
        </Card>
        <Card className="border-border/80">
          <CardHeader>
            <CardTitle className="text-lg">Contact channels</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <a
              href={whatsappHref}
              target="_blank"
              rel="noopener noreferrer"
              className="flex items-center gap-3 rounded-md border border-border bg-background/60 p-4 text-sm transition-colors hover:border-primary/50"
            >
              <MessageCircle className="h-5 w-5 text-primary" />
              <span>
                <span className="block font-medium">WhatsApp</span>
                <span className="text-muted-foreground">{siteConfig.contact.whatsapp}</span>
              </span>
            </a>
            <a
              href={`mailto:${siteConfig.contact.email}`}
              className="flex items-center gap-3 rounded-md border border-border bg-background/60 p-4 text-sm transition-colors hover:border-primary/50"
            >
              <Mail className="h-5 w-5 text-primary" />
              <span>
                <span className="block font-medium">Email</span>
                <span className="text-muted-foreground">{siteConfig.contact.email}</span>
              </span>
            </a>
          </CardContent>
        </Card>
      </div>
      <p className="mt-8 max-w-2xl text-sm leading-6 text-muted-foreground">
        7T does not list a company address or social media accounts here. Use the contact channels above for
        communication about the platform.
      </p>
    </MarketingSection>
  );
}
