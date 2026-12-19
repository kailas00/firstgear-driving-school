import { expect, test } from "@playwright/test";
import { loginAs } from "./helpers";

test("instructor can open breakdown reporting tab", async ({ page }) => {
  await loginAs(page, "instructor1");
  await page.goto("/vehicles");
  await page.getByRole("tab", { name: "Breakdowns" }).click();
  await expect(page.getByText("Report breakdown")).toBeVisible();
});
