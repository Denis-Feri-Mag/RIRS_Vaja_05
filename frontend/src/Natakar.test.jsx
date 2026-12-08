import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import Natakar from "./Natakar";

function odgovor(telo) {
  return {
    ok: true,
    status: 200,
    json: async () => telo,
  };
}

function pripraviFetch(rezervacije) {
  return vi.fn(async (url, options) => {
    const pot = String(url);
    if (pot.includes("/api/rezervacije/") && options?.method === "POST") {
      return odgovor({ status: "gost_prisel" });
    }
    if (pot.includes("/api/rezervacije/dan")) return odgovor(rezervacije);
    if (pot.includes("/api/narocila/mize")) return odgovor([]);
    if (pot.includes("/api/narocila/jedilnik")) return odgovor([]);
    if (pot.includes("/api/zaloge/")) return odgovor([]);
    return odgovor([]);
  });
}

describe("Natakar", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("pri potrjeni rezervaciji oznaci prihod", async () => {
    const fetchMock = pripraviFetch([
      {
        id: 7,
        ura: "10:00",
        stevilka_mize: 1,
        ime: "Ana",
        priimek: "Gost",
        opomba: "",
        status: "potrjena",
      },
    ]);
    vi.stubGlobal("fetch", fetchMock);
    const uporabnik = userEvent.setup();

    render(<Natakar />);

    expect(await screen.findByRole("button", { name: "Prihod" })).toBeInTheDocument();
    expect(screen.getByText("potrjena")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Zaključi" })).toBeInTheDocument();

    await uporabnik.click(screen.getByRole("button", { name: "Prihod" }));

    await vi.waitFor(() => {
      const klic = fetchMock.mock.calls.find(
        ([url, options]) => String(url).includes("/api/rezervacije/7/prihod") && options?.method === "POST",
      );
      expect(klic).toBeTruthy();
    });
  });

  it("pri prispelem gostu skrije prihod in obdrzi zakljucek", async () => {
    vi.stubGlobal(
      "fetch",
      pripraviFetch([
        {
          id: 8,
          ura: "12:00",
          stevilka_mize: 2,
          ime: "Ana",
          priimek: "Gost",
          opomba: "",
          status: "gost_prisel",
        },
      ]),
    );

    render(<Natakar />);

    expect(await screen.findByText("gost je prišel")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Zaključi" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Prihod" })).not.toBeInTheDocument();
  });

  function mizeZaPrestavitev(prestavljeno) {
    if (prestavljeno) {
      return [
        { id: 4, stevilka: 4, status: "prosta", narocilo_id: null },
        { id: 1, stevilka: 1, status: "zasedena", narocilo_id: 9 },
      ];
    }
    return [
      { id: 4, stevilka: 4, status: "zasedena", narocilo_id: 9 },
      { id: 1, stevilka: 1, status: "prosta", narocilo_id: null },
    ];
  }

  function pripraviNarocilo(obPrestavitev) {
    let prestavljeno = false;
    return vi.fn(async (url, options) => {
      const pot = String(url);
      if (pot.includes("/api/narocila/9/prestavitev") && options?.method === "POST") {
        const telo = obPrestavitev();
        if (telo.ok !== false) prestavljeno = true;
        return telo;
      }
      if (pot.includes("/api/narocila/mize")) return odgovor(mizeZaPrestavitev(prestavljeno));
      if (pot.includes("/api/narocila/9/postavke")) {
        return odgovor([
          {
            id: 3,
            jed_id: 1,
            naziv: "Juha",
            kolicina: 1,
            cena: "8.50",
            status: "caka",
            hod: 1,
            skladisce: "kuhinja",
          },
        ]);
      }
      if (pot.includes("/api/rezervacije/dan")) return odgovor([]);
      if (pot.includes("/api/narocila/jedilnik")) return odgovor([]);
      if (pot.includes("/api/zaloge/")) return odgovor([]);
      return odgovor([]);
    });
  }

  it("prestavitev odprtega narocila izbere prosto mizo", async () => {
    const fetchMock = pripraviNarocilo(() => odgovor({ id: 9, miza_id: 1, status: "odprto" }));
    vi.stubGlobal("fetch", fetchMock);
    const uporabnik = userEvent.setup();

    render(<Natakar />);

    await uporabnik.click(await screen.findByRole("button", { name: /Miza 4/ }));
    await uporabnik.click(screen.getByRole("button", { name: "Prestavi na prosto mizo" }));

    const pogovor = screen.getByRole("dialog", { name: "Prestavi naročilo" });
    await uporabnik.click(within(pogovor).getByRole("button", { name: "Miza 1" }));
    await uporabnik.click(within(pogovor).getByRole("button", { name: "Da" }));

    await vi.waitFor(() => {
      const klic = fetchMock.mock.calls.find(
        ([url, options]) => String(url).includes("/api/narocila/9/prestavitev") && options?.method === "POST",
      );
      expect(klic).toBeTruthy();
      expect(JSON.parse(klic[1].body)).toEqual({ miza_id: 1 });
    });
    expect(await screen.findByRole("heading", { name: "Naročilo · Miza 1" })).toBeInTheDocument();
    expect(screen.getByText("Juha")).toBeInTheDocument();
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("brez odprtega narocila skrije prestavitev", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url) => {
        const pot = String(url);
        if (pot.includes("/api/narocila/mize")) {
          return odgovor([
            { id: 1, stevilka: 1, status: "prosta", narocilo_id: null },
            { id: 2, stevilka: 2, status: "zasedena", narocilo_id: null },
          ]);
        }
        if (pot.includes("/api/rezervacije/dan")) return odgovor([]);
        if (pot.includes("/api/narocila/jedilnik")) return odgovor([]);
        if (pot.includes("/api/zaloge/")) return odgovor([]);
        return odgovor([]);
      }),
    );
    const uporabnik = userEvent.setup();

    render(<Natakar />);

    await uporabnik.click(await screen.findByRole("button", { name: /Miza 1/ }));
    expect(screen.getByRole("button", { name: "Zasedi mizo" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Prestavi na prosto mizo" })).not.toBeInTheDocument();

    await uporabnik.click(screen.getByRole("button", { name: /Miza 2/ }));
    expect(screen.getByRole("button", { name: "Odpri naročilo" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Prestavi na prosto mizo" })).not.toBeInTheDocument();
  });

  it("napako prestavitve izpise in obdrzi mizo", async () => {
    const fetchMock = pripraviNarocilo(() => ({
      ok: false,
      status: 409,
      json: async () => ({ napaka: "Miza ni prosta." }),
    }));
    vi.stubGlobal("fetch", fetchMock);
    const uporabnik = userEvent.setup();

    render(<Natakar />);

    await uporabnik.click(await screen.findByRole("button", { name: /Miza 4/ }));
    await uporabnik.click(screen.getByRole("button", { name: "Prestavi na prosto mizo" }));
    const pogovor = screen.getByRole("dialog", { name: "Prestavi naročilo" });
    await uporabnik.click(within(pogovor).getByRole("button", { name: "Miza 1" }));
    await uporabnik.click(within(pogovor).getByRole("button", { name: "Da" }));

    expect(await screen.findByText("Miza ni prosta.")).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Naročilo · Miza 4" })).toBeInTheDocument();
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });
});
