"use client";

import Link from "next/link";
import { ArrowRight, Package, Wallet, UserRound } from "lucide-react";
import { PageHeader } from "@/components/page-header";
import { LoadingState } from "@/components/data-state";
import { Badge } from "@/components/ui/badge";
import { buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useProducts } from "@/features/catalog/hooks";
import { useSubscriptions } from "@/features/subscriptions/hooks";
import { isProfileComplete, missingProfileFields, readProfileMetadata } from "@/features/profile/metadata";
import { useAuthStore } from "@/stores/auth-store";
import { titleCase } from "@/lib/format";

export default function DashboardPage() {
  const session = useAuthStore((state) => state.session);
  const products = useProducts();
  const subscriptions = useSubscriptions();
  const profile = readProfileMetadata(session?.user.user_metadata);
  const complete = isProfileComplete(session?.user.user_metadata);
  const missing = missingProfileFields(session?.user.user_metadata);

  const subs = subscriptions.data ?? [];
  const active = subs.filter((sub) => sub.status === "ACTIVE");

  const displayName = profile.display_name || profile.full_name || session?.user.email || "there";

  return (
    <>
      <PageHeader
        title={`Welcome, ${displayName}`}
        description="Your 7T account at a glance."
        actions={
          <Link href="/my-products" className={buttonVariants({ size: "sm" })}>
            Browse products <ArrowRight className="h-4 w-4" />
          </Link>
        }
      />

      {!complete ? (
        <Card className="mb-6 border-accent/40 bg-accent/5">
          <CardContent className="flex flex-col gap-3 p-5 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <p className="font-medium">Complete your profile</p>
              <p className="text-sm text-muted-foreground">
                Add {missing.map((field) => titleCase(field.replace("_", " "))).join(", ")} so products can personalize your experience.
              </p>
            </div>
            <Link href="/profile" className={buttonVariants({ variant: "outline", size: "sm" })}>
              <UserRound className="h-4 w-4" /> Update profile
            </Link>
          </CardContent>
        </Card>
      ) : null}

      <div className="grid gap-4 sm:grid-cols-3">
        <Card className="border-border/80 bg-card/60">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">Products</CardTitle>
            <Package className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-semibold">{products.isLoading ? "…" : products.data?.length ?? 0}</p>
            <p className="text-xs text-muted-foreground">available in your account</p>
          </CardContent>
        </Card>
        <Card className="border-border/80 bg-card/60">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">Active subscriptions</CardTitle>
            <Wallet className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-semibold">{subscriptions.isLoading ? "…" : active.length}</p>
            <p className="text-xs text-muted-foreground">{subs.length} total records</p>
          </CardContent>
        </Card>
        <Card className="border-border/80 bg-card/60">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">Profile</CardTitle>
            <UserRound className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <Badge variant={complete ? "success" : "warning"}>{complete ? "Complete" : "Incomplete"}</Badge>
            <p className="mt-2 truncate text-xs text-muted-foreground">{session?.user.email}</p>
          </CardContent>
        </Card>
      </div>

      <Card className="mt-6 border-border/80 bg-card/60">
        <CardHeader>
          <CardTitle className="text-base">Recent subscriptions</CardTitle>
        </CardHeader>
        <CardContent>
          {subscriptions.isLoading ? (
            <LoadingState rows={2} />
          ) : subs.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              No subscriptions yet. Visit <Link href="/my-products" className="text-accent hover:underline">My Products</Link> to get started.
            </p>
          ) : (
            <ul className="divide-y divide-border">
              {subs.slice(0, 5).map((sub) => (
                <li key={sub.id} className="flex items-center justify-between gap-3 py-3">
                  <div>
                    <p className="text-sm font-medium">{sub.plan_snapshot?.name ?? sub.plan_id}</p>
                    <p className="text-xs text-muted-foreground">{sub.status}</p>
                  </div>
                  <Link href="/subscriptions" className="text-sm text-accent hover:underline">
                    Details
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>
    </>
  );
}
