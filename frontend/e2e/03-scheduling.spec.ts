import { expect, test } from "@playwright/test";
import { loginAs } from "./helpers";

test("schedule page loads and learner sees countdown", async ({ page }) => {
  await loginAs(page, "learner1");
  await page.goto("/schedule");
  await expect(page.getByRole("heading", { name: "Schedule" })).toBeVisible();
  await expect(page.getByText(/lessons left/i)).toBeVisible();
});
