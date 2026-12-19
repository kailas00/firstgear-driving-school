"use client";

import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

export function CodeInput({
  id = "otp-code",
  label = "6-digit code",
  value,
  onChange,
  disabled,
}: {
  id?: string;
  label?: string;
  value: string;
  onChange: (next: string) => void;
  disabled?: boolean;
}) {
  return (
    <div className="space-y-2">
      <Label htmlFor={id}>{label}</Label>
      <Input
        id={id}
        name="code"
        type="text"
        inputMode="numeric"
        autoComplete="one-time-code"
        pattern="[0-9]{6}"
        maxLength={6}
        required
        placeholder="123456"
        value={value}
        disabled={disabled}
        onChange={(e) => {
          const digits = e.target.value.replace(/\D/g, "").slice(0, 6);
          onChange(digits);
        }}
        className="h-12 rounded-xl text-center text-lg font-semibold tracking-[0.35em] tabular-nums"
      />
    </div>
  );
}
