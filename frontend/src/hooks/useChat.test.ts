import { act, renderHook, waitFor } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { json, mockFetch, postedBodies } from "../test/helpers";
import { useChat } from "./useChat";

const session = (id: string) => ({ id, created_at: "t", updated_at: "t" });
const reply = (text: string, sid = "s1") =>
  json({ reply: text, provider: "p", model: "m", session_id: sid });
const stored = (id: number, role: string, content: string) => ({
  id, role, content, created_at: "t",
});

describe("useChat", () => {
  it("carrega as sessões ao montar", async () => {
    mockFetch({ "GET /sessions": () => json([session("s1")]) });
    const { result } = renderHook(() => useChat());
    await waitFor(() => expect(result.current.sessions).toHaveLength(1));
  });

  it("informa servidor inacessível quando a listagem falha", async () => {
    mockFetch({ "GET /sessions": () => new TypeError("x") });
    const { result } = renderHook(() => useChat());
    await waitFor(() => expect(result.current.error).toBe("Servidor inacessível."));
  });

  it("envia mensagem, acrescenta a resposta e ativa a sessão", async () => {
    mockFetch({
      "GET /sessions": () => json([]),
      "POST /chat": () => reply("Olá, senhor."),
    });
    const { result } = renderHook(() => useChat());
    let ok = false;
    await act(async () => {
      ok = await result.current.send("oi");
    });
    expect(ok).toBe(true);
    expect(result.current.messages).toEqual([
      { role: "user", content: "oi" },
      { role: "assistant", content: "Olá, senhor." },
    ]);
    expect(result.current.activeId).toBe("s1");
  });

  it("reutiliza o session_id nas mensagens seguintes", async () => {
    const fn = mockFetch({
      "GET /sessions": () => json([]),
      "POST /chat": () => reply("ok"),
    });
    const { result } = renderHook(() => useChat());
    await act(async () => {
      await result.current.send("primeira");
    });
    await act(async () => {
      await result.current.send("segunda");
    });
    expect(postedBodies(fn).map((b) => b.session_id)).toEqual([null, "s1"]);
  });

  it("remove a mensagem otimista e informa o erro quando o provedor falha", async () => {
    mockFetch({
      "GET /sessions": () => json([]),
      "POST /chat": () => json({ detail: "Falha no provedor (groq)" }, 502),
    });
    const { result } = renderHook(() => useChat());
    let ok = true;
    await act(async () => {
      ok = await result.current.send("oi");
    });
    expect(ok).toBe(false);
    expect(result.current.messages).toEqual([]);
    expect(result.current.activeId).toBeNull();
    expect(result.current.error).toBe("Falha no provedor de IA. Tente novamente.");
  });

  it("abre uma sessão existente", async () => {
    mockFetch({
      "GET /sessions": () => json([session("s9")]),
      "GET /sessions/s9": () =>
        json({ ...session("s9"), messages: [stored(1, "user", "a"), stored(2, "assistant", "b")] }),
    });
    const { result } = renderHook(() => useChat());
    await act(async () => {
      await result.current.openSession("s9");
    });
    expect(result.current.activeId).toBe("s9");
    expect(result.current.messages).toEqual([
      { role: "user", content: "a" },
      { role: "assistant", content: "b" },
    ]);
  });

  it("informa erro e mantém o estado quando a sessão não existe", async () => {
    mockFetch({
      "GET /sessions": () => json([]),
      "GET /sessions/x": () => json({ detail: "Sessão não encontrada" }, 404),
    });
    const { result } = renderHook(() => useChat());
    await act(async () => {
      await result.current.openSession("x");
    });
    expect(result.current.error).toBe("Sessão não encontrada.");
    expect(result.current.activeId).toBeNull();
  });

  it("newSession limpa sessão ativa, mensagens e erro", async () => {
    mockFetch({
      "GET /sessions": () => json([]),
      "GET /sessions/s9": () =>
        json({ ...session("s9"), messages: [stored(1, "user", "a")] }),
    });
    const { result } = renderHook(() => useChat());
    await act(async () => {
      await result.current.openSession("s9");
    });
    act(() => result.current.newSession());
    expect(result.current.activeId).toBeNull();
    expect(result.current.messages).toEqual([]);
    expect(result.current.error).toBeNull();
  });
});