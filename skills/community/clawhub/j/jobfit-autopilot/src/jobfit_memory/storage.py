"""SQLite schema bootstrap for local JobFit Memory."""

from __future__ import annotations

from pathlib import Path
import hashlib
import json
import sqlite3
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = PROJECT_ROOT / "sql" / "schema.sql"
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "jobfit_memory.db"

# ADD COLUMN must stay backward compatible with a Phase 1 database.
ANALYSIS_MIGRATIONS = {
    "profile_hash": "TEXT NOT NULL DEFAULT ''",
    "resume_version": "TEXT NOT NULL DEFAULT 'A' CHECK(resume_version IN ('A', 'B'))",
    "resume_hash": "TEXT NOT NULL DEFAULT ''",
    "parent_analysis_id": "INTEGER",
    "job_priority": "TEXT NOT NULL DEFAULT '{}'",
}

JOB_MIGRATIONS = {
    "source": "TEXT NOT NULL DEFAULT 'manual'",
    "source_job_id": "TEXT",
    "official_url": "TEXT",
    "location": "TEXT",
    "degree_requirement": "TEXT",
    "recruit_type": "TEXT",
    "source_metadata": "TEXT NOT NULL DEFAULT '{}'",
    "discovered_at": "TEXT",
    "last_seen_at": "TEXT",
}

APPLICATION_MIGRATIONS = {
    "analysis_id": "INTEGER",
    "adapter": "TEXT",
    "run_mode": "TEXT",
    "manifest_path": "TEXT",
    "uploaded_resume_hash": "TEXT",
    "final_url": "TEXT",
    "paused_reason": "TEXT",
    "application_context": "TEXT NOT NULL DEFAULT '{}'",
}


def initialize_database(path: str | Path = DEFAULT_DB_PATH) -> Path:
    # Resolve before connecting so callers may safely provide a relative path.
    database_path = Path(path).expanduser().resolve()
    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(database_path))
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        schema = SCHEMA_PATH.read_text(encoding="utf-8")
        # Existing Phase 1 databases do not have parent_analysis_id yet, so defer
        # this one index until after ADD COLUMN has completed.
        schema = schema.replace(
            "CREATE INDEX IF NOT EXISTS idx_analyses_parent_analysis_id ON analyses(parent_analysis_id);\n", ""
        )
        # A Phase-1 jobs table may predate source/source_job_id.  As with the
        # analyses index above, defer this index until after ADD COLUMN.
        schema = schema.replace(
            "CREATE INDEX IF NOT EXISTS idx_jobs_source_job_id ON jobs(source, source_job_id);\n", ""
        )
        connection.executescript(schema)
        _migrate_analyses(connection)
        _migrate_columns(connection, "jobs", JOB_MIGRATIONS)
        _migrate_applications_schema(connection)
        _migrate_columns(connection, "applications", APPLICATION_MIGRATIONS)
        connection.execute("CREATE INDEX IF NOT EXISTS idx_analyses_parent_analysis_id ON analyses(parent_analysis_id)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_jobs_source_job_id ON jobs(source, source_job_id)")
        connection.commit()
    finally:
        connection.close()
    return database_path.resolve()


def _migrate_analyses(connection: sqlite3.Connection) -> None:
    _migrate_columns(connection, "analyses", ANALYSIS_MIGRATIONS)


def _migrate_columns(connection: sqlite3.Connection, table: str, migrations: dict[str, str]) -> None:
    existing = {row[1] for row in connection.execute(f"PRAGMA table_info({table})")}
    for name, definition in migrations.items():
        if name not in existing:
            connection.execute(f"ALTER TABLE {table} ADD COLUMN {name} {definition}")


def _migrate_applications_schema(connection: sqlite3.Connection) -> None:
    """SQLite cannot add CHECK values, so safely rebuild only pre-autopilot application tables."""
    row = connection.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='applications'").fetchone()
    existing_sql = (row[0] or "") if row else ""
    if "'paused_need_user'" in existing_sql and "'skipped'" in existing_sql and "'failed'" in existing_sql:
        return
    connection.execute("ALTER TABLE applications RENAME TO applications_pre_autopilot")
    connection.execute(
        """CREATE TABLE applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id INTEGER NOT NULL REFERENCES jobs(id),
            analysis_id INTEGER REFERENCES analyses(id),
            status TEXT NOT NULL DEFAULT 'analyzed' CHECK(status IN ('discovered', 'analyzed', 'selected', 'prepared', 'applying', 'paused_need_user', 'planned', 'applied', 'assessment', 'interview', 'rejected', 'offer', 'skipped', 'failed')),
            applied_at TEXT, resume_version TEXT CHECK(resume_version IN ('A', 'B')), result TEXT,
            adapter TEXT, run_mode TEXT, manifest_path TEXT, paused_reason TEXT, application_context TEXT NOT NULL DEFAULT '{}',
            uploaded_resume_hash TEXT, final_url TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
        )"""
    )
    connection.execute(
        """INSERT INTO applications (id, job_id, status, applied_at, resume_version, result, created_at, updated_at)
           SELECT id, job_id, status, applied_at, resume_version, result, created_at, updated_at
           FROM applications_pre_autopilot"""
    )
    connection.execute("DROP TABLE applications_pre_autopilot")


def canonical_hash(value: Any) -> str:
    """Stable SHA-256 fingerprint; no profile/resume content is persisted by it."""
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def profile_fingerprint(profile: dict[str, Any]) -> str:
    """Hash candidate abilities only; resume presentation changes stay independent."""
    candidate_only = {key: value for key, value in profile.items() if key != "resumes"}
    return canonical_hash(candidate_only)


def save_analysis(
    database: str | Path,
    raw_job: dict[str, Any],
    structured_job: dict[str, Any],
    profile: dict[str, Any],
    resume: dict[str, Any],
    resume_version: str,
    candidate_match: dict[str, Any],
    resume_match: dict[str, Any],
    optimization_advice: list[dict[str, Any]],
    parent_analysis_id: int | None = None,
) -> int:
    """Persist only hashes plus derived analysis JSON; never store a private profile snapshot."""
    database_path = initialize_database(database)
    if resume_version not in {"A", "B"}:
        raise ValueError("resume_version must be A or B")
    job_data = structured_job["job"]
    jd_hash = canonical_hash(raw_job["jd_text"].strip())
    connection = sqlite3.connect(str(database_path))
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute(
            """INSERT INTO jobs (company, job_title, jd_hash, jd_text, direction, source, source_job_id,
               official_url, location, degree_requirement, recruit_type, source_metadata, discovered_at, last_seen_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now','localtime'), datetime('now','localtime'))
               ON CONFLICT(jd_hash) DO UPDATE SET
                 company=excluded.company, job_title=excluded.job_title,
                 direction=excluded.direction, official_url=excluded.official_url,
                 location=excluded.location, degree_requirement=excluded.degree_requirement,
                 recruit_type=excluded.recruit_type, source_metadata=excluded.source_metadata,
                 last_seen_at=datetime('now','localtime')""",
            (
                job_data["company"], job_data["job_title"], jd_hash, raw_job["jd_text"], structured_job["job_direction"]["label"],
                raw_job.get("source", "manual"), str(raw_job.get("source_job_id", raw_job.get("id", ""))),
                raw_job.get("official_url", ""), job_data["city"], job_data["degree_requirement"], raw_job.get("recruit_type", ""),
                json.dumps(raw_job.get("source_metadata", {}), ensure_ascii=False),
            ),
        )
        job_id = connection.execute("SELECT id FROM jobs WHERE jd_hash=?", (jd_hash,)).fetchone()[0]
        if parent_analysis_id is not None:
            parent = connection.execute("SELECT job_id FROM analyses WHERE id=?", (parent_analysis_id,)).fetchone()
            if parent is None:
                raise ValueError(f"parent analysis {parent_analysis_id} does not exist")
            if parent[0] != job_id:
                raise ValueError("parent_analysis_id must refer to the same job")
        cursor = connection.execute(
            """INSERT INTO analyses (
                 job_id, profile_version, profile_hash, resume_version, resume_hash, parent_analysis_id,
                 job_priority, candidate_fit_score, resume_fit_score, job_grade, recommended_resume,
                 strengths, gaps, risks, optimization_advice
               ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                job_id, profile.get("profile_version", "unversioned"), profile_fingerprint(profile), resume_version,
                canonical_hash(resume), parent_analysis_id, json.dumps(structured_job["job_priority"], ensure_ascii=False),
                candidate_match["candidate_job_fit_score"], resume_match["resume_fit_score"],
                structured_job["job_priority"]["grade"], resume_match["recommended_resume"],
                json.dumps(candidate_match["strengths"], ensure_ascii=False),
                json.dumps(candidate_match["gaps"], ensure_ascii=False),
                json.dumps(candidate_match["risks"], ensure_ascii=False),
                json.dumps(optimization_advice, ensure_ascii=False),
            ),
        )
        connection.commit()
        return int(cursor.lastrowid)
    finally:
        connection.close()


def get_analysis_scores(database: str | Path, analysis_id: int) -> dict[str, int]:
    connection = sqlite3.connect(str(Path(database).expanduser().resolve()))
    try:
        row = connection.execute(
            "SELECT candidate_fit_score, resume_fit_score FROM analyses WHERE id=?", (analysis_id,)
        ).fetchone()
    finally:
        connection.close()
    if row is None:
        raise ValueError(f"analysis {analysis_id} does not exist")
    return {"candidate_job_fit_score": row[0], "resume_fit_score": row[1]}


def save_discovered_job(database: str | Path, job: dict[str, Any]) -> int:
    """Persist a discovered job before it has a full analysis; no profile data is stored."""
    database_path = initialize_database(database)
    jd_text = str(job.get("jd_text", "")).strip()
    if not jd_text:
        raise ValueError("A discovered job needs jd_text before it can enter Memory.")
    jd_hash = canonical_hash(jd_text)
    connection = sqlite3.connect(str(database_path))
    try:
        connection.execute(
            """INSERT INTO jobs (company, job_title, jd_hash, jd_text, direction, source, source_job_id,
               official_url, location, degree_requirement, recruit_type, source_metadata, discovered_at, last_seen_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now','localtime'), datetime('now','localtime'))
               ON CONFLICT(jd_hash) DO UPDATE SET last_seen_at=datetime('now','localtime'),
               official_url=excluded.official_url, source_metadata=excluded.source_metadata""",
            (job.get("company", ""), job.get("job_title", ""), jd_hash, jd_text, job.get("direction", ""),
             job.get("source", "manual"), str(job.get("source_job_id", job.get("id", ""))), job.get("official_url", ""),
             job.get("city", ""), job.get("degree_requirement", ""), job.get("recruit_type", ""),
             json.dumps(job.get("source_metadata", {}), ensure_ascii=False)),
        )
        job_id = int(connection.execute("SELECT id FROM jobs WHERE jd_hash=?", (jd_hash,)).fetchone()[0])
        existing = connection.execute("SELECT id FROM applications WHERE job_id=? ORDER BY id DESC LIMIT 1", (job_id,)).fetchone()
        if not existing:
            connection.execute("INSERT INTO applications (job_id, status) VALUES (?, 'discovered')", (job_id,))
        connection.commit()
        return job_id
    finally:
        connection.close()


def _job_id_for_analysis(connection: sqlite3.Connection, analysis_id: int | None) -> int:
    if analysis_id is None:
        row = connection.execute("SELECT job_id FROM analyses ORDER BY id DESC LIMIT 1").fetchone()
    else:
        row = connection.execute("SELECT job_id FROM analyses WHERE id=?", (analysis_id,)).fetchone()
    if row is None:
        raise ValueError("No matching analysis exists; analyze a job first.")
    return int(row[0])


def record_application(database: str | Path, analysis_id: int | None = None, resume_version: str | None = None) -> dict[str, Any]:
    database_path = initialize_database(database)
    connection = sqlite3.connect(str(database_path))
    try:
        job_id = _job_id_for_analysis(connection, analysis_id)
        if resume_version is None:
            row = connection.execute("SELECT recommended_resume FROM analyses WHERE job_id=? ORDER BY id DESC LIMIT 1", (job_id,)).fetchone()
            resume_version = row[0] if row else "A"
        existing = connection.execute("SELECT id FROM applications WHERE job_id=? ORDER BY id DESC LIMIT 1", (job_id,)).fetchone()
        if existing:
            application_id = int(existing[0])
            connection.execute("UPDATE applications SET status='applied', applied_at=datetime('now','localtime'), resume_version=?, updated_at=datetime('now','localtime') WHERE id=?", (resume_version, application_id))
        else:
            cursor = connection.execute("INSERT INTO applications (job_id, status, applied_at, resume_version) VALUES (?, 'applied', datetime('now','localtime'), ?)", (job_id, resume_version))
            application_id = int(cursor.lastrowid)
        connection.commit()
        return {"application_id": application_id, "job_id": job_id, "status": "applied", "resume_version": resume_version}
    finally:
        connection.close()


def record_preparation(
    database: str | Path, analysis_id: int, resume_version: str, manifest_path: str, adapter: str | None, run_mode: str,
) -> dict[str, Any]:
    database_path = initialize_database(database)
    connection = sqlite3.connect(str(database_path))
    try:
        job_id = _job_id_for_analysis(connection, analysis_id)
        existing = connection.execute("SELECT id FROM applications WHERE job_id=? ORDER BY id DESC LIMIT 1", (job_id,)).fetchone()
        if existing:
            application_id = int(existing[0])
            connection.execute(
                "UPDATE applications SET status='prepared', analysis_id=?, resume_version=?, adapter=?, run_mode=?, manifest_path=?, updated_at=datetime('now','localtime') WHERE id=?",
                (analysis_id, resume_version, adapter, run_mode, manifest_path, application_id),
            )
        else:
            cursor = connection.execute(
                "INSERT INTO applications (job_id, analysis_id, status, resume_version, adapter, run_mode, manifest_path) VALUES (?, ?, 'prepared', ?, ?, ?, ?)",
                (job_id, analysis_id, resume_version, adapter, run_mode, manifest_path),
            )
            application_id = int(cursor.lastrowid)
        connection.commit()
        return {"application_id": application_id, "job_id": job_id, "status": "prepared"}
    finally:
        connection.close()


def application_record(database: str | Path, analysis_id: int) -> dict[str, Any]:
    database_path = initialize_database(database)
    connection = sqlite3.connect(str(database_path))
    connection.row_factory = sqlite3.Row
    try:
        row = connection.execute(
            """SELECT applications.*, analyses.resume_hash, analyses.profile_hash, analyses.resume_version AS analysis_resume_version,
                      jobs.company, jobs.job_title, jobs.official_url
               FROM applications JOIN analyses ON analyses.id=applications.analysis_id
               JOIN jobs ON jobs.id=applications.job_id WHERE applications.analysis_id=? ORDER BY applications.id DESC LIMIT 1""",
            (analysis_id,),
        ).fetchone()
    finally:
        connection.close()
    if row is None:
        raise ValueError(f"No application record exists for analysis {analysis_id}")
    result = dict(row)
    result["application_context"] = json.loads(result.get("application_context") or "{}")
    return result


def update_application_state(
    database: str | Path, analysis_id: int, status: str, reason: str = "", context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    allowed = {"discovered", "analyzed", "selected", "prepared", "applying", "paused_need_user", "planned", "applied", "assessment", "interview", "rejected", "offer", "skipped", "failed"}
    if status not in allowed:
        raise ValueError(f"Unsupported application status: {status}")
    database_path = initialize_database(database)
    connection = sqlite3.connect(str(database_path))
    try:
        row = connection.execute("SELECT id, application_context FROM applications WHERE analysis_id=? ORDER BY id DESC LIMIT 1", (analysis_id,)).fetchone()
        if row is None:
            raise ValueError(f"No application record exists for analysis {analysis_id}")
        merged = json.loads(row[1] or "{}")
        merged.update(context or {})
        connection.execute(
            "UPDATE applications SET status=?, paused_reason=?, application_context=?, updated_at=datetime('now','localtime') WHERE id=?",
            (status, reason, json.dumps(merged, ensure_ascii=False), row[0]),
        )
        if status == "applied":
            connection.execute("UPDATE applications SET applied_at=datetime('now','localtime') WHERE id=?", (row[0],))
        connection.commit()
        return {"application_id": row[0], "analysis_id": analysis_id, "status": status, "reason": reason, "context": merged}
    finally:
        connection.close()


def record_submission_audit(
    database: str | Path, analysis_id: int, event: str, details: dict[str, Any],
    *, resume_hash: str = "", final_url: str = "",
) -> dict[str, Any]:
    """Persist a minimal, non-sensitive audit event after ATS verification."""
    database_path = initialize_database(database)
    connection = sqlite3.connect(str(database_path))
    try:
        row = connection.execute("SELECT id FROM applications WHERE analysis_id=? ORDER BY id DESC LIMIT 1", (analysis_id,)).fetchone()
        if row is None:
            raise ValueError(f"No application record exists for analysis {analysis_id}")
        application_id = int(row[0])
        cursor = connection.execute(
            "INSERT INTO application_audit_log (application_id, event, details) VALUES (?, ?, ?)",
            (application_id, event, json.dumps(details, ensure_ascii=False)),
        )
        if resume_hash or final_url:
            connection.execute(
                "UPDATE applications SET uploaded_resume_hash=COALESCE(NULLIF(?, ''), uploaded_resume_hash), final_url=COALESCE(NULLIF(?, ''), final_url), updated_at=datetime('now','localtime') WHERE id=?",
                (resume_hash, final_url, application_id),
            )
        connection.commit()
        return {"audit_id": int(cursor.lastrowid), "application_id": application_id, "event": event}
    finally:
        connection.close()


def applications_today(database: str | Path) -> int:
    database_path = initialize_database(database)
    connection = sqlite3.connect(str(database_path))
    try:
        return int(connection.execute(
            "SELECT COUNT(*) FROM applications WHERE status='applied' AND date(applied_at, 'localtime')=date('now', 'localtime')"
        ).fetchone()[0])
    finally:
        connection.close()


def record_feedback(
    database: str | Path, stage: str, feedback: str, analysis_id: int | None = None,
    failure_reason: str = "", interview_questions: list[str] | None = None,
) -> dict[str, Any]:
    database_path = initialize_database(database)
    connection = sqlite3.connect(str(database_path))
    try:
        job_id = _job_id_for_analysis(connection, analysis_id)
        cursor = connection.execute(
            "INSERT INTO feedback (job_id, stage, feedback, failure_reason, interview_questions) VALUES (?, ?, ?, ?, ?)",
            (job_id, stage, feedback, failure_reason, json.dumps(interview_questions or [], ensure_ascii=False)),
        )
        if stage in {"assessment", "interview", "rejected", "offer"}:
            connection.execute("UPDATE applications SET status=?, result=?, updated_at=datetime('now','localtime') WHERE job_id=?", (stage, failure_reason or feedback, job_id))
        connection.commit()
        return {"feedback_id": int(cursor.lastrowid), "job_id": job_id, "stage": stage}
    finally:
        connection.close()


def career_summary(database: str | Path) -> dict[str, Any]:
    database_path = initialize_database(database)
    connection = sqlite3.connect(str(database_path))
    try:
        job_count = connection.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
        direction_rows = connection.execute(
            """SELECT jobs.direction, ROUND(AVG(analyses.candidate_fit_score), 1), COUNT(*)
               FROM analyses JOIN jobs ON jobs.id=analyses.job_id GROUP BY jobs.direction"""
        ).fetchall()
        statuses = dict(connection.execute("SELECT status, COUNT(*) FROM applications GROUP BY status").fetchall())
        gap_counts: dict[str, int] = {}
        for (raw_gaps,) in connection.execute("SELECT gaps FROM analyses"):
            for gap in json.loads(raw_gaps or "[]"):
                label = str(gap).split("：", 1)[0]
                gap_counts[label] = gap_counts.get(label, 0) + 1
        analyzed = max(job_count, 1)
        applied = statuses.get("applied", 0) + statuses.get("assessment", 0) + statuses.get("interview", 0) + statuses.get("rejected", 0) + statuses.get("offer", 0)
        interview_or_better = statuses.get("interview", 0) + statuses.get("offer", 0)
        enough = job_count >= 3
        return {
            "analyzed_job_count": job_count,
            "average_candidate_fit_by_direction": [
                {"direction": direction, "average_candidate_fit": average, "sample_size": count}
                for direction, average, count in direction_rows
            ],
            "common_gaps": [name for name, _ in sorted(gap_counts.items(), key=lambda item: (-item[1], item[0]))[:3]],
            "application_status": statuses,
            "interview_rate": round(interview_or_better / applied, 2) if applied else None,
            "top_improvement_areas": [name for name, _ in sorted(gap_counts.items(), key=lambda item: (-item[1], item[0]))[:3]],
            "data_sufficiency": "样本不足：至少需要 3 个已分析岗位才能形成稳定的方向与能力结论。" if not enough else "样本量达到基础总结阈值。",
        }
    finally:
        connection.close()
