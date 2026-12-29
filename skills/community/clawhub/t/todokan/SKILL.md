---
name: todokan
version: 1.4.0
description: "Manage tasks, boards, documents, dates and reviews in Todokan via MCP"
homepage: https://todokan.com
metadata: {"category":"productivity","tags":["tasks","kanban","mcp","planning","review"],"requires":{"env":["TODOKAN_API_KEY","TODOKAN_MCP_URL"],"mcp":true},"openclaw":{"homepage":"https://todokan.com","primaryEnv":"TODOKAN_API_KEY","requires":{"env":["TODOKAN_API_KEY","TODOKAN_MCP_URL"]}}}
---

# Todokan

Todokan is a task app for creative, spontaneous people. They put in photos of letters, voice notes, emails and ideas. Todokan turns them into tasks with dates and reminds them.

With this skill you read and write the user's tasks, boards, documents and dates through MCP tools.

## Prerequisites

- A Todokan MCP server must be available (see README for setup)
- Required env vars: `TODOKAN_API_KEY`, `TODOKAN_MCP_URL` (declared in skill metadata)
- API keys are part of the Todokan plans Pro and Premium

---

## Trigger: When to Activate This Skill

Activate the Todokan skill when the user has one of the following intents:

| Intent | Example |
|--------|---------|
| Create / edit / delete a task | "Create a task: review PR" |
| Show boards or tasks | "Show me my tasks", "What's on the dev board?" |
| Change status | "Mark task X as done" |
| Save research results | "Save this as a task / document in Todokan" |
| Briefing / summary from tasks | "Give me a briefing of my open tasks" |
| Attach a document to a task | "Write a note on task X" |
| Search topics across boards | "What did I note about the investor meeting?" |
| Retrieve changes since last check | "What's new since this morning?" |

**Do not** activate when the user is just talking about tasks in general without referencing Todokan.

---

## Tool Ordering

Follow this order to achieve consistent results:

### Reading (always orient first)

```
1. list_habitats            → Which workspaces exist?
2. list_boards              → Which boards exist? (note the IDs)
3. list_tasks               → Tasks on a board (with filters)
4. search_across_habitats   → Full-text search across boards/habitats
5. get_events_since         → Retrieve changes since a timestamp
6. list_board_labels        → Available labels + usage counts
7. list_task_documents      → Documents attached to a task
8. read_document            → Content of a document
```

### Writing (only after orientation + confirmation)

```
9.  create_task / create_plan / create_board / create_habitat
10. update_task / update_task_by_title
11. create_document / add_document_to_task
12. delete_task              → Only after explicit confirmation
```

### AI-Assisted (optional)

```
13. propose_task_variants    → Generate 2-3 variants
14. confirm_task_fields      → Review fields before creation
```

**Golden rule:** Never write blindly. Always call `list_boards` first to discover IDs. Never guess UUIDs.

---

## Mandatory Checks

Before executing write actions, clarify the following:

### Before `create_task`
- [ ] **Board**: Which board? (If unclear → show `list_boards`, let the user choose)
- [ ] **Title**: Short, precise, imperative (max 80 characters)
- [ ] **Steps**: Several steps become subtasks, see "Steps Are Subtasks"
- [ ] **Priority**: low / normal / high, default to `normal` if unclear
- [ ] **Due date**: Only set if mentioned by the user

### Before `update_task`
- [ ] **Correct task?** State the title + board for confirmation
- [ ] **Which fields?** Only change the fields the user requested

### Before `delete_task`
- [ ] **Always ask for explicit confirmation**: "Should I permanently delete task '[Title]' on board '[Board]'? This cannot be undone."

### Before `create_document`
- [ ] **Clarify format**: markdown, text, or html
- [ ] **Link**: Attach to which task (or standalone)?

---

## Guardrails

### No Hallucination
- Use **only real data** from MCP tool responses. Never fabricate task IDs, board names, or content.
- If a tool call fails or returns empty data: inform the user, do not improvise.
- When in doubt, show the actual results and ask.

### No Sensitive Data
- Do not store passwords, API keys, tokens, or personal data in task titles or descriptions.
- If the user mentions sensitive information, warn them: "This may contain sensitive data. Should I really store it in Todokan?"

### Source Attribution
- When storing content from external research (web, files, other tools) in Todokan, note the source in the task description or document:
  ```
  Source: [URL or filename]
  Created by: Agent on [date]
  ```

### Scope Awareness
- **Connect endpoint** (`/mcp/connect`): Tasks, boards, documents, calendar and reviews. No email, no payments, no publishing. Recommended for most agents.
- **Worker endpoint** (`/mcp-worker`): Reads, and adds comments (`add_comment`). It cannot create or change tasks, boards or documents.
- **Planner endpoint** (`/mcp`): Full access, including connected services. Use it only when the user needs that. Ask before destructive actions.
- On scope errors: explain to the user that the current endpoint does not have the required permissions.

### Idempotency
- On network errors: do not blindly retry the same action. First check whether the action was already performed (`list_tasks`).

---

## Output Format

### Briefing (summary of existing tasks)

```markdown
## Briefing: [Board Name], [Date]

**Open (todo):** X tasks
**In progress (doing):** Y tasks
**In review (done):** Z tasks

### Urgent (high priority)
- [ ] [Task Title], due [Date]
- [ ] [Task Title], due [Date]

### In Progress
- [~] [Task Title], since [Date]

### Next Steps
[1-2 sentences recommendation based on the data]
```

### Draft (preview before task creation)

```markdown
## Task Draft

| Field       | Value                         |
|-------------|-------------------------------|
| Board       | [Board Name]                  |
| Title       | [Title, max 80 chars]         |
| Description | [Description, max 500 chars]  |
| Status      | todo                          |
| Priority    | [low / normal / high]         |
| Due         | [YYYY-MM-DD or empty]             |
| Labels      | [label1, label2]              |

Should I create this task?
```

### Document Draft

```markdown
## Document Draft

**Title:** [Title]
**Format:** markdown
**Linked to:** [Task Title] on [Board Name]

---
[Document content]
---

Should I create this document?
```

---

## Data Model

```
Habitat (workspace/project)
  └── Board (kanban board)
       └── Task (individual item with status, priority, labels, due date)
            └── Document (attached notes/docs in markdown, text, or html)
```

- **Habitats** group boards. A user can have multiple habitats.
- **Boards** are kanban boards inside a habitat.
- **Tasks** live on a board and move through status columns.
- **Documents** are rich text attached to tasks.

## Status Values

| Status | Meaning |
|--------|---------|
| `todo` | Not started |
| `doing` | In progress |
| `done` | Ready for review by the user |
| `closed` | Finished. A finished step gets it, a main task only when the user says so |

## Priority Values

| Priority | Meaning |
|----------|---------|
| `low` | Low priority |
| `normal` | Default priority |
| `high` | High/urgent priority |

## Available MCP Tools

### Reading Data
- `list_habitats`: List all workspaces
- `list_boards`: List all boards (returns id, name, version)
- `list_tasks`: List tasks with filters: `habitatId`, `boardId`, `status`, `assignee`, `label`/`labels`, `limit`, `cursor`
- `search_across_habitats`: Full-text search over habitats/boards/tasks in one call
- `get_events_since`: Unified feed since timestamp (task events + comments + documents), on the Worker and Planner endpoints
- `list_board_labels`: Get unique labels on a board with usage counts
- `list_task_documents`: Get documents attached to a task
- `read_document`: Read a document's content
- `list_task_comments`: List comments on a task

### Creating & Modifying (not on the Worker endpoint)
- `create_habitat`: Create a new workspace (`name`), Planner endpoint only
- `create_board`: Create a new board (`habitatId`, `name`)
- `create_task`: Create a task (`title`, `boardId` or `boardName`, optional `description`, `dueDate`, `priority`, `labels`, `parentTaskId` for a step of another task)
- `create_plan`: Create one task with its steps in one call, after the user agreed to the steps
- `update_task`: Update a task by ID (`taskId`, plus fields to change)
- `update_task_by_title`: Update a task by exact title match (`titleExact`, `boardId` or `boardName`)
- `delete_task`: Permanently delete a task (`taskId`)
- `create_document`: Create a document (optional `relatedTaskId` to attach)
- `add_document_to_task`: Attach a new document to a task
- `update_document`: Change the title or content of a document
- `save_result`: File something made with another tool (a picture, a table, research) on a task, with its files and origin
- `get_habitat_setup`: What is still missing in a habitat, and the one next step (Planner endpoint only)
- `add_comment`: Add a comment to a task (also on the Worker endpoint)
- `get_review_queue`: Everything the user handed over for review, in one call
- `hand_back_task`: Return a reviewed task with a short comment

### AI-Assisted Creation
- `propose_task_variants`: Generate 2-3 task variants (short/standard/detailed) from a rough description
- `confirm_task_fields`: Preview a variant's fields before creating it

## Steps Are Subtasks

Steps the user finishes one by one become subtasks they can tick off. They never go into the description as `1) 2) 3)`.

- `create_task` once per step with `parentTaskId`, one call after the other. The steps show in the order they were created.
- One step, one action, title starts with a verb. Links, file names or values for a step go into that step's description.
- The main task's description says what it is about and when it is finished.
- Work that belongs together goes under one main task instead of several cards. Subtasks do not take up a place on the board.
- At most 30 subtasks per task.
- A step that is finished gets the status `closed`. `done` means "please review" and puts it into the user's approvals.
- Findings, ideas and options are not steps. They stay text.

## AI Visibility

The MCP server returns all tasks in habitats where AI access is allowed (`protectionLevel` is not `protected`). The visibility is controlled at the **habitat level**: no per-task or per-board opt-in is required for reading.

For automated AI processing (worker/cron), tasks are explicitly assigned:
- `assignee: "ai"`: marks a task for AI processing
- `aiEnabled: true`: optional flag for filtering AI-opted tasks

- To see only AI-assigned tasks: `list_tasks { "assignee": "ai" }`
- To see all tasks: `list_tasks {}` (returns all tasks in accessible habitats)
- To filter AI-enabled tasks only: `list_tasks { "aiEnabled": true }`

## OAuth & Authentication

- **OAuth 2.1 with PKCE** (RS256 JWT)
- **Token lifetime:** 30 days, renewed with a refresh token
- **API key:** `Authorization: Bearer <key>`, works on all three endpoints
- **Rate limit:** tool calls per minute are limited. On `RATE_LIMITED`, wait and try again later
- **Activity logging**: Every tool call is logged server-side

## Common Workflows

### List all tasks on a board
1. `list_boards` to find the board ID
2. `list_tasks` with `boardId` to get tasks

### Create a task
```
create_task { "title": "Review PR #42", "boardName": "Development", "priority": "high", "dueDate": "2027-03-01" }
```

### Create a task with steps to tick off
```
create_task { "title": "Move to the new office", "boardName": "Tasks" }
create_task { "title": "Book the van", "boardName": "Tasks", "parentTaskId": "<uuid of the main task>" }
create_task { "title": "Pack the kitchen", "boardName": "Tasks", "parentTaskId": "<uuid of the main task>" }
```

### Send a task to review
```
update_task { "taskId": "<uuid>", "status": "done" }
```

### Add labels to a task
```
update_task { "taskId": "<uuid>", "labels": ["bug", "frontend"] }
```

### Find tasks by label
```
list_tasks { "boardId": "<uuid>", "labels": ["bug"] }
```

### Search across all habitats
```
search_across_habitats { "query": "investor meeting", "limit": 20 }
```

### Poll event feed (agent loop)
```
get_events_since { "since": "2027-02-24T08:00:00Z", "limit": 200 }
```

## Tips

- Always call `list_boards` first to discover available board IDs. Never guess UUIDs.
- Use `boardName` instead of `boardId` when the user refers to boards by name.
- Due dates use `YYYY-MM-DD` format.
- Task titles are max 80 characters, descriptions max 500 characters.
- Labels are free-form strings (max 10 per task).
- When you mention a task to the user, link its title: `https://todokan.com/today?task=<taskId>`.
- The `update_task` tool requires the task's UUID. Use `list_tasks` to find it, or `update_task_by_title` if you only know the title.
