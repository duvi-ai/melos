import ast
import io
import sys
import tokenize
from collections.abc import Iterator
from pathlib import Path

ROOT = Path(__file__).parent.parent
APP = ROOT / "app"
MAX_LINES = 400

DOMAINS = {
    "auth", "users", "organizations", "profiles", "features", "updates", "posts", "comments",
    "bell", "launches", "media", "chat", "notes", "search", "events", "health",
}  # fmt: skip
PARTS = {"agent", "oauth", "mcp", "jobs", "clients"}
PRIVATE_TO_ORGANIZATION = {
    "profiles", "features", "updates", "posts", "comments", "bell", "launches", "media", "chat",
    "notes", "search",
}  # fmt: skip
DOMAIN_FILES = {
    "__init__.py", "router.py", "schemas.py", "service.py", "repository.py",
    "models.py", "dependencies.py", "tasks.py",
}  # fmt: skip
ROOT_FILES = {
    "__init__.py", "main.py", "worker.py", "cli.py", "config.py", "database.py",
    "errors.py", "schemas.py", "paging.py", "request_id.py",
}  # fmt: skip
SQL_ROLES = {"repository", "models", "database"}
SPLIT_ROLES = {"service", "repository"}
FOLDERS_FROM = 3
ACROSS_ORGANIZATIONS = "_everywhere"
CLIENT_PACKAGES = {
    "aiosmtplib", "anthropic", "fastembed", "google", "httpx", "httpx2", "langchain", "ollama",
    "openai", "openrouter", "redis", "sentry",
}  # fmt: skip
ALLOWED_COMMENTS = ("# pyright: ignore[", "# noqa: ", "# fmt: skip")


def imports(tree: ast.AST) -> Iterator[tuple[int, str]]:
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for name in node.names:
                yield node.lineno, name.name
        elif isinstance(node, ast.ImportFrom) and node.module:
            for name in node.names:
                yield node.lineno, f"{node.module}.{name.name}"


def role(path: Path) -> str:
    if path.parent.name in SPLIT_ROLES:
        return path.parent.name
    first, _, topic = path.stem.partition("_")
    return first if topic and first in SPLIT_ROLES else path.stem


def is_domain_file(path: Path) -> bool:
    inside = path.relative_to(APP).parts[1:]
    if len(inside) == 1:
        return path.name in DOMAIN_FILES or role(path) in SPLIT_ROLES
    return len(inside) == 2 and inside[0] in SPLIT_ROLES


def check_folders(domain: Path) -> Iterator[tuple[int, str]]:
    services = [path for path in domain.rglob("*.py") if role(path) == "service"]
    needs_folders = sum(path.name != "__init__.py" for path in services) >= FOLDERS_FROM
    for name in sorted(SPLIT_ROLES):
        if needs_folders and any(domain.glob(f"{name}*.py")):
            yield 1, f"has {FOLDERS_FROM} or more services, so {name} is a folder"
        if not needs_folders and (domain / name).is_dir():
            yield 1, f"has fewer than {FOLDERS_FROM} services, so {name} is a file"


def check_place(path: Path) -> Iterator[tuple[int, str]]:
    folder, *inside = path.relative_to(APP).parts
    if not inside:
        if folder not in ROOT_FILES:
            yield 1, "is not a known file at the top of app/. See docs/standards/structure.md"
        return
    if folder not in DOMAINS | PARTS:
        yield 1, f"is in app/{folder}/, which is not a known folder"
    if folder in DOMAINS and not is_domain_file(path):
        yield 1, f"is not one of the files a domain may have: {', '.join(sorted(DOMAIN_FILES))}"


def check_imports(path: Path, tree: ast.AST) -> Iterator[tuple[int, str]]:
    folder = path.relative_to(APP).parts[0]
    for line, name in imports(tree):
        target = name.split(".")
        if target[0] == "sqlalchemy" and role(path) not in SQL_ROLES:
            yield line, "uses SQLAlchemy outside a repository or model"
        if target[0].partition("_")[0] in CLIENT_PACKAGES and folder != "clients":
            yield line, f"uses {target[0]} outside clients/"
        if target[0] == "asyncpg" and path.name != "database.py":
            yield line, "connects to the database outside database.py"
        if len(target) < 3 or target[0] != "app":
            continue
        is_repository = target[2].split("_")[0] == "repository"
        if is_repository and target[1] != folder:
            yield line, f"reaches into the repository of {target[1]}. Call its service"
        if is_repository and role(path) not in {"service", "dependencies"}:
            yield line, "calls a repository. Only a service does"
        if target[2] == "models" and (role(path) in {"router", "schemas"} or folder == "mcp"):
            yield line, "imports a model. What faces outside works with schemas"
        if target[1] in {"mcp", "agent"} and folder in DOMAINS - {"health"}:
            yield line, f"imports app.{target[1]}. Domains never depend on who calls them"


def check_code(path: Path, tree: ast.AST) -> Iterator[tuple[int, str]]:
    in_app = path.is_relative_to(APP)
    for node in ast.walk(tree):
        if in_app and isinstance(node, ast.Attribute):
            if node.attr in {"environ", "getenv"} and path.name != "config.py":
                yield node.lineno, "reads the environment outside config.py"
            if node.attr in {"commit", "rollback"} and path.name != "database.py":
                yield node.lineno, "ends a transaction by hand. database.py does that"
        if isinstance(node, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef):
            first = node.body[0] if node.body else None
            if (
                isinstance(first, ast.Expr)
                and isinstance(first.value, ast.Constant)
                and isinstance(first.value.value, str)
            ):
                yield first.lineno, "has a docstring. Names explain code, docs explain why"


def check_organization(path: Path, tree: ast.Module) -> Iterator[tuple[int, str]]:
    folder = path.relative_to(APP).parts[0]
    if role(path) != "repository" or folder not in PRIVATE_TO_ORGANIZATION:
        return
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            continue
        arguments = {arg.arg for arg in (*node.args.args, *node.args.kwonlyargs)}
        if node.name.startswith("_") or node.name.endswith(ACROSS_ORGANIZATIONS):
            continue
        if "organization_id" not in arguments:
            yield node.lineno, f"{node.name}() does not take organization_id"


def check_text(source: str) -> Iterator[tuple[int, str]]:
    lines = source.count("\n")
    if lines > MAX_LINES:
        yield 1, f"has {lines} lines. The limit is {MAX_LINES}"
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type == tokenize.COMMENT and not token.string.startswith(ALLOWED_COMMENTS):
            yield token.start[0], "has a comment"


def check(path: Path) -> Iterator[tuple[int, str]]:
    source = path.read_text()
    tree = ast.parse(source)
    yield from check_text(source)
    yield from check_code(path, tree)
    if path.is_relative_to(APP):
        yield from check_place(path)
        yield from check_imports(path, tree)
        yield from check_organization(path, tree)


def main() -> int:
    folders = (APP, ROOT / "alembic", ROOT / "scripts", ROOT / "tests")
    files = [path for folder in folders for path in sorted(folder.rglob("*.py"))]
    domains = [APP / name for name in sorted(DOMAINS) if (APP / name).is_dir()]
    found = [(path, sorted(set(check(path)))) for path in files]
    found += [(domain, list(check_folders(domain))) for domain in domains]
    problems = [
        f"{path.relative_to(ROOT)}:{line} {message}"
        for path, lines in found
        for line, message in lines
    ]
    print("\n".join(problems) or f"Structure: {len(files)} files, all pass.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
