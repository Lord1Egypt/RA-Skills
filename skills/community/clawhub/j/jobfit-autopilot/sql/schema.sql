PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company TEXT NOT NULL,
    job_title TEXT NOT NULL,
    jd_hash TEXT NOT NULL UNIQUE,
    jd_text TEXT NOT NULL,
    direction TEXT,
    source TEXT NOT NULL DEFAULT 'manual',
    source_job_id TEXT,
    official_url TEXT,
    location TEXT,
    degree_requirement TEXT,
    recruit_type TEXT,
    source_metadata TEXT NOT NULL DEFAULT '{}',
    discovered_at TEXT,
    last_seen_at TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS analyses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id INTEGER NOT NULL REFERENCES jobs(id),
    profile_version TEXT NOT NULL,
    profile_hash TEXT NOT NULL,
    resume_version TEXT NOT NULL CHECK(resume_version IN ('A', 'B')),
    resume_hash TEXT NOT NULL,
    parent_analysis_id INTEGER REFERENCES analyses(id),
    job_priority TEXT NOT NULL DEFAULT '{}',
    candidate_fit_score INTEGER CHECK(candidate_fit_score BETWEEN 0 AND 100),
    resume_fit_score INTEGER CHECK(resume_fit_score BETWEEN 0 AND 100),
    job_grade TEXT CHECK(job_grade IN ('S', 'A', 'B', 'C', 'D')),
    recommended_resume TEXT CHECK(recommended_resume IN ('A', 'B')),
    strengths TEXT NOT NULL DEFAULT '[]',
    gaps TEXT NOT NULL DEFAULT '[]',
    risks TEXT NOT NULL DEFAULT '[]',
    optimization_advice TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS applications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id INTEGER NOT NULL REFERENCES jobs(id),
    analysis_id INTEGER REFERENCES analyses(id),
    status TEXT NOT NULL DEFAULT 'analyzed' CHECK(status IN ('discovered', 'analyzed', 'selected', 'prepared', 'applying', 'paused_need_user', 'planned', 'applied', 'assessment', 'interview', 'rejected', 'offer', 'skipped', 'failed')),
    applied_at TEXT,
    resume_version TEXT CHECK(resume_version IN ('A', 'B')),
    result TEXT,
    adapter TEXT,
    run_mode TEXT,
    manifest_path TEXT,
    uploaded_resume_hash TEXT,
    final_url TEXT,
    paused_reason TEXT,
    application_context TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id INTEGER NOT NULL REFERENCES jobs(id),
    stage TEXT NOT NULL,
    feedback TEXT,
    failure_reason TEXT,
    interview_questions TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS application_audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    application_id INTEGER NOT NULL REFERENCES applications(id),
    event TEXT NOT NULL,
    details TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE INDEX IF NOT EXISTS idx_jobs_direction ON jobs(direction);
CREATE INDEX IF NOT EXISTS idx_jobs_source_job_id ON jobs(source, source_job_id);
CREATE INDEX IF NOT EXISTS idx_analyses_job_id ON analyses(job_id);
CREATE INDEX IF NOT EXISTS idx_analyses_parent_analysis_id ON analyses(parent_analysis_id);
CREATE INDEX IF NOT EXISTS idx_applications_status ON applications(status);
CREATE INDEX IF NOT EXISTS idx_feedback_job_id ON feedback(job_id);
CREATE INDEX IF NOT EXISTS idx_application_audit_log_application ON application_audit_log(application_id);
