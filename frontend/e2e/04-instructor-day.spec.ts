import { expect, test } from "@playwright/test";
import { loginAs } from "./helpers";

test("instructor today page loads cleanly", async ({ page }) => {
  await loginAs(page, "instructor1");
  await page.goto("/today");
  await expect(page.getByRole("heading", { name: "Today" })).toBeVisible();
});
