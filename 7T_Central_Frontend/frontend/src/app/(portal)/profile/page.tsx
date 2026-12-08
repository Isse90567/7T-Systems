"use client";

import { useEffect, useState, type FormEvent } from "react";
import { PageHeader } from "@/components/page-header";
import { AuthNotice } from "@/components/auth";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Select } from "@/components/ui/input";
import { readProfileMetadata, REQUIRED_PROFILE_FIELDS, type ProfileMetadata } from "@/features/profile/metadata";
import { supabase } from "@/lib/supabase";
import { useAuthStore } from "@/stores/auth-store";
import { titleCase } from "@/lib/format";

const LANGUAGES = [
  { value: "en", label: "English" },
  { value: "so", label: "Somali" },
  { value: "ar", label: "Arabic" },
];

const TIMEZONES = [
  "UTC",
  "Africa/Mogadishu",
  "Africa/Nairobi",
  "Africa/Cairo",
  "Europe/London",
  "Europe/Berlin",
  "Asia/Dubai",
  "Asia/Riyadh",
  "America/New_York",
  "America/Los_Angeles",
];

export default function ProfilePage() {
  const session = useAuthStore((state) => state.session);
  const updateMetadata = useAuthStore((state) => state.updateMetadata);
  const [form, setForm] = useState<ProfileMetadata>(readProfileMetadata(session?.user.user_metadata));
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  useEffect(() => {
    setForm(readProfileMetadata(session?.user.user_metadata));
  }, [session?.user.user_metadata]);

  function setField<K extends keyof ProfileMetadata>(key: K, value: ProfileMetadata[K]) {
    setForm((current) => ({ ...current, [key]: value }));
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setSuccess(null);
    const missing = REQUIRED_PROFILE_FIELDS.filter((field) => !String(form[field] ?? "").trim());
    if (missing.length > 0) {
      setError(`Please complete: ${missing.map((field) => titleCase(field.replace("_", " "))).join(", ")}.`);
      return;
    }
    if (!supabase) {
      setError("Authentication is not configured. Please contact support.");
      return;
    }
    setSaving(true);
    const data: Record<string, unknown> = {
      full_name: form.full_name.trim(),
      display_name: form.display_name.trim(),
      avatar_url: form.avatar_url?.trim() || null,
      language: form.language,
      timezone: form.timezone,
      country: form.country.trim(),
      region: form.region.trim(),
    };
    const { error: updateError } = await supabase.auth.updateUser({ data });
    setSaving(false);
    if (updateError) {
      setError(updateError.message);
      return;
    }
    updateMetadata(data);
    setSuccess("Profile updated. Your details are shared across every 7T product.");
  }

  return (
    <>
      <PageHeader title="Profile" description="This information is part of your shared 7T identity." />

      {error ? <AuthNotice tone="error">{error}</AuthNotice> : null}
      {success ? <AuthNotice tone="success">{success}</AuthNotice> : null}

      <Card className="border-border/80 bg-card/60">
        <CardHeader>
          <CardTitle className="text-base">Personal details</CardTitle>
        </CardHeader>
        <CardContent>
          <form className="grid gap-4 sm:grid-cols-2" onSubmit={handleSubmit}>
            <div className="space-y-1.5">
              <label htmlFor="full_name" className="text-sm font-medium">Full name</label>
              <Input id="full_name" value={form.full_name} onChange={(e) => setField("full_name", e.target.value)} required />
            </div>
            <div className="space-y-1.5">
              <label htmlFor="display_name" className="text-sm font-medium">Display name</label>
              <Input id="display_name" value={form.display_name} onChange={(e) => setField("display_name", e.target.value)} required />
            </div>
            <div className="space-y-1.5 sm:col-span-2">
              <label htmlFor="avatar_url" className="text-sm font-medium">Avatar URL <span className="text-muted-foreground">(optional)</span></label>
              <Input id="avatar_url" type="url" placeholder="https://…" value={form.avatar_url ?? ""} onChange={(e) => setField("avatar_url", e.target.value)} />
            </div>
            <div className="space-y-1.5">
              <label htmlFor="language" className="text-sm font-medium">Language</label>
              <Select id="language" value={form.language} onChange={(e) => setField("language", e.target.value)} required>
                <option value="">Select language</option>
                {LANGUAGES.map((language) => (
                  <option key={language.value} value={language.value}>{language.label}</option>
                ))}
              </Select>
            </div>
            <div className="space-y-1.5">
              <label htmlFor="timezone" className="text-sm font-medium">Timezone</label>
              <Select id="timezone" value={form.timezone} onChange={(e) => setField("timezone", e.target.value)} required>
                <option value="">Select timezone</option>
                {TIMEZONES.map((timezone) => (
                  <option key={timezone} value={timezone}>{timezone}</option>
                ))}
              </Select>
            </div>
            <div className="space-y-1.5">
              <label htmlFor="country" className="text-sm font-medium">Country</label>
              <Input id="country" value={form.country} onChange={(e) => setField("country", e.target.value)} required />
            </div>
            <div className="space-y-1.5">
              <label htmlFor="region" className="text-sm font-medium">Region</label>
              <Input id="region" value={form.region} onChange={(e) => setField("region", e.target.value)} required />
            </div>
            <div className="sm:col-span-2">
              <Button type="submit" disabled={saving}>{saving ? "Saving…" : "Save profile"}</Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </>
  );
}
