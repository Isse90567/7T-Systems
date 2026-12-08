"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { ArrowRight, Check, Menu, X } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button, buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { siteConfig } from "@/config/site";
import { cn } from "@/lib/utils";
import { useAuthStore } from "@/stores/auth-store";

const publicNav = [
  { label: "Home", href: "/" },
  { label: "How It Works", href: "/#how-it-works" },
  { label: "Pricing", href: "/pricing" },
  { label: "About", href: "/about" },
  { label: "Contact", href: "/contact" },
] as const;

export function BrandMark({ compact = false }: { compact?: boolean }) {
  return (
    <Link href="/" className="inline-flex items-center gap-2 text-foreground" aria-label="7T home">
      <span className="grid h-9 w-9 place-items-center rounded-lg border border-primary/40 bg-primary/10 text-sm font-bold text-primary">
        7T
      </span>
      {compact ? null : <span className="text-lg font-semibold tracking-tight">7T</span>}
    </Link>
  );
}

export function PublicHeader() {
  const pathname = usePathname();
  const session = useAuthStore((state) => state.session);
  const [open, setOpen] = useState(false);
  const [hash, setHash] = useState("");
  const menuButtonRef = useRef<HTMLButtonElement>(null);
  const mobileNavRef = useRef<HTMLElement>(null);

  useEffect(() => {
    const updateHash = () => setHash(window.location.hash);
    updateHash();
    window.addEventListener("hashchange", updateHash);
    return () => window.removeEventListener("hashchange", updateHash);
  }, []);

  useEffect(() => setOpen(false), [pathname]);

  useEffect(() => {
    if (!open) return;
    mobileNavRef.current?.querySelector<HTMLAnchorElement>("a")?.focus();
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key !== "Escape") return;
      setOpen(false);
      menuButtonRef.current?.focus();
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [open]);

  const isActive = (href: string) => {
    if (href === "/#how-it-works") return pathname === "/" && hash === "#how-it-works";
    return pathname === href;
  };

  return (
    <header className="sticky top-0 z-50 border-b border-border/80 bg-background/90 backdrop-blur">
      <div className="mx-auto flex h-16 w-full max-w-6xl items-center gap-6 px-4 sm:px-6 lg:px-8">
        <BrandMark />
        <nav className="hidden flex-1 items-center gap-5 md:flex" aria-label="Main navigation">
          {publicNav.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "text-sm transition-colors hover:text-foreground",
                isActive(item.href) ? "text-foreground" : "text-muted-foreground",
              )}
              aria-current={isActive(item.href) ? "page" : undefined}
            >
              {item.label}
            </Link>
          ))}
        </nav>
        <div className="ml-auto hidden items-center gap-2 md:flex">
          {session ? (
            <Link
              href="/dashboard"
              className={cn(buttonVariants({ variant: "ghost", size: "sm" }), "text-muted-foreground")}
            >
              Dashboard
            </Link>
          ) : null}
          <Link href="/login" className={buttonVariants({ variant: "ghost", size: "sm" })}>
            Login
          </Link>
          <Link href="/signup" className={buttonVariants({ size: "sm" })}>
            Get Started
          </Link>
        </div>
        <Button
          ref={menuButtonRef}
          type="button"
          variant="ghost"
          size="icon"
          className="ml-auto md:hidden"
          aria-label={open ? "Close navigation" : "Open navigation"}
          aria-expanded={open}
          aria-controls="public-mobile-nav"
          onClick={() => setOpen((value) => !value)}
        >
          {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </Button>
      </div>
      {open ? (
        <>
          <button
            type="button"
            className="fixed inset-0 top-16 z-40 bg-black/60 md:hidden"
            aria-label="Close navigation"
            onClick={() => {
              setOpen(false);
              menuButtonRef.current?.focus();
            }}
          />
          <nav
            ref={mobileNavRef}
            id="public-mobile-nav"
            className="absolute inset-x-0 top-16 z-50 border-b border-border bg-card p-4 shadow-lg md:hidden"
            aria-label="Mobile navigation"
          >
            <div className="grid gap-1">
              {publicNav.map((item) => (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={() => setOpen(false)}
                  className={cn(
                    "rounded-md px-3 py-2 text-sm transition-colors hover:bg-muted",
                    isActive(item.href) ? "bg-primary/10 text-foreground" : "text-muted-foreground",
                  )}
                  aria-current={isActive(item.href) ? "page" : undefined}
                >
                  {item.label}
                </Link>
              ))}
              {session ? (
                <Link
                  href="/dashboard"
                  onClick={() => setOpen(false)}
                  className="rounded-md px-3 py-2 text-sm text-muted-foreground transition-colors hover:bg-muted"
                >
                  Dashboard
                </Link>
              ) : null}
              <Link
                href="/login"
                onClick={() => setOpen(false)}
                className="rounded-md px-3 py-2 text-sm text-muted-foreground transition-colors hover:bg-muted"
              >
                Login
              </Link>
              <Link
                href="/signup"
                onClick={() => setOpen(false)}
                className={cn(buttonVariants({ size: "sm" }), "mt-2 justify-center")}
              >
                Get Started
              </Link>
            </div>
          </nav>
        </>
      ) : null}
    </header>
  );
}

export function RiskDisclaimer({ className }: { className?: string }) {
  return (
    <p className={cn("text-sm leading-6 text-muted-foreground", className)}>
      Cryptocurrency trading involves financial risk. Losses are possible, and automated trading does not guarantee
      profits. Past performance does not guarantee future results.
    </p>
  );
}

export function PublicFooter() {
  return (
    <footer className="border-t border-border bg-card/40">
      <div className="mx-auto w-full max-w-6xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="grid gap-10 md:grid-cols-[1.5fr_1fr_1fr]">
          <div>
            <BrandMark />
            <p className="mt-4 max-w-sm text-sm leading-6 text-muted-foreground">
              7T builds practical technology products through software engineering, AI, and automation. Its current
              product automates Binance Spot trading.
            </p>
            <RiskDisclaimer className="mt-4" />
          </div>
          <div>
            <h2 className="text-sm font-semibold">Website</h2>
            <ul className="mt-4 space-y-2 text-sm text-muted-foreground">
              <li><Link className="hover:text-foreground" href="/">Home</Link></li>
              <li><Link className="hover:text-foreground" href="/about">About</Link></li>
              <li><Link className="hover:text-foreground" href="/pricing">Pricing</Link></li>
              <li><Link className="hover:text-foreground" href="/contact">Contact</Link></li>
              <li><Link className="hover:text-foreground" href="/login">Login</Link></li>
              <li><Link className="hover:text-foreground" href="/signup">Sign Up</Link></li>
            </ul>
          </div>
          <div>
            <h2 className="text-sm font-semibold">Legal</h2>
            <ul className="mt-4 space-y-2 text-sm text-muted-foreground">
              <li><Link className="hover:text-foreground" href="/terms">Terms of Service</Link></li>
              <li><Link className="hover:text-foreground" href="/privacy">Privacy Policy</Link></li>
              <li><Link className="hover:text-foreground" href="/risk-disclosure">Risk Disclosure</Link></li>
            </ul>
          </div>
        </div>
        <p className="mt-10 border-t border-border pt-6 text-xs text-muted-foreground">
          © {new Date().getFullYear()} {siteConfig.name}. Automated spot trading carries financial risk.
        </p>
      </div>
    </footer>
  );
}

export function MarketingSection({
  id,
  eyebrow,
  title,
  description,
  children,
  className,
}: {
  id?: string;
  eyebrow?: string;
  title?: string;
  description?: string;
  children?: ReactNode;
  className?: string;
}) {
  return (
    <section id={id} className={cn("scroll-mt-20 py-16 md:py-24", className)}>
      <div className="mx-auto w-full max-w-6xl px-4 sm:px-6 lg:px-8">
        {eyebrow ? <p className="mb-3 text-sm font-medium uppercase tracking-[0.2em] text-accent">{eyebrow}</p> : null}
        {title ? <h2 className="max-w-3xl text-3xl font-semibold tracking-tight md:text-4xl">{title}</h2> : null}
        {description ? <p className="mt-4 max-w-3xl text-base leading-7 text-muted-foreground md:text-lg">{description}</p> : null}
        {children}
      </div>
    </section>
  );
}

export function FeatureCard({ title, description }: { title: string; description: string }) {
  return (
    <Card className="h-full border-border/80 bg-card/60">
      <CardHeader>
        <CardTitle className="text-base">{title}</CardTitle>
      </CardHeader>
      <CardContent>
        <p className="text-sm leading-6 text-muted-foreground">{description}</p>
      </CardContent>
    </Card>
  );
}

export function StepCard({ number, title, children }: { number: number; title: string; children: ReactNode }) {
  return (
    <Card className="h-full border-border/80 bg-card/60">
      <CardHeader className="gap-4">
        <span className="grid h-10 w-10 place-items-center rounded-full border border-primary/40 bg-primary/10 text-sm font-semibold text-primary">
          {number}
        </span>
        <CardTitle className="text-lg">{title}</CardTitle>
      </CardHeader>
      <CardContent className="text-sm leading-6 text-muted-foreground">{children}</CardContent>
    </Card>
  );
}

export function HeroPreview() {
  return (
    <Card className="w-full overflow-hidden border-border/80 bg-card/70 shadow-2xl shadow-black/20">
      <div className="flex items-center justify-between border-b border-border px-4 py-3">
        <div className="flex items-center gap-2">
          <span className="h-2 w-2 rounded-full bg-accent motion-safe:animate-pulse" />
          <span className="text-sm font-medium">Illustrative trading workspace</span>
        </div>
        <Badge variant="neutral">Preview</Badge>
      </div>
      <CardContent className="grid gap-4 p-4 sm:p-5">
        <div className="rounded-lg border border-border bg-background/60 p-4">
          <div className="mb-3 flex items-center justify-between text-xs text-muted-foreground">
            <span>Market monitoring</span>
            <span>Automated</span>
          </div>
          <svg viewBox="0 0 420 120" className="h-28 w-full" role="img" aria-label="Illustrative market chart">
            <path d="M0 92 C40 84, 62 100, 98 74 S164 44, 200 62 S266 34, 306 48 S372 20, 420 28" fill="none" stroke="currentColor" strokeWidth="2" className="text-primary" />
            <path d="M0 104 L420 104" fill="none" stroke="currentColor" strokeWidth="1" className="text-border" />
          </svg>
        </div>
        <div className="grid gap-3 sm:grid-cols-2">
          <div className="rounded-lg border border-border bg-background/60 p-4">
            <p className="text-xs text-muted-foreground">Exchange</p>
            <p className="mt-1 text-sm font-medium">Binance Spot</p>
          </div>
          <div className="rounded-lg border border-border bg-background/60 p-4">
            <p className="text-xs text-muted-foreground">Configuration</p>
            <p className="mt-1 text-sm font-medium">Managed by 7T</p>
          </div>
          <div className="rounded-lg border border-border bg-background/60 p-4">
            <p className="text-xs text-muted-foreground">Strategy</p>
            <p className="mt-1 text-sm font-medium">Buy Low &amp; Sell High</p>
          </div>
          <div className="rounded-lg border border-border bg-background/60 p-4">
            <p className="text-xs text-muted-foreground">Activity data</p>
            <p className="mt-1 text-sm font-medium">Illustrative only</p>
          </div>
        </div>
        <div className="flex items-center gap-2 rounded-lg border border-primary/30 bg-primary/10 p-3 text-sm text-foreground">
          <Check className="h-4 w-4 text-primary" />
          Automated spot orders execute on the user&apos;s connected Binance account.
        </div>
        <Link href="/#how-it-works" className={cn(buttonVariants({ variant: "outline", size: "sm" }), "justify-center")}>
          See how it works <ArrowRight className="h-4 w-4" />
        </Link>
      </CardContent>
    </Card>
  );
}
