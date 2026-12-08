import type { ReactNode } from "react";
import Link from "next/link";
import { BrandMark } from "@/components/marketing";

export default function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <div className="grid min-h-screen bg-background lg:grid-cols-2">
      <div className="hidden flex-col justify-between border-r border-border bg-card/40 p-10 lg:flex">
        <BrandMark />
        <div>
          <h1 className="text-3xl font-semibold tracking-tight">One account. Every 7T product.</h1>
          <p className="mt-4 max-w-md text-sm leading-6 text-muted-foreground">
            Sign in once to manage your products, subscriptions, payments, and profile from a single secure place.
          </p>
        </div>
        <p className="text-xs text-muted-foreground">© {new Date().getFullYear()} 7T — Somalia Tech</p>
      </div>
      <div className="flex items-center justify-center px-4 py-12 sm:px-6">
        <div className="w-full max-w-md">
          <div className="mb-8 lg:hidden">
            <BrandMark />
          </div>
          {children}
          <p className="mt-8 text-center text-sm text-muted-foreground">
            <Link href="/" className="hover:text-foreground">
              Back to 7T website
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
