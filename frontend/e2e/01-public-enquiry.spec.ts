import { expect, test } from "@playwright/test";
import { loginAs } from "./helpers";

test("public enquiry appears in staff waiting queue and trial requests", async ({ page }) => {
  await page.goto("/enquire?src=google");
  await page.getByLabel("Your name").fill("E2E Trial Lead");
  await page.getByLabel("Mobile number").fill("9876543291");
  await page.getByRole("checkbox").last().check();
  await page.getByRole("button", { name: /send enquiry|request trial/i }).click();
  await expect(page.getByText(/Thanks! Our team will call you shortly/i)).toBeVisible();

  await loginAs(page, "staff1");
  await page.goto("/crm");
  await expect(page.getByText("E2E Trial Lead")).toBeVisible();
});
