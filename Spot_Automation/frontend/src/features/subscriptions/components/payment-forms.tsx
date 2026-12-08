"use client";

import { useEffect, useState, type FormEvent } from "react";
import { BadgeCheck, Send } from "lucide-react";
import { DetailList } from "@/components/detail-list";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { formatNumber, titleCase } from "@/lib/format";
import { useCreatePayment, useVerifyPayment } from "../hooks";
import { paymentId as getPaymentId, type Payment } from "../types";

export function PaymentForms({ subscriptionId }: { subscriptionId?: string }) {
  const [targetSubscription, setTargetSubscription] = useState(subscriptionId ?? "");
  const [installment, setInstallment] = useState(1);
  const [instructions, setInstructions] = useState<Payment | null>(null);
  const [verifyPaymentId, setVerifyPaymentId] = useState("");
  const [hash, setHash] = useState("");
  const [message, setMessage] = useState("");
  const createPayment = useCreatePayment();
  const verify = useVerifyPayment(verifyPaymentId);

  useEffect(() => {
    if (subscriptionId) setTargetSubscription(subscriptionId);
  }, [subscriptionId]);

  async function handleInstructions(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage("");
    try {
      const result = await createPayment.mutateAsync({
        subscription_id: targetSubscription,
        installment_number: installment,
      });
      setInstructions(result.data);
      setVerifyPaymentId(getPaymentId(result.data));
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Could not generate payment instructions.");
    }
  }

  return (
    <div className="mb-6 grid gap-4 lg:grid-cols-2">
      <Card>
        <CardHeader>
          <CardTitle>Payment instructions</CardTitle>
          <CardDescription>Generate BSC USDT transfer details for an installment.</CardDescription>
        </CardHeader>
        <CardContent>
          <form className="grid gap-3 sm:grid-cols-[2fr_1fr_auto] sm:items-end" onSubmit={(event) => void handleInstructions(event)}>
            <label className="space-y-2 text-sm">
              <span className="font-medium">Subscription ID</span>
              <Input value={targetSubscription} onChange={(event) => setTargetSubscription(event.target.value)} required />
            </label>
            <label className="space-y-2 text-sm">
              <span className="font-medium">Installment</span>
              <Input
                type="number"
                min={1}
                value={installment}
                onChange={(event) => setInstallment(Number(event.target.value))}
                required
              />
            </label>
            <Button type="submit" disabled={createPayment.isPending}>
              <Send className="h-4 w-4" />
              {createPayment.isPending ? "Generating…" : "Generate"}
            </Button>
          </form>
          {instructions ? (
            <div className="mt-4">
              <DetailList
                items={[
                  { label: "Amount", value: `${formatNumber(instructions.amount)} ${instructions.currency ?? "USDT"}` },
                  { label: "Network", value: instructions.network ?? "BSC" },
                  { label: "Receiving address", value: instructions.receiving_address },
                  { label: "Token contract", value: instructions.token_contract },
                  { label: "Payment ID", value: getPaymentId(instructions) },
                  { label: "Status", value: titleCase(instructions.status ?? instructions.payment_status) },
                ]}
              />
            </div>
          ) : null}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Verify transaction</CardTitle>
          <CardDescription>The backend verifies the BSC transaction before activating access.</CardDescription>
        </CardHeader>
        <CardContent>
          <form
            className="space-y-3"
            onSubmit={(event) => {
              event.preventDefault();
              setMessage("");
              verify.mutate(hash, {
                onSuccess: (result) => setMessage(`Transaction submitted: ${titleCase(result.data.status ?? result.data.payment_status)}`),
                onError: (error) => setMessage(error instanceof Error ? error.message : "Verification failed."),
              });
            }}
          >
            <label className="block space-y-2 text-sm">
              <span className="font-medium">Payment ID</span>
              <Input value={verifyPaymentId} onChange={(event) => setVerifyPaymentId(event.target.value)} required />
            </label>
            <label className="block space-y-2 text-sm">
              <span className="font-medium">Transaction hash</span>
              <Input
                placeholder="0x…"
                value={hash}
                onChange={(event) => setHash(event.target.value)}
                required
              />
            </label>
            <Button type="submit" variant="outline" disabled={verify.isPending}>
              <BadgeCheck className="h-4 w-4" />
              {verify.isPending ? "Submitting…" : "Submit for verification"}
            </Button>
          </form>
          {message ? <p className="mt-3 text-sm text-muted-foreground">{message}</p> : null}
        </CardContent>
      </Card>
    </div>
  );
}
