import type { Metadata } from "next";
import { LegalPage } from "@/components/legal-page";
import { RiskDisclaimer } from "@/components/marketing";
import { siteConfig } from "@/config/site";

export const metadata: Metadata = {
  title: "Risk Disclosure",
  description: "7T disclosure about the risks of automated cryptocurrency spot trading.",
};

export default function RiskDisclosurePage() {
  return (
    <LegalPage
      title="Risk Disclosure"
      description="Important information about the risks of using an automated cryptocurrency spot trading platform."
      reviewItems={[
        "Final wording and effective date",
        "Jurisdiction-specific risk notices",
        "Confirmation of any required exchange-specific disclaimers",
      ]}
    >
      <section>
        <h2 className="mb-2 text-lg font-semibold text-foreground">General trading risk</h2>
        <RiskDisclaimer />
      </section>
      <section>
        <h2 className="mb-2 text-lg font-semibold text-foreground">Automated trading</h2>
        <p>
          7T uses predefined strategies and configurations to monitor markets and execute spot orders automatically.
          Automation does not remove market risk, ensure favorable execution, or prevent losses. Users should not commit
          funds they cannot afford to lose.
        </p>
      </section>
      <section>
        <h2 className="mb-2 text-lg font-semibold text-foreground">Binance account and API permissions</h2>
        <p>
          Users connect their own Binance accounts through API credentials. Funds remain in the user&apos;s Binance
          account, and spot orders are executed on Binance. Users should enable only permissions required for spot
          trading and must leave withdrawal permission disabled. 7T is not officially affiliated with or endorsed by
          Binance.
        </p>
      </section>
      <section>
        <h2 className="mb-2 text-lg font-semibold text-foreground">Spot only</h2>
        <p>
          7T supports Binance Spot trading only. It does not offer futures, margin, or leveraged trading.
        </p>
      </section>
      <section>
        <h2 className="mb-2 text-lg font-semibold text-foreground">Subscription payments</h2>
        <p>
          Subscriptions are described in USDT terms. Network and payment instructions are provided during the
          subscription process. Users should review payment details carefully before submitting any transfer.
        </p>
      </section>
      <section>
        <h2 className="mb-2 text-lg font-semibold text-foreground">Questions</h2>
        <p>
          Risk questions can be sent to {siteConfig.founder.name} at {siteConfig.contact.email}.
        </p>
      </section>
    </LegalPage>
  );
}
