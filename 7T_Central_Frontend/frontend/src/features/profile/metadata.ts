export interface ProfileMetadata {
  full_name: string;
  display_name: string;
  avatar_url?: string | null;
  language: string;
  timezone: string;
  country: string;
  region: string;
}

export const REQUIRED_PROFILE_FIELDS: (keyof ProfileMetadata)[] = [
  "full_name",
  "display_name",
  "language",
  "timezone",
  "country",
  "region",
];

export const OPTIONAL_PROFILE_FIELDS: (keyof ProfileMetadata)[] = ["avatar_url"];

export function readProfileMetadata(metadata: Record<string, unknown> | undefined | null): ProfileMetadata {
  const m = metadata ?? {};
  return {
    full_name: typeof m.full_name === "string" ? m.full_name : "",
    display_name: typeof m.display_name === "string" ? m.display_name : "",
    avatar_url: typeof m.avatar_url === "string" ? m.avatar_url : "",
    language: typeof m.language === "string" ? m.language : "",
    timezone: typeof m.timezone === "string" ? m.timezone : "",
    country: typeof m.country === "string" ? m.country : "",
    region: typeof m.region === "string" ? m.region : "",
  };
}

export function missingProfileFields(metadata: Record<string, unknown> | undefined | null): (keyof ProfileMetadata)[] {
  const profile = readProfileMetadata(metadata);
  return REQUIRED_PROFILE_FIELDS.filter((field) => !String(profile[field] ?? "").trim());
}

export function isProfileComplete(metadata: Record<string, unknown> | undefined | null): boolean {
  return missingProfileFields(metadata).length === 0;
}

export function initiatedProfile(metadata: Record<string, unknown> | undefined | null): boolean {
  // Has the user started filling anything? Used to avoid nagging brand-new empty accounts on the public site.
  const m = metadata ?? {};
  return Object.keys(m).some((key) => key in (m as Record<string, unknown>) && String((m as Record<string, unknown>)[key] ?? "").trim() !== "");
}
