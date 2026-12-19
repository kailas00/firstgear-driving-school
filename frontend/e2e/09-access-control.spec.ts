import { expect, test } from "@playwright/test";
import { loginAs } from "./helpers";

test("access control sweep blocks unauthorized roles", async ({ page }) => {
  await loginAs(page, "mechanic1");
  await page.goto("/crm");
  await expect(page.getByText("Not allowed")).toBeVisible();

  await page.goto("/audit");
  await expect(page.getByText("Not allowed")).toBeVisible();

  await page.goto("/documents");
  await expect(page.getByRole("heading", { name: "Access denied" })).toBeVisible();
});
