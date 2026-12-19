"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ShieldAlert, Trash2, UserPlus } from "lucide-react";
import { toast } from "sonner";
import { apiFetch, ApiError } from "@/lib/api";
import { useMe } from "@/lib/auth";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

interface GuardianLink {
  id: string;
  name: string;
  phone: string;
  email: string;
  relationship: string;
  can_view_progress: boolean;
  can_view_payments: boolean;
  can_receive_whatsapp: boolean;
  revoked_at: string | null;
}

export default function GuardiansPage() {
  const { data: me } = useMe();
  const qc = useQueryClient();
  const [name, setName] = useState("");
  const [relationship, setRelationship] = useState("Parent");
  const [phone, setPhone] = useState("");
  const [email, setEmail] = useState("");

  const { data: guardians = [], isLoading } = useQuery<GuardianLink[]>({
    queryKey: ["my-guardians"],
    queryFn: () => apiFetch("/api/learners/me/guardians"),
    enabled: me?.role === "LEARNER",
  });

  const addMutation = useMutation({
    mutationFn: () =>
      apiFetch("/api/learners/me/guardians", {
        method: "POST",
        body: JSON.stringify({ name, relationship, phone, email }),
      }),
    onSuccess: () => {
      toast.success("Guardian invited via WhatsApp.");
      setName("");
      setPhone("");
      setEmail("");
      qc.invalidateQueries({ queryKey: ["my-guardians"] });
    },
    onError: (err) => toast.error(err instanceof ApiError ? err.message : "Could not add guardian."),
  });

  const toggleMutation = useMutation({
    mutationFn: ({ id, patch }: { id: string; patch: Partial<GuardianLink> }) =>
      apiFetch(`/api/learners/me/guardians/${id}`, {
        method: "PATCH",
        body: JSON.stringify(patch),
      }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["my-guardians"] }),
    onError: (err) => toast.error(err instanceof ApiError ? err.message : "Update failed."),
  });

  const revokeMutation = useMutation({
    mutationFn: (id: string) =>
      apiFetch(`/api/learners/me/guardians/${id}`, { method: "DELETE" }),
    onSuccess: () => {
      toast.success("Access revoked.");
      qc.invalidateQueries({ queryKey: ["my-guardians"] });
    },
    onError: (err) => toast.error(err instanceof ApiError ? err.message : "Revoke failed."),
  });

  if (me && me.role !== "LEARNER") {
    return (
      <Card>
        <CardContent className="flex items-center gap-3 py-8 text-sm text-muted-foreground">
          <ShieldAlert className="size-5" />
          Only learners can manage their own parent/guardian permissions.
        </CardContent>
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-brand-olive">
          Privacy & consent
        </p>
        <h1 className="text-3xl font-semibold tracking-tight">Parent / guardian access</h1>
        <p className="text-sm text-muted-foreground">
          Guardians are always view-only. You can change permissions or revoke access at any time (max 4 active).
        </p>
      </div>

      <Card className="rounded-3xl">
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-lg">
            <UserPlus className="size-4" />
            Invite a guardian
          </CardTitle>
          <CardDescription>They receive a WhatsApp message and sign in with OTP.</CardDescription>
        </CardHeader>
        <CardContent>
          <form
            className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4"
            onSubmit={(e) => {
              e.preventDefault();
              addMutation.mutate();
            }}
          >
            <div className="space-y-1.5">
              <Label htmlFor="g-name">Name</Label>
              <Input id="g-name" required value={name} onChange={(e) => setName(e.target.value)} />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="g-rel">Relationship</Label>
              <Input
                id="g-rel"
                required
                value={relationship}
                onChange={(e) => setRelationship(e.target.value)}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="g-phone">Phone</Label>
              <Input
                id="g-phone"
                required
                placeholder="+91..."
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="g-email">Email (optional)</Label>
              <Input id="g-email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
            </div>
            <div className="sm:col-span-2 lg:col-span-4">
              <Button type="submit" className="rounded-full" disabled={addMutation.isPending}>
                {addMutation.isPending ? "Inviting..." : "Add guardian"}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      <div className="space-y-3">
        {isLoading && <p className="text-sm text-muted-foreground">Loading guardians...</p>}
        {!isLoading && guardians.length === 0 && (
          <Card className="rounded-3xl">
            <CardContent className="py-8 text-center text-sm text-muted-foreground">
              No guardians linked yet.
            </CardContent>
          </Card>
        )}
        {guardians.map((g) => (
          <Card key={g.id} className="rounded-3xl">
            <CardContent className="flex flex-wrap items-center justify-between gap-4 py-5">
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <p className="font-semibold">{g.name}</p>
                  <Badge variant="secondary">{g.relationship || "Guardian"}</Badge>
                  {g.revoked_at && <Badge variant="destructive">Revoked</Badge>}
                </div>
                <p className="text-xs text-muted-foreground">{g.phone}</p>
              </div>
              {!g.revoked_at && (
                <div className="flex flex-wrap items-center gap-2">
                  <Button
                    size="sm"
                    variant={g.can_view_progress ? "default" : "outline"}
                    className="rounded-full"
                    onClick={() =>
                      toggleMutation.mutate({
                        id: g.id,
                        patch: { can_view_progress: !g.can_view_progress },
                      })
                    }
                  >
                    Progress: {g.can_view_progress ? "On" : "Off"}
                  </Button>
                  <Button
                    size="sm"
                    variant={g.can_view_payments ? "default" : "outline"}
                    className="rounded-full"
                    onClick={() =>
                      toggleMutation.mutate({
                        id: g.id,
                        patch: { can_view_payments: !g.can_view_payments },
                      })
                    }
                  >
                    Payments: {g.can_view_payments ? "On" : "Off"}
                  </Button>
                  <Button
                    size="sm"
                    variant={g.can_receive_whatsapp ? "default" : "outline"}
                    className="rounded-full"
                    onClick={() =>
                      toggleMutation.mutate({
                        id: g.id,
                        patch: { can_receive_whatsapp: !g.can_receive_whatsapp },
                      })
                    }
                  >
                    WhatsApp: {g.can_receive_whatsapp ? "On" : "Off"}
                  </Button>
                  <Button
                    size="sm"
                    variant="destructive"
                    className="rounded-full"
                    onClick={() => {
                      if (window.confirm(`Revoke access for ${g.name}?`)) {
                        revokeMutation.mutate(g.id);
                      }
                    }}
                  >
                    <Trash2 className="mr-1 size-3.5" />
                    Revoke
                  </Button>
                </div>
              )}
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
