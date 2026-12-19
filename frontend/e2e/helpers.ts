import type { Page } from "@playwright/test";

export const SEED_PASSWORD = process.env.SEED_PASSWORD || "";

export async function loginAs(page: Page, username: string) {
  if (!SEED_PASSWORD) {
    throw new Error("SEED_PASSWORD env var is required to run E2E tests.");
  }
  await page.goto("/login");
  await page.getByLabel("Username").fill(username);
  await page.getByLabel("Password").fill(SEED_PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.waitForURL(/\/dashboard/);
}
