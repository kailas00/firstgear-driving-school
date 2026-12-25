"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { KeyRound, UserPlus } from "lucide-react";
import { toast } from "sonner";
import { codeLabel } from "@/lib/labels";
import { ApiError, apiFetch } from "@/lib/api";
import { RequireRole } from "@/lib/auth";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

interface TeamMember {
  id: string;
  member_id: string;
  username: string;
  first_name: string;
  last_name: string;
  full_name: string;
  role: "OWNER" | "STAFF" | "INSTRUCTOR";
  phone: string;
  email: string;
  is_active: boolean;
  shift: string | null;
}

function TeamContent() {
  const qc = useQueryClient();
  const [username, setUsername] = useState("");
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [role, setRole] = useState<"STAFF" | "INSTRUCTOR">("STAFF");
  const [phone, setPhone] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [shift, setShift] = useState("BOTH");
  const [resetTarget, setResetTarget] = useState<TeamMember | null>(null);
  const [newPassword, setNewPassword] = useState("");

  const { data: team = [], isLoading } = useQuery<TeamMember[], ApiError>({
    queryKey: ["team-members"],
    queryFn: () => apiFetch("/api/team"),
  });

  const createMutation = useMutation({
    mutationFn: () =>
      apiFetch("/api/team", {
        method: "POST",
        body: JSON.stringify({
          username: username.trim(),
          first_name: firstName.trim(),
          last_name: lastName.trim(),
          role,
          phone: phone.trim(),
          email: email.trim(),
          password,
          shift,
          teaches_car: true,
          teaches_scooter: role === "INSTRUCTOR",
        }),
      }),
    onSuccess: () => {
      toast.success("Account created.");
      setUsername("");
      setFirstName("");
      setLastName("");
      setPhone("");
      setEmail("");
      setPassword("");
      qc.invalidateQueries({ queryKey: ["team-members"] });
    },
    onError: (err: ApiError) => toast.error(err.message),
  });

  const patchMutation = useMutation({
    mutationFn: ({ id, patch }: { id: string; patch: Record<string, unknown> }) =>
      apiFetch(`/api/team/${id}`, {
        method: "PATCH",
        body: JSON.stringify(patch),
      }),
    onSuccess: () => {
      toast.success("Updated.");
      setResetTarget(null);
      setNewPassword("");
      qc.invalidateQueries({ queryKey: ["team-members"] });
    },
    onError: (err: ApiError) => toast.error(err.message),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">Logins</h1>
        <p className="text-sm text-muted-foreground">
          Give staff and instructors a login, reset a password or switch someone off.
        </p>
      </div>

      <Card className="rounded-3xl">
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-lg">
            <UserPlus className="size-5 text-brand-olive" />
            Create new ID
          </CardTitle>
        </CardHeader>
        <CardContent>
          <form
            className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4"
            onSubmit={(e) => {
              e.preventDefault();
              createMutation.mutate();
            }}
          >
            <div className="space-y-1.5">
              <Label htmlFor="t-role">Role</Label>
              <select
                id="t-role"
                value={role}
                onChange={(e) => setRole(e.target.value as "STAFF" | "INSTRUCTOR")}
                className="h-10 w-full rounded-xl border border-input bg-background px-3 text-sm"
              >
                <option value="STAFF">Staff (operations)</option>
                <option value="INSTRUCTOR">Instructor</option>
              </select>
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="t-user">Username</Label>
              <Input
                id="t-user"
                required
                placeholder="staff3"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="rounded-xl"
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="t-first">First name</Label>
              <Input
                id="t-first"
                required
                value={firstName}
                onChange={(e) => setFirstName(e.target.value)}
                className="rounded-xl"
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="t-last">Last name</Label>
              <Input
                id="t-last"
                value={lastName}
                onChange={(e) => setLastName(e.target.value)}
                className="rounded-xl"
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="t-phone">Phone</Label>
              <Input
                id="t-phone"
                placeholder="+91..."
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                className="rounded-xl"
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="t-email">Email</Label>
              <Input
                id="t-email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="rounded-xl"
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="t-pass">Initial password</Label>
              <Input
                id="t-pass"
                type="password"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="rounded-xl"
              />
            </div>
            {role === "INSTRUCTOR" && (
              <div className="space-y-1.5">
                <Label htmlFor="t-shift">Shift</Label>
                <select
                  id="t-shift"
                  value={shift}
                  onChange={(e) => setShift(e.target.value)}
                  className="h-10 w-full rounded-xl border border-input bg-background px-3 text-sm"
                >
                  <option value="MORNING">Morning (6 AM – 1 PM)</option>
                  <option value="EVENING">Evening (1 PM – 8 PM)</option>
                  <option value="BOTH">Full day (6 AM – 8 PM)</option>
                </select>
              </div>
            )}
            <div className="sm:col-span-2 lg:col-span-4">
              <Button type="submit" className="rounded-full" disabled={createMutation.isPending}>
                {createMutation.isPending ? "Creating..." : "Create account"}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      <Card className="rounded-3xl">
        <CardHeader>
          <CardTitle className="text-lg">Current team ({team.length})</CardTitle>
        </CardHeader>
        <CardContent className="divide-y p-0">
          {isLoading ? (
            <p className="px-6 py-8 text-sm text-muted-foreground">Loading team...</p>
          ) : (
            team.map((m) => (
              <div
                key={m.id}
                className="flex flex-wrap items-center justify-between gap-4 px-6 py-4 text-sm"
              >
                <div className="space-y-0.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-semibold">{m.full_name}</span>
                    <Badge variant={m.role === "OWNER" ? "default" : "secondary"}>
                      {m.role}
                    </Badge>
                    {!m.is_active && <Badge variant="destructive">Disabled</Badge>}
                  </div>
                  <p className="text-xs text-muted-foreground">
                    @{m.username} · {m.member_id}
                    {m.phone ? ` · ${m.phone}` : ""}
                    {m.shift ? ` · ${codeLabel(m.shift)}` : ""}
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Button
                    size="sm"
                    variant="outline"
                    className="rounded-full"
                    onClick={() => {
                      setResetTarget(m);
                      setNewPassword("");
                    }}
                  >
                    <KeyRound className="size-3.5" />
                    Reset password
                  </Button>
                  {m.role !== "OWNER" && (
                    <Button
                      size="sm"
                      variant={m.is_active ? "ghost" : "default"}
                      className="rounded-full"
                      disabled={patchMutation.isPending}
                      onClick={() =>
                        patchMutation.mutate({
                          id: m.id,
                          patch: { is_active: !m.is_active },
                        })
                      }
                    >
                      {m.is_active ? "Disable" : "Enable"}
                    </Button>
                  )}
                </div>
              </div>
            ))
          )}
        </CardContent>
      </Card>

      <Dialog open={Boolean(resetTarget)} onOpenChange={(o) => !o && setResetTarget(null)}>
        <DialogContent className="rounded-3xl sm:max-w-sm">
          <DialogHeader>
            <DialogTitle>Reset password — {resetTarget?.full_name}</DialogTitle>
          </DialogHeader>
          <div className="space-y-2">
            <Label htmlFor="reset-pw">New password (8+ characters)</Label>
            <Input
              id="reset-pw"
              type="password"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              className="rounded-xl"
            />
          </div>
          <DialogFooter>
            <Button variant="outline" className="rounded-full" onClick={() => setResetTarget(null)}>
              Cancel
            </Button>
            <Button
              className="rounded-full"
              disabled={newPassword.length < 8 || patchMutation.isPending}
              onClick={() =>
                resetTarget &&
                patchMutation.mutate({
                  id: resetTarget.id,
                  patch: { password: newPassword },
                })
              }
            >
              Save password
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}

export default function TeamPage() {
  return (
    <RequireRole roles={["OWNER"]}>
      <TeamContent />
    </RequireRole>
  );
}
