import { describe, expect, it } from "vitest";
import { json, mockFetch, postedBodies } from "../test/helpers";
import { api, ApiError } from "./client";

const ok = { reply: "Olá", provider: "p", model: "m", session_id: "s1" };

describe("api.chat", () => {
  it("envia mensagem e session_id e devolve a resposta", async () => {
    const fn = mockFetch({ "POST /chat": () => json(ok) });
    const r = await api.chat("oi", "s1");
    expect(r.session_id).toBe("s1");
    expect(postedBodies(fn)).toEqual([{ message: "oi", session_id: "s1" }]);
  });

  it("envia session_id nulo quando não informado", async () => {
    const fn = mockFetch({ "POST /chat": () => json(ok) });
    await api.chat("oi");
    expect(postedBodies(fn)).toEqual([{ message: "oi", session_id: null }]);
  });

  it("usa o detail do backend em erros HTTP", async () => {
    mockFetch({ "POST /chat": () => json({ detail: "Falha no provedor (groq)" }, 502) });
    const err = await api.chat("oi").catch((e) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect(err.status).toBe(502);
    expect(err.message).toBe("Falha no provedor (groq)");
  });

  it("usa HTTP <status> quando o corpo não é JSON", async () => {
    mockFetch({ "POST /chat": () => new Response("<html>", { status: 500 }) });
    const err = await api.chat("oi").catch((e) => e);
    expect(err.status).toBe(500);
    expect(err.message).toBe("HTTP 500");
  });

  it("ignora detail que não é string (422)", async () => {
    mockFetch({ "POST /chat": () => json({ detail: [{ msg: "x" }] }, 422) });
    const err = await api.chat("oi").catch((e) => e);
    expect(err.status).toBe(422);
    expect(err.message).toBe("HTTP 422");
  });

  it("converte falha de rede em ApiError com status 0", async () => {
    mockFetch({ "POST /chat": () => new TypeError("failed to fetch") });
    const err = await api.chat("oi").catch((e) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect(err.status).toBe(0);
    expect(err.message).toBe("Servidor inacessível");
  });
});

describe("sessões", () => {
  it("lista sessões e recupera uma sessão pelo id", async () => {
    const s = { id: "abc", created_at: "t", updated_at: "t" };
    mockFetch({
      "GET /sessions": () => json([s]),
      "GET /sessions/abc": () => json({ ...s, messages: [] }),
    });
    expect(await api.listSessions()).toEqual([s]);
    expect((await api.getSession("abc")).id).toBe("abc");
  });
});