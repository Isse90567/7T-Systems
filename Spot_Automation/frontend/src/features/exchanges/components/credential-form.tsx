"use client";

import { useState, type FormEvent } from "react";
import { KeyRound, Trash2 } from "lucide-react";
import { StatusBadge } from "@/components/status-badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useCredentialStatus, useDeleteCredentials, useSaveCredentials } from "../hooks";
import { formatDate } from "@/lib/format";

export function CredentialForm({ accountId }: { accountId: string }) {
  const [apiKey, setApiKey] = useState("");
  const [apiSecret, setApiSecret] = useState("");
  const [message, setMessage] = useState("");
  const statusQuery = useCredentialStatus(accountId);
  const save = useSaveCredentials(accountId);
  const remove = useDeleteCredentials(accountId);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage("");
    try {
      await save.mutateAsync({ api_key: apiKey, api_secret: apiSecret });
      setApiKey("");
      setApiSecret("");
      setMessage("Credentials saved. The stored secrets cannot be viewed again.");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Could not save credentials.");
    }
  }

  return (
    <div className="rounded-md border border-border bg-background/40 p-4">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <h4 className="flex items-center gap-2 text-sm font-medium">
          <KeyRound className="h-4 w-4" />
          API credentials
        </h4>
        <StatusBadge value={statusQuery.data?.credential_status ?? (statusQuery.data?.has_credentials ? "PRESENT" : "MISSING")} />
      </div>
      <p className="mb-3 text-xs text-muted-foreground">
        Stored secrets are hidden. Submit new values to replace them. Last validated:{" "}
        {formatDate(statusQuery.data?.last_validated_at)}.
      </p>
      <form className="grid gap-3 sm:grid-cols-2" onSubmit={(event) => void handleSubmit(event)}>
        <Input
          type="password"
          autoComplete="off"
          placeholder="API key"
          aria-label="API key"
          value={apiKey}
          onChange={(event) => setApiKey(event.target.value)}
          required
        />
        <Input
          type="password"
          autoComplete="off"
          placeholder="API secret"
          aria-label="API secret"
          value={apiSecret}
          onChange={(event) => setApiSecret(event.target.value)}
          required
        />
        <div className="flex flex-wrap gap-2 sm:col-span-2">
          <Button type="submit" size="sm" disabled={save.isPending}>
            {save.isPending ? "Saving…" : "Save credentials"}
          </Button>
          <Button
            type="button"
            size="sm"
            variant="outline"
            disabled={remove.isPending}
            onClick={() => {
              setMessage("");
              remove.mutate(undefined, {
                onSuccess: () => setMessage("Stored credentials removed."),
                onError: (error) => setMessage(error instanceof Error ? error.message : "Could not remove credentials."),
              });
            }}
          >
            <Trash2 className="h-4 w-4" />
            Remove
          </Button>
        </div>
      </form>
      {message ? <p className="mt-3 text-sm text-muted-foreground">{message}</p> : null}
    </div>
  );
}
