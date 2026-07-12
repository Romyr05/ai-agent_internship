# Marketer Web App — Spec (revised: creation-first flow)

Planning document. The previous revision of this spec (review + revision
tool) was partially implemented — phases 0–6 of that revision are built
(migration, backend auth, read endpoints, frontend skeleton, job detail +
history, image upload, regenerate endpoint), and uncommitted
regenerate/edit frontend work exists. This revision changes the core
flow; the built read/auth/image/history work carries over unchanged, the
regenerate/edit endpoints and forms are removed and replaced (see Phased
build order). Implementation happens phase by phase, each phase
requiring explicit yes.

## What this app is (confirmed understanding)

The web app is the **primary entry point for content creation and
revision**. The marketer drafts content in the web app, refines it in a
pre-approval drafting loop, and submits it for approval. Telegram (with
a higher-up) stays the *only* place a job is actually approved/rejected
for posting — that never changes; the web app is never a second approval
gate.

`agent.py` is demoted to a **dev/CLI testing tool**: useful for
exercising the webhook-callback/status round trip during development,
no longer the production entry point for content.

### Core flow

1. The marketer types a content prompt into an editor view. The
   marketer's prompt replaces the topic hardcoded in `agent.py`; the
   brand system prompt, model id, platform rules, and UTM construction
   all stay server-side and are never exposed in the UI.
2. The backend generates a **platform-agnostic draft caption** (no job
   row, no n8n call). The marketer refines it by manual edit or
   re-prompt, alternating freely, as many rounds as wanted.
3. When satisfied: the marketer picks platform(s) (LinkedIn/Facebook
   checkboxes), attaches at least one image (required — uploaded via
   `POST /images`; submit is disabled with zero images), and submits.
4. Submit **fans out**: for each selected platform, the backend tailors
   the draft with a platform-specific OpenRouter call (the
   `make_captions` rules), appends the UTM link server-side, mints a
   `job_id`, inserts a `pending` row, and POSTs to the n8n webhook — one
   Telegram approval message per platform, exactly as today. Note
   explicitly: **the platform-tailored text Riche approves may differ
   from the editor draft** — the editor draft is the base, not the
   final.
5. Rejection: the job's status becomes `rejected` and it waits in the
   marketer's queue. **Nothing automatic happens** — no auto-regenerate.
6. The marketer opens a rejected job; it loads into the same editor
   (caption pre-filled **without** the UTM link, from the
   `caption_without_utm` field). They refine and resubmit. Resubmit
   creates **new** child rows (`parent_job_id` = the rejected job) and
   flips the rejected parent to `superseded`. The rejected row is never
   updated back to `pending`.

## Locked decisions (recap)

- Vite + React + TanStack Query. No router library, no state library.
- Lives in `./frontend/`.
- All data access goes through FastAPI (`backend/`) — never Supabase
  directly from the browser, including image upload (browser → FastAPI →
  Supabase Storage, not browser → Supabase Storage directly).
- Data-fetching hooks live in `frontend/src/hooks/`, separated from UI,
  for future extraction into a browser extension.
- Auth is real: Supabase Auth, admin-created marketer accounts (no
  self-signup, no password reset, no roles). Browser gets a Supabase JWT;
  FastAPI verifies it. Multiple marketer accounts are supported; the
  draft slot and localStorage state are per-user per-browser.
- History threading: `parent_job_id` column (already migrated) rather
  than inferring lineage from matching fields.
- Backend calls OpenRouter directly for drafting and platform tailoring
  (duplicates `make_captions` logic from `agent.py` — small, acceptable
  duplication, not worth sharing a module over).
- Platform selection is a checkbox list restricted to `Linkedin` and
  `Facebook` for v1 (matches what `agent.py`'s prompt already
  special-cases — hashtag rules differ per platform). Checking multiple
  platforms fans out into multiple independent job rows/approvals, not
  one grouped approval.
- Image upload/replace is in scope via `POST /images`, reusing the
  `wsl_fileBucket` Supabase Storage bucket and the service-role Supabase
  client the backend already holds — no new secret needed.
- **Campaign name and destination link are hardcoded server-side
  constants in v1.** No campaign input field in the UI. Because they are
  constants, campaign/link are identical across resubmissions by
  construction.

## Draft persistence (hybrid)

- **While drafting: everything is client-side.** One draft slot per user
  in localStorage (draft text + refinement turns); starting a new draft
  or loading a rejected job overwrites the slot. Limitation, accepted
  for v1: **unsubmitted drafts are per-browser/per-device** — they are
  lost on another machine or when browser storage is cleared.
- **At submit:** the refinement history (prompt/response turns, capped
  at the last 10) is sent in the submit payload and stored on each new
  job row in the `refinement_history` column (see Database migration).
- **Reopening a rejected job** loads `refinement_history` from the DB
  into the editor as the refinement guide.
- **Editor clear rules:** the editor clears on submit; the refinement
  guide remains visible while the submitted job is `pending`; on
  approval or any other terminal state nothing needs clearing beyond the
  already-cleared editor (the history lives on the row; no UI surfaces
  it for terminal jobs).

## Image handling (resolved — multiple images per post)

A post carries **one or more** images. Two fields exist side by side so
nothing already running breaks:

- `image_url` (string, required, unchanged) — the **primary** image,
  always the first of the list. `agent.py`, the n8n workflow, and the
  `webhook-callback` contract keep reading this exact field, untouched.
- `image_urls` (array of strings, min 1, includes the primary as its
  first element) — carried in the submit fan-out payload to n8n and
  stored on the row. The n8n workflow can start reading it when
  multi-image posting is wired on the n8n side — a separate future task;
  until then only the primary `image_url` is actually posted (see Out of
  scope).

In the web app, `ImagePicker` manages the image list for the editor
(for resubmits: the parent job's images, plus any uploaded via
`POST /images`), lets the marketer add or remove images but never down
to zero at submit time — the submit button is disabled with zero images.
On submit, **every** image in the pool is sent as `image_urls`; the
first one is the primary. The pool ordering is editor state until
submitted.

## Backend secrets

- `openrouter_api_key` — used by both `POST /draft` and the per-platform
  tailoring in `POST /submit`.
- `n8n_webhook_url` — used by `POST /submit` to fan out to n8n.
- Supabase JWT verification secret (project JWT secret or JWKS URL,
  per the project's Supabase Auth signing mode) — wired in the built
  auth phase.
- `SUPABASE_URL` / `SUPABASE_SECRET_KEY` (service role) — already
  present; covers table access and storage upload.

## Database migration (schema change — needs yes when built)

Migrations live in `supabase/migrations/` (Supabase CLI root is the repo
root).

Already applied (previous revision's phase 0):

```sql
alter table message add column parent_job_id uuid;
alter table message add column image_urls jsonb;
```

New in this revision:

```sql
alter table message add column refinement_history jsonb;
alter table message alter column topic drop not null;
```

`topic` is a legacy `agent.py` field with no use in the web-app flow:
`POST /submit` omits it entirely (rows get null), and the n8n payload no
longer carries it. The read path (`JobOut.topic`) and the callback
contract (`Callback.topic`) stay tolerant of it because old CLI-created
rows and `agent.py`'s own flow still have real values.

All nullable. No FK constraint on `parent_job_id` (a plain uuid column
is enough for an internal tool). `image_urls` is null on rows created by
`agent.py` — the backend treats null as `[image_url]` when serving
reads. `refinement_history` is null on every row not created by
`POST /submit`; when present it is the array of drafting turns (capped
at the last 10) sent in the submit payload.

## Status values

`pending`, `approved`, `rejected`, `posted`, `failed`, `expired`,
`superseded`. Terminal (never overwritten): `posted`, `failed`,
`expired`, `superseded`.

`superseded` is written by the backend itself — when `POST /submit` is
called with a `parent_job_id`, it updates that parent job's status from
`rejected` to `superseded` as part of the same request (one extra status
write, no new endpoint). The marketer's actionable queue in the UI is
`status == rejected` only — `superseded` jobs still show up in history,
just not as something to act on.

## Backend structure

The backend follows a separation-of-concerns layout instead of a single
`main.py`:

```
backend/
  main.py            — app factory: create FastAPI app, add CORS,
                       include routers. No route logic here.
  core/
    config.py        — env loading (pydantic-settings), all env var
                       names in one place
    auth.py          — Supabase JWT verification dependency +
                       X-API-Key dependency
  routers/
    jobs.py          — GET /jobs, GET /jobs/{id}, GET /jobs/{id}/history
    drafting.py      — POST /draft, POST /submit
    images.py        — POST /images
    callbacks.py     — POST /webhook-callback, GET /status/{job_id}
    me.py            — GET /me
  schemas/
    jobs.py, drafting.py, callbacks.py
                     — pydantic request/response models; routers never
                       accept or return raw dicts
  services/
    supabase.py      — client init + all DB reads/writes
    generation.py    — OpenRouter calls (draft + platform tailoring)
                       and UTM construction
    n8n.py           — webhook POST to n8n
```

Rules:

- Routers contain HTTP concerns only (status codes, auth deps,
  validation); business logic lives in services.
- Schemas are the single source of truth for request/response shapes —
  the endpoint documentation in this spec must match them.
- No `repositories/` layer, no dependency-injection framework beyond
  FastAPI's `Depends` — deliberate: this is a small internal service.

## Endpoints

### Removed in this revision

- `POST /jobs/{job_id}/regenerate` and `POST /jobs/{job_id}/edit` —
  built under the previous revision, replaced by `POST /draft` +
  `POST /submit` below. Deleted in the restructure phase.

### Existing, unchanged

- `POST /webhook-callback` — n8n → backend, no auth, private Docker
  network only.
- `GET /status/{job_id}` — `agent.py` polling, `X-API-Key` header.

**`GET /me`**
- Auth: `Authorization: Bearer <supabase JWT>`
- Response: `{ "user_id": "...", "email": "..." }`
- 401 if the token is missing/invalid.

**`GET /jobs`**
- Auth: Bearer JWT.
- Query params (optional): `status` (CSV, e.g. `rejected,pending`),
  `campaign`.
- Response: array of job objects, newest first:
  ```json
  [{
    "job_id": "uuid",
    "parent_job_id": "uuid|null",
    "platform": "Linkedin",
    "topic": null,
    "caption": "...",
    "caption_without_utm": "...",
    "utm_link": "https://www.worldwideshippingandlogistics.com/?utm_source=linkedin&utm_medium=social&utm_campaign=testing_stage",
    "image_urls": ["https://...", "https://..."],
    "status": "rejected",
    "feedback": "too long, tighten it up",
    "refinement_history": [{ "prompt": "...", "response": "..." }],
    "campaign": "Testing_stage",
    "created_at": "iso8601",
    "updated_at": "iso8601"
  }]
  ```
  `topic` is a legacy `agent.py` field — rows created by `POST /submit`
  leave it null; only old CLI-created rows carry a value.

  `caption_without_utm` is served from the `caption_body` DB column: the
  caption with the UTM link replaced by the literal `{{LINK}}` placeholder
  token. The LLM writes the token inside the caption (never a real URL) and
  code substitutes the real link, so the AI can never mangle the UTM. At
  callback time the backend finds the link in the caption by regex
  (`split_caption`) and stores both columns; for legacy rows where
  `caption_body` is null, the same regex split runs at read time. It exists
  so the editor can pre-fill a rejected job's caption without the marketer
  ever seeing or re-appending the UTM link (the backend appends it fresh on
  submit, so exactly one UTM link ends up in the published caption either
  way).

  `utm_link` is the link actually found in the stored caption (from the
  `utm_link` column, same regex fallback), or null when the caption
  contains none. All UTM parameter values are lowercase.

  `image_urls` is the full image list (primary first). The old single
  `image_url` column was dropped by the phase 0 migration; the array is
  the only representation.

  `feedback` is nullable and, until free-text Telegram feedback is
  wired into the n8n callback (blocked by bot privacy mode in group
  chats — a separate future task), expect it to be `null`/empty on
  every row. The frontend must render an empty/absent `feedback`
  gracefully rather than assuming it's populated.

  `refinement_history` is nullable — null on rows not created by
  `POST /submit`. When a rejected job is reopened in the editor, this
  field seeds the refinement guide.

**`GET /jobs/{job_id}`**
- Auth: Bearer JWT. Same object shape as above (including
  `caption_without_utm` and `refinement_history`). 404 if unknown.

**`GET /jobs/{job_id}/history`**
- Auth: Bearer JWT.
- Ancestors only: backend walks `parent_job_id` upward from the
  requested job to the root. Descendants/sibling branches are not
  returned.
- Response: flat array of job objects, oldest first (root → requested
  job).

**`POST /images`**
- Auth: Bearer JWT.
- Body: `multipart/form-data`, single file field.
- Behavior: backend uploads the file to the `wsl_fileBucket` Supabase
  Storage bucket under a fresh path (e.g. `uploads/{uuid}-{filename}`)
  using the existing service-role client, returns the public URL.
- Response: `{ "image_url": "https://...supabase.co/storage/v1/object/public/wsl_fileBucket/uploads/..." }`
- This is a standalone endpoint — the frontend uploads first, gets a URL
  back, then includes that URL in the submit request body below.

### New

**`POST /draft`**
- Auth: Bearer JWT.
- Body: `{ "prompt": str, "previous_caption": str (optional), "refinement_note": str (optional) }`
- Behavior: **stateless** — calls OpenRouter with the server-side brand
  system prompt and returns the generated caption. No DB write, no n8n
  call, no UTM link. The first turn sends `prompt` only; refinement
  turns send `previous_caption` + `refinement_note` (the `make_captions`
  revision pattern). The endpoint sees only the current caption plus the
  new instruction, never the full turn history.
- Response: `{ "caption": str }`

**`POST /submit`**
- Auth: Bearer JWT.
- Body: `{ "caption": str, "platforms": ["Linkedin"|"Facebook", ...] (non-empty), "image_urls": [str, ...] (required, min 1, primary first), "parent_job_id": uuid (optional), "refinement_history": array (optional, last 10 turns) }`
- Behavior: `platforms` must be a non-empty subset of
  `{Linkedin, Facebook}` (422 otherwise). For **each** platform in the
  list: tailor the caption via OpenRouter with that platform's
  `make_captions` rules, append the UTM link server-side (`build_UTM`
  logic — campaign and destination link are server constants), mint a
  new `job_id`, insert a `pending` row (with `parent_job_id` and
  `refinement_history` if given, `image_urls` from the body,
  `image_url` = its first element), and POST to the n8n webhook (same
  payload shape as today minus the legacy `topic` field, one call per
  platform). If `parent_job_id` is
  set: verify that job's status is `rejected` (409 otherwise) and update
  it to `superseded` in the same request.
- Response: the array of newly created job objects (one per platform).
- Note: the platform-tailored text sent to Telegram may differ from the
  submitted editor caption — the editor draft is the base, not the
  final.

## Frontend

### Components (no router library — view state is
`'list' | 'detail' | 'editor'` held in a single top-level `useState`;
detail view takes a `job_id`)

- `App` — holds current view + selected `job_id`.
- `LoginPage` — Supabase Auth login form (email/password against
  admin-created accounts).
- `JobListPage` → `JobCard` (repeated) — platform, caption snippet,
  status badge, click to open detail. **The job list is the history
  nav**: submitted jobs only, filterable by status. There is no separate
  chat-history feature — drafting turns are not a history surface. The
  actionable queue is `status == rejected` only; `superseded` jobs are
  visible via history, not as something needing action.
- `JobDetailPage` — full caption, image preview, status, and:
  - `HistoryTimeline` — renders the lineage from `/jobs/{id}/history`.
  - A way to open a `rejected` job in the editor (loads
    `caption_without_utm` and `refinement_history` into `EditorView`).
- `EditorView` — the drafting surface: prompt/refine input, editable
  caption area, refinement guide list (from localStorage, or from
  `refinement_history` for reopened rejected jobs), and the right-panel
  submit controls: `PlatformCheckboxes`, `ImagePicker`, submit button
  (disabled with zero images).
  - `PlatformCheckboxes` — limited to LinkedIn/Facebook.
  - `ImagePicker` — manages the image pool (parent job's `image_urls`
    for resubmits, plus any uploaded via `POST /images`); add/remove
    freely, submit blocked at zero. Every image in the pool is submitted
    as `image_urls`; the first is the primary.
- `StatusBadge` — shared, maps status string → color/label.

Removed: `RegenerateForm`, `EditForm` (built under the previous
revision; deleted when `EditorView` lands).

### Hooks (`frontend/src/hooks/`)

- `useSession` — wraps Supabase Auth session/JWT. Unchanged.
- `useJobs(filters)` — `GET /jobs`, query key `['jobs', filters]`.
  Unchanged.
- `useJob(jobId)` — `GET /jobs/{id}`, query key `['job', jobId]`.
  Unchanged.
- `useJobHistory(jobId)` — `GET /jobs/{id}/history`, query key
  `['job', jobId, 'history']`. Unchanged.
- `useUploadImage()` — mutation on `POST /images`, returns the new
  `image_url` for the caller to hold in editor state. Unchanged.
- `useDraft()` — mutation on `POST /draft`; the result goes into editor
  state. Owns no query key.
- `useSubmitJobs()` — mutation on `POST /submit`; on success invalidate
  `['jobs']` and, when `parent_job_id` was set, `['job', parentId]` and
  its history key.

Removed: `useRegenerateJob`, `useEditJob`.

`frontend/src/lib/apiClient.ts` (not a hook) — thin `fetch` wrapper that
attaches the Supabase JWT as `Authorization: Bearer` and the backend base
URL, used by all hooks above.

### Query keys / invalidation map

| Key | Populated by | Invalidated by |
|---|---|---|
| `['jobs', filters]` | `useJobs` | `useSubmitJobs` success |
| `['job', jobId]` | `useJob` | `useSubmitJobs` success when `parent_job_id == jobId` |
| `['job', jobId, 'history']` | `useJobHistory` | `useSubmitJobs` success when `parent_job_id` was set (invalidate using the parent jobId, not the new ones) |

`useDraft` and `useUploadImage` own no query keys — both are one-shot
mutations whose results (a caption / a URL) live in editor state until
submit fires.

### Polling

TanStack Query `refetchInterval` on `useJobs` and `useJob` — 5s, using
`refetchIntervalInBackground: false` (built-in: pause when the browser
tab isn't focused, so it's not hammering the backend when nobody's
looking). No manual exponential backoff like `agent.py`'s poller — the
UI is a live view someone is actively watching, not a long-unattended
background wait.

## CORS

Backend allows `http://localhost:5173` (Vite dev default) for now.
Production origin for the web app itself is an open decision — add it to
the allow-list when that's picked (out of scope for v1, see below).

## Development topology

All phases below are developed and verified against a **locally-run
backend** (`uvicorn` on the laptop), which CORS already targets
(`localhost:5173`). The deployed VPS backend only exposes
`PathPrefix('/status')` via Traefik today; exposing `/me`, `/jobs`,
`/images`, `/draft`, and `/submit` on the VPS is a deploy step **after**
everything else, requiring your explicit yes — see the final phase
below.

Exception: inside the submit-endpoint and editor-UI verify steps, the
local backend still POSTs to the real n8n **production** webhook — that
part is unchanged from today and still needs your yes per run.

## Phased build order

Already built under the previous revision and carried over unchanged:
the `parent_job_id`/`image_urls` migration, backend auth + `GET /me`,
`GET /jobs` + `GET /jobs/{id}`, the frontend skeleton + job list, job
detail + history, and `POST /images`. Not re-phased here.

Each phase below ends with something you can run and see. Stop and get
a yes between phases. Migrations and live n8n calls need explicit yes.

**Phase 1 — Migration**
Add the `refinement_history` column (needs yes — schema change).
Verify: run the migration, `select refinement_history from message
limit 1;` succeeds.

**Phase 2 — Backend restructure (needs yes — refactors deployed
working code)**
Restructure the existing backend into the Backend structure layout,
moving the current `webhook-callback` and `/status` logic — and the
already-built `/me`, jobs reads, and `/images` — unchanged. Delete
`POST /jobs/{id}/regenerate` and `POST /jobs/{id}/edit` as part of the
move (their replacement is the next two phases).
Verify: the existing `agent.py` round trip (fire job → Telegram →
reject → terminal status) still passes against the restructured
backend.

**Phase 3 — `POST /draft`**
Stateless draft generation, no frontend yet.
Verify: `curl` a first-turn prompt → caption back; `curl` a refinement
turn (`previous_caption` + `refinement_note`) → revised caption. No new
DB rows, no Telegram messages.

**Phase 4 — `POST /submit`**
Fan-out submit, no frontend yet.
Verify: `curl` a fresh submit with 1 and then 2 platforms — confirm the
right number of new `pending` rows appear in Supabase with `image_urls`
and `refinement_history` set, and each row shows up as its own Telegram
approval prompt. Then `curl` a resubmit with `parent_job_id` pointing at
a real `rejected` job — confirm the children link back via
`parent_job_id` and the parent flips to `superseded`; confirm a
non-`rejected` parent returns 409. (Real n8n calls against the live
production webhook — needs your yes per run.)

**Phase 5 — `EditorView` + hooks**
`EditorView`, `useDraft`, `useSubmitJobs`, the localStorage draft slot,
and removal of `RegenerateForm`/`EditForm`/`useRegenerateJob`/
`useEditJob`.
Verify: full round trip in the browser — draft from a prompt, refine
twice (once by re-prompt, once by manual edit), attach an image, submit
to both platforms, reject one in Telegram, reopen it from the queue
(caption pre-filled without UTM, refinement guide loaded from the row),
resubmit, and watch the parent flip to `superseded` without a manual
refresh. Also verify the draft slot survives a page reload and is
overwritten by starting a new draft.

**Phase 6 — VPS routing + production CORS (needs yes; stays last)**
Expose `/me`, `/jobs`, `/images`, `/draft`, and `/submit` on the VPS
Traefik config (today only `PathPrefix('/status')` is routed); add the
web app's production origin to backend CORS once that hosting decision
is made.
Deploy-file changes deferred to this phase (decided during the Phase 2
restructure, which left `Dockerfile` and `docker-compose.yml` untouched):
- `Dockerfile`: `COPY main.py .` → `COPY backend/ .` (the backend is now
  a package of directories, and the documented build context has
  `backend/` as a subdirectory).
- `docker-compose.yml`: add `openrouter_api_key` and `n8n_webhook_url`
  to the `environment:` list — the backend requires both at startup and
  the container will crash without them.
- VPS `/docker/fastapi/.env`: add the `openrouter_api_key` and
  `n8n_webhook_url` values (names only here; values never in git).
Verify: hit each newly-routed endpoint over HTTPS against the VPS
domain instead of localhost.

## Out of scope for v1

- Campaign as a marketer-facing input field — campaign name stays a
  hardcoded server-side constant.
- Per-campaign destination URLs — the destination link stays a
  hardcoded server-side constant.
- Server-side persistence of unsubmitted drafts — drafting state is
  localStorage only (per-user per-browser, lost across devices).
- Multi-draft management — one draft slot per user; new draft or
  reopened rejected job overwrites it.
- WhatsApp as an approval channel.
- Auto-regeneration on rejection — a rejected job waits for the
  marketer; nothing fires automatically.
- Grouping multiple platforms under one *shared* Telegram approval —
  fan-out creates independent rows/approvals per platform instead
  (see above).
- `MAX_ROUNDS` retry cap — unlimited draft turns and resubmit attempts
  in v1.
- Self-signup, password reset, roles/permissions — admin-created accounts
  only.
- Backend posting directly to social platforms — n8n + PostProxy keep
  owning that entirely; the web app never bypasses Telegram.
- Submitting a job with no image at all — `image_urls` is required with
  min 1 (the first element is the primary `image_url`); the submit
  button is disabled with zero images.
- n8n workflow changes to actually attach every image in `image_urls`
  to the social post — until that's built on the n8n side, only the
  primary `image_url` is posted, and the Telegram approval preview
  likewise shows the primary image only.
- Platforms beyond LinkedIn/Facebook.
- Production hosting decision for the web app itself (static host,
  subdomain, etc.) — CORS is only set up for local dev in v1.
- Browser extension — the hooks/UI split sets up for it, but it isn't
  built now.
- Notifications beyond in-app UI (no email/push/Slack).
- Full lineage tree view (descendants/branches) — v1 history is
  ancestor chain only.
- Pagination on `/jobs` — the table grows unboundedly with unlimited
  retries × platform fan-out; deliberately deferred.
- Idempotency/double-click guard on submit — two rapid submits produce
  duplicate fan-outs, and the 409-on-non-rejected parent check has a
  read-then-write race; deliberately deferred.
- Size/type validation on `POST /images`, and cleanup of orphaned
  uploads left behind when a draft is abandoned before submit.
- Confirming `wsl_fileBucket` is actually configured as a **public**
  bucket — if it isn't, the "public URL" `POST /images` returns won't
  render for marketers.
- Platform string casing: `"Linkedin"` must match `agent.py`'s casing
  exactly everywhere (table rows, `status` filters, `platforms` body
  values) — a mismatch silently drops rows from filters instead of
  erroring.
