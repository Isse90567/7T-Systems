"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { AlertCircle, CheckCircle2, Copy, Link2, Unplug, Wallet as WalletIcon } from "lucide-react";
import { PageHeader } from "@/components/page-header";
import { LoadingState, ErrorState } from "@/components/data-state";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { formatDate, formatNumber } from "@/lib/format";
import { tradingApi } from "@/features/trading/api";
import { useBalance, useWallet } from "@/features/trading/hooks";
import { connectProvider, signWalletMessage } from "./signing";

export function WalletView() {
  const queryClient = useQueryClient();
  const wallet = useWallet();
  const connected = wallet.data?.wallet_status === "CONNECTED";
  const balance = useBalance(connected);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const connect = useMutation({
    mutationFn: async () => {
      setError("");
      setNotice("");
      const { provider, address } = await connectProvider();
      const challenge = await tradingApi.wallet(address);
      if (!challenge.data.challenge) throw new Error("Wallet challenge was not issued.");
      const signature = await signWalletMessage(provider, challenge.data.challenge.message);
      return (
        await tradingApi.connectWallet({
          wallet_address: address,
          challenge_token: challenge.data.challenge.token,
          signature,
        })
      ).data;
    },
    onSuccess: () => {
      setNotice("Wallet verified and connected.");
      void queryClient.invalidateQueries({ queryKey: ["trading"] });
    },
    onError: (cause: Error) => setError(cause.message),
  });

  const disconnect = useMutation({
    mutationFn: async () => (await tradingApi.disconnectWallet()).data,
    onSuccess: () => {
      setNotice("Wallet disconnected. Auto trading was disabled.");
      void queryClient.invalidateQueries({ queryKey: ["trading"] });
    },
    onError: (cause: Error) => setError(cause.message),
  });

  if (wallet.isPending) return <LoadingState label="Loading wallet…" />;
  if (wallet.isError) return <ErrorState error={wallet.error} onRetry={() => void wallet.refetch()} />;

  const address = wallet.data?.wallet_address;

  return (
    <div>
      <PageHeader
        title="Wallet"
        description="Connect a Solana wallet with a signed challenge. 7T never receives or stores your private keys."
        actions={
          connected ? (
            <Button variant="outline" onClick={() => disconnect.mutate()} disabled={disconnect.isPending}>
              <Unplug className="h-4 w-4" />
              Disconnect
            </Button>
          ) : (
            <Button onClick={() => connect.mutate()} disabled={connect.isPending}>
              <Link2 className="h-4 w-4" />
              {connect.isPending ? "Waiting for wallet…" : "Connect wallet"}
            </Button>
          )
        }
      />

      {error ? (
        <Card className="mb-4 border-destructive/40 bg-destructive/10 p-3 text-sm text-destructive">
          <span className="flex items-center gap-2">
            <AlertCircle className="h-4 w-4" />
            {error}
          </span>
        </Card>
      ) : null}
      {notice ? (
        <Card className="mb-4 border-emerald-500/40 bg-emerald-500/10 p-3 text-sm text-emerald-300">
          <span className="flex items-center gap-2">
            <CheckCircle2 className="h-4 w-4" />
            {notice}
          </span>
        </Card>
      ) : null}

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <WalletIcon className="h-4 w-4" />
              Connection
            </CardTitle>
            <CardDescription>Only a verified wallet can approve BUY transactions.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4 text-sm">
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Status</span>
              <Badge variant={connected ? "success" : "neutral"}>
                {connected ? "Connected" : "Disconnected"}
              </Badge>
            </div>
            <div className="space-y-1">
              <span className="text-muted-foreground">Address</span>
              <div className="flex items-center gap-2 font-mono text-xs">
                <span className="truncate">{address ?? "No wallet connected"}</span>
                {address ? (
                  <Button
                    variant="ghost"
                    size="icon"
                    aria-label="Copy address"
                    onClick={() => void navigator.clipboard.writeText(address)}
                  >
                    <Copy className="h-3.5 w-3.5" />
                  </Button>
                ) : null}
              </div>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Connected at</span>
              <span>{formatDate(wallet.data?.connected_at)}</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Auto trading</span>
              <Badge variant={wallet.data?.auto_trading_enabled ? "success" : "neutral"}>
                {wallet.data?.auto_trading_enabled ? "Enabled" : "Disabled"}
              </Badge>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>SOL Balance</CardTitle>
            <CardDescription>Used for swap size, network fees, and balance checks.</CardDescription>
          </CardHeader>
          <CardContent>
            {!connected ? (
              <p className="text-sm text-muted-foreground">Connect a wallet to load its balance.</p>
            ) : balance.isPending ? (
              <p className="text-sm text-muted-foreground">Loading balance…</p>
            ) : balance.isError ? (
              <p className="text-sm text-destructive">Could not read the balance from Solana.</p>
            ) : (
              <div>
                <p className="text-3xl font-semibold">{formatNumber(balance.data?.sol, 4)} SOL</p>
                <p className="mt-1 text-xs text-muted-foreground">{balance.data?.lamports.toLocaleString()} lamports</p>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
