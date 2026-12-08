import type { ReactNode } from "react";
import { AlertCircle } from "lucide-react";
import { MarketingSection } from "@/components/marketing";
import { Card, CardContent } from "@/components/ui/card";

export function LegalPage({
  title,
  description,
  children,
  reviewItems,
}: {
  title: string;
  description: string;
  children: ReactNode;
  reviewItems: string[];
}) {
  return (
    <MarketingSection eyebrow="Legal" title={title} description={description}>
      <div className="mt-10 grid gap-8 lg:grid-cols-[1fr_300px]">
        <article className="space-y-8 text-sm leading-7 text-muted-foreground">
          {children}
        </article>
        <Card className="h-fit border-warning/30 bg-warning/5">
          <CardContent className="pt-6">
            <p className="flex items-start gap-2 text-sm font-medium text-foreground">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-warning" />
              Initial draft — review required before publication
            </p>
            <p className="mt-3 text-sm leading-6 text-muted-foreground">
              This draft reflects the current 7T product and does not claim legal review, registration, or regulatory
              approval.
            </p>
            <h2 className="mt-5 text-sm font-semibold text-foreground">Items requiring review</h2>
            <ul className="mt-3 list-disc space-y-2 pl-5 text-sm leading-6 text-muted-foreground">
              {reviewItems.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </CardContent>
        </Card>
      </div>
    </MarketingSection>
  );
}
