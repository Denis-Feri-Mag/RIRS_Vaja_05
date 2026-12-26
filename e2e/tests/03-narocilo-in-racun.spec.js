import { expect, test } from "@playwright/test";
import { ADMIN, NATAKAR, dodajJed, mizaNatakar, odjava, odpriNarocilo, prijava } from "./pomoc.js";

test("natakar odpre narocilo, postreze pijaco, zakljuci racun in admin ga vidi", async ({ page }) => {
  await prijava(page, NATAKAR);
  await odpriNarocilo(page, 1);
  await dodajJed(page, "Mineralna voda");
  await dodajJed(page, "Mineralna voda");

  const voda = page.locator(".racun .kuhinja-jed", { hasText: "Mineralna voda" });
  await expect(voda).toContainText("čaka · 2 × 2,50 €");
  await voda.getByRole("button", { name: "Postrežena" }).click();
  await expect(voda).toContainText("postrežena · 2 × 2,50 €");

  await page.reload();
  await mizaNatakar(page, 1).click();
  await expect(page.getByText("Znesek: 5,00 €")).toBeVisible();
  await page.getByRole("button", { name: "Zaključi račun" }).click();
  const dialog = page.getByRole("dialog", { name: "Zaključek računa" });
  await expect(dialog).toContainText("Znesek: 5,00 €");
  await dialog.getByRole("button", { name: "Da" }).click();
  await expect(mizaNatakar(page, 1)).toContainText("prosta");
  await odjava(page);

  await prijava(page, ADMIN);
  await page.getByRole("link", { name: "Računi" }).click();
  const racun = page.locator(".racun-vrstica", { hasText: "Miza 1" });
  await expect(racun).toContainText("5,00 €");
  await expect(racun).toContainText("Mineralna voda · 2 × 2,50 €");
  await expect(racun).toContainText("Natakar: Nina Natakar");
});
