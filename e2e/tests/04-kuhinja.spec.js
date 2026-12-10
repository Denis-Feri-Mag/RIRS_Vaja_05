import { expect, test } from "@playwright/test";
import { KUHAR, NATAKAR, dodajJed, mizaNatakar, odjava, odpriNarocilo, prijava } from "./pomoc.js";

test("kuhar pripravi jed in natakar jo lahko postreze", async ({ page }) => {
  await prijava(page, NATAKAR);
  await odpriNarocilo(page, 2);
  await dodajJed(page, "Gobova juha");
  const juha = page.locator(".racun .kuhinja-jed", { hasText: "Gobova juha" });
  await expect(juha).toContainText("čaka");
  await expect(juha.getByRole("button", { name: "Postrežena" })).toHaveCount(0);
  await odjava(page);

  await prijava(page, KUHAR);
  const miza = page.locator(".kuhinja-miza", { hasText: "Miza 2" });
  await expect(miza).toContainText("hod 1");
  const jed = miza.locator(".kuhinja-jed", { hasText: "Gobova juha" });
  await jed.getByRole("button", { name: "Pripravljena" }).click();
  await expect(jed).toContainText("status: pripravljena");
  await odjava(page);

  await prijava(page, NATAKAR);
  await mizaNatakar(page, 2).click();
  await expect(juha).toContainText("pripravljena");
  await juha.getByRole("button", { name: "Postrežena" }).click();
  await expect(juha).toContainText("postrežena");
});
