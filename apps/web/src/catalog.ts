import type { Catalog } from "./types";

const hostedCatalog =
  "https://huggingface.co/datasets/Abu-ls-10/RegressionLens-demo/resolve/e1dddb64c2e6e9b6f5a46fef0869bcc8757db67c/demo/catalog.json";

export async function loadCatalog(): Promise<Catalog> {
  const source = import.meta.env.VITE_REPLAY_URL?.trim() || hostedCatalog;
  const url = new URL(source, location.origin);
  const response = await fetch(url);
  if (!response.ok) throw Error("Recorded examples could not be loaded");
  const catalog: Catalog = await response.json();
  if (!Array.isArray(catalog.cases) || !catalog.cases.length)
    throw Error("The recorded examples catalog is empty");
  return {
    ...catalog,
    cases: catalog.cases.map((example) => ({
      ...example,
      expected: new URL(example.expected.replace(/^\/demo\//, ""), url).href,
      actual: new URL(example.actual.replace(/^\/demo\//, ""), url).href,
    })),
  };
}
