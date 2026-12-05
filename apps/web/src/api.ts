import { Client, handle_file } from "@gradio/client";
let connection: ReturnType<typeof Client.connect> | undefined;
export function client() {
  return (connection ??= Client.connect(
    import.meta.env.VITE_GRADIO_URL || "http://127.0.0.1:7860",
    { events: ["status", "data"] },
  ).catch((error) => {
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
