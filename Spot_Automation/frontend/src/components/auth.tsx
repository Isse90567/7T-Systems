"use client";

import { useState, type FormEvent, type ReactNode } from "react";
import Link from "next/link";
import { Eye, EyeOff } from "lucide-react";
import { BrandMark } from "@/components/marketing";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

export function PasswordInput({
  id,
  value,
  onChange,
  placeholder = "Password",
  autoComplete = "current-password",
}: {
  id: string;
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  autoComplete?: string;
}) {
  const [visible, setVisible] = useState(false);

  return (
    <div className="relative">
      <Input
        id={id}
        type={visible ? "text" : "password"}
        autoComplete={autoComplete}
        placeholder={placeholder}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className="pr-10"
        required
      />
      <Button
        type="button"
        variant="ghost"
        size="icon"
        className="absolute right-0 top-0 h-9 w-9 text-muted-foreground"
        aria-label={visible ? "Hide password" : "Show password"}
        onClick={() => setVisible((current) => !current)}
      >
        {visible ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
      </Button>
    </div>
  );
}

export function AuthCard({
  title,
  description,
  children,
  footer,
}: {
  title: string;
  description: string;
  children: ReactNode;
  footer?: ReactNode;
}) {
  return (
    <Card className="w-full max-w-md border-border/80 bg-card/80 shadow-xl shadow-black/20">
      <CardHeader className="gap-3">
        <BrandMark />
        <CardTitle className="text-2xl">{title}</CardTitle>
        <CardDescription>{description}</CardDescription>
      </CardHeader>
      <CardContent>
        {children}
        {footer ? <div className="mt-6 border-t border-border pt-5 text-sm text-muted-foreground">{footer}</div> : null}
      </CardContent>
    </Card>
  );
}

export function AuthNotice({ children, tone = "info" }: { children: ReactNode; tone?: "info" | "error" | "success" }) {
  const toneClass =
    tone === "error"
      ? "border-destructive/40 bg-destructive/10 text-destructive"
      : tone === "success"
        ? "border-primary/40 bg-primary/10 text-foreground"
        : "border-accent/40 bg-accent/10 text-foreground";

  return <div className={`mb-4 rounded-md border p-3 text-sm ${toneClass}`}>{children}</div>;
}

export function AuthForm({
  onSubmit,
  children,
  submitLabel,
  loading,
  disabled,
}: {
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
  children: ReactNode;
  submitLabel: string;
  loading: boolean;
  disabled?: boolean;
}) {
  return (
    <form className="space-y-4" onSubmit={onSubmit}>
      {children}
      <Button type="submit" className="w-full" disabled={disabled || loading}>
        {loading ? "Please wait…" : submitLabel}
      </Button>
      <p className="text-center text-sm text-muted-foreground">
        <Link href="/" className="hover:text-foreground">
          Back to website
        </Link>
      </p>
    </form>
  );
}
