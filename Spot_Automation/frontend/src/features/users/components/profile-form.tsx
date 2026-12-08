"use client";

import { useEffect, useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { useUpdateProfile } from "../hooks";
import type { UserProfile } from "../types";

export function ProfileForm({ profile }: { profile: UserProfile }) {
  const [fullName, setFullName] = useState(profile.full_name ?? "");
  const [phone, setPhone] = useState(profile.phone ?? "");
  const [message, setMessage] = useState("");
  const update = useUpdateProfile();

  useEffect(() => {
    setFullName(profile.full_name ?? "");
    setPhone(profile.phone ?? "");
  }, [profile]);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage("");
    update.mutate(
      { full_name: fullName, phone: phone || null, profile_picture: profile.profile_picture ?? null },
      {
        onSuccess: () => setMessage("Profile updated."),
        onError: (error) => setMessage(error instanceof Error ? error.message : "Could not update profile."),
      },
    );
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Profile</CardTitle>
      </CardHeader>
      <CardContent>
        <form className="space-y-4" onSubmit={handleSubmit}>
          <label className="block space-y-2 text-sm">
            <span className="font-medium">Email</span>
            <Input value={profile.email ?? ""} disabled />
          </label>
          <label className="block space-y-2 text-sm">
            <span className="font-medium">Full name</span>
            <Input value={fullName} onChange={(event) => setFullName(event.target.value)} required />
          </label>
          <label className="block space-y-2 text-sm">
            <span className="font-medium">Phone</span>
            <Input value={phone} onChange={(event) => setPhone(event.target.value)} placeholder="+252…" />
          </label>
          {message ? <p className="text-sm text-muted-foreground">{message}</p> : null}
          <Button type="submit" disabled={update.isPending}>
            {update.isPending ? "Saving…" : "Save profile"}
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}
