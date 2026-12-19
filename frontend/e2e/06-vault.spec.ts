import { expect, test } from "@playwright/test";
import { loginAs } from "./helpers";

test("vault shows access denied to instructor", async ({ page }) => {
  await loginAs(page, "instructor1");
  await page.goto("/documents");
  await expect(page.getByRole("heading", { name: "Access denied" })).toBeVisible();
});
