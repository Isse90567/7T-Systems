"use client";

import { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { tradingApi } from "./api";
import type { Execution } from "./types";
import { connectProvider, signSerializedTransaction } from "@/features/wallet/signing";

export function ApproveButton({ execution }: { execution: Execution }) {
  const queryClient = useQueryClient();
  const [state, setState] = useState<"idle" | "preparing" | "signing" | "submitting" | "done">("idle");
  const [error, setError] = useState("");

  if (!["AWAITING_APPROVAL", "AWAITING_SIGNATURE"].includes(execution.status)) return null;

  async function approve() {
    setError("");
    try {
      setState("preparing");
      const prepared = await tradingApi.approve(execution.id, {});
      if (prepared.data.transaction_signature) {
        setState("done");
        await queryClient.invalidateQueries({ queryKey: ["trading"] });
        return;
      }
      if (!prepared.data.unsigned_transaction || !prepared.data.approval_token) {
        throw new Error("The prepared swap did not include a signable transaction.");
      }
      setState("signing");
      const { provider, address } = await connectProvider();
      if (address !== execution.wallet_address) {
        throw new Error("The connected wallet does not match the execution wallet.");
      }
      const signed = await signSerializedTransaction(provider, prepared.data.unsigned_transaction);
      setState("submitting");
      await tradingApi.approve(execution.id, {
        approval_token: prepared.data.approval_token,
        signed_transaction: signed,
      });
      setState("done");
      await queryClient.invalidateQueries({ queryKey: ["trading"] });
    } catch (cause) {
      setState("idle");
      setError(cause instanceof Error ? cause.message : "Approval failed.");
    }
  }

  return (
    <div className="flex flex-col items-end gap-1">
      <Button size="sm" onClick={() => void approve()} disabled={state !== "idle"}>
        {state === "idle" ? "Approve & sign" : null}
        {state === "preparing" ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : null}
        {state === "preparing" ? "Preparing swap…" : null}
        {state === "signing" ? "Sign in wallet…" : null}
        {state === "submitting" ? "Submitting…" : null}
        {state === "done" ? <CheckCircle2 className="h-3.5 w-3.5" /> : null}
        {state === "done" ? "Submitted" : null}
      </Button>
      {error ? <span className="max-w-56 text-right text-xs text-destructive">{error}</span> : null}
    </div>
  );
}
