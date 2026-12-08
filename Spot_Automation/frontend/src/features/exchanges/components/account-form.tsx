"use client";

import { useState, type FormEvent } from "react";
import { Plus } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Select } from "@/components/ui/input";
import { useCreateAccount } from "../hooks";
import type { ExchangeProvider } from "../types";

export function AccountForm({ providers }: { providers: ExchangeProvider[] }) {
  const [providerId, setProviderId] = useState("");
  const [accountName, setAccountName] = useState("");
  const [message, setMessage] = useState("");
  const createAccount = useCreateAccount();

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!providerId || !accountName.trim()) return;
    setMessage("");
    try {
      await createAccount.mutateAsync({ provider_id: providerId, account_name: accountName.trim() });
      setAccountName("");
      setMessage("Account connected. Add API credentials below to test the connection.");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Could not connect the account.");
    }
  }

  return (
    <Card className="mb-6">
      <CardHeader>
        <CardTitle>Connect an exchange account</CardTitle>
        <CardDescription>API keys are submitted directly to the backend and are never displayed.</CardDescription>
      </CardHeader>
      <CardContent>
        <form className="grid gap-3 sm:grid-cols-[2fr_2fr_auto] sm:items-end" onSubmit={(event) => void handleSubmit(event)}>
          <label className="space-y-2 text-sm">
            <span className="font-medium">Provider</span>
            <Select value={providerId} onChange={(event) => setProviderId(event.target.value)} required>
              <option value="">Select a provider</option>
              {providers.map((provider) => (
                <option key={provider.provider_id} value={provider.provider_id}>
                  {provider.name}
                </option>
              ))}
            </Select>
          </label>
          <label className="space-y-2 text-sm">
            <span className="font-medium">Account name</span>
            <Input
              placeholder="My Binance Account"
              value={accountName}
              onChange={(event) => setAccountName(event.target.value)}
              required
            />
          </label>
          <Button type="submit" disabled={createAccount.isPending || providers.length === 0}>
            <Plus className="h-4 w-4" />
            {createAccount.isPending ? "Connecting…" : "Connect"}
          </Button>
        </form>
        {message ? <p className="mt-3 text-sm text-muted-foreground">{message}</p> : null}
      </CardContent>
    </Card>
  );
}
