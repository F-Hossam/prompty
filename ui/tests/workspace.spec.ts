import { expect, test } from "@playwright/test";

test("sidebar URLs stay consistent through hydration and navigation", async ({ page, request }) => {
  const errors: string[] = [];
  page.on("console", (message) => {
    if (message.type() === "error") errors.push(message.text());
  });
  page.on("pageerror", (error) => errors.push(error.message));
  const html = await (await request.get("/")).text();
  expect(html).toContain('href="/email-classification/"');
  await page.goto("/");
  // Exercise a client control to ensure hydration has completed.
  await page.getByRole("button", { name: "Clear", exact: true }).click();
  await expect(page.getByLabel("Email body")).toHaveValue("");
  const link = page.getByRole("navigation", { name: "Feature navigation" }).getByRole("link");
  await expect(link).toHaveAttribute("href", "/email-classification/");
  await link.click();
  await expect(page).toHaveURL(/\/email-classification\/$/);
  await page.getByRole("button", { name: "Clear", exact: true }).click();
  await expect(page.getByLabel("Email body")).toHaveValue("");
  expect(errors).toEqual([]);
});

test("samples keep the email, category, and JSON aligned", async ({ page }) => {
  await page.goto("/email-classification/");
  await page.getByRole("button", { name: /Account Getting back/ }).click();
  await expect(page.getByLabel("Email body")).toHaveValue(/authenticator/);
  await expect(page.getByRole("heading", { name: "Account", exact: true })).toBeVisible();
  await page.getByRole("button", { name: "JSON", exact: true }).click();
  const result = JSON.parse(await page.locator(".json-output").innerText());
  expect(result.category).toBe("account");
  expect(result.summary).toContain("authenticator");
});

test("custom input never produces a fake classification or an API request", async ({ page }) => {
  const requests: string[] = [];
  page.on("request", (request) => {
    if (["fetch", "xhr"].includes(request.resourceType())) requests.push(request.url());
  });
  await page.goto("/");
  await page.getByLabel("Email body").fill("This is a custom email.");
  await expect(page.getByRole("button", { name: "Preview example" })).toBeDisabled();
  await expect(page.getByRole("button", { name: "Copy JSON" })).toBeDisabled();
  await expect(page.getByText("A little clarity, right here.")).toBeVisible();
  await page.getByRole("button", { name: "Clear", exact: true }).click();
  await expect(page.getByLabel("Email body")).toHaveValue("");
  expect(requests).toEqual([]);
});

for (const width of [375, 768, 1440]) {
  test(`workspace fits a ${width}px viewport`, async ({ page }) => {
    await page.setViewportSize({ width, height: 1000 });
    const errors: string[] = [];
    page.on("pageerror", (error) => errors.push(error.message));
    await page.goto("/email-classification/");
    await expect(page.getByRole("heading", { name: "Email classification", exact: true })).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
    expect(errors).toEqual([]);
    if (width === 375 || width === 1440) {
      await page.screenshot({ path: `test-results/workspace-${width}.png`, fullPage: true });
    }
  });
}
