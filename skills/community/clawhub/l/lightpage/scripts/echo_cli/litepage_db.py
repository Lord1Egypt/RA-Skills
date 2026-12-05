"""Creator database inventory and operations."""

import json
import re
import uuid
from pathlib import Path

from echo_cli.compat import subparsers


def commands(root):
    group = root.add_parser("db", help="Manage assigned LightPage databases")
    actions = subparsers(group, dest="db_command")
    listing = actions.add_parser("list", help="List assigned databases")
    listing.add_argument("--cursor", type=uuid.UUID)
    actions.add_parser("apply", help="Request access to a LightPage database")
    status = actions.add_parser("status", help="Read a database's state")
    status.add_argument("--db", type=uuid.UUID)
    executing = actions.add_parser("execute", help="Execute SQL once as the database owner")
    executing.add_argument("--db", type=uuid.UUID)
    executing.add_argument("--file", type=Path, required=True)
    operations = actions.add_parser("operation", help="Manage reusable work data operations")
    operation = subparsers(operations, dest="operation_command").add_parser(
        "apply", help="Register a data operation"
    )
    operation.add_argument("name")
    operation.add_argument("--db", type=uuid.UUID)
    operation.add_argument("--file", type=Path, required=True)
    schema = actions.add_parser("schema", help="Manage database tables")
    schema_actions = subparsers(schema, dest="schema_command")
    create = schema_actions.add_parser("apply", help="Create a managed database table")
    create.add_argument("name")
    create.add_argument("--db", type=uuid.UUID)
    create.add_argument("--file", type=Path, required=True)


def execute(api, args):
    root = "/v1/hosting/db"

    def list_databases(cursor=None, limit=20):
        params = {"limit": limit}
        if cursor:
            params["cursor"] = str(cursor)
        return api.request(
            "GET", root + "/databases", params=params, authenticated=True, response_limit=16384
        )

    if args.db_command == "list":
        return list_databases(args.cursor)
    if args.db_command == "apply":
        return api.request("POST", root + "/applications", authenticated=True, response_limit=8192)
    database_id = args.db
    if database_id is None:
        items = list_databases(limit=2)["items"]
        if len(items) != 1:
            raise ValueError("Specify --db using a database ID from lightpage db list")
        database_id = items[0]["id"]
    if args.db_command == "execute":
        with args.file.open("rb") as source:
            data = source.read(16385)
        if len(data) > 16384:
            raise ValueError("SQL must be at most 16 KiB")
        return api.request(
            "POST",
            "{}/databases/{}/execute".format(root, database_id),
            json={"sql": data.decode("utf-8")},
            authenticated=True,
            response_limit=131072,
        )
    if args.db_command in ("operation", "schema"):
        if not re.fullmatch(r"[a-z][a-z0-9_]{0,62}", args.name):
            raise ValueError("Use a lowercase name of at most 63 characters")
        with args.file.open("rb") as source:
            data = source.read(16385)
        if len(data) > 16384:
            raise ValueError("Operation definition must be at most 16 KiB")
        group = "operations" if args.db_command == "operation" else "schema/tables"
        return api.request(
            "PUT",
            "{}/databases/{}/{}/{}".format(root, database_id, group, args.name),
            json=json.loads(data.decode("utf-8")),
            authenticated=True,
            response_limit=16384,
        )
    if args.db_command == "status":
        return api.request(
            "GET",
            "{}/databases/{}".format(root, database_id),
            authenticated=True,
            response_limit=16384,
        )
