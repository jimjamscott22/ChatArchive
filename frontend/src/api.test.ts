import { describe, expect, it } from "vitest";

import { resolveApiBase } from "./api";

describe("resolveApiBase", () => {
  it.each([
    "http://localhost:5173/",
    "http://127.0.0.1:5173/",
    "http://[::1]:5173/",
  ])("uses the loopback API for the local Vite server at %s", (url) => {
    expect(resolveApiBase(new URL(url), true)).toBe("http://localhost:8000");
  });

  it.each([
    "http://localhost:8000/",
    "http://127.0.0.1:8000/",
    "http://[::1]:8000/",
    "https://archive.example/",
    "https://archive.example:8443/",
    "https://localhost:5173/",
    "http://localhost:5173/",
  ])("uses the page origin for a built UI served at %s", (url) => {
    const page = new URL(url);
    expect(resolveApiBase(page, false)).toBe(page.origin);
  });

  it.each(["https://archive.example/", "http://archive.example:5173/", "https://localhost:5173/"])(
    "keeps same-origin API requests outside the loopback dev server at %s",
    (url) => {
      const page = new URL(url);
      expect(resolveApiBase(page, true)).toBe(page.origin);
    },
  );
});
