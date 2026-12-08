"use client";

import { useState, type FormEvent } from "react";
import { Trash2 } from "lucide-react";
import { ConfirmDialog } from "@/components/confirm-dialog";
import { StatusBadge } from "@/components/status-badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { useDeleteAccount, useUpdateAccount } from "../hooks";
import type { ExchangeAccount } from "../types";
import { CredentialForm } from "./credential-form";
import { ConnectionPanel } from "./connection-panel";

export function AccountCard({ account, providerName }: { account: ExchangeAccount; providerName: string }) {
  const [name, setName] = useState(account.account_name);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [message, setMessage] = useState("");
  const update = useUpdateAccount(account.account_id);
  const remove = useDeleteAccount();

  function handleRename(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage("");
    update.mutate(
      { account_name: name },
      {
        onSuccess: () => setMessage("Account name updated."),
        onError: (error) => setMessage(error instanceof Error ? error.message : "Could not update account."),
      },
    );
  }

  return (
    <>
      <Card className="mb-4">
        <CardHeader className="flex flex-row items-start justify-between gap-3">
          <div>
            <CardTitle>{account.account_name}</CardTitle>
            <p className="mt-1 text-sm text-muted-foreground">
              {providerName} · Connected {account.created_at ? new Date(account.created_at).toLocaleDateString() : "—"}
            </p>
          </div>
          <div className="flex items-center gap-2">
            <StatusBadge value={account.connection_status ?? "PENDING"} />
            <Button variant="ghost" size="icon" aria-label="Delete account" onClick={() => setConfirmDelete(true)}>
              <Trash2 className="h-4 w-4 text-destructive" />
            </Button>
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          <form className="flex flex-wrap items-end gap-2" onSubmit={handleRename}>
            <label className="min-w-[200px] flex-1 space-y-2 text-sm">
              <span className="font-medium">Account name</span>
              <Input value={name} onChange={(event) => setName(event.target.value)} required />
            </label>
            <Button type="submit" variant="outline" size="sm" disabled={update.isPending}>
              Save name
            </Button>
          </form>
          {message ? <p className="text-sm text-muted-foreground">{message}</p> : null}
          <CredentialForm accountId={account.account_id} />
          <ConnectionPanel accountId={account.account_id} />
        </CardContent>
      </Card>
      <ConfirmDialog
        open={confirmDelete}
        title="Disconnect this account?"
        description="The account and its stored credentials will be removed. This cannot be undone."
        confirmLabel="Disconnect"
        loading={remove.isPending}
        onCancel={() => setConfirmDelete(false)}
        onConfirm={() =>
          remove.mutate(account.account_id, { onSuccess: () => setConfirmDelete(false) })
        }
      />
    </>
  );
}
