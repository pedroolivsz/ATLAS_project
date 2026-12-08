import { vi } from "vitest";

type Handler = (init?: RequestInit) => Response | Error;

export const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });

export function mockFetch(routes: Record<string, Handler>) {
  const fn = vi.fn<typeof fetch>(async (input, init) => {
    const path = new URL(String(input)).pathname;
    const handler = routes[`${init?.method ?? "GET"} ${path}`];
    if (!handler) return new Response("rota não mockada", { status: 599 });
    const result = handler(init);
    if (result instanceof Error) throw result;
    return result;
  });
  vi.stubGlobal("fetch", fn);
  return fn;
}

export function postedBodies(fn: ReturnType<typeof mockFetch>) {
  return fn.mock.calls
    .filter(([, init]) => init?.method === "POST")
    .map(([, init]) => JSON.parse(String(init?.body)));
}