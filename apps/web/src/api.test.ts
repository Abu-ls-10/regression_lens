import { afterEach, expect, test, vi } from "vitest";

const connect = vi.hoisted(() => vi.fn(() => Promise.resolve({})));
vi.mock("@gradio/client", () => ({
  Client: { connect },
  handle_file: vi.fn(),
}));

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
  expect(connect).toHaveBeenCalledWith(
    "https://example.hf.space",
    expect.any(Object),
  );
});

test("personal GPU access is sent to Hugging Face and can be forgotten", async () => {
  vi.stubEnv("VITE_GRADIO_URL", "https://example.hf.space");
  const api = await import("./api");
  api.setHuggingFaceToken("hf_sessionTest");
  expect(api.hasHuggingFaceToken()).toBe(true);
  await api.client();
  expect(connect).toHaveBeenLastCalledWith(
    "https://example.hf.space",
    expect.objectContaining({ token: "hf_sessionTest" }),
  );
  api.setHuggingFaceToken("");
  expect(api.hasHuggingFaceToken()).toBe(false);
  await api.client();
  expect(connect).toHaveBeenLastCalledWith("https://example.hf.space", {
    events: ["status", "data"],
  });
});

test("personal tokens are rejected for non-Hugging-Face endpoints", async () => {
  vi.stubEnv("VITE_GRADIO_URL", "https://example.com");
  const api = await import("./api");
  expect(api.supportsHuggingFaceAuth()).toBe(false);
  expect(() => api.setHuggingFaceToken("hf_sessionTest")).toThrow(
    "configured Hugging Face backend",
  );
  expect(connect).not.toHaveBeenCalled();
});
