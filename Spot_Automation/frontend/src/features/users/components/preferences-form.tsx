"use client";

import { useEffect, useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Select } from "@/components/ui/input";
import { useUpdatePreferences } from "../hooks";
import type { UserPreferences } from "../types";

export function PreferencesForm({ preferences }: { preferences: UserPreferences }) {
  const [form, setForm] = useState<UserPreferences>(preferences);
  const [message, setMessage] = useState("");
  const update = useUpdatePreferences();

  useEffect(() => setForm(preferences), [preferences]);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage("");
    update.mutate(form, {
      onSuccess: () => setMessage("Preferences saved."),
      onError: (error) => setMessage(error instanceof Error ? error.message : "Could not save preferences."),
    });
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Preferences</CardTitle>
      </CardHeader>
      <CardContent>
        <form className="space-y-4" onSubmit={handleSubmit}>
          <label className="block space-y-2 text-sm">
            <span className="font-medium">Language</span>
            <Select value={form.language} onChange={(event) => setForm({ ...form, language: event.target.value })}>
              <option value="en">English</option>
              <option value="so">Somali</option>
            </Select>
          </label>
          <label className="block space-y-2 text-sm">
            <span className="font-medium">Timezone</span>
            <Input value={form.timezone} onChange={(event) => setForm({ ...form, timezone: event.target.value })} required />
          </label>
          <label className="block space-y-2 text-sm">
            <span className="font-medium">Theme</span>
            <Select value={form.theme} onChange={(event) => setForm({ ...form, theme: event.target.value })}>
              <option value="dark">Dark</option>
              <option value="light">Light</option>
            </Select>
          </label>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              className="h-4 w-4 accent-emerald-500"
              checked={form.notifications.email}
              onChange={(event) =>
                setForm({ ...form, notifications: { ...form.notifications, email: event.target.checked } })
              }
            />
            Email notifications
          </label>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              className="h-4 w-4 accent-emerald-500"
              checked={form.notifications.in_app}
              onChange={(event) =>
                setForm({ ...form, notifications: { ...form.notifications, in_app: event.target.checked } })
              }
            />
            In-app notifications
          </label>
          {message ? <p className="text-sm text-muted-foreground">{message}</p> : null}
          <Button type="submit" disabled={update.isPending}>
            {update.isPending ? "Saving…" : "Save preferences"}
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}
