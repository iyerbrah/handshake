# Handshake

A take-home for Upwright, built from the brief at <https://github.com/shrivatsas/handshake>.

A fund administrator's operations team receives partner capital account statements in many formats. This project pulls out the key figures (commitment, contributions, distributions, NAV), links every figure to the exact page or cell it came from, flags anything doubtful, and lets a person accept or correct each figure before anyone relies on it.

It is built as two pieces that agree through a written contract:

| Piece | What it does | Stack |
|---|---|---|
| `service/` | Extraction service. Reads an uploaded document, returns each figure with its citation, confidence and flags, and stores reviewer decisions. | Python 3.12, FastAPI, SQLite |
| `desk/` | Review desk. Uploads a document, shows each figure beside its source, puts doubtful figures first, and records accept or correct. | React, TypeScript, Vite |
| `contract/openapi.yaml` | The contract between them. Written first; both sides are generated from it. | OpenAPI 3.1 |

## Run it

> Run instructions arrive with the code. The target is a single `make dev` to run both pieces, with `make test` for the full test suite.

### Desk

```
cd desk
npm ci
npx playwright install chromium   # once: the browser for the end-to-end test
npm run dev            # the desk on http://localhost:5173, talking to the service on :8000
npm run dev:fixtures   # the desk on built-in sample data, no service needed
npm test               # contract types up to date, then unit tests
npm run test:e2e       # upload, review, correct, read back through the browser; starts its own service (:8001) and desk (:5174)
```

## Layout

```
contract/   the API contract (source of truth)
service/    extraction service
desk/       review desk
samples/    the two synthetic sample documents from the brief
docs/       DECISIONS.md: what was decided, what was rejected, and why
SUBMISSION.md  the one-page write-up
```

## Status

- [x] Repository base and decision log
- [x] Contract (`contract/openapi.yaml`, v0.1.0)
- [ ] Extraction service
- [ ] Review desk
- [ ] Tests that cross the boundary (HTTP and UI)
- [ ] Write-up
