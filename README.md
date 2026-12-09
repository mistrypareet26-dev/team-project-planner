# Team Project Planner

A Django API for managing **users**, **teams**, and **project boards with tasks**.
Business logic lives in plain Python classes that extend the provided base classes, and data is persisted in local JSON files.

- 18 methods across three modules (users, teams, boards and tasks)
- JSON in, JSON out, with specific validation errors for every invalid input
- Atomic file writes, with no database setup needed
- A readable `.txt` report for any board

---

## Quick start

Requires Python 3.12 or newer (needed by Django 6).

```bash
python -m venv venv
venv\Scripts\activate          # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
python manage.py runserver
```

The API is now at `http://127.0.0.1:8000/api/`.


### Try it

```python
import requests

BASE = "http://127.0.0.1:8000/api"
post = lambda path, body: requests.post(f"{BASE}/{path}", json=body).json()

alice = post("users/create", {"name": "alice", "display_name": "Alice"})["id"]
team = post("teams/create", {"name": "Core", "description": "Core team", "admin": alice})["id"]
board = post("boards/create", {"name": "Sprint 1", "description": "First sprint", "team_id": team})["id"]
task = post("tasks/add", {"board_id": board, "title": "Design", "description": "UI", "user_id": alice})["id"]

post("tasks/update_status", {"id": task, "status": "COMPLETE"})
post("boards/close", {"id": board})
print(post("boards/export", {"id": board}))   # {"out_file": "board_<id>.txt"}
```

---

## Project structure

```
.
├── user_base.py                 # Given interfaces (unchanged)
├── team_base.py
├── project_board_base.py
├── implementations/
│   ├── user_implementation.py   # UserImplementation
│   ├── team_implementation.py   # TeamImplementation
│   └── board_implementation.py  # BoardImplementation
├── storage/
│   └── json_storage.py          # load_data / save_data
├── planner_app/
│   ├── views.py                 # make_view(): wraps a method as a Django view
│   └── urls.py                  # one URL per API method
├── planner_project/             # Django settings and root URLs
├── db/                          # JSON data files (created at runtime)
├── out/                         # Exported board reports (.txt)
├── manage.py
└── requirements.txt
```

---

## Architecture

```
HTTP request ──► Django view ──► Implementation class ──► json_storage ──► db/*.json
   (JSON)        make_view()     (validation + rules)     (atomic write)
```

| Layer | Responsibility |
|---|---|
| **Views** (`planner_app`) | Turn the HTTP body into a string, call one method, and return its JSON. Catch `ValueError` and return a `400`. No business logic. |
| **Implementations** | All validation, constraints and rules. They take and return JSON strings exactly as the base-class docstrings describe, so they work without Django. |
| **Storage** | Read and write whole JSON files. The only code that touches the disk. |

This keeps each layer small, and the rules can be tested without starting a server.

---

## API reference

All endpoints are `POST` with a JSON body, except the two `GET` list endpoints.
Success returns `200` and the JSON response. Any invalid input returns `400` with `{"error": "<message>"}`.

### Users

| Endpoint | Request body | Response |
|---|---|---|
| `POST /api/users/create` | `{"name", "display_name"}` | `{"id"}` |
| `GET  /api/users/list` | none | `[{"name", "display_name", "creation_time"}]` |
| `POST /api/users/describe` | `{"id"}` | `{"name", "description", "creation_time"}` |
| `POST /api/users/update` | `{"id", "user": {"display_name", "name"?}}` | `{}` |
| `POST /api/users/teams` | `{"id"}` | `[{"name", "description", "creation_time"}]` |

### Teams

| Endpoint | Request body | Response |
|---|---|---|
| `POST /api/teams/create` | `{"name", "description", "admin"}` | `{"id"}` |
| `GET  /api/teams/list` | none | `[{"name", "description", "creation_time", "admin"}]` |
| `POST /api/teams/describe` | `{"id"}` | `{"name", "description", "creation_time", "admin"}` |
| `POST /api/teams/update` | `{"id", "team": {"name"?, "description"?, "admin"?}}` | `{}` |
| `POST /api/teams/add_users` | `{"id", "users": [ids]}` | `{}` |
| `POST /api/teams/remove_users` | `{"id", "users": [ids]}` | `{}` |
| `POST /api/teams/users` | `{"id"}` | `[{"id", "name", "display_name"}]` |

### Boards and tasks

| Endpoint | Request body | Response |
|---|---|---|
| `POST /api/boards/create` | `{"name", "description", "team_id", "creation_time"?}` | `{"id"}` |
| `POST /api/boards/close` | `{"id"}` | `{}` |
| `POST /api/boards/list` | `{"id": "<team_id>"}` | `[{"id", "name"}]` (OPEN boards only) |
| `POST /api/boards/export` | `{"id"}` | `{"out_file"}` |
| `POST /api/tasks/add` | `{"board_id", "title", "description", "user_id", "creation_time"?}` | `{"id"}` |
| `POST /api/tasks/update_status` | `{"id", "status"}` where status is `OPEN`, `IN_PROGRESS` or `COMPLETE` | `{}` |

`?` marks an optional field.

### Constraints

| Item | Rule |
|---|---|
| User name | Unique, max 64 characters |
| Display name | Max 64 on create, max 128 on update |
| Team name | Unique, max 64 characters |
| Team description | Max 128 characters |
| Team members | Max 50 per team, and max 50 ids per add/remove request |
| Board name | Unique within a team, max 64 characters |
| Board description | Max 128 characters |
| Task title | Unique within a board, max 64 characters |
| Task description | Max 128 characters |

---

## Business rules

- A board can be **closed** only when every task on it is `COMPLETE`. Closing records the `end_time`.
- Tasks can be added only to an `OPEN` board, and cannot be changed once it is closed.
- A task can be assigned only to an existing user who is a **member of the board's team**.
- The team **admin** is automatically a member and cannot be removed. Change the admin first.
- User names cannot be changed after creation.

---

## Board export

`POST /api/boards/export` writes `out/<board_id>.txt`:

```
============================================================
  BOARD: Sprint 1
============================================================
  Team     : Core
  Status   : CLOSED
  Created  : 2026-12-09 20:05:37
  Closed   : 2026-12-09 20:05:37
  Progress : 2/2 done (100%)

--- OPEN (0) ------------------------------

--- IN_PROGRESS (0) ------------------------------

--- COMPLETE (2) ------------------------------
  * Design  ->  Alice
      UI
  * Build  ->  Bob
      API
```

Tasks are grouped by status, shown with the assignee's display name, and the header carries the team, dates and a completion percentage.

---

## Design decisions

| Decision | Why |
|---|---|
| **Thin views, one `make_view` helper** | 18 endpoints would otherwise repeat the same body-reading and error handling. Rules stay in one place, the implementations. |
| **JSON files for storage** | No setup, human-readable, and a good fit for the scale. `save_data` writes a temp file and then replaces the real one, so a crash cannot leave a half-written file. |
| **Paths built from `__file__`** | Data always lands in the project's `db/` and `out/` folders, whatever directory the server starts from. |
| **Validate before reading storage** | Bad input never causes a file read, and errors are cheap. |
| **Fresh load on every call** | Nothing is cached in memory, so there is no stale data. |
| **One exception type (`ValueError`)** | Callers handle a single error type, and the message says what is wrong. |
| **Small shared helpers** (`_parse`, `_clean_str`, `_get_id`, `_find`) | Each rule is written once per module, so a fix applies to every method. |
| **Separate `tasks.json` and `boards.json`** | Updating a task status does not rewrite its board record. |
| **Prefixed `uuid4` ids** (`user_`, `team_`, `board_`, `task_`) | No counter to persist, no collisions, and the id shows what it refers to. |
| **`dict` lookups where useful** | For example `list_team_users` and `export_board` build an id-to-user map instead of searching the list for every member. |

### Data files (`db/`)

| File | Record fields |
|---|---|
| `users.json` | `id`, `name`, `display_name`, `creation_time` |
| `teams.json` | `id`, `name`, `description`, `admin`, `users` (list of user ids), `creation_time` |
| `boards.json` | `id`, `name`, `description`, `team_id`, `status`, `creation_time`, `end_time` |
| `tasks.json` | `id`, `board_id`, `title`, `description`, `user_id`, `status`, `creation_time` |

---

## Assumptions

Where the interfaces were silent, these choices were made:

**General**
- Text values are trimmed, and uniqueness checks are case-sensitive.
- Methods with no documented return value return `{}`.
- Descriptions may be empty, but must be strings.

**Users**
- The user has no separate description, so `describe_user` returns `display_name` as `description`.
- `update_user` requires `display_name`. `name` is optional, but if sent it must equal the stored name.

**Teams**
- The admin must be an existing user. Setting a new admin makes them a member.
- `update_team` fields are all optional, but at least one must be sent.
- Adding someone who is already a member, or removing someone who is not, is ignored and not treated as an error. Duplicate ids in one request are merged.
- If any user id in an `add_users` request does not exist, the whole request fails and nobody is added.

**Boards and tasks**
- `add_task` takes a `board_id`. The interface docstring omits it, but a task must belong to a board.
- `creation_time` is optional in requests. If it is missing, the current time is used.
- A board with no tasks can be closed, and closing a closed board is an error.
- `list_boards` returns only `OPEN` boards, as its comment says.

---

## Known limitations and next steps

- **Whole-file reads and writes.** Every call loads and rewrites its JSON file. This is fine for a small dataset, but a database would scale better.
- **No locking.** Two simultaneous writers could overwrite each other. A database, or a file lock, would fix this.
- **Linear scans.** Uniqueness checks and lookups by id are O(n) over the loaded list.
- **Error types.** Invalid input and not-found both raise `ValueError` and return `400`. A small exception hierarchy would let the API return `404` and `409` where they fit.
- **Shared helpers.** `_parse` and `_clean_str` are repeated in each implementation class and could move into a shared `utils` module.
- **No authentication.** Every endpoint is open, as the task did not call for access control.
