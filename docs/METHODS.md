# Code and methods used

## Technologies
| Layer | Used | Why |
|---|---|---|
| Frontend | HTML, CSS, JavaScript (no framework) | light, no build step |
| Backend | Python, Flask | simple API server |
| AI | Google Gemini REST API through `requests` | no extra SDK |
| Storage | SQLite | built into Python |
| Testing | pytest | automated checks |
| Hosting | gunicorn on Render | HTTPS for phones |

## Techniques
| Technique | Where |
|---|---|
| Prompt engineering with fixed classification rules | `backend/prompts.py` |
| Structured output (JSON schema) | `prompts.py`, `ai_service.py` |
| Instruction to ignore commands inside client text | `prompts.py` |
| Model fallback and retry with a time limit | `ai_service.py` |
| Evidence grounding (quote verification) | `validator.py` |
| Rule-based text matching (regular expressions) | `demo_analyzer.py` |
| Sliding-window rate limiting | `app.py` |
| Parameterised SQL (prevents injection) | `database.py` |
| Safe DOM rendering (prevents script injection) | `frontend/app.js` |
| Responsive grid: 1 column on phone, 3 on laptop | `frontend/styles.css` |
| Installable web app (manifest, service worker) | `frontend/` |

## Main functions
| Function | File | Job |
|---|---|---|
| `create_app` | app.py | builds the server and routes |
| `analyze` | app.py | validates input, runs analysis |
| `analyze_with_gemini` | ai_service.py | calls the AI with fallback |
| `build_user_prompt` | prompts.py | wraps client text in markers |
| `validate` | validator.py | cleans and checks the result |
| `find_evidence` | validator.py | locates a quote in the request |
| `analyze_offline` | demo_analyzer.py | keyword draft |
| `save_brief`, `list_briefs`, `get_brief`, `delete_brief` | database.py | storage |
| `analyze` | app.js | sends the request |
| `render`, `renderGroup`, `renderList` | app.js | draws the editable brief |
| `toText`, `copy`, `download` | app.js | export |

## Team responsibilities (from the proposal)
| Member | Files to understand |
|---|---|
| Md Yusuf Ali (AI) | prompts.py, ai_service.py, validator.py |
| N Abhishek (Frontend) | frontend/ |
| Manjunatha (Backend) | app.py, database.py, config.py, tests/ |
