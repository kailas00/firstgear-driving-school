import { expect, test } from "@playwright/test";

test("whatsapp login tab shows code input after request", async ({ page }) => {
  await page.goto("/login");
  await page.getByRole("tab", { name: "WhatsApp" }).click();
  await page.getByLabel("WhatsApp mobile number").fill("98765 43210");
  await page.getByRole("button", { name: "Send code" }).click();
  await expect(page.getByText(/If this number is registered/i)).toBeVisible();
});
