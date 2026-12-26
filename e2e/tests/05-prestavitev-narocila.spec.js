import { expect, test } from "@playwright/test";
import { NATAKAR, dodajJed, mizaNatakar, odpriNarocilo, prijava } from "./pomoc.js";

test("natakar prestavi odprto narocilo na prosto mizo", async ({ page }) => {
  await prijava(page, NATAKAR);
  await odpriNarocilo(page, 3);
  await dodajJed(page, "Zrezek");
  await dodajJed(page, "Čaša vina");

  await page.getByRole("button", { name: "Prestavi na prosto mizo" }).click();
  const dialog = page.getByRole("dialog", { name: "Prestavi naročilo" });
  await dialog.getByRole("button", { name: "Miza 4" }).click();
  await dialog.getByRole("button", { name: "Da" }).click();
  await expect(dialog).toHaveCount(0);
  await expect(page.getByRole("heading", { name: "Naročilo · Miza 4" })).toBeVisible();

  await page.reload();
  await expect(mizaNatakar(page, 3)).toContainText("prosta");
  await expect(mizaNatakar(page, 4)).toContainText("naročilo");
  await mizaNatakar(page, 4).click();
  const racun = page.locator(".racun");
  await expect(racun).toContainText("Zrezek");
  await expect(racun).toContainText("Čaša vina");
  await expect(page.getByText("Znesek: 19,50 €")).toBeVisible();
});
