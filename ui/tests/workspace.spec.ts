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
  await page.getByLabel("Email body").fill("An email");
  await page.getByRole("button", { name: "Clear", exact: true }).click();
  await expect(page.getByLabel("Email body")).toHaveValue("");
  const link = page.getByRole("navigation", { name: "Feature navigation" }).getByRole("link");
  await expect(link).toHaveAttribute("href", "/email-classification/");
  await link.click();
  await expect(page).toHaveURL(/\/email-classification\/$/);
  await page.getByLabel("Email body").fill("Another email");
  await page.getByRole("button", { name: "Clear", exact: true }).click();
  await expect(page.getByLabel("Email body")).toHaveValue("");
  expect(errors).toEqual([]);
});

const cors = { "Access-Control-Allow-Origin": "*" };

test("custom email submits once and renders actual API output", async ({ page }) => {
  const result = { category: "technical", summary: "Export fails with a server error." };
  let count = 0;
  let release!: () => void;
  const pending = new Promise<void>((resolve) => { release = resolve; });
  await page.route("**/email-classification", async (route) => {
    expect(route.request().method()).toBe("POST");
    expect(route.request().postDataJSON()).toEqual({ body: "My export fails." });
    count += 1;
    await pending;
    await route.fulfill({ json: result, headers: cors });
  });
  await page.goto("/");
  await page.getByLabel("Email body").fill("My export fails.");
  await page.getByRole("button", { name: "Classify email", exact: true }).click();
  await expect(page.getByRole("button", { name: "Classifying…" })).toBeDisabled();
  await expect(page.getByRole("button", { name: "Copy JSON" })).toBeDisabled();
  release();
  await expect(page.getByRole("heading", { name: "Technical", exact: true })).toBeVisible();
  await expect(page.getByText(result.summary, { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "JSON", exact: true }).click();
  expect(JSON.parse(await page.locator(".json-output").innerText())).toEqual(result);
  expect(count).toBe(1);
});

test("samples fill the input without fabricating a result", async ({ page }) => {
  await page.route("**/email-classification", (route) => route.fulfill({
    json: { category: "general", summary: "A response from the API." }, headers: cors,
  }));
  await page.goto("/");
  await page.getByRole("button", { name: /Account Getting back/ }).click();
  await expect(page.getByLabel("Email body")).toHaveValue(/authenticator/);
  await expect(page.getByRole("button", { name: "Copy JSON" })).toBeDisabled();
  await page.getByRole("button", { name: "Classify email", exact: true }).click();
  await expect(page.getByRole("heading", { name: "General", exact: true })).toBeVisible();
  await page.getByLabel("Email body").fill("Different email");
  await expect(page.getByRole("button", { name: "Copy JSON" })).toBeDisabled();
  await expect(page.getByRole("heading", { name: "General", exact: true })).not.toBeVisible();
});

test("provider errors are displayed and requests can be retried", async ({ page }) => {
  let count = 0;
  await page.route("**/email-classification", async (route) => {
    count += 1;
    await route.fulfill(count === 1
      ? { status: 503, json: { detail: "The model is busy. Please try again later." }, headers: cors }
      : { json: { category: "billing", summary: "Requests a refund." }, headers: cors });
  });
  await page.goto("/");
  await page.getByLabel("Email body").fill("Refund please");
  await page.getByRole("button", { name: "Classify email", exact: true }).click();
  await expect(page.locator(".input-panel").getByRole("alert")).toHaveText("The model is busy. Please try again later.");
  await expect(page.getByLabel("Email body")).toHaveValue("Refund please");
  await page.getByRole("button", { name: "Classify email", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Billing", exact: true })).toBeVisible();
  await expect(page.locator(".input-panel").getByRole("alert")).not.toBeVisible();
});

test("invalid responses and connection failures never display results", async ({ page }) => {
  let count = 0;
  await page.route("**/email-classification", (route) => {
    count += 1;
    return count === 1 ? route.fulfill({ json: { category: "invalid", summary: "Bad" }, headers: cors }) : route.abort();
  });
  await page.goto("/");
  await page.getByLabel("Email body").fill("An email");
  await page.getByRole("button", { name: "Classify email", exact: true }).click();
  await expect(page.locator(".input-panel").getByRole("alert")).toContainText("invalid classification");
  await page.getByRole("button", { name: "Classify email", exact: true }).click();
  await expect(page.locator(".input-panel").getByRole("alert")).toContainText("Could not reach");
  await expect(page.getByRole("button", { name: "Copy JSON" })).toBeDisabled();
});

test("editing cancels pending requests and clears stale results", async ({ page }) => {
  let release!: () => void;
  const pending = new Promise<void>((resolve) => { release = resolve; });
  await page.route("**/email-classification", async (route) => {
    await pending;
    await route.fulfill({ json: { category: "billing", summary: "An old result." }, headers: cors }).catch(() => {});
  });
  await page.goto("/");
  await expect(page.getByRole("button", { name: "Classify email", exact: true })).toBeDisabled();
  await page.getByLabel("Email body").fill("   ");
  await expect(page.getByRole("button", { name: "Classify email", exact: true })).toBeDisabled();
  await page.getByLabel("Email body").fill("First email");
  const sent = page.waitForRequest((request) => request.method() === "POST");
  await page.getByRole("button", { name: "Classify email", exact: true }).click();
  await sent;
  await page.getByLabel("Email body").fill("Second email");
  release();
  await expect(page.getByRole("button", { name: "Classify email", exact: true })).toBeEnabled();
  await expect(page.getByText("An old result.")).not.toBeVisible();
  await expect(page.getByRole("button", { name: "Copy JSON" })).toBeDisabled();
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
