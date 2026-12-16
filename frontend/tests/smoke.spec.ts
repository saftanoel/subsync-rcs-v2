import { expect, test } from "@playwright/test";

// Frontend-only smoke checks; they do not need the backend to be running.
test("landing page renders", async ({ page }) => {
  await page.goto("/");
  await expect(page).toHaveTitle(/SubSync/);
});

test("login page shows a single username/password form", async ({ page }) => {
  await page.goto("/login");
  await expect(page.getByLabel("Username")).toBeVisible();
  await expect(page.getByLabel("Password")).toBeVisible();
  await expect(page.getByRole("button", { name: "Sign In" })).toBeVisible();
});

test("dashboard redirects anonymous visitors to login", async ({ page }) => {
  await page.goto("/dashboard");
  await expect(page).toHaveURL(/\/login$/);
});
