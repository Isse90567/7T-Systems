import type { Metadata } from "next";
import { LegalPage } from "@/components/legal-page";
import { siteConfig } from "@/config/site";

export const metadata: Metadata = {
  title: "Privacy Policy",
  description: "Initial draft of the 7T Privacy Policy.",
};

export default function PrivacyPage() {
  return (
    <LegalPage
      title="Privacy Policy"
      description="Initial draft describing how 7T handles information in connection with the platform."
      reviewItems={[
        "Data retention periods and deletion process",
        "Subprocessor list and hosting locations",
        "Cookie and analytics disclosure",
        "Privacy contact and final publication date",
      ]}
    >
      <section>
        <h2 className="mb-2 text-lg font-semibold text-foreground">Information handled</h2>
        <p>
          7T handles account information such as email address and authentication identifiers provided through Supabase.
          The platform also handles subscription records, payment verification records, notifications, and service logs
          needed to operate the authenticated workspace.
        </p>
      </section>
      <section>
        <h2 className="mb-2 text-lg font-semibold text-foreground">Binance API credentials</h2>
        <p>
          To provide automated spot trading, users connect their Binance accounts with API credentials. Stored secrets
          are not displayed again in the authenticated interface. Users should grant only the permissions required for
          spot trading and must not enable withdrawal permission.
        </p>
      </section>
      <section>
        <h2 className="mb-2 text-lg font-semibold text-foreground">How information is used</h2>
        <p>
          Information is used to authenticate users, provide dashboard access, manage subscriptions, operate automated
          trading, show notifications, maintain security, and support service reliability. Public website pages do not
          require an account.
        </p>
      </section>
      <section>
        <h2 className="mb-2 text-lg font-semibold text-foreground">Payments</h2>
        <p>
          Subscription payment information is handled through the approved 7T subscription workflow. The accepted
          currency is USDT. Network and payment details are provided during the subscription process and are not
          published on the public pricing page.
        </p>
      </section>
      <section>
        <h2 className="mb-2 text-lg font-semibold text-foreground">Security and access</h2>
        <p>
          Authenticated areas rely on Supabase authentication and backend authorization checks. Access to administrative
          functions is restricted by role. Users are responsible for protecting their account credentials and Binance
          API secrets.
        </p>
      </section>
      <section>
        <h2 className="mb-2 text-lg font-semibold text-foreground">Your choices</h2>
        <p>
          Users may contact 7T to ask about their account data, request correction of inaccurate information, or ask
          about account deletion. The exact verification and response process requires final policy review.
        </p>
      </section>
      <section>
        <h2 className="mb-2 text-lg font-semibold text-foreground">Contact</h2>
        <p>
          Privacy questions can be sent to {siteConfig.founder.name} at {siteConfig.contact.email}.
        </p>
      </section>
    </LegalPage>
  );
}
