# Monarch UI (Vite + React + TS)

- **Stack:** Vite 8, React 19, TypeScript (strict), Tailwind CSS v4 (`@tailwindcss/vite`), shadcn/ui (radix-nova preset)
- **Dev server:** proxies `/api` → `http://127.0.0.1:8000` (run the FastAPI app separately)

```bash
npm install
npm run dev
```

Open the URL Vite prints (usually `http://127.0.0.1:5173`).

**Production build** (served by FastAPI from `frontend/dist`):

```bash
npm run build
```

Then from the repo root: `python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000` and open `http://127.0.0.1:8000`.

## Layout

| Path | Role |
|------|------|
| `src/app/` | App shell / page composition |
| `src/features/mastering/` | Mastering domain: API client, audio helpers, hooks, UI sections |
| `src/components/ui/` | shadcn primitives |
| `src/lib/` | Shared utilities (`cn`, formatters) |

The `shadcn` npm package is required for `@import "shadcn/tailwind.css"` in `src/index.css` (theme preset).
