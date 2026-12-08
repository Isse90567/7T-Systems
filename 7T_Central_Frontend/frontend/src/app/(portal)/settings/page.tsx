"use client";

import { useEffect, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { LogOut } from "lucide-react";
import { PageHeader } from "@/components/page-header";
import { AuthNotice } from "@/components/auth";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Select } from "@/components/ui/input";
import { readProfileMetadata } from "@/features/profile/metadata";
import { supabase } from "@/lib/supabase";
import { useAuthStore } from "@/stores/auth-store";

const LANGUAGES = [
  { value: "en", label: "English" },
  { value: "so", label: "Somali" },
  { value: "ar", label: "Arabic" },
];

const TIMEZONES = ["UTC", "Africa/Mogadishu", "Africa/Nairobi", "Africa/Cairo", "Europe/London", "Europe/Berlin", "Asia/Dubai", "Asia/Riyadh", "America/New_York", "America/Los_Angeles"];

export default function SettingsPage() {
  const router = useRouter();
  const session = useAuthStore((state) => state.session);
  const updateMetadata = useAuthStore((state) => state.updateMetadata);
  const clear = useAuthStore((state) => state.clear);
  const profile = readProfileMetadata(session?.user.user_metadata);
  const [language, setLanguage] = useState(profile.language || "en");
  const [timezone, setTimezone] = useState(profile.timezone || "UTC");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  useEffect(() => {
    const current = readProfileMetadata(session?.user.user_metadata);
    setLanguage(current.language || "en");
    setTimezone(current.timezone || "UTC");
  }, [session?.user.user_metadata]);

  async function savePreferences(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setSuccess(null);
    if (!supabase) {
      setError("Authentication is not configured. Please contact support.");
      return;
    }
    setSaving(true);
    const { error: updateError } = await supabase.auth.updateUser({ data: { language, timezone } });
    setSaving(false);
    if (updateError) {
      setError(updateError.message);
      return;
    }
    updateMetadata({ language, timezone });
    setSuccess("Preferences saved.");
  }

  async function signOut() {
    await supabase?.auth.signOut();
    clear();
    router.replace("/login");
  }

  return (
    <>
      <PageHeader title="Settings" description="Account details and preferences." />

      {error ? <AuthNotice tone="error">{error}</AuthNotice> : null}
      {success ? <AuthNotice tone="success">{success}</AuthNotice> : null}

      <div className="grid gap-4">
        <Card className="border-border/80 bg-card/60">
          <CardHeader>
            <CardTitle className="text-base">Account</CardTitle>
          </CardHeader>
          <CardContent className="grid gap-3 text-sm sm:grid-cols-2">
            <div>
              <p className="text-muted-foreground">Email</p>
              <p className="break-all">{session?.user.email}</p>
            </div>
            <div>
              <p className="text-muted-foreground">User ID</p>
              <p className="break-all font-mono text-xs">{session?.user.id}</p>
            </div>
          </CardContent>
        </Card>

        <Card className="border-border/80 bg-card/60">
          <CardHeader>
            <CardTitle className="text-base">Preferences</CardTitle>
          </CardHeader>
          <CardContent>
            <form className="grid gap-4 sm:grid-cols-2" onSubmit={savePreferences}>
              <div className="space-y-1.5">
                <label htmlFor="language" className="text-sm font-medium">Language</label>
                <Select id="language" value={language} onChange={(e) => setLanguage(e.target.value)}>
                  {LANGUAGES.map((item) => (
                    <option key={item.value} value={item.value}>{item.label}</option>
                  ))}
                </Select>
              </div>
              <div className="space-y-1.5">
                <label htmlFor="timezone" className="text-sm font-medium">Timezone</label>
                <Select id="timezone" value={timezone} onChange={(e) => setTimezone(e.target.value)}>
                  {TIMEZONES.map((item) => (
                    <option key={item} value={item}>{item}</option>
                  ))}
                </Select>
              </div>
              <div className="sm:col-span-2">
                <Button type="submit" disabled={saving}>{saving ? "Saving…" : "Save preferences"}</Button>
              </div>
            </form>
          </CardContent>
        </Card>

        <Card className="border-border/80 bg-card/60">
          <CardHeader>
            <CardTitle className="text-base">Session</CardTitle>
          </CardHeader>
          <CardContent>
            <Button type="button" variant="outline" onClick={signOut}>
              <LogOut className="mr-2 h-4 w-4" /> Sign out
            </Button>
          </CardContent>
        </Card>
      </div>
    </>
  );
}
