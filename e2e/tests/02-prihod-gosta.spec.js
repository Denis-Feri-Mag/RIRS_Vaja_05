import { expect, test } from "@playwright/test";
import { NATAKAR, datumCez, odjava, prijava, registracija, rezerviraj } from "./pomoc.js";

test("natakar oznaci prihod gosta in gost vidi spremenjen status", async ({ page }) => {
  const gost = await registracija(page, "Bor", "Prihod");
  const datum = datumCez(31);
  await rezerviraj(page, { datum, ure: "12", minute: "15", osebe: 4, miza: 4 });
  await odjava(page);

  await prijava(page, NATAKAR);
  await page.getByLabel("Dan").fill(datum);
  const vrstica = page.locator(".rezervacija-vrstica", { hasText: "Bor Prihod" });
  await expect(vrstica).toContainText("12:15 · Miza 4");
  await expect(vrstica).toContainText("potrjena");
  await vrstica.getByRole("button", { name: "Prihod" }).click();
  await expect(vrstica).toContainText("gost je prišel");
  await expect(vrstica.getByRole("button", { name: "Prihod" })).toHaveCount(0);
  await odjava(page);

  await prijava(page, gost);
  await page.getByRole("link", { name: "Moje rezervacije" }).click();
  const zgodovina = page.locator("section", { has: page.getByRole("heading", { name: "Zgodovina" }) });
  await expect(zgodovina.locator(".rezervacija-vrstica", { hasText: "Miza 4" })).toContainText("gost je prišel");
});
