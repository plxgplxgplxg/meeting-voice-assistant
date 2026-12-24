import assert from "node:assert/strict";
import { test } from "node:test";
import { fetchApi } from "../src/lib/api/client.ts";

test("an expired token on auth/me is refreshed once and retried", async () => {
  const values = new Map([["access_token", "expired"], ["refresh_token", "left by an old release"]]);
  const storage = {
    getItem: (key: string): string | null => values.get(key) ?? null,
    setItem: (key: string, value: string): void => { values.set(key, value); },
    removeItem: (key: string): void => { values.delete(key); },
  };
  const originalFetch = globalThis.fetch;
  let refreshes = 0;
  Object.defineProperty(globalThis, "window", { configurable: true, value: new EventTarget() });
  Object.defineProperty(globalThis, "localStorage", { configurable: true, value: storage });
  globalThis.fetch = async (input, init): Promise<Response> => {
    if (String(input).endsWith("/auth/refresh")) {
      refreshes += 1;
      assert.equal(init?.credentials, "include");
      assert.equal(init?.body, undefined);
      await new Promise((resolve) => setTimeout(resolve, 10));
      return Response.json({ access_token: "new" });
    }
    const token = new Headers(init?.headers).get("Authorization");
    return token === "Bearer new" ? Response.json({ ok: true }) : new Response(null, { status: 401 });
  };
  try {
    const results = await Promise.all([fetchApi("/auth/me"), fetchApi("/users/me")]);
    assert.deepEqual(results, [{ ok: true }, { ok: true }]);
    assert.equal(refreshes, 1);
    assert.equal(storage.getItem("refresh_token"), null);
  } finally {
    globalThis.fetch = originalFetch;
    Reflect.deleteProperty(globalThis, "window");
    Reflect.deleteProperty(globalThis, "localStorage");
  }
});

test("invalid login credentials never refresh an existing session", async () => {
  const calls: string[] = [];
  const originalFetch = globalThis.fetch;
  Object.defineProperty(globalThis, "window", { configurable: true, value: new EventTarget() });
  Object.defineProperty(globalThis, "localStorage", {
    configurable: true,
    value: { getItem: (): string => "existing" },
  });
  globalThis.fetch = async (input): Promise<Response> => {
    calls.push(String(input));
    return Response.json({ error: { message: "Invalid credentials" } }, { status: 401 });
  };
  try {
    await assert.rejects(fetchApi("/auth/login", { method: "POST" }));
    assert.deepEqual(calls, ["/api/v1/auth/login"]);
  } finally {
    globalThis.fetch = originalFetch;
    Reflect.deleteProperty(globalThis, "window");
    Reflect.deleteProperty(globalThis, "localStorage");
  }
});
