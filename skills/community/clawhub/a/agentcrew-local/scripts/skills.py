"""Local shared Skill registry with scope isolation and conflict detection.

Supports two scopes:
- shared: reusable across tools and projects (e.g. ~/.agentcrew/skills)
- project: private to a single project ledger (<home>/skills)

Standard library only.
"""

from pathlib import Path
import hashlib
import re
import time
import budget
import members

SCOPES = ("shared", "project")


def migrate(db):
    with budget.atomic(db):
        db.execute(
            """CREATE TABLE IF NOT EXISTS skill_roots(
                path TEXT PRIMARY KEY,
                scope TEXT NOT NULL,
                added_at INT NOT NULL
            )"""
        )
        db.execute(
            """CREATE TABLE IF NOT EXISTS skill_catalogs(path TEXT PRIMARY KEY, added_at INT NOT NULL)"""
        )
        db.execute(
            """CREATE TABLE IF NOT EXISTS skill_variants(
                name TEXT, scope TEXT, root TEXT, skill_path TEXT, digest TEXT, origin TEXT, selected INT,
                PRIMARY KEY(name, skill_path)
            )"""
        )
        db.execute(
            """CREATE TABLE IF NOT EXISTS skill_index(
                name TEXT PRIMARY KEY,
                scope TEXT NOT NULL,
                root TEXT NOT NULL,
                skill_path TEXT NOT NULL,
                description TEXT DEFAULT '',
                excerpt TEXT DEFAULT '',
                updated INT NOT NULL
            )"""
        )


def parse_skill_md(path):
    """Parse YAML frontmatter name/description and compact body excerpt from SKILL.md."""
    raw = Path(path).read_text(encoding="utf-8-sig", errors="replace")
    name = Path(path).parent.name
    desc = ""
    body = raw
    m = re.match(r"\A---\s*\r?\n([\s\S]*?)\r?\n---\s*\r?\n?([\s\S]*)\Z", raw)
    if m:
        front, body = m.group(1), m.group(2)
        for line in front.splitlines():
            kv = re.match(r"^\s*([a-zA-Z0-9_-]+)\s*:\s*(.*?)\s*$", line)
            if not kv:
                continue
            k, v = kv.group(1).lower(), kv.group(2).strip().strip("\"'")
            if k == "name" and v:
                name = v
            elif k == "description" and v:
                desc = v
    clean_body = re.sub(r"\s+", " ", body).strip()
    return {
        "name": name.strip(),
        "description": desc[:400],
        "excerpt": clean_body[:500],
    }


def add_root(db, path, scope="shared"):
    migrate(db)
    if scope not in SCOPES:
        raise ValueError("Scope must be shared or project")
    p = Path(path).expanduser().resolve()
    if not p.is_dir():
        raise ValueError("Skill root directory does not exist: " + str(p))
    with budget.atomic(db):
        db.execute(
            """INSERT INTO skill_roots(path,scope,added_at) VALUES(?,?,?)
               ON CONFLICT(path) DO UPDATE SET scope=excluded.scope""",
            (str(p), scope, int(time.time())),
        )
    return {"path": str(p), "scope": scope}


def remove_root(db, path):
    migrate(db)
    p = str(Path(path).expanduser().resolve())
    with budget.atomic(db):
        cur = db.execute("DELETE FROM skill_roots WHERE path=?", (p,))
        if cur.rowcount == 0:
            raise ValueError("Skill root not registered")
    return {"removed": p}


def list_roots(db, home=None):
    migrate(db)
    rows = [
        dict(r)
        for r in db.execute(
            "SELECT path,scope,added_at FROM skill_roots ORDER BY CASE scope WHEN 'project' THEN 0 ELSE 1 END, added_at ASC"
        )
    ]
    if home:
        proj_dir = (Path(home).resolve() / "skills")
        if proj_dir.is_dir() and not any(Path(r["path"]).resolve() == proj_dir for r in rows):
            rows.insert(0, {"path": str(proj_dir), "scope": "project", "added_at": 0, "implicit": True})
    return rows


def add_catalog(db, path):
    """Register an existing local catalog TSV. No downloads, copies or installs."""
    migrate(db)
    p = Path(path).expanduser().resolve(strict=True)
    if not p.is_file() or p.suffix.lower() != ".tsv" or p.stat().st_size > 4 * 1024 * 1024:
        raise ValueError("Expected a readable local SKILL catalog TSV (<=4 MiB)")
    with budget.atomic(db):
        db.execute("INSERT OR IGNORE INTO skill_catalogs VALUES(?,?)", (str(p), int(time.time())))
    return {"path":str(p)}


def remove_catalog(db, path):
    migrate(db)
    p = str(Path(path).expanduser().resolve())
    with budget.atomic(db):
        if db.execute("DELETE FROM skill_catalogs WHERE path=?", (p,)).rowcount == 0:
            raise ValueError("Catalog not registered")
    return {"removed":p}


def _has_table(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def list_catalogs(db):
    if not _has_table(db, "skill_catalogs"):
        return []
    return [dict(r) for r in db.execute("SELECT path,added_at FROM skill_catalogs ORDER BY added_at,path")]


def inspect_index(db, home=None):
    """Read-only discovery from registered roots and the existing catalog(s), no skill execution."""
    roots = [dict(r) for r in db.execute(
        "SELECT path,scope,added_at FROM skill_roots ORDER BY CASE scope WHEN 'project' THEN 0 ELSE 1 END, added_at,path"
    )] if _has_table(db, "skill_roots") else []
    if home:
        project_root=(Path(home).resolve() / "skills")
        if project_root.is_dir() and not any(Path(r["path"]).resolve()==project_root for r in roots):
            roots.insert(0, {"path":str(project_root), "scope":"project", "added_at":0, "implicit":True})
    catalogs = list_catalogs(db)
    winners, variants, conflicts, missing = {}, {}, [], []
    now = int(time.time())

    def include(path, root, scope, origin, catalog=False):
        file = Path(path)
        if not file.is_file():
            missing.append(str(file))
            return
        file = file.resolve()
        if file.stat().st_size > 4 * 1024 * 1024:
            missing.append(str(file))
            return
        meta = parse_skill_md(file)
        name = meta["name"]
        if not name:
            return
        key = (name, str(file))
        if key in variants:
            return
        digest = hashlib.sha256(file.read_bytes()).hexdigest()
        entry = {"name":name, "scope":scope, "root":str(root), "skill_path":str(file),
                 "description":meta["description"], "excerpt":"" if catalog else meta["excerpt"],
                 "updated":now, "digest":digest, "origin":origin}
        variants[key] = entry
        if name not in winners:
            winners[name]=entry
            return
        prev = winners[name]
        if digest == prev["digest"]:
            return  # identical content is an alias, not another skill/version
        conflicts.append({"name":name,"active_scope":prev["scope"],"active_path":prev["skill_path"],
                          "shadowed_scope":scope,"shadowed_path":str(file),
                          "reason":"project skill overrides shared skill" if prev["scope"] == "project" and scope=="shared"
                                   else "different SKILL.md contents; explicit choice required"})

    for r in roots:
        root=Path(r["path"])
        if not root.is_dir():
            raise ValueError("Registered Skill root unavailable; original index retained: "+str(root))
        found=[root/"SKILL.md"] if (root/"SKILL.md").is_file() else []
        found += [child/"SKILL.md" for child in sorted(root.iterdir()) if child.is_dir() and (child/"SKILL.md").is_file()]
        for f in found:
            include(f, root, r["scope"], "root")

    for cat in catalogs:
        path=Path(cat["path"])
        if not path.is_file() or path.stat().st_size > 4*1024*1024:
            raise ValueError("Registered Skill catalog unavailable; original index retained: "+str(path))
        lines=path.read_text(encoding="utf-8-sig").splitlines()
        if len(lines)>10000:
            raise ValueError("Skill catalog exceeds 10000 rows")
        for i,line in enumerate(lines,1):
            if not line.strip():continue
            pieces=line.split("\t")
            if len(pieces)!=3 or not pieces[0].strip() or not pieces[1].strip():
                raise ValueError(f"Malformed Skill catalog row {i}; original index retained")
            file=Path(pieces[2].strip())
            if not file.is_absolute() or file.name.casefold()!="skill.md":
                raise ValueError(f"Invalid Skill catalog path at row {i}; original index retained")
            include(file, file.parent.parent, "shared", "catalog:"+str(path), catalog=True)

    return {"roots":roots,"catalogs":catalogs,"skills":list(winners.values()),
            "variants":list(variants.values()),"conflicts":conflicts,"missing":missing}


def scan(db, home=None):
    """Index canonical local source paths and catalog references; retain variants and warn on conflicts."""
    migrate(db)
    # Build before transaction. Any unavailable registered source fails without replacing the previous derived index.
    data=inspect_index(db, home=home)
    with budget.atomic(db):
        db.execute("DELETE FROM skill_index")
        db.execute("DELETE FROM skill_variants")
        chosen = {(e["name"],e["skill_path"]) for e in data["skills"]}
        for e in data["skills"]:
            db.execute("INSERT INTO skill_index(name,scope,root,skill_path,description,excerpt,updated) VALUES(?,?,?,?,?,?,?)",
                       (e["name"],e["scope"],e["root"],e["skill_path"],e["description"],e["excerpt"],e["updated"]))
        for e in data["variants"]:
            db.execute("INSERT INTO skill_variants VALUES(?,?,?,?,?,?,?)",
                       (e["name"],e["scope"],e["root"],e["skill_path"],e["digest"],e["origin"],
                        int((e["name"],e["skill_path"]) in chosen)))
    return data


def variant_status(db, name):
    """Index-derived status; an explicit project-local winner may override shared variants."""
    if not _has_table(db,"skill_variants"):
        return {"ambiguous":False,"variants":0}
    rows=[dict(r) for r in db.execute("SELECT * FROM skill_variants WHERE name=?", (name,))]
    winner=next((r for r in rows if r["selected"]),None)
    ambiguous=bool(winner and len({r["digest"] for r in rows})>1 and winner["scope"]!="project")
    return {"ambiguous":ambiguous,"variants":len(rows),"winner_digest":winner["digest"] if winner else None}



def list_skills(db, scope=None, query=""):
    migrate(db)
    if scope is not None and scope not in SCOPES:
        raise ValueError("Scope must be shared or project")
    clauses = []
    params = []
    if scope:
        clauses.append("scope=?")
        params.append(scope)
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    rows = [
        dict(r)
        for r in db.execute(
            f"SELECT name,scope,root,skill_path,description FROM skill_index {where} ORDER BY scope, name",
            params,
        )
    ]
    q = (query or "").strip().lower()
    if q:
        rows = [
            r
            for r in rows
            if q in r["name"].lower() or q in (r["description"] or "").lower()
        ]
    return rows


def assign(db, member_name, skill_names):
    migrate(db)
    if not members.exists(db, member_name):
        raise ValueError("Unknown member")
    missing = []
    valid = []
    for s in skill_names:
        row = db.execute("SELECT name FROM skill_index WHERE name=?", (s,)).fetchone()
        if not row:
            missing.append(s)
        elif variant_status(db,s)["ambiguous"]:
            raise ValueError("Conflicting shared Skill versions; choose an explicit project override: "+s)
        elif s not in valid:
            valid.append(s)
    if missing:
        raise ValueError("Unknown indexed skill(s): " + ", ".join(missing))
    prof = members.set_profile(db, member_name, skills=valid)
    return {"member": member_name, "skills": prof["skills"]}


def context_for_member(db, member_name, max_chars=900):
    """Build compact, bounded skill instructions for a member (reusable across any tool)."""
    migrate(db)
    prof = members.get_profile(db, member_name)
    names = prof.get("skills") or []
    if not names or max_chars <= 0:
        return []
    out = []
    used = 0
    for sname in names:
        row = db.execute(
            "SELECT name,scope,skill_path,description,excerpt FROM skill_index WHERE name=?",
            (sname,),
        ).fetchone()
        if not row:
            continue
        status = variant_status(db,sname)
        if status["ambiguous"]:
            out.append(f"[skill:{sname} unavailable: conflicting shared versions]")
            continue
        path=Path(row["skill_path"])
        if not path.is_file() or (status.get("winner_digest") and hashlib.sha256(path.read_bytes()).hexdigest()!=status["winner_digest"]):
            out.append(f"[skill:{sname} unavailable: source changed; re-scan]")
            continue
        desc = row["description"] or row["excerpt"]
        entry = f"[skill:{row['name']} ({row['scope']}) @ {row['skill_path']}] {desc}"
        if row["excerpt"] and row["description"] and len(entry) + len(row["excerpt"]) + 3 <= max_chars - used:
            entry += " | " + row["excerpt"][:240]
        if used + len(entry) > max_chars:
            if not out and max_chars > 60:
                out.append(entry[: max_chars - 3] + "...")
            break
        out.append(entry)
        used += len(entry) + 1
    return out
