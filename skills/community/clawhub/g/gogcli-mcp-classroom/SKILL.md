---
name: gogcli-mcp-classroom
description: Use when the user asks to manage Google Classroom — create or update courses, enroll students and teachers, post announcements, create assignments or materials, view submissions, grade work, manage topics, guardians and assignees, or send/accept invitations. Triggers for requests involving classrooms, courses, assignments, coursework, course materials, homework, student rosters, guardians/parents, gradebook, or classroom management. Includes auth and Classroom tools only.
---

# gogcli-mcp-classroom

Extended Google Classroom MCP server via [gogcli](https://github.com/openclaw/gogcli) — 68 tools: auth (8), the `gog_classroom_run` escape hatch, and 59 dedicated Classroom tools spanning courses, students, teachers, coursework, materials, submissions, announcements, assignees, topics, invitations, guardians, and profiles.

- **Source:** [github.com/chrischall/gogcli-mcp](https://github.com/chrischall/gogcli-mcp)

## Requirements

- [gogcli](https://github.com/openclaw/gogcli) installed and authenticated
- Node.js 22 or later

## Setup

```json
{
  "mcpServers": {
    "gogcli-classroom": {
      "command": "npx",
      "args": ["-y", "gogcli-mcp-classroom"],
      "env": {
        "GOG_ACCOUNT": "you@gmail.com"
      }
    }
  }
}
```

## Tools (68)

The 8 auth tools (`gog_auth_*`), plus:

| Area | Tools |
|------|-------|
| Courses | `gog_classroom_courses_list`, `gog_classroom_courses_get`, `gog_classroom_courses_create`, `gog_classroom_courses_update`, `gog_classroom_courses_delete`, `gog_classroom_courses_archive`, `gog_classroom_courses_unarchive`, `gog_classroom_courses_join`, `gog_classroom_courses_leave`, `gog_classroom_courses_url` |
| Students | `gog_classroom_students_list`, `gog_classroom_students_get`, `gog_classroom_students_add`, `gog_classroom_students_remove` |
| Teachers | `gog_classroom_teachers_list`, `gog_classroom_teachers_get`, `gog_classroom_teachers_add`, `gog_classroom_teachers_remove` |
| Roster | `gog_classroom_roster` (combined students + teachers) |
| Coursework | `gog_classroom_coursework_list`, `gog_classroom_coursework_get`, `gog_classroom_coursework_create`, `gog_classroom_coursework_update`, `gog_classroom_coursework_delete`, `gog_classroom_coursework_assignees` |
| Submissions | `gog_classroom_submissions_list`, `gog_classroom_submissions_get`, `gog_classroom_submissions_grade`, `gog_classroom_submissions_return`, `gog_classroom_submissions_turn_in`, `gog_classroom_submissions_reclaim` |
| Announcements | `gog_classroom_announcements_list`, `gog_classroom_announcements_get`, `gog_classroom_announcements_create`, `gog_classroom_announcements_update`, `gog_classroom_announcements_delete`, `gog_classroom_announcements_assignees` |
| Materials | `gog_classroom_materials_list`, `gog_classroom_materials_get`, `gog_classroom_materials_create`, `gog_classroom_materials_update`, `gog_classroom_materials_delete` |
| Topics | `gog_classroom_topics_list`, `gog_classroom_topics_get`, `gog_classroom_topics_create`, `gog_classroom_topics_update`, `gog_classroom_topics_delete` |
| Invitations | `gog_classroom_invitations_list`, `gog_classroom_invitations_get`, `gog_classroom_invitations_create`, `gog_classroom_invitations_accept`, `gog_classroom_invitations_delete` |
| Guardians | `gog_classroom_guardians_list`, `gog_classroom_guardians_get`, `gog_classroom_guardians_delete` |
| Guardian invitations | `gog_classroom_guardian_invitations_list`, `gog_classroom_guardian_invitations_get`, `gog_classroom_guardian_invitations_create` |
| Profile | `gog_classroom_profile_get` (self or by userId) |
| Escape hatch | `gog_classroom_run` (refuses anything that reaches students without asking, and names the tool that asks) |

Anything that reaches someone — publishing, widening assignees, roster changes for someone else, invitations, guardian removal, permanent deletes — asks the user to confirm first. To stage coursework or a material without asking, create it with state DRAFT and no scheduled time.
