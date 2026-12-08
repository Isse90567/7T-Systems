"use client";

import { EmptyState, ErrorState, LoadingState } from "@/components/data-state";
import { DetailList } from "@/components/detail-list";
import { PageHeader } from "@/components/page-header";
import { StatusBadge } from "@/components/status-badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { formatDate } from "@/lib/format";
import { PreferencesForm } from "@/features/users/components/preferences-form";
import { ProfileForm } from "@/features/users/components/profile-form";
import { useAccount, usePreferences, useProfile } from "@/features/users/hooks";

export default function UsersPage() {
  const profileQuery = useProfile();
  const accountQuery = useAccount();
  const preferencesQuery = usePreferences();

  return (
    <>
      <PageHeader title="Account & preferences" description="Manage your personal profile and notification settings." />

      <Card className="mb-6">
        <CardHeader>
          <CardTitle>Account</CardTitle>
        </CardHeader>
        <CardContent>
          {accountQuery.isPending ? (
            <LoadingState rows={2} />
          ) : accountQuery.isError ? (
            <ErrorState error={accountQuery.error} onRetry={() => void accountQuery.refetch()} />
          ) : accountQuery.data ? (
            <DetailList
              items={[
                { label: "User ID", value: accountQuery.data.user_id },
                { label: "Status", value: <StatusBadge value={accountQuery.data.account_status} /> },
                { label: "Created", value: formatDate(accountQuery.data.created_at) },
                { label: "Updated", value: formatDate(accountQuery.data.updated_at) },
              ]}
            />
          ) : (
            <EmptyState title="No account details" />
          )}
        </CardContent>
      </Card>

      <div className="grid gap-4 lg:grid-cols-2">
        {profileQuery.isPending ? (
          <LoadingState label="Loading profile…" rows={4} />
        ) : profileQuery.isError ? (
          <ErrorState error={profileQuery.error} onRetry={() => void profileQuery.refetch()} />
        ) : profileQuery.data ? (
          <ProfileForm profile={profileQuery.data} />
        ) : (
          <EmptyState title="No profile found" />
        )}

        {preferencesQuery.isPending ? (
          <LoadingState label="Loading preferences…" rows={4} />
        ) : preferencesQuery.isError ? (
          <ErrorState error={preferencesQuery.error} onRetry={() => void preferencesQuery.refetch()} />
        ) : preferencesQuery.data ? (
          <PreferencesForm preferences={preferencesQuery.data} />
        ) : (
          <EmptyState title="No preferences found" />
        )}
      </div>
    </>
  );
}
