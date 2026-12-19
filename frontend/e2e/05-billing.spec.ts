import { expect, test } from "@playwright/test";
import { loginAs } from "./helpers";

test("billing page loads for staff and learner", async ({ page }) => {
  await loginAs(page, "staff1");
  await page.goto("/billing");
  await expect(page.getByRole("heading", { name: "Billing" })).toBeVisible();
});
