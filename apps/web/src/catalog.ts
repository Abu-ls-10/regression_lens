import type { Catalog } from "./types";

const hostedCatalog =
  "https://huggingface.co/datasets/Abu-ls-10/RegressionLens-demo/resolve/1455add51c45935c0b1a2689cbc1c8d75ff34d9a/demo/catalog.json";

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
