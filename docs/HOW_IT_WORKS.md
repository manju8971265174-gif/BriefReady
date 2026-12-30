# How BriefReady works

```
Browser (frontend/)
   │  POST /api/analyze {"text": "..."}
   ▼
Flask (app.py): check input, rate limit
   │
   ├── key set ──► ai_service.py ──► Gemini API (JSON forced by a schema)
   └── no key  ──► demo_analyzer.py (keyword rules)
   ▼
validator.py: check fields, verify every evidence quote
   ▼
Browser: editable brief ──► copy / download / print / save (SQLite)
```

## One request, step by step
1. The user pastes text and presses **Analyse request**.
2. The server rejects empty, too short or over-long text before any AI call.
3. The server sends the text to Gemini with fixed rules (`prompts.py`) and a JSON schema, so the reply has a known shape. The API key stays on the server.
4. If a model is retired, busy or over its limit, the next model in the list is tried. A malformed answer is retried once. A bad key stops immediately.
5. The validator searches the original request for each evidence quote. Case, spacing and curly quotes may differ; the words may not. A "confirmed" item with no matching quote is moved to **Unclear**. This limits invented requirements, but it cannot prove the AI's interpretation is right, so a person must review.
6. The browser shows the result. The user edits, removes, adds or moves items, then copies or downloads it.

## API
| Method and path | Purpose |
|---|---|
| `GET /api/health` | status, AI on/off, limits |
| `POST /api/analyze` | `{text, demo?}` returns `{brief, engine}` |
| `POST /api/briefs` | save a brief |
| `GET /api/briefs` | list your saved briefs |
| `GET`, `DELETE /api/briefs/<id>` | open or delete one |

Save routes need the `X-Owner-Token` header, a random ID the browser creates.

## Privacy and security
- The original message is not saved. A saved brief contains the short quotes from it.
- Saving happens only when the user presses **Save**.
- AI text is inserted as plain text, never as HTML.
- Security headers, size limits and a per-IP rate limit are applied.
- There are no user accounts. The browser token separates saved briefs; clearing browser data loses access to them.

## Limitations
- The offline mode is a simple English keyword matcher. It exists for running without a key.
- AI output varies between runs and can misclassify.
- One request produces one brief. No email, project-tool or payment integrations (as in the proposal).
