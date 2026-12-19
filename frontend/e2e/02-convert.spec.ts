import { expect, test } from "@playwright/test";
import { loginAs } from "./helpers";

test("staff logs call and converts enquiry to learner", async ({ page }) => {
  await loginAs(page, "staff1");
  await page.goto("/crm");
  await page.getByRole("button", { name: /quick add/i }).click();
  await page.getByLabel("Name").fill("Convert Me");
  await page.getByLabel("Mobile number").fill("9876543292");
  await page.getByRole("button", { name: "Save enquiry" }).click();

  await page.getByText("Convert Me").first().click();
  await page.getByPlaceholder(/what happened/i).fill("Called and ready to join");
  await page.getByRole("button", { name: "Log" }).click();
  await page.getByRole("button", { name: "Convert to learner" }).click();
  await expect(page.getByText("ENROLLED")).toBeVisible();
});
