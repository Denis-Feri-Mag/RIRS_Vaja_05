import { expect, test } from "@playwright/test";
import { datumCez, prikaz, registracija, rezerviraj } from "./pomoc.js";

test("gost se registrira, rezervira mizo in jo po osvezitvi najde med svojimi", async ({ page }) => {
  await registracija(page, "Ana", "Gost");

  const datum = datumCez(30);
  await rezerviraj(page, { datum, ure: "19", minute: "30", osebe: 2, miza: 5, opomba: "ob oknu" });

  await page.reload();
  const prihajajoce = page.locator("section", { has: page.getByRole("heading", { name: "Prihajajoče" }) });
  const vrstica = prihajajoce.locator(".rezervacija-vrstica", { hasText: "Miza 5" });
  await expect(vrstica).toContainText(`${prikaz(datum)}, 19:30`);
  await expect(vrstica).toContainText("2 osebi · potrjena");
  await expect(vrstica).toContainText("Opomba: ob oknu");
});
