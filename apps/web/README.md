# Research frontend

[Open Regression Lens](https://regression-lens.vercel.app/).

The views cover the project overview, live Playground, recorded Benchmark
examples and research background. The Benchmark view loads a published
14-case catalog while aggregate charts report the full evaluation.

Use Node.js 22.12 or later and run the following from `apps/web`.

```bash
npm ci
npm run dev
```

Copy `.env.example` to `.env.local` to configure the backend URL.
`VITE_GRADIO_URL` is public browser configuration. Kimi and Hugging Face
credentials belong on the backend.

```bash
npm test
npm run build
npm run test:e2e
```

Browser integration tests require their documented opt-in flags and services.
Vercel uses `apps/web` as its root, `npm run build` and the `dist` output
directory. See the [full application guide](../../docs/application/webapp.md).
