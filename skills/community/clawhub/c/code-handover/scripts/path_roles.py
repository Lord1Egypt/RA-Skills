"""Classify source paths by the role they commonly play in a service."""

import re

from java_evidence import CLIENT_SUFFIXES, PAGE_SUFFIXES
from source_scope import JAVA_BUILD_NAMES, is_manifest


DEPLOYMENT_NAMES = {
    "compose.yaml", "compose.yml", "docker-compose.yaml", "docker-compose.yml",
    "web.xml", "serverless.yml", "serverless.yaml",
}
ENTRY_WORDS = {
    "api", "controller", "controllers", "consumer", "consumers", "handler",
    "handlers", "job", "jobs", "listener", "listeners", "route", "routes",
    "router", "routers", "subscriber", "subscribers",
}


COMPOSE_NAME = re.compile(r"(?:docker-)?compose(?:[.-][\w.-]+)?\.ya?ml")


def path_words(text):
    spaced = re.sub(r"([a-z])([A-Z])", r"\1 \2", text)
    return set(re.findall(r"[a-z]+", spaced.lower()))


def java_roles(path, words, stem_words):
    name = path.name.lower()
    suffix = path.suffix.lower()
    if name in JAVA_BUILD_NAMES or name == "module-info.java":
        yield "java_build"
    if suffix in PAGE_SUFFIXES:
        yield "java_view"
    if suffix in CLIENT_SUFFIXES:
        yield "web_client"
    if name == "web.xml" or name.endswith("-servlet.xml"):
        yield "java_web_config"
    if name in {"persistence.xml", "orm.xml"} or (
        suffix == ".xml" and words & {"mapper", "mappers", "mybatis", "ibatis"}
    ):
        yield "java_persistence"
    if suffix != ".java" or words & {"test", "tests", "spec", "specs"}:
        return
    if stem_words & {"application", "bootstrap"} or path.stem.lower() == "main":
        yield "java_bootstrap"
    if words & {"controller", "controllers", "servlet", "servlets", "resource", "resources"}:
        yield "java_request"
    if words & {"repository", "repositories", "mapper", "mappers", "dao", "entity", "entities"}:
        yield "java_persistence"
    if words & {"consumer", "consumers", "listener", "listeners", "job", "jobs", "scheduler"}:
        yield "java_event_or_job"


def candidate_roles(path):
    name = path.name.lower()
    words = path_words(path.as_posix())
    stem_words = path_words(path.stem)
    manifest = is_manifest(path)
    if manifest:
        yield "manifest"
    if (manifest or name in {
        "gradle-wrapper.properties", "maven-wrapper.properties", "libs.versions.toml",
        "gradle.lockfile", "toolchains.xml", ".java-version", ".tool-versions", ".sdkmanrc",
        ".nvmrc", ".node-version", "package-lock.json", "pnpm-lock.yaml", "yarn.lock",
        ".python-version", "uv.lock", "poetry.lock", ".ruby-version", "gemfile.lock",
        "composer.lock", "cargo.lock", "rust-toolchain.toml", "global.json", "directory.build.props",
        "directory.packages.props", "packages.lock.json",
    } or name.startswith("dockerfile") or name in {"jenkinsfile", ".gitlab-ci.yml"}
            or (path.parts[:2] == (".github", "workflows") and path.suffix.lower() in {".yaml", ".yml"})):
        yield "stack_sources"
    if name in {"index.html", "index.htm", "index.xhtml", "default.html", "default.htm"}:
        yield "web_entry"
    if (name in DEPLOYMENT_NAMES or name.startswith("dockerfile") or COMPOSE_NAME.fullmatch(name)
            or (path.suffix.lower() == ".conf" and words & {"nginx", "gateway", "proxy"})):
        yield "deployment"
    entry_suffixes = CLIENT_SUFFIXES | {".java", ".kt", ".py", ".rb", ".go", ".rs", ".cs", ".php"}
    if path.suffix.lower() in entry_suffixes and (
        stem_words & ENTRY_WORDS or path.stem.lower() in {"main", "app", "application", "program", "server"}
    ):
        yield "entry_point"
    if path.suffix.lower() == ".sql" or words & {"migration", "migrations", "schema", "schemas"}:
        yield "data"
    if words & {"test", "tests", "spec", "specs"}:
        yield "test"
    yield from java_roles(path, words, stem_words)


def is_test_path(path):
    stem = path.stem.lower()
    directories = {part.lower() for part in path.parts[:-1]}
    return (bool({"test", "tests", "__tests__", "spec", "specs"} & directories)
            or stem.endswith((".test", ".spec")) or stem.startswith("test_"))


def feature_entry_kind(path):
    """Find conventional entry files. Registration and behavior still need a source read."""
    if is_test_path(path):
        return None
    suffix = path.suffix.lower()
    stem = path.stem.lower()
    stem_words = path_words(path.stem)
    directories = tuple(part.lower() for part in path.parts[:-1])
    if suffix in PAGE_SUFFIXES | {".php", ".asp", ".aspx", ".cshtml"}:
        return "view_template"
    if suffix in CLIENT_SUFFIXES:
        if "pages" in directories:
            after_pages = directories[directories.index("pages") + 1:]
            if after_pages[:1] == ("api",) and suffix != ".vue":
                return "web_server_route"
            return "web_page"
        if "app" in directories:
            if stem == "page":
                return "web_page"
            if stem == "route":
                return "web_server_route"
        if "server" in directories and {"api", "routes"}.intersection(directories):
            return "web_server_route"
        if ({"layouts", "layout"}.intersection(directories) or stem in {"app", "layout", "error"}
                or {"menu", "navigation", "header", "footer", "sidenav", "navbar", "sidebar", "topbar"}.intersection(stem_words)):
            return "web_shell"
        if ({"router", "routes", "middleware", "plugins"}.intersection(directories)
                or stem.startswith(("nuxt.config", "next.config", "vite.config", "router."))
                or stem_words.intersection({"route", "router", "middleware"})):
            return "web_registration"
    roles = set(candidate_roles(path))
    if "java_request" in roles:
        return "server_handler"
    if "java_event_or_job" in roles:
        return "background_entry"
    if roles.intersection({"entry_point", "java_bootstrap", "java_web_config"}):
        return "runtime_registration"
    return None
