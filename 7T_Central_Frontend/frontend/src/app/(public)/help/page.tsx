import { MarketingSection } from "@/components/marketing";
import { buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { siteConfig, whatsappLink } from "@/config/site";

export const metadata = { title: "Help & Support" };

const faqs = [
  {
    question: "What is a 7T account?",
    answer:
      "One shared identity for all 7T products. Sign in once and manage your products, subscriptions, payments, and profile from the central portal.",
  },
  {
    question: "How do subscriptions work?",
    answer:
      "Each product has plans. After you choose a plan, the portal gives you payment instructions. Access is activated only after the payment is verified on-chain by the 7T Core API.",
  },
  {
    question: "Where do I see my payment history?",
    answer: "Open the Subscriptions section in your portal. Payments and invoice history are listed with their current status.",
  },
  {
    question: "How do I update my profile details?",
    answer:
      "Go to Profile in the portal. Your name, language, timezone, country, and region are stored securely in your 7T identity and apply across products.",
  },
];

export default function HelpPage() {
  return (
    <MarketingSection
      eyebrow="Help & Support"
      title="How can we help?"
      description="Answers to common questions, plus a direct line to the 7T team."
    >
      <div className="mt-10 grid gap-4 lg:grid-cols-[1.5fr_1fr]">
        <div className="space-y-3">
          {faqs.map((faq) => (
            <Card key={faq.question} className="border-border/80 bg-card/60">
              <CardHeader>
                <CardTitle className="text-base">{faq.question}</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-sm leading-6 text-muted-foreground">{faq.answer}</p>
              </CardContent>
            </Card>
          ))}
        </div>
        <Card className="h-fit border-border/80 bg-card/60">
          <CardHeader>
            <CardTitle className="text-base">Contact support</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm text-muted-foreground">
            <p>Fastest response is on WhatsApp.</p>
            <a href={whatsappLink("Hello 7T, I need support.")} target="_blank" rel="noreferrer" className={buttonVariants({ className: "w-full" })}>
              Chat on WhatsApp
            </a>
            <a href={`mailto:${siteConfig.contact.email}`} className={buttonVariants({ variant: "outline", className: "w-full" })}>
              Email {siteConfig.contact.email}
            </a>
            <p className="text-xs">{siteConfig.contact.whatsapp}</p>
          </CardContent>
        </Card>
      </div>
    </MarketingSection>
  );
}
