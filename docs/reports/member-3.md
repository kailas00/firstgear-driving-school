# Member 3 Report — Frontend Shell

## Summary

Completed the FirstGear Next.js frontend shell on branch `m3-frontend` (rebased onto `origin/main` commit `2a6e336`, which includes Member 1's merged backend foundation):
- Scaffolded `frontend/` with Next.js (App Router, strict TypeScript, Tailwind CSS v4, ESLint, `src/` directory, `@/*` import alias).
- Initialized shadcn/ui (`base-nova` style) and added `button`, `input`, `label`, `card`, `table`, `badge`, `dialog`, `select`, `dropdown-menu`, `separator`, `skeleton`, and `sonner`.
- Installed `@tanstack/react-query` (no other state or data libraries).
- Configured same-origin API rewrites (`/api/:path*` → `${BACKEND_URL}/api/:path*`) in `frontend/next.config.ts` and committed `frontend/.env.local.example` with `BACKEND_URL=http://localhost:8000`.
- Implemented `src/lib/api.ts` (`apiFetch`, `ApiError`, `credentials: "include"`, `X-CSRFToken` on non-GET), `src/lib/money.ts` (`formatPaise`), `src/lib/types.ts`, `src/lib/auth.tsx` (`QueryProvider`, `useMe`, `RequireRole`), and `src/config/nav.ts`.
- Built `/login`, responsive `(app)` layout with mobile drawer sidebar and logout, `/dashboard`, `/enquiries` (table + "New enquiry" dialog), read-only tables (`/learners`, `/courses`, `/vehicles`, `/instructors`), and 4 `// TODO(core)` placeholder pages (`/schedule`, `/billing`, `/documents`, `/licences`).
- Verified `npm run lint`, `npm run build`, all route HTTP responses, and end-to-end API proxy flows against Member 1's merged Django backend (no files in `backend/` were modified).

## Versions

- Node.js: `v26.15.1` (LTS Lithium, installed locally into `~/.local/node`)
- npm: `11.21.3`
- Next.js: `16.5.3` (Turbopack)
- React / React DOM: `19.3.1`
- `@tanstack/react-query`: `^5.108.9`
- Tailwind CSS: `4.3.3`
- TypeScript: `^5`
- ESLint: `^10`
- shadcn CLI: `^4.24.1` (`style: base-nova`, backed by `@base-ui/react ^1.10.0`)

## `frontend/src` File Tree

```text
frontend/src/
  app/
    favicon.ico
    globals.css
    layout.tsx
    page.tsx
    login/
      page.tsx
    (app)/
      layout.tsx
      billing/
        page.tsx
      courses/
        page.tsx
      dashboard/
        page.tsx
      documents/
        page.tsx
      enquiries/
        page.tsx
      instructors/
        page.tsx
      learners/
        page.tsx
      licences/
        page.tsx
      schedule/
        page.tsx
      vehicles/
        page.tsx
  components/
    app-sidebar.tsx
    status-badge.tsx
    table-states.tsx
    ui/
      badge.tsx
      button.tsx
      card.tsx
      dialog.tsx
      dropdown-menu.tsx
      input.tsx
      label.tsx
      select.tsx
      separator.tsx
      skeleton.tsx
      sonner.tsx
      table.tsx
  config/
    nav.ts
  lib/
    api.ts
    auth.tsx
    money.ts
    types.ts
    utils.ts
```

## Verification Commands

| Command | Status | Result |
| --- | --- | --- |
| `npx --yes create-next-app@latest frontend --typescript --tailwind --eslint --app --src-dir --import-alias "@/*" --use-npm --yes` | PASS | Scaffolded Next.js `16.5.3`, 0 vulnerabilities |
| `npm install @tanstack/react-query` | PASS | Installed `@tanstack/react-query`, 0 vulnerabilities |
| `npx --yes shadcn@latest init --defaults --yes` | PASS | Wrote `components.json`, `src/components/ui/button.tsx`, `src/lib/utils.ts`, updated `globals.css` |
| `npx --yes shadcn@latest add --yes input label card table badge dialog select dropdown-menu separator skeleton sonner` | PASS | Created 11 component files; `button.tsx` already existed |
| `npm run lint` (in `frontend/`) | PASS | Passed with 0 errors and 0 warnings |
| `npm run build` (in `frontend/`) | PASS | Compiled in 4.8s, TypeScript passed in 4.8s, generated 15/15 static pages |
| Next.js proxy API test against Member 1's Django backend on `127.0.0.1:8000` (temp venv & SQLite DB in `/tmp`, cleaned up afterward) | PASS | `GET /api/auth/me` (logged out) `403`, `GET /api/auth/csrf` `200` (cookie set), `POST /api/auth/login` (wrong) `400`, `POST /api/auth/login` (`owner`) `200` (`OWNER`), `GET /api/auth/me` `200`, `GET /api/courses` `200` (`count: 4`), `GET /api/instructors` `200` (`count: 10`), `POST /api/auth/logout` `204`, `GET /api/auth/me` (after logout) `403` |
| SSR HTTP check against `npm run dev` on `http://localhost:3000` | PASS | All 12 routes (`/`, `/login`, `/dashboard`, `/enquiries`, `/learners`, `/courses`, `/vehicles`, `/instructors`, `/schedule`, `/billing`, `/documents`, `/licences`) returned HTTP `200` (`/` redirected `307` → `/dashboard` `200`) |
| Interactive browser E2E test (`chrome_devtools` MCP) | SKIPPED | `chrome_devtools` MCP server was not available in this session |

### Member 2 Endpoints Status

During proxy testing against Member 1's merged backend (`origin/main`), the following endpoints returned `404` as expected because Member 2's apps (`learners`, `fleet`) are still empty URL stubs:
- `GET /api/learners` → `404`
- `GET /api/vehicles` → `404`
- `GET /api/enquiries` → `404`

## Deviations from Spec

1. **Linux / bash environment instead of Windows + PowerShell**: Commands were run in Ubuntu 26.04 LTS using bash. Node.js was not pre-installed, so Node.js `v26.15.1` LTS was downloaded from `nodejs.org`, SHA256-verified against `SHASUMS256.txt`, and extracted into `~/.local/node`.
2. **Root `.gitignore` edit**: Rule 1 restricts edits to `frontend/` and `docs/reports/member-3.md`, while Section 1 explicitly asks to add `frontend/node_modules`, `frontend/.next`, and `frontend/.env.local` to the root `.gitignore` if not already covered. `node_modules/` was already present, so `frontend/.next` and `frontend/.env.local` were added to root `.gitignore`.
3. **shadcn v4 `base-nova` style (`@base-ui/react`)**: Latest `shadcn@latest init --defaults` generated `base-nova` components backed by `@base-ui/react` rather than Radix UI. Triggers use `render={<Button />}` (and `nativeButton={false}` when wrapping `<Link>`).
4. **Removed `cacheComponents` and `partialPrefetching` from `frontend/next.config.ts`**: The Next.js 16.5.3 scaffold included those flags by default; `next.config.ts` was kept minimal with Turbopack CSS rules and the `/api/:path*` rewrite required by Section 2.
5. **`Course.lesson_count` typed as `number | null`**: Matches `backend/apps/courses/models.py`, where `REFRESHER` has `lesson_count = null`.
6. **Course interest `"__NONE__"` sentinel in `/enquiries` dialog**: Base UI `Select` uses string values, so `"__NONE__"` represents "No preference" in the UI and maps to `null` in the `POST /api/enquiries` payload.
7. **`frontend/AGENTS.md` kept as generated**: `create-next-app` generated `frontend/AGENTS.md` (and notes `next dev` re-creates it if removed), so it was left untouched.
8. **`frontend/.gitignore` opt-in for `.env.local.example`**: Added `!.env.local.example` so the example env file can be committed while `.env.local` remains ignored.

## `TODO(core)` Locations

- `frontend/src/app/(app)/billing/page.tsx:3` — `// TODO(core): Implement GST billing, instalments, and payments screen.`
- `frontend/src/app/(app)/documents/page.tsx:3` — `// TODO(core): Implement encrypted document vault screen.`
- `frontend/src/app/(app)/licences/page.tsx:3` — `// TODO(core): Implement RTO and learner licence tracking screen.`
- `frontend/src/app/(app)/schedule/page.tsx:3` — `// TODO(core): Implement conflict-free lesson scheduling screen.`

## Failed or Skipped Items

- **Interactive browser verification**: Skipped because `chrome_devtools` MCP was not available in this session. Verified login, CSRF cookie handling, `/api/courses`, `/api/instructors`, and logout through the real Next.js rewrite proxy (`http://localhost:3000/api/*` → `http://127.0.0.1:8000/api/*`), and verified all 12 page routes return HTTP `200` on `npm run dev`.
- **Member 2 table live data verification**: `/enquiries`, `/learners`, and `/vehicles` returned `404` from Member 1's backend because Member 2's work is not merged yet. Those pages display the error state until Member 2's PR is merged.
- **Peer-dependency warnings during `npm install`**: `eslint@10` triggered peer dependency warnings from `eslint-config-next@16.5.3` plugins (`eslint-plugin-import`, `eslint-plugin-jsx-a11y`, `eslint-plugin-react`). Both `npm run lint` and `npm run build` passed with 0 errors.
- **Next.js telemetry notice**: Standard first-run telemetry notice appeared during `next build`.
