import { expect } from "@playwright/test";

export const NATAKAR = { email: "natakar@e2e.si", geslo: "e2e-geslo" };
export const KUHAR = { email: "kuhar@e2e.si", geslo: "e2e-geslo" };
export const ADMIN = { email: "admin@gmail.com", geslo: "admin" };

export async function prijava(page, { email, geslo }) {
  await page.goto("/");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Geslo").fill(geslo);
  await page.getByRole("button", { name: "Prijavi se" }).click();
  await expect(page.getByRole("button", { name: "Odjava" })).toBeVisible();
}

export async function odjava(page) {
  await page.getByRole("button", { name: "Odjava" }).click();
  await expect(page.getByRole("button", { name: "Prijavi se" })).toBeVisible();
}

export async function registracija(page, ime, priimek) {
  const email = `${ime.toLowerCase()}.${Date.now()}@e2e.si`;
  const geslo = "gost-geslo";
  await page.goto("/#registracija");
  await page.getByLabel("Ime", { exact: true }).fill(ime);
  await page.getByLabel("Priimek").fill(priimek);
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Geslo").fill(geslo);
  await page.getByRole("button", { name: "Registriraj se" }).click();
  await expect(page.getByRole("heading", { name: /Rezervacija mize/ })).toBeVisible();
  return { email, geslo };
}

// datum čez nekaj dni, da je termin vedno v prihodnosti
export function datumCez(dni) {
  const d = new Date();
  d.setDate(d.getDate() + dni);
  const mesec = String(d.getMonth() + 1).padStart(2, "0");
  const dan = String(d.getDate()).padStart(2, "0");
  return `${d.getFullYear()}-${mesec}-${dan}`;
}

export function prikaz(datum) {
  const [leto, mesec, dan] = datum.split("-");
  return `${dan}. ${mesec}. ${leto}`;
}

export async function rezerviraj(page, { datum, ure, minute, osebe, miza, opomba }) {
  await page.getByLabel("Datum").fill(datum);
  await page.locator('select[aria-label="Ura"]').selectOption(ure);
  await page.locator('select[aria-label="Minute"]').selectOption(minute);
  await page.getByLabel("Število oseb").fill(String(osebe));
  await page.getByRole("button", { name: new RegExp(`^Miza ${miza} prosta`) }).click();
  await expect(page.getByText(`Izbrana: Miza ${miza}`)).toBeVisible();
  if (opomba) await page.getByLabel("Opomba").fill(opomba);
  await page.getByRole("button", { name: "Rezerviraj" }).click();
  const dialog = page.getByRole("dialog", { name: "Preverite rezervacijo" });
  await expect(dialog).toContainText(`Miza ${miza}`);
  await dialog.getByRole("button", { name: "Potrdi" }).click();
  await expect(page.getByRole("heading", { name: /Moje rezervacije/ })).toBeVisible();
}

export function mizaNatakar(page, stevilka) {
  return page
    .locator("section", { has: page.getByRole("heading", { name: "Mize", exact: true }) })
    .getByRole("button", { name: new RegExp(`^Miza ${stevilka}\\b`) });
}

export async function odpriNarocilo(page, stevilka) {
  await mizaNatakar(page, stevilka).click();
  await expect(page.getByRole("heading", { name: `Naročilo · Miza ${stevilka}` })).toBeVisible();
  await page.getByRole("button", { name: "Zasedi mizo" }).click();
  await page.getByRole("button", { name: "Odpri naročilo" }).click();
  await expect(page.getByRole("button", { name: "Dodaj na naročilo" })).toBeVisible();
}

export async function dodajJed(page, naziv) {
  await page.locator("button.meni-jed", { hasText: naziv }).click();
  await page.getByRole("button", { name: "Dodaj na naročilo" }).click();
  await expect(page.locator(".racun .kuhinja-jed", { hasText: naziv })).toBeVisible();
}
