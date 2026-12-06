import { afterEach, expect, test, vi } from "vitest";

const connect = vi.hoisted(() => vi.fn(() => Promise.resolve({})));
vi.mock("@gradio/client", () => ({ Client: { connect }, handle_file: vi.fn() }));

afterEach(() => {
  vi.unstubAllEnvs();
  vi.resetModules();
  connect.mockClear();
});

test("production without a configured backend never contacts visitor localhost", async () => {
  vi.stubEnv("PROD", true);
  vi.stubEnv("VITE_GRADIO_URL", "");
  const { client } = await import("./api");
  await expect(client()).rejects.toThrow("Live inference is not configured");
  expect(connect).not.toHaveBeenCalled();
});

test("configured production uses the supplied public endpoint", async () => {
  vi.stubEnv("PROD", true);
  vi.stubEnv("VITE_GRADIO_URL", "https://example.hf.space");
  const { client } = await import("./api");
  await client();
  expect(connect).toHaveBeenCalledWith("https://example.hf.space", expect.any(Object));
});
