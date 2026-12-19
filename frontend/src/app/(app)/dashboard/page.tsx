"use client";

import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { getNavForRole } from "@/config/nav";
import { useMe } from "@/lib/auth";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

export default function DashboardPage() {
  const { data: me } = useMe();
  const displayName = me ? me.first_name.trim() || me.username : "";
  const links = me
    ? getNavForRole(me.role).filter((item) => item.href !== "/dashboard")
    : [];

  return (
    <div className="space-y-6">
      <div className="space-y-1">
        <div className="flex flex-wrap items-center gap-2">
          <h1 className="text-2xl font-semibold tracking-tight">
            Welcome{displayName ? `, ${displayName}` : ""}
          </h1>
          {me && <Badge variant="secondary">{me.role}</Badge>}
        </div>
        <p className="text-sm text-muted-foreground">
          Choose a section below to view your records.
        </p>
      </div>

      {links.length > 0 ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {links.map((item) => (
            <Link key={item.href} href={item.href} className="group block">
              <Card className="h-full transition-colors group-hover:border-primary/50">
                <CardHeader>
                  <CardTitle className="flex items-center justify-between text-base">
                    <span>{item.label}</span>
                    <ArrowRight className="size-4 text-muted-foreground transition-transform group-hover:translate-x-0.5 group-hover:text-foreground" />
                  </CardTitle>
                  <CardDescription>{item.description}</CardDescription>
                </CardHeader>
              </Card>
            </Link>
          ))}
        </div>
      ) : (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Your account is ready</CardTitle>
            <CardDescription>
              Additional learner and parent features will be available soon.
            </CardDescription>
          </CardHeader>
          <CardContent className="text-sm text-muted-foreground">
            You are signed in with the {me?.role ?? ""} role.
          </CardContent>
        </Card>
      )}
    </div>
  );
}
