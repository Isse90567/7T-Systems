"use client";

import { useEffect, useState, type ReactNode } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Menu, X } from "lucide-react";
import { Button, buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { siteConfig } from "@/config/site";
import { cn } from "@/lib/utils";
import { useAuthStore } from "@/stores/auth-store";

const publicNav = [
  { label: "Home", href: "/" },
  { label: "Products", href: "/products" },
  { label: "About", href: "/about" },
  { label: "Social", href: "/social" },
  { label: "Help", href: "/help" },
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

  useEffect(() => setOpen(false), [pathname]);

  const isActive = (href: string) => pathname === href;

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
            <Link href="/dashboard" className={buttonVariants({ size: "sm" })}>
              Open Portal
            </Link>
          ) : (
            <>
              <Link href="/login" className={buttonVariants({ variant: "ghost", size: "sm" })}>
                Login
              </Link>
              <Link href="/signup" className={buttonVariants({ size: "sm" })}>
                Get Started
              </Link>
            </>
          )}
        </div>
        <Button
          type="button"
          variant="ghost"
          size="icon"
          className="ml-auto md:hidden"
          aria-label={open ? "Close navigation" : "Open navigation"}
          aria-expanded={open}
          onClick={() => setOpen((value) => !value)}
        >
          {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </Button>
      </div>
      {open ? (
        <nav className="border-b border-border bg-card p-4 shadow-lg md:hidden" aria-label="Mobile navigation">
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
              >
                {item.label}
              </Link>
            ))}
            {session ? (
              <Link href="/dashboard" onClick={() => setOpen(false)} className={cn(buttonVariants({ size: "sm" }), "mt-2 justify-center")}>
                Open Portal
              </Link>
            ) : (
              <Link href="/login" onClick={() => setOpen(false)} className={cn(buttonVariants({ size: "sm" }), "mt-2 justify-center")}>
                Login
              </Link>
            )}
          </div>
        </nav>
      ) : null}
    </header>
  );
}

export function PublicFooter() {
  return (
    <footer className="border-t border-border bg-card/40">
      <div className="mx-auto w-full max-w-6xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="grid gap-10 md:grid-cols-[1.5fr_1fr_1fr]">
          <div>
            <BrandMark />
            <p className="mt-4 max-w-sm text-sm leading-6 text-muted-foreground">{siteConfig.description}</p>
          </div>
          <div>
            <h2 className="text-sm font-semibold">Website</h2>
            <ul className="mt-4 space-y-2 text-sm text-muted-foreground">
              <li><Link className="hover:text-foreground" href="/">Home</Link></li>
              <li><Link className="hover:text-foreground" href="/products">Products</Link></li>
              <li><Link className="hover:text-foreground" href="/about">About</Link></li>
              <li><Link className="hover:text-foreground" href="/social">Social</Link></li>
              <li><Link className="hover:text-foreground" href="/help">Help &amp; Support</Link></li>
            </ul>
          </div>
          <div>
            <h2 className="text-sm font-semibold">Account</h2>
            <ul className="mt-4 space-y-2 text-sm text-muted-foreground">
              <li><Link className="hover:text-foreground" href="/login">Login</Link></li>
              <li><Link className="hover:text-foreground" href="/signup">Sign Up</Link></li>
              <li><Link className="hover:text-foreground" href="/dashboard">Portal</Link></li>
            </ul>
          </div>
        </div>
        <p className="mt-10 border-t border-border pt-6 text-xs text-muted-foreground">
          © {new Date().getFullYear()} {siteConfig.legalName}.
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
