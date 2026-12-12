"""JobFit Memory: local job analysis and career-memory foundation."""


def analyze_job(*args, **kwargs):
    """Lazy import keeps database initialization independent of PyYAML."""
    from .jd_analyzer import analyze_job as implementation
    return implementation(*args, **kwargs)


def analyze_candidate_and_resume(*args, **kwargs):
    from .analysis_service import analyze_candidate_and_resume as implementation
    return implementation(*args, **kwargs)


__all__ = ["analyze_job", "analyze_candidate_and_resume"]
