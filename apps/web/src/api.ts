import { Client, handle_file } from "@gradio/client";
let connection: ReturnType<typeof Client.connect> | undefined;
let token: `hf_${string}` | undefined;

export const hasHuggingFaceToken = () => Boolean(token);

export function supportsHuggingFaceAuth() {
  try {
    const url = new URL(import.meta.env.VITE_GRADIO_URL?.trim() || "");
    return (
      url.protocol === "https:" &&
      (url.hostname.endsWith(".hf.space") ||
        url.hostname === "huggingface.co") &&
      !url.username &&
      !url.password &&
      !url.search &&
      !url.hash
    );
  } catch {
    return false;
  }
}

export function setHuggingFaceToken(value: string) {
  const next = value.trim();
  if (next && (!/^hf_[A-Za-z0-9]+$/.test(next) || !supportsHuggingFaceAuth()))
    throw Error(
      "Use a Hugging Face token with the configured Hugging Face backend.",
    );
  token = next ? (next as `hf_${string}`) : undefined;
  connection = undefined;
}
export function client() {
  const endpoint = import.meta.env.VITE_GRADIO_URL?.trim();
  if (import.meta.env.PROD && !endpoint)
    return Promise.reject(
      Error(
        "Live inference is not configured for this deployment. Benchmark charts and research pages remain available.",
      ),
    );
  if (import.meta.env.PROD) {
    try {
      const url = new URL(endpoint!);
      if (
        url.protocol !== "https:" ||
        url.username ||
        url.password ||
        url.search ||
        url.hash
      ) {
        throw Error();
      }
    } catch {
      return Promise.reject(
        Error(
          "The deployed inference endpoint must be an HTTPS URL without embedded credentials.",
        ),
      );
    }
  }
  return (connection ??= Client.connect(endpoint || "http://127.0.0.1:7860", {
    events: ["status", "data"],
    ...(token ? { token } : {}),
  }).catch((error) => {
    connection = undefined;
    throw error;
  }));
}
export async function call<T>(
  endpoint: string,
  params: unknown[],
  onStatus?: (s: string) => void,
): Promise<T> {
  const c = await client();
  const job = c.submit(endpoint, params);
  let result: T | undefined;
  for await (const event of job) {
    if (event.type === "status") {
      const e = event as unknown as {
        stage?: string;
        message?: string;
        position?: number;
      };
      if (e.stage === "error")
        throw Error(
          e.message || "The inference service could not complete this request",
        );
      onStatus?.(
        e.message ||
          e.stage ||
          (e.position !== undefined
            ? `Queue position ${e.position}`
            : "Processing"),
      );
    }
    if (event.type === "data") result = (event.data as T[])[0];
  }
  if (result === undefined)
    throw Error("The inference service returned no result");
  return result;
}
export { handle_file };
