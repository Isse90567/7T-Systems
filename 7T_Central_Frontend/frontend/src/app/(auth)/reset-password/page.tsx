"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AuthCard, AuthForm, AuthNotice, PasswordInput } from "@/components/auth";
import { supabase } from "@/lib/supabase";

export default function ResetPasswordPage() {
  const router = useRouter();
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    if (!supabase) {
      setError("Authentication is not configured. Please contact support.");
      return;
    }
    // Supabase parses the recovery token from the URL and emits a session.
    void supabase.auth.getSession().then(() => setReady(true));
    const { data } = supabase.auth.onAuthStateChange(() => setReady(true));
    return () => data.subscription.unsubscribe();
  }, []);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    if (password.length < 8) {
      setError("Password must be at least 8 characters.");
      return;
    }
    if (password !== confirm) {
      setError("Passwords do not match.");
      return;
    }
    if (!supabase) return;
    const { error: updateError } = await supabase.auth.updateUser({ password });
    if (updateError) {
      setError(updateError.message);
      return;
    }
    await supabase.auth.signOut();
    router.replace("/login?reset=success");
  }

  return (
    <AuthCard
      title="Choose a new password"
      description="Enter and confirm your new password to regain access."
      footer={
        <p>
          <Link href="/login" className="hover:text-foreground">
            Back to sign in
          </Link>
        </p>
      }
    >
      {error ? <AuthNotice tone="error">{error}</AuthNotice> : null}
      <AuthForm onSubmit={handleSubmit} submitLabel="Update password" loading={false} disabled={!ready}>
        <div className="space-y-1.5">
          <label htmlFor="password" className="text-sm font-medium">New password</label>
          <PasswordInput id="password" value={password} onChange={setPassword} autoComplete="new-password" />
        </div>
        <div className="space-y-1.5">
          <label htmlFor="confirm" className="text-sm font-medium">Confirm password</label>
          <PasswordInput id="confirm" value={confirm} onChange={setConfirm} autoComplete="new-password" />
        </div>
      </AuthForm>
    </AuthCard>
  );
}
