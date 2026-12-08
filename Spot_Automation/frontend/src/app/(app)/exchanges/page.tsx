"use client";

import { useState } from "react";
import { EmptyState, ErrorState, LoadingState } from "@/components/data-state";
import { PageHeader } from "@/components/page-header";
import { Pagination } from "@/components/pagination";
import { StatusBadge } from "@/components/status-badge";
import { Card } from "@/components/ui/card";
import { AccountCard } from "@/features/exchanges/components/account-card";
import { AccountForm } from "@/features/exchanges/components/account-form";
import { useExchangeAccounts, useProviders } from "@/features/exchanges/hooks";

export default function ExchangesPage() {
  const [page, setPage] = useState(1);
  const providersQuery = useProviders();
  const accountsQuery = useExchangeAccounts(page);
  const providers = providersQuery.data ?? [];
  const accounts = accountsQuery.data?.data ?? [];

  return (
    <>
      <PageHeader title="Exchanges" description="Connect exchange accounts, manage API credentials and monitor health." />

      <Card className="mb-6 p-5">
        <h2 className="mb-3 text-sm font-semibold">Supported providers</h2>
        {providersQuery.isPending ? (
          <LoadingState rows={2} />
        ) : providersQuery.isError ? (
          <ErrorState error={providersQuery.error} onRetry={() => void providersQuery.refetch()} />
        ) : providers.length === 0 ? (
          <EmptyState title="No providers available" description="Exchange providers appear here once configured." />
        ) : (
          <div className="flex flex-wrap gap-3">
            {providers.map((provider) => (
              <div key={provider.provider_id} className="flex items-center gap-2 rounded-md border border-border px-3 py-2">
                <span className="text-sm font-medium">{provider.name}</span>
                <StatusBadge value={provider.status ?? "ACTIVE"} />
              </div>
            ))}
          </div>
        )}
      </Card>

      <AccountForm providers={providers} />

      <h2 className="mb-3 text-base font-semibold">Connected accounts</h2>
      {accountsQuery.isPending ? (
        <LoadingState label="Loading exchange accounts…" rows={4} />
      ) : accountsQuery.isError ? (
        <ErrorState error={accountsQuery.error} onRetry={() => void accountsQuery.refetch()} />
      ) : accounts.length === 0 ? (
        <EmptyState title="No connected accounts" description="Connect an exchange account above to get started." />
      ) : (
        accounts.map((account) => (
          <AccountCard
            key={account.account_id}
            account={account}
            providerName={providers.find((provider) => provider.provider_id === account.provider_id)?.name ?? "Exchange"}
          />
        ))
      )}
      <Pagination pagination={accountsQuery.data?.pagination ?? null} onPageChange={setPage} />
    </>
  );
}
