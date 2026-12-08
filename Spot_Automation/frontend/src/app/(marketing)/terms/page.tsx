import type { Metadata } from "next";
import { LegalPage } from "@/components/legal-page";
import { siteConfig } from "@/config/site";

export const metadata: Metadata = {
  title: "Terms of Service",
  description: "Initial draft of the 7T Terms of Service.",
};

export default function TermsPage() {
  return (
    <LegalPage
      title="Terms of Service"
      description="Initial draft describing the terms that apply to the 7T website and automated spot trading service."
      reviewItems={[
        "Legal entity name and registered details",
        "Governing law and dispute process",
        "Refund, cancellation, and renewal policy",
        "Final acceptance language and effective date",
      ]}
    >
      <section>
        <h2 className="mb-2 text-lg font-semibold text-foreground">1. Service</h2>
        <p>
          7T provides an automated cryptocurrency spot trading platform. The service monitors markets and executes
          predefined Buy Low &amp; Sell High strategies through the user&apos;s connected Binance account. 7T is an
          independent technology provider and is not officially affiliated with or endorsed by Binance.
        </p>
      </section>
      <section>
        <h2 className="mb-2 text-lg font-semibold text-foreground">2. Accounts</h2>
        <p>
          Users are responsible for the accuracy of their account information, for keeping their credentials secure,
          and for activity that occurs under their accounts. Access to the authenticated dashboard requires a valid 7T
          account.
        </p>
      </section>
      <section>
        <h2 className="mb-2 text-lg font-semibold text-foreground">3. Binance connection</h2>
        <p>
          A Binance account connection is mandatory because funds remain in the user&apos;s Binance account and spot
          orders are executed on Binance. Users connect through Binance API credentials and should enable only the
          permissions required for spot trading. Withdrawal permission must remain disabled. Users retain control of
          their Binance accounts.
        </p>
      </section>
      <section>
        <h2 className="mb-2 text-lg font-semibold text-foreground">4. Subscriptions and payment</h2>
        <p>
          Access to automated trading requires an active subscription. Public plans are described in USDT terms.
          Network and payment instructions are provided during the subscription process and are not specified on the
          public pricing page. Subscription features and payment handling remain subject to the approved product
          workflow.
        </p>
      </section>
      <section>
        <h2 className="mb-2 text-lg font-semibold text-foreground">5. User responsibilities</h2>
        <p>
          Users are responsible for understanding cryptocurrency trading risks, maintaining appropriate Binance API
          permissions, and ensuring their use of the service complies with applicable rules and exchange requirements.
          Users should not share account credentials or API secrets.
        </p>
      </section>
      <section>
        <h2 className="mb-2 text-lg font-semibold text-foreground">6. Risk and availability</h2>
        <p>
          Cryptocurrency trading involves financial risk. Losses are possible, and automated trading does not guarantee
          profits. Service availability may depend on Binance APIs, market conditions, network access, and the user&apos;s
          account configuration.
        </p>
      </section>
      <section>
        <h2 className="mb-2 text-lg font-semibold text-foreground">7. Contact</h2>
        <p>
          Questions about these terms can be sent to {siteConfig.founder.name} at {siteConfig.contact.email}.
        </p>
      </section>
    </LegalPage>
  );
}
