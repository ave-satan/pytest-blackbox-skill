"""Stdlib-first fallback checks for pytest-blackbox rules."""

from __future__ import annotations

import ast
import io
import re
import tokenize
import tomllib
from collections.abc import Sequence
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path

from .models import Finding, Policy


@dataclass(frozen=True)
class TestNode:
    node: ast.FunctionDef | ast.AsyncFunctionDef
    inherited_decorators: tuple[ast.expr, ...] = ()


@dataclass(frozen=True)
class TestCollection:
    tests: tuple[TestNode, ...] = ()
    assertion_exempt_ids: frozenset[int] = frozenset()
    classes: tuple[ast.ClassDef, ...] = ()


def dotted_name(node: ast.AST) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        owner = dotted_name(node.value)
        return f"{owner}.{node.attr}" if owner else node.attr
    return None


def import_aliases(tree: ast.Module) -> dict[str, str]:
    aliases: dict[str, str] = {}
    for node in tree.body:
        if isinstance(node, ast.Import):
            for imported in node.names:
                local = imported.asname or imported.name.split(".", 1)[0]
                aliases[local] = imported.name if imported.asname else local
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            for imported in node.names:
                if imported.name == "*":
                    continue
                local = imported.asname or imported.name
                aliases[local] = f"{node.module}.{imported.name}"
    return aliases


def resolved_dotted_name(node: ast.AST, aliases: dict[str, str]) -> str | None:
    name = dotted_name(node)
    if not name:
        return None
    root, separator, remainder = name.partition(".")
    resolved_root = aliases.get(root, root)
    return f"{resolved_root}.{remainder}" if separator else resolved_root


class _ScopeSymbols(ast.NodeVisitor):
    def __init__(self) -> None:
        self.aliases: dict[str, str] = {}
        self.bound: set[str] = set()

    def visit_Import(self, node: ast.Import) -> None:
        for imported in node.names:
            local = imported.asname or imported.name.split(".", 1)[0]
            self.aliases[local] = imported.name if imported.asname else local

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        if node.level != 0 or not node.module:
            return
        for imported in node.names:
            if imported.name != "*":
                self.aliases[imported.asname or imported.name] = (
                    f"{node.module}.{imported.name}"
                )

    def visit_Name(self, node: ast.Name) -> None:
        if isinstance(node.ctx, ast.Store):
            self.bound.add(node.id)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self.bound.add(node.name)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self.bound.add(node.name)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self.bound.add(node.name)

    def visit_Lambda(self, node: ast.Lambda) -> None:
        return None


def function_aliases(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    inherited: dict[str, str],
) -> dict[str, str]:
    symbols = _ScopeSymbols()
    for statement in node.body:
        symbols.visit(statement)
    bound = symbols.bound | function_args(node)
    aliases = {
        name: target
        for name, target in inherited.items()
        if name not in bound or name in symbols.aliases
    }
    aliases.update(symbols.aliases)
    return aliases


class _ResolvedCallVisitor(ast.NodeVisitor):
    def __init__(self, aliases: dict[str, str]) -> None:
        self.aliases = aliases
        self.names: dict[int, str] = {}

    def visit_Call(self, node: ast.Call) -> None:
        self.names[id(node)] = resolved_dotted_name(node.func, self.aliases) or ""
        self.generic_visit(node)

    def _visit_function(
        self,
        node: ast.FunctionDef | ast.AsyncFunctionDef,
    ) -> None:
        parent_aliases = self.aliases
        self.aliases = function_aliases(node, parent_aliases)
        for statement in node.body:
            self.visit(statement)
        self.aliases = parent_aliases

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._visit_function(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._visit_function(node)


def resolved_call_names(tree: ast.Module) -> dict[int, str]:
    visitor = _ResolvedCallVisitor(import_aliases(tree))
    visitor.visit(tree)
    return visitor.names


def function_args(node: ast.FunctionDef | ast.AsyncFunctionDef) -> set[str]:
    positional = [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]
    return {
        argument.arg for argument in positional if argument.arg not in {"self", "cls"}
    }


def function_arguments(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
) -> tuple[ast.arg, ...]:
    return (*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs)


def assigned_names(node: ast.Assign | ast.AnnAssign) -> set[str]:
    targets = node.targets if isinstance(node, ast.Assign) else [node.target]
    return {
        candidate.id
        for target in targets
        for candidate in ast.walk(target)
        if isinstance(candidate, ast.Name) and isinstance(candidate.ctx, ast.Store)
    }


def uses_any_name(node: ast.AST, names: set[str]) -> bool:
    return any(
        isinstance(candidate, ast.Name)
        and isinstance(candidate.ctx, ast.Load)
        and candidate.id in names
        for candidate in ast.walk(node)
    )


def production_settings_arguments(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    aliases: dict[str, str],
    tests_package: str,
) -> set[str]:
    result: set[str] = set()
    for argument in function_arguments(node):
        if argument.annotation is None:
            continue
        annotation = resolved_dotted_name(argument.annotation, aliases) or ""
        leaf = annotation.rsplit(".", 1)[-1].lower()
        if annotation.startswith(f"{tests_package}."):
            continue
        if leaf == "settings" or leaf.endswith(("settings", "config", "configuration")):
            result.add(argument.arg)
    return result


def tainted_names(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    initial: set[str],
) -> set[str]:
    tainted = set(initial)
    assignments = [
        candidate
        for candidate in ast.walk(node)
        if isinstance(candidate, (ast.Assign, ast.AnnAssign))
        and candidate.value is not None
    ]
    changed = True
    while changed:
        changed = False
        for assignment in assignments:
            if any(
                isinstance(candidate, ast.Await)
                for candidate in ast.walk(assignment.value)
            ):
                continue
            if not uses_any_name(assignment.value, tainted):
                continue
            new_names = {
                name
                for name in assigned_names(assignment) - tainted
                if not name.startswith("actual")
            }
            if new_names:
                tainted.update(new_names)
                changed = True
    return tainted


def source_test_owner(path: Path, tests_dir: Path) -> tuple[str, ...]:
    relative = path.relative_to(tests_dir).with_suffix("").parts
    return (tests_dir.name, *relative[:-1])


def imported_modules(
    node: ast.Import | ast.ImportFrom,
    source_owner: tuple[str, ...],
) -> list[str]:
    if isinstance(node, ast.Import):
        return [alias.name for alias in node.names]
    if node.level == 0:
        return [node.module or ""]

    retained = max(0, len(source_owner) - node.level + 1)
    parts = [*source_owner[:retained]]
    if node.module:
        parts.extend(node.module.split("."))
        return [".".join(parts)]
    return [".".join((*parts, alias.name)) for alias in node.names]


def imports_narrow_test_group(
    source_owner: tuple[str, ...],
    module: str,
    tests_package: str,
) -> bool:
    target = tuple(part for part in module.split(".") if part)
    if not target or target[0] != tests_package:
        return False
    common = 0
    for source_part, target_part in zip(source_owner, target, strict=False):
        if source_part != target_part:
            break
        common += 1
    return any(part.startswith("test_") for part in target[common:])


_CAPABILITY_FIXTURE_ROLES = {
    "client",
    "collector",
    "connection",
    "job",
    "publisher",
    "runner",
    "scheduler",
    "transport",
    "worker",
}
_CASE_STATE_MUTATION_NAMES = {
    "clear",
    "create",
    "delete",
    "expire",
    "insert",
    "mark",
    "remove",
    "replace",
    "reset",
    "revoke",
    "set",
    "update",
}


def is_capability_argument(name: str) -> bool:
    parts = set(name.split("_"))
    return bool(
        "client" in parts
        or parts
        & {
            "connection",
            "job",
            "publisher",
            "runner",
            "scheduler",
            "transport",
            "worker",
        }
    )


def is_stimulus_method(name: str) -> bool:
    exact_stimuli = {
        "connect",
        "delete",
        "get",
        "handle",
        "handshake",
        "head",
        "options",
        "patch",
        "post",
        "put",
        "request",
        "run",
        "run_once",
        "trace",
    }
    stimulus_prefixes = (
        "dispatch_",
        "execute_",
        "handle_",
        "invoke_",
        "process_",
        "publish_",
        "run_",
        "send_",
        "trigger_",
    )
    return name in exact_stimuli or name.startswith(stimulus_prefixes)


def direct_capability_call(
    node: ast.Call,
    capability_arguments: set[str],
) -> bool:
    name = dotted_name(node.func) or ""
    owner, separator, remainder = name.partition(".")
    if not separator or owner not in capability_arguments:
        return False
    leaf = remainder.rsplit(".", 1)[-1]
    return is_stimulus_method(leaf)


def capability_fixture_repository_mutation(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
) -> tuple[str, str, int] | None:
    if node.name.startswith("_"):
        return None
    name_parts = set(node.name.split("_"))
    if not name_parts & _CAPABILITY_FIXTURE_ROLES:
        return None
    non_capability_suffixes = {
        "config",
        "context",
        "credentials",
        "identity",
        "record",
        "repository",
        "result",
        "settings",
        "state",
    }
    if node.name.rsplit("_", 1)[-1] in non_capability_suffixes:
        return None
    repositories = {
        argument for argument in function_args(node) if argument.endswith("_repository")
    }
    if not repositories:
        return None
    for candidate in ast.walk(node):
        if not isinstance(candidate, ast.Call):
            continue
        function = candidate.func
        if not (
            isinstance(function, ast.Attribute)
            and isinstance(function.value, ast.Name)
            and function.value.id in repositories
        ):
            continue
        method_root = function.attr.split("_", 1)[0]
        if method_root in _CASE_STATE_MUTATION_NAMES:
            return function.value.id, function.attr, candidate.lineno
    return None


def is_fixture(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    aliases: dict[str, str] | None = None,
) -> bool:
    for decorator in node.decorator_list:
        candidate = decorator.func if isinstance(decorator, ast.Call) else decorator
        name = resolved_dotted_name(candidate, aliases or {})
        if name and name.rsplit(".", 1)[-1] in {"fixture", "yield_fixture"}:
            return True
    return False


def pytest_marks(statements: Sequence[ast.stmt]) -> tuple[ast.expr, ...]:
    marks: list[ast.expr] = []
    for statement in statements:
        if not isinstance(statement, (ast.Assign, ast.AnnAssign)):
            continue
        if "pytestmark" not in assigned_names(statement):
            continue
        value = statement.value
        if isinstance(value, (ast.List, ast.Tuple)):
            marks.extend(value.elts)
        elif value is not None:
            marks.append(value)
    return tuple(marks)


def pytest_ini_options(root: Path) -> dict[str, object] | None:
    pyproject = nearest_pyproject(root)
    config_directories: list[Path] = []
    for directory in (root, *root.parents):
        config_directories.append(directory)
        if (directory == pyproject.parent and pyproject.is_file()) or (
            directory / ".git"
        ).exists():
            break
    # Do not infer active defaults when another pytest configuration can win.
    if any(
        (directory / filename).is_file()
        for directory in config_directories
        for filename in (
            "pytest.ini",
            ".pytest.ini",
            "pytest.toml",
            ".pytest.toml",
            "tox.ini",
            "setup.cfg",
        )
    ):
        return None
    if not pyproject.is_file():
        return {}
    try:
        data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError):
        return None
    tool = data.get("tool", {})
    pytest = tool.get("pytest", {}) if isinstance(tool, dict) else {}
    if not isinstance(pytest, dict) or (pytest and "ini_options" not in pytest):
        return None
    options = pytest.get("ini_options", {})
    return options if isinstance(options, dict) else None


def collection_patterns(
    options: dict[str, object], key: str, defaults: tuple[str, ...]
) -> tuple[str, ...] | None:
    value = options.get(key, defaults)
    if isinstance(value, str):
        return tuple(value.split())
    if isinstance(value, (list, tuple)) and all(
        isinstance(item, str) for item in value
    ):
        return tuple(value)
    return None


def static_test_enabled(statements: Sequence[ast.stmt], target: str) -> bool:
    enabled = True
    for statement in statements:
        if not isinstance(statement, (ast.Assign, ast.AnnAssign)):
            continue
        targets = (
            statement.targets
            if isinstance(statement, ast.Assign)
            else [statement.target]
        )
        if any(dotted_name(candidate) == target for candidate in targets):
            value = statement.value
            # A dynamic opt-in/out is unknown, not evidence for a layout error.
            enabled = isinstance(value, ast.Constant) and bool(value.value)
    return enabled


def matches_test_name(name: str, patterns: tuple[str, ...]) -> bool:
    return any(
        name.startswith(pattern) or fnmatchcase(name, pattern) for pattern in patterns
    )


def has_noncollecting_constructor(node: ast.ClassDef) -> bool:
    return (
        not node.keywords
        and all(dotted_name(base) == "object" for base in node.bases)
        and any(
            isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
            and item.name in {"__init__", "__new__"}
            for item in node.body
        )
    )


def possible_test_ids(
    tree: ast.Module,
    functions: tuple[str, ...] | None = None,
    classes: tuple[str, ...] | None = None,
) -> frozenset[int]:
    """Exempt only direct possible tests; nested helpers/constructor classes stay support."""
    possible: set[int] = set()
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if functions is None or matches_test_name(node.name, functions):
                possible.add(id(node))
        elif isinstance(node, ast.ClassDef) and not has_noncollecting_constructor(node):
            if classes is not None and not matches_test_name(node.name, classes):
                continue
            possible.update(
                id(method)
                for method in node.body
                if isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef))
                and (functions is None or matches_test_name(method.name, functions))
            )
    return frozenset(possible)


def collect_test_nodes(
    path: Path,
    tree: ast.Module,
    aliases: dict[str, str],
    options: dict[str, object] | None,
) -> TestCollection:
    """Recognize direct pytest-style tests, not runtime collection or inheritance."""
    if options is None:
        return TestCollection(assertion_exempt_ids=possible_test_ids(tree))
    addopts = options.get("addopts", "")
    if any(
        key in str(addopts)
        for key in ("python_files", "python_functions", "python_classes")
    ):
        return TestCollection(assertion_exempt_ids=possible_test_ids(tree))
    files = collection_patterns(options, "python_files", ("test_*.py", "*_test.py"))
    functions = collection_patterns(options, "python_functions", ("test",))
    classes = collection_patterns(options, "python_classes", ("Test",))
    unknown = TestCollection(
        assertion_exempt_ids=possible_test_ids(tree, functions, classes)
    )
    if files is None or any("/" in pattern or "\\" in pattern for pattern in files):
        return unknown  # Path-qualified collection patterns need pytest root context.
    if not any(fnmatchcase(path.name, pattern) for pattern in files):
        return TestCollection()
    if functions is None or classes is None:
        return unknown
    module_enabled = static_test_enabled(tree.body, "__test__")
    tests: list[TestNode] = []
    exempt: set[int] = set()
    test_classes: list[ast.ClassDef] = []

    def candidate(node: ast.AST) -> bool:
        return (
            isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and matches_test_name(node.name, functions)
            and not is_fixture(node, aliases)
        )

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and candidate(
            node
        ):
            if module_enabled and static_test_enabled(
                tree.body, f"{node.name}.__test__"
            ):
                tests.append(TestNode(node))
            else:
                exempt.add(id(node))
        if not isinstance(node, ast.ClassDef) or not matches_test_name(
            node.name, classes
        ):
            continue
        enabled = (
            module_enabled
            and static_test_enabled(node.body, "__test__")
            and static_test_enabled(tree.body, f"{node.name}.__test__")
        )
        if enabled and has_noncollecting_constructor(node):
            continue  # A direct bare constructor class is proven support, not unknown.
        if node.keywords or any(dotted_name(base) != "object" for base in node.bases):
            enabled = False  # Imported/inherited collection behavior is unknown.
        if any(
            isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
            and item.name in {"__init__", "__new__"}
            for item in node.body
        ):
            enabled = False
        if enabled:
            test_classes.append(node)
        for method in node.body:
            if not isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            if not candidate(method):
                continue
            if (
                enabled
                and static_test_enabled(node.body, f"{method.name}.__test__")
                and static_test_enabled(
                    tree.body, f"{node.name}.{method.name}.__test__"
                )
            ):
                tests.append(
                    TestNode(method, (*node.decorator_list, *pytest_marks(node.body)))
                )
            else:
                exempt.add(id(method))
    return TestCollection(tuple(tests), frozenset(exempt), tuple(test_classes))


def has_multiple_param_rows(decorators: Sequence[ast.expr]) -> bool:
    for decorator in decorators:
        if not isinstance(decorator, ast.Call) or len(decorator.args) < 2:
            continue
        name = dotted_name(decorator.func) or ""
        rows = decorator.args[1]
        if (
            name.rsplit(".", 1)[-1] == "parametrize"
            and isinstance(rows, (ast.List, ast.Tuple))
            and len(rows.elts) > 1
        ):
            return True
    return False


def has_wide_scoped_fixture(
    nodes: Sequence[ast.FunctionDef | ast.AsyncFunctionDef],
) -> bool:
    for node in nodes:
        if not is_fixture(node):
            continue
        for decorator in node.decorator_list:
            if not isinstance(decorator, ast.Call):
                continue
            scope = next(
                (
                    keyword.value
                    for keyword in decorator.keywords
                    if keyword.arg == "scope"
                ),
                None,
            )
            if isinstance(scope, ast.Constant) and scope.value in {"class", "session"}:
                return True
    return False


def is_simple_alias_fixture(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
) -> str | None:
    body = list(node.body)
    if (
        body
        and isinstance(body[0], ast.Expr)
        and isinstance(body[0].value, ast.Constant)
        and isinstance(body[0].value.value, str)
    ):
        body = body[1:]
    if len(body) != 1:
        return None
    statement = body[0]
    value: ast.AST | None = None
    if isinstance(statement, ast.Return):
        value = statement.value
    elif isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Yield):
        value = statement.value.value
    if isinstance(value, ast.Name) and value.id in function_args(node):
        return value.id
    return None


def fixture_returns_generated_value(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
) -> bool:
    body = list(node.body)
    if (
        body
        and isinstance(body[0], ast.Expr)
        and isinstance(body[0].value, ast.Constant)
        and isinstance(body[0].value.value, str)
    ):
        body = body[1:]
    if len(body) != 1:
        return False
    statement = body[0]
    value: ast.AST | None = None
    if isinstance(statement, ast.Return):
        value = statement.value
    elif isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Yield):
        value = statement.value.value
    if value is None:
        return False
    visitor = FreshValueVisitor()
    visitor.visit(value)
    return bool(visitor.calls)


def is_json_call(node: ast.AST) -> bool:
    return (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "json"
    )


def static_sequence(
    node: ast.expr, constants: dict[str, ast.List | ast.Tuple]
) -> ast.List | ast.Tuple | None:
    if isinstance(node, ast.Name):
        return constants.get(node.id)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left = static_sequence(node.left, constants)
        right = static_sequence(node.right, constants)
        if left is None or right is None or type(left) is not type(right):
            return None
        # Bound expansion even for repeated doubling of earlier constants.
        if len(left.elts) + len(right.elts) > 10000:
            return None
        elements = left.elts + right.elts
        kind = type(left)
    elif isinstance(node, (ast.Tuple, ast.List)):
        if not any(isinstance(item, ast.Starred) for item in node.elts):
            return node
        elements = []
        kind = type(node)
        for item in node.elts:
            if isinstance(item, ast.Starred):
                part = static_sequence(item.value, constants)
                if part is None or len(elements) + len(part.elts) > 10000:
                    return None
                elements.extend(part.elts)
            else:
                elements.append(item)
    else:
        return None
    return ast.copy_location(kind(elts=elements, ctx=ast.Load()), node)


class _SequenceChanges(_ScopeSymbols):
    """Track uncertain writes inside control flow, excluding function bodies."""

    def visit_Call(self, node: ast.Call) -> None:
        if isinstance(node.func, ast.Attribute) and isinstance(
            node.func.value, ast.Name
        ):
            self.bound.add(node.func.value.id)
        self.generic_visit(node)

    def visit_Subscript(self, node: ast.Subscript) -> None:
        if isinstance(node.ctx, (ast.Store, ast.Del)) and isinstance(
            node.value, ast.Name
        ):
            self.bound.add(node.value.id)
        self.generic_visit(node)


def sequence_constants(tree: ast.Module) -> dict[str, ast.List | ast.Tuple]:
    constants: dict[str, ast.List | ast.Tuple] = {}
    seen: set[str] = set()
    for statement in tree.body:
        if isinstance(statement, (ast.Assign, ast.AnnAssign)) and statement.value:
            targets = (
                statement.targets
                if isinstance(statement, ast.Assign)
                else [statement.target]
            )
            value = static_sequence(statement.value, constants)
            for name in assigned_names(statement):
                if (
                    value is None
                    or name in seen
                    or not all(isinstance(t, ast.Name) for t in targets)
                ):
                    constants.pop(name, None)
                else:
                    constants[name] = value
                seen.add(name)
            if all(isinstance(t, ast.Name) for t in targets):
                continue
        changes = _SequenceChanges()
        changes.visit(statement)
        for name in changes.bound | changes.aliases.keys():
            constants.pop(name, None)
            seen.add(name)
    return constants


def standalone_calls(tree: ast.Module) -> set[int]:
    """Only exempt code confined to the script entry point, never an entire path."""
    guards = [
        statement
        for statement in tree.body
        if isinstance(statement, ast.If)
        and isinstance(statement.test, ast.Compare)
        and isinstance(statement.test.left, ast.Name)
        and statement.test.left.id == "__name__"
        and len(statement.test.ops) == 1
        and isinstance(statement.test.ops[0], ast.Eq)
        and isinstance(statement.test.comparators[0], ast.Constant)
        and statement.test.comparators[0].value == "__main__"
    ]
    if len(guards) != 1:
        return set()
    body = guards[0].body
    guarded = [
        stmt.value
        for stmt in body
        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call)
    ]
    calls = {id(call) for call in guarded}
    if not any(
        isinstance(call.func, ast.Name) and call.func.id == "main" for call in guarded
    ):
        return calls
    references = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Name) and node.id == "main"
    ]
    mains = [
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "main"
    ]
    if len(references) != 1 or len(mains) != 1 or mains[0].decorator_list:
        return calls
    pending: list[ast.AST] = list(mains[0].body)
    while pending:
        node = pending.pop()
        if isinstance(
            node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)
        ):
            continue
        if isinstance(node, ast.Call):
            calls.add(id(node))
        pending.extend(ast.iter_child_nodes(node))
    return calls


def subprocess_command(node: ast.Call) -> tuple[str | None, ...]:
    args = (
        node.args[0]
        if node.args
        else next((kw.value for kw in node.keywords if kw.arg == "args"), None)
    )
    if isinstance(args, ast.Constant) and isinstance(args.value, str):
        return (args.value,)
    if not isinstance(args, (ast.List, ast.Tuple)):
        return ()
    return tuple(
        arg.value
        if isinstance(arg, ast.Constant) and isinstance(arg.value, str)
        else None
        for arg in args.elts
    )


def uses_shell(node: ast.Call) -> bool:
    return any(
        kw.arg in {None, "executable"}
        or kw.arg == "shell"
        and not (isinstance(kw.value, ast.Constant) and kw.value.value is False)
        for kw in node.keywords
    )


class LambdaSkippingVisitor(ast.NodeVisitor):
    def visit_Lambda(self, node: ast.Lambda) -> None:
        return None


class FreshValueVisitor(LambdaSkippingVisitor):
    def __init__(self, aliases: dict[str, str] | None = None) -> None:
        self.calls: list[ast.Call] = []
        self.aliases = aliases or {}

    def visit_Call(self, node: ast.Call) -> None:
        name = resolved_dotted_name(node.func, self.aliases) or ""
        leaf = name.rsplit(".", 1)[-1]
        owner = name.split(".", 1)[0]
        if leaf in {"now", "utcnow", "today", "uuid1", "uuid4"} or owner in {
            "fake",
            "faker",
            "generators",
        }:
            self.calls.append(node)
        self.generic_visit(node)


class NameUseVisitor(ast.NodeVisitor):
    def __init__(self, names: set[str]) -> None:
        self.names = names
        self.found = False

    def visit_Name(self, node: ast.Name) -> None:
        if node.id in self.names:
            self.found = True


def nearest_pyproject(root: Path) -> Path:
    if (root / ".git").exists() and not (root / "pyproject.toml").is_file():
        return root / "pyproject.toml"
    for directory in (root, *root.parents):
        candidate = directory / "pyproject.toml"
        if candidate.is_file():
            return candidate
        if directory != root and (directory / ".git").exists():
            break
    return root / "pyproject.toml"


def load_policy(root: Path) -> tuple[Policy, list[str]]:
    pyproject = nearest_pyproject(root)
    if not pyproject.is_file():
        return Policy(), ["pyproject.toml is absent; run project onboarding"]
    return _read_policy(pyproject)


def _read_policy(path: Path) -> tuple[Policy, list[str]]:
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as error:
        return Policy(configured=True), [f"cannot read {path.name}: {error}"]
    tool = data.get("tool")
    if "tool" in data and not isinstance(tool, dict):
        return Policy(configured=True), ["[tool] must be a table"]
    if tool is None or "pytest-blackbox" not in tool:
        return Policy(), ["[tool.pytest-blackbox] is absent; run project onboarding"]
    raw = tool.get("pytest-blackbox")
    if not isinstance(raw, dict):
        return Policy(configured=True), ["[tool.pytest-blackbox] must be a table"]

    errors: list[str] = []
    supported_keys = {
        "compose_lifecycle",
        "config_version",
        "coverage",
        "dependency_group",
        "external_services",
        "generators_backend",
        "infrastructure",
        "layout",
        "prefer_test_classes",
        "state_access",
        "target",
        "test_concurrency",
    }
    unknown_keys = sorted(set(raw) - supported_keys)
    if unknown_keys:
        errors.append("unsupported configuration keys: " + ", ".join(unknown_keys))
    version = raw.get("config_version")
    layout = raw.get("layout", "standard")
    target = raw.get("target", Policy.target)
    compose = raw.get("compose_lifecycle", "disabled")
    external = raw.get("external_services", "intercept")
    infrastructure = raw.get("infrastructure", "existing-services")
    generators_backend = raw.get("generators_backend", "faker")
    dependency_group = raw.get("dependency_group")
    prefer_classes = raw.get("prefer_test_classes", True)
    test_concurrency = raw.get("test_concurrency", False)
    if type(version) is not int or version != 1:
        errors.append(f"unsupported or missing config_version {version!r}")
    if not isinstance(layout, str) or layout not in {"standard", "preserve"}:
        errors.append(f"unsupported layout {layout!r}")
    if not isinstance(target, str) or target not in {"in-process", "external"}:
        errors.append("target must be 'in-process' or 'external'")
        target = Policy.target
    state_access = raw.get("state_access")
    if "state_access" in raw and (
        not isinstance(state_access, str) or state_access not in {"public", "direct"}
    ):
        errors.append("state_access must be 'public' or 'direct'")
        state_access = None
    if not isinstance(compose, str) or compose not in {"disabled", "enabled"}:
        errors.append(f"unsupported compose_lifecycle {compose!r}")
    if not isinstance(external, str) or external not in {
        "intercept",
        "testcontainers",
        "mixed",
    }:
        errors.append(f"unsupported external_services {external!r}")
    if not isinstance(prefer_classes, bool):
        errors.append("prefer_test_classes must be boolean")
        prefer_classes = True
    if not isinstance(test_concurrency, bool):
        errors.append("test_concurrency must be boolean")
        test_concurrency = False
    for key, value in (
        ("infrastructure", infrastructure),
        ("generators_backend", generators_backend),
    ):
        if not isinstance(value, str) or not value.strip():
            errors.append(f"{key} must be a non-empty string")
    if not isinstance(infrastructure, str) or not infrastructure.strip():
        infrastructure = "existing-services"
    if not isinstance(generators_backend, str) or not generators_backend.strip():
        generators_backend = "faker"
    if dependency_group is not None:
        if not isinstance(dependency_group, str) or not dependency_group.strip():
            errors.append("dependency_group must be a non-empty string when enabled")
            dependency_group = None
        elif dependency_group.strip().lower() in {
            "default",
            "dev",
            "development",
            "lint",
            "linting",
            "main",
            "qa",
            "runtime",
            "test",
            "testing",
        }:
            errors.append(
                "dependency_group must name a dedicated AI/tooling group, "
                "not a runtime, general dev, or test group"
            )
            dependency_group = None
        else:
            dependency_group = dependency_group.strip()
    coverage = raw.get("coverage", [])
    coverage_rules: list[tuple[str, str]] = []
    seen_selectors: dict[str, int] = {}
    if not isinstance(coverage, list):
        errors.append("coverage must be an array of tables")
    else:
        http_prefixes = (
            "CONNECT ",
            "DELETE ",
            "GET ",
            "HEAD ",
            "OPTIONS ",
            "PATCH ",
            "POST ",
            "PUT ",
            "TRACE ",
        )
        for index, rule in enumerate(coverage, start=1):
            if not isinstance(rule, dict):
                errors.append(f"coverage rule {index} must be a table")
                continue
            unknown_rule_keys = sorted(
                set(rule) - {"selector", "decision", "rationale"}
            )
            if unknown_rule_keys:
                errors.append(
                    f"coverage rule {index} has unsupported keys: "
                    + ", ".join(unknown_rule_keys)
                )
            selector = rule.get("selector")
            decision = rule.get("decision")
            rationale = rule.get("rationale")
            if not isinstance(selector, str) or not selector.strip():
                errors.append(f"coverage rule {index} requires a selector")
            else:
                selector = selector.strip()
                selector_key = selector.casefold()
                if selector.upper().startswith(http_prefixes) or selector.startswith(
                    "/"
                ):
                    errors.append(
                        f"coverage rule {index} looks operation-specific; "
                        "use a generalized policy-scopable surface selector"
                    )
                if selector_key in seen_selectors:
                    errors.append(
                        f"coverage rule {index} duplicates selector {selector!r} "
                        f"from rule {seen_selectors[selector_key]}"
                    )
                else:
                    seen_selectors[selector_key] = index
            if not isinstance(decision, str) or decision not in {
                "exclude",
                "focused",
                "standard",
            }:
                errors.append(
                    f"coverage rule {index} has invalid decision {decision!r}"
                )
            if not isinstance(rationale, str) or not rationale.strip():
                errors.append(f"coverage rule {index} requires a rationale")
            if (
                isinstance(selector, str)
                and isinstance(decision, str)
                and decision
                in {
                    "exclude",
                    "focused",
                    "standard",
                }
            ):
                coverage_rules.append((selector, decision))
    return (
        Policy(
            configured=True,
            layout=(
                layout
                if isinstance(layout, str) and layout in {"standard", "preserve"}
                else "standard"
            ),
            prefer_test_classes=prefer_classes,
            target=target,
            configured_state_access=state_access,
            test_concurrency=test_concurrency,
            compose_lifecycle=(
                compose
                if isinstance(compose, str) and compose in {"disabled", "enabled"}
                else "disabled"
            ),
            external_services=(
                external
                if isinstance(external, str)
                and external in {"intercept", "testcontainers", "mixed"}
                else "intercept"
            ),
            infrastructure=infrastructure,
            generators_backend=generators_backend,
            dependency_group=dependency_group,
            coverage_rules=tuple(coverage_rules),
        ),
        errors,
    )


def load_temporary_policy(path: Path) -> tuple[Policy, list[str]]:
    if not path.is_file():
        return Policy(), ["temporary policy must be a readable TOML file"]
    policy, errors = _read_policy(path)
    if policy.dependency_group is not None:
        errors.append("temporary policy cannot enable dependency_group")
    return policy, errors


class Audit:
    def __init__(self, root: Path, tests_dir: Path, policy: Policy) -> None:
        self.root = root
        self.tests_dir = tests_dir
        self.policy = policy
        self.findings: list[Finding] = []
        self.noqa_reasons: dict[tuple[Path, int, str], str] = {}
        self.fixtures: list[tuple[str, Path, int]] = []
        self.test_fixture_uses: list[tuple[Path, set[str]]] = []
        self.fixture_dependency_uses: list[tuple[Path, set[str]]] = []
        self.fixture_plugins: set[str] = set()
        self.fixture_free_support: list[tuple[Path, str, int]] = []
        self.collection_options = pytest_ini_options(root)
        self.pytest_options = self.collection_options or {}
        self.uses_asyncio = False

    def record_noqa(self, path: Path, source: str) -> None:
        if "noqa:" not in source:
            return
        for token in tokenize.generate_tokens(io.StringIO(source).readline):
            line, column = token.start
            if token.type != tokenize.COMMENT or not token.line[:column].strip():
                continue
            match = re.fullmatch(
                r"# noqa:\s+([A-Z]+[0-9]+)\s+([^\s,].*)",
                token.string,
            )
            if match:
                reason = match[2].strip()
                if reason.isprintable():
                    self.noqa_reasons[path, line, match[1]] = reason

    def add(
        self,
        severity: str,
        code: str,
        path: Path,
        line: int,
        message: str,
    ) -> None:
        try:
            display_path = str(path.relative_to(self.root))
        except ValueError:
            display_path = str(path)
        reason = ""
        if severity in {"WARNING", "MANUAL"}:
            reason = self.noqa_reasons.get((path, line, code), "")
        self.findings.append(
            Finding(display_path, line, severity, code, message, noqa_reason=reason)
        )

    def run(self) -> list[Finding]:
        for path in sorted(self.tests_dir.rglob("*.py")):
            self.audit_file(path)
        self.report_fixture_free_support()
        self.audit_fixture_visibility()
        self.audit_source_savepoints()
        self.audit_asyncio_defaults()
        return sorted(self.findings)

    def audit_file(self, path: Path) -> None:
        try:
            source = path.read_text(encoding="utf-8")
            tree = ast.parse(source, filename=str(path))
        except (OSError, UnicodeError, SyntaxError) as error:
            line = getattr(error, "lineno", None) or 1
            self.add("ERROR", "PY001", path, line, f"cannot parse file: {error}")
            return

        self.record_noqa(path, source)
        functions = [
            node
            for node in tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        ]
        aliases = import_aliases(tree)
        constants = sequence_constants(tree)
        self.record_fixture_plugins(tree)
        fixtures = [node for node in functions if is_fixture(node, aliases)]
        collection = collect_test_nodes(path, tree, aliases, self.collection_options)
        tests = list(collection.tests)
        test_ids = {id(test.node) for test in tests}
        test_classes = collection.classes
        method_constants: dict[int, dict[str, ast.List | ast.Tuple]] = {}
        for test_class in test_classes:
            methods = [
                node
                for node in test_class.body
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            ]
            fixtures.extend(node for node in methods if is_fixture(node, aliases))
            class_tests = [node for node in methods if id(node) in test_ids]
            if not class_tests:
                continue
            shadows = _SequenceChanges()
            for statement in test_class.body:
                shadows.visit(statement)
            visible = {
                name: value
                for name, value in constants.items()
                if name not in shadows.bound and name not in shadows.aliases
            }
            for method in class_tests:
                method_constants[id(method)] = visible
            collected_variants = has_multiple_param_rows(
                test_class.decorator_list
            ) or any(
                has_multiple_param_rows(node.decorator_list) for node in class_tests
            )
            reusable_preparation = has_wide_scoped_fixture(methods)
            if path.name == "test_validation.py":
                self.add(
                    "ERROR",
                    "CLS002",
                    path,
                    test_class.lineno,
                    "validation fields use parametrized functions, not TestClass grouping",
                )
            if (
                self.policy.prefer_test_classes
                and len(class_tests) == 1
                and not (collected_variants and reusable_preparation)
            ):
                self.add(
                    "WARNING",
                    "CLS001",
                    path,
                    test_class.lineno,
                    "TestClass contains one case; use a function unless the class "
                    "materially reuses expensive preparation",
                )

        if tests:
            self.audit_test_path(path)
            self.audit_standard_surface_path(path)
        forbidden_generic_categories = {
            "test_behavior.py",
            "test_happy_path.py",
            "test_success.py",
            "test_technical.py",
            "test_works.py",
        }
        if (
            path.name in forbidden_generic_categories
            and self.policy.layout == "standard"
        ):
            self.add(
                "ERROR" if self.policy.configured else "WARNING",
                "STR003",
                path,
                1,
                f"active standard layout forbids vague category {path.name!r}; "
                "name the public contract behavior instead",
            )
        if tests and path.name == "test_topology.py":
            self.add(
                "ERROR",
                "STR007",
                path,
                1,
                "broker topology is a private session-bootstrap invariant, not a "
                "collected test module; remove this surface and invoke the real "
                "production bootstrap from fixture-owned environment setup",
            )

        self.audit_migration_tests(path, tests, tree)
        self.audit_asyncio_loops(path, tree, tests, fixtures, aliases)

        self.audit_imports(path, tree)
        self.audit_calls(
            path,
            tree,
            aliases,
            standalone=not tests and not fixtures and path.name != "conftest.py",
        )
        self.audit_conftest(path, tree, fixtures)
        self.audit_fixture_module_ownership(path, tree, aliases)
        self.audit_assertion_helpers(
            path, tree, tests, fixtures, collection.assertion_exempt_ids
        )
        self.audit_public_client_fields(path, tree)
        self.audit_cross_component_private_access(path, tree)
        self.audit_matcher_bounds(path, tree)
        self.audit_temporal_matchers(path, tree, aliases)
        self.audit_production_settings_oracles(
            path,
            functions,
            fixtures,
            tests,
            aliases,
        )

        for fixture in fixtures:
            self.fixtures.append((fixture.name, path, fixture.lineno))
            self.fixture_dependency_uses.append((path, function_args(fixture)))
            mutation = capability_fixture_repository_mutation(fixture)
            if mutation:
                repository, method, line = mutation
                self.add(
                    "ERROR",
                    "FIX005",
                    path,
                    line,
                    f"public capability fixture {fixture.name!r} mutates repository "
                    f"state through {repository}.{method}(); move baseline creation "
                    "to a private typed context or arrange a special transition "
                    "visibly in the test",
                )
            alias = is_simple_alias_fixture(fixture)
            if alias:
                self.add(
                    "ERROR",
                    "FIX003",
                    path,
                    fixture.lineno,
                    f"fixture merely aliases {alias!r}; expose its owner or a "
                    "purposeful typed projection",
                )
            if fixture_returns_generated_value(fixture):
                self.add(
                    "ERROR",
                    "GEN003",
                    path,
                    fixture.lineno,
                    "generated UUID/time/payload/domain values are arrange-time calls, "
                    "not fixtures",
                )

        for test in tests:
            arguments = function_args(test.node)
            self.test_fixture_uses.append((path, arguments))
            for argument in sorted(arguments):
                if argument.startswith("_"):
                    self.add(
                        "ERROR",
                        "FIX001",
                        path,
                        test.node.lineno,
                        f"test directly requests private fixture {argument!r}",
                    )
                if argument in {"monkeypatch", "mocker", "mock"}:
                    self.add(
                        "MANUAL",
                        "MOCK001",
                        path,
                        test.node.lineno,
                        f"verify fixture {argument!r} does not patch application source",
                    )
            self.audit_test_decorators(
                path,
                test.node,
                (*test.inherited_decorators, *test.node.decorator_list),
                aliases,
                method_constants.get(id(test.node), constants),
            )
            self.audit_test_semantics(
                path,
                test.node,
                (*test.inherited_decorators, *test.node.decorator_list),
                aliases,
            )

    def audit_test_path(self, path: Path) -> None:
        relative = path.relative_to(self.tests_dir)
        directories = relative.parts[:-1]
        for directory in directories:
            if directory in {"test_infrastructure", "test_application"}:
                self.add(
                    "ERROR",
                    "STR004",
                    path,
                    1,
                    f"forbidden generic test group {directory!r}",
                )
        if self.policy.layout != "standard" or directories == ("test_health",):
            return
        if not 2 <= len(directories) <= 3:
            self.add(
                "ERROR" if self.policy.configured else "WARNING",
                "STR005",
                path,
                1,
                "active standard layout requires public surface + optional "
                "area + terminal component",
            )
        for directory in directories:
            if not directory.startswith("test_"):
                self.add(
                    "ERROR" if self.policy.configured else "WARNING",
                    "STR006",
                    path,
                    1,
                    f"active standard layout requires test_ directory {directory!r}",
                )

    def audit_standard_surface_path(self, path: Path) -> None:
        if self.policy.layout != "standard":
            return
        directories = path.relative_to(self.tests_dir).parts[:-1]
        if not directories:
            return  # The missing hierarchy is already covered by STR005.
        surface = directories[0]
        severity = "ERROR" if self.policy.configured else "WARNING"
        canonical = (
            surface
            in {
                "test_cli",
                "test_jobs",
                "test_schedulers",
                "test_consumers",
                "test_workers",
                "test_health",
            }
            or re.fullmatch(r"test_(?:api|jsonrpc)(?:_[a-z0-9]+)*", surface) is not None
        )
        if not canonical and surface not in {"test_infrastructure", "test_application"}:
            self.add(
                severity,
                "STR008",
                path,
                1,
                f"noncanonical standard-layout surface group {surface!r}; "
                "use test_api or test_jsonrpc with an optional _snake_qualifier, "
                "or exact test_cli, test_jobs, test_schedulers, test_consumers, test_workers, "
                "or test_health "
                "according to source evidence",
            )
        if surface == "test_health" and len(directories) > 1:
            self.add(
                severity,
                "STR009",
                path,
                1,
                "standard-layout health test files belong directly inside "
                "tests/test_health without component/category directories",
            )

    def audit_migration_tests(
        self,
        path: Path,
        tests: Sequence[TestNode],
        tree: ast.Module,
    ) -> None:
        call_names = resolved_call_names(tree)
        for test in tests:
            for node in ast.walk(test.node):
                if not isinstance(node, ast.Call):
                    continue
                name = call_names.get(id(node), "")
                if name in {"alembic.command.upgrade", "alembic.command.downgrade"} or (
                    ".environment.migrations." in name
                    and name.rsplit(".", 1)[-1]
                    in {
                        "apply_migrations",
                        "downgrade_database",
                        "downgrade_database_to",
                        "run_migrations",
                        "upgrade_database",
                        "upgrade_database_to",
                    }
                ):
                    self.add(
                        "ERROR",
                        "MIG001",
                        path,
                        node.lineno,
                        "remove this standalone schema-migration test; keep only "
                        "the ordinary upgrade/reversal lifecycle in fixture-owned "
                        "setup, without moving data-preservation or before/after "
                        "assertions into fixtures. Runtime compatibility, when "
                        "promised, is a separate public-boundary contract",
                    )
                    break

    def audit_test_semantics(
        self,
        path: Path,
        test: ast.FunctionDef | ast.AsyncFunctionDef,
        _decorators: Sequence[ast.expr],
        aliases: dict[str, str],
    ) -> None:
        scoped_aliases = function_aliases(test, aliases)
        for node in ast.walk(test):
            if not isinstance(node, (ast.With, ast.AsyncWith)):
                continue
            connects = [
                item.context_expr
                for item in node.items
                if isinstance(item.context_expr, ast.Call)
                and (dotted_name(item.context_expr.func) or "").rsplit(".", 1)[-1]
                in {"connect", "websocket_connect"}
            ]
            if connects and len(node.body) == 1 and isinstance(node.body[0], ast.Pass):
                self.add(
                    "ERROR",
                    "WS001",
                    path,
                    node.lineno,
                    "empty WebSocket connection context hides the observable lifecycle "
                    "outcome; expose and assert a natural accepted/denied/close value "
                    "through the test-owned adapter",
                )

        call_counts: dict[str, list[ast.Call]] = {}
        tested_arguments = {
            name for name in function_args(test) if is_capability_argument(name)
        }
        for node in ast.walk(test):
            if not isinstance(node, ast.Call):
                continue
            name = dotted_name(node.func) or ""
            owner = name.split(".", 1)[0]
            if direct_capability_call(node, tested_arguments):
                call_counts.setdefault(owner, []).append(node)
        if self.policy.configured and not self.policy.test_concurrency:
            concurrent_invocations: list[ast.Call] = []
            scheduled_invocations: list[ast.Call] = []
            for node in ast.walk(test):
                if not isinstance(node, ast.Call):
                    continue
                name = resolved_dotted_name(node.func, scoped_aliases) or ""
                nested_invocations = [
                    candidate
                    for candidate in ast.walk(node)
                    if isinstance(candidate, ast.Call)
                    and candidate is not node
                    and direct_capability_call(candidate, tested_arguments)
                ]
                if (
                    name in {"asyncio.gather", "anyio.gather"}
                    and len(nested_invocations) > 1
                ):
                    concurrent_invocations.extend(nested_invocations)
                elif nested_invocations and (
                    name in {"asyncio.create_task", "asyncio.ensure_future"}
                    or name.rsplit(".", 1)[-1] == "create_task"
                ):
                    scheduled_invocations.extend(nested_invocations)
                elif name.rsplit(".", 1)[-1] == "start_soon" and node.args:
                    target = dotted_name(node.args[0]) or ""
                    target_owner, separator, target_leaf = target.partition(".")
                    if (
                        separator
                        and target_owner in tested_arguments
                        and is_stimulus_method(target_leaf)
                    ):
                        scheduled_invocations.append(node)
            violation = concurrent_invocations or (
                scheduled_invocations if len(scheduled_invocations) > 1 else []
            )
            if violation:
                self.add(
                    "ERROR",
                    "CONC001",
                    path,
                    violation[0].lineno,
                    "concurrent application invocations contradict active "
                    "test_concurrency = false",
                )
        for owner, calls in call_counts.items():
            if len(calls) > 1:
                self.add(
                    "MANUAL",
                    "CALL002",
                    path,
                    calls[1].lineno,
                    f"{owner!r} is invoked {len(calls)} times; separate prerequisites and "
                    "observations from tested calls; justify repetition by contract",
                )

        assigned_json_names = {
            target.id
            for node in ast.walk(test)
            if isinstance(node, (ast.Assign, ast.AnnAssign))
            for target in (
                node.targets if isinstance(node, ast.Assign) else [node.target]
            )
            if isinstance(target, ast.Name)
            and node.value is not None
            and is_json_call(node.value)
        }
        partial_json = any(
            isinstance(node, ast.Subscript)
            and (
                is_json_call(node.value)
                or isinstance(node.value, ast.Name)
                and node.value.id in assigned_json_names
            )
            for node in ast.walk(test)
        )
        full_json_equality = False
        for node in ast.walk(test):
            if not isinstance(node, ast.Compare) or not any(
                isinstance(operator, (ast.Eq, ast.NotEq)) for operator in node.ops
            ):
                continue
            operands = [node.left, *node.comparators]
            if any(
                is_json_call(operand)
                or isinstance(operand, ast.Name)
                and operand.id in assigned_json_names
                for operand in operands
            ):
                full_json_equality = True
                break
        if test.name == "test_contract" and partial_json and not full_json_equality:
            self.add(
                "MANUAL",
                "CON002",
                path,
                test.lineno,
                "primary contract indexes the response body but never exact-compares "
                "the complete public value",
            )

        split_keys: dict[str, set[str | int]] = {}
        for node in ast.walk(test):
            if not isinstance(node, ast.Assert):
                continue
            observed = (
                node.test.left if isinstance(node.test, ast.Compare) else node.test
            )
            if not isinstance(observed, ast.Subscript) or not isinstance(
                observed.slice, ast.Constant
            ):
                continue
            key = observed.slice.value
            if not isinstance(key, (str, int)):
                continue
            owner = observed.value
            if isinstance(owner, ast.Call) and not is_json_call(owner):
                continue
            root = ast.unparse(owner)
            split_keys.setdefault(root, set()).add(key)
        for root, keys in split_keys.items():
            if len(keys) >= 2:
                self.add(
                    "WARNING",
                    "AST002",
                    path,
                    test.lineno,
                    f"compound observation {root!r} has separate assertions for "
                    f"{len(keys)} keys; prefer one exact/matcher equality",
                )

    def audit_asyncio_defaults(self) -> None:
        if not self.uses_asyncio:
            return
        for option in (
            "asyncio_default_test_loop_scope",
            "asyncio_default_fixture_loop_scope",
        ):
            value = self.pytest_options.get(option)
            if isinstance(value, str) and value in {
                "function",
                "class",
                "module",
                "package",
            }:
                self.add(
                    "ERROR",
                    "LOOP003",
                    nearest_pyproject(self.root),
                    1,
                    f"{option}={value!r} selects a non-session asyncio loop; "
                    "use session loop scope (fixture caching scope is independent)",
                )

    def audit_asyncio_loops(
        self,
        path: Path,
        tree: ast.Module,
        tests: Sequence[TestNode],
        fixtures: Sequence[ast.FunctionDef | ast.AsyncFunctionDef],
        aliases: dict[str, str],
    ) -> None:
        auto = self.pytest_options.get("asyncio_mode") == "auto"

        def name(decorator: ast.expr) -> str | None:
            target = decorator.func if isinstance(decorator, ast.Call) else decorator
            return resolved_dotted_name(target, aliases)

        def check(decorator: ast.expr, *, marker: bool) -> None:
            if not isinstance(decorator, ast.Call):
                return
            keywords = {keyword.arg: keyword.value for keyword in decorator.keywords}
            scope = keywords.get("loop_scope")
            if scope is None and marker:
                scope = keywords.get("scope")  # Legacy asyncio marker spelling only.
            if (
                isinstance(scope, ast.Constant)
                and isinstance(scope.value, str)
                and scope.value in {"function", "class", "module", "package"}
            ):
                self.add(
                    "ERROR",
                    "LOOP003",
                    path,
                    decorator.lineno,
                    f"explicit asyncio loop scope {scope.value!r} is not session; "
                    "use loop_scope='session' without changing fixture caching scope",
                )

        module_marks = pytest_marks(tree.body)
        for test in tests:
            if not isinstance(test.node, ast.AsyncFunctionDef):
                continue
            decorators = (
                *module_marks,
                *test.inherited_decorators,
                *test.node.decorator_list,
            )
            asyncio_marks = [
                item for item in decorators if name(item) == "pytest.mark.asyncio"
            ]
            anyio = any(name(item) == "pytest.mark.anyio" for item in decorators)
            if asyncio_marks:
                self.uses_asyncio = True
                # The closest marker level overrides an outer class/module.
                # Multiple marks at one level need pytest's runtime ordering.
                for level in (
                    test.node.decorator_list,
                    test.inherited_decorators,
                    module_marks,
                ):
                    closest = [
                        item for item in level if name(item) == "pytest.mark.asyncio"
                    ]
                    if closest:
                        if len(closest) == 1:
                            check(closest[0], marker=True)
                        break
            elif auto and not anyio and "anyio_backend" not in function_args(test.node):
                self.uses_asyncio = True

        for fixture in fixtures:
            if not isinstance(fixture, ast.AsyncFunctionDef):
                continue
            for decorator in fixture.decorator_list:
                resolved = name(decorator)
                if resolved == "pytest_asyncio.fixture" or (
                    auto
                    and resolved == "pytest.fixture"
                    and "anyio_backend" not in function_args(fixture)
                ):
                    self.uses_asyncio = True
                    check(decorator, marker=False)

    def audit_public_client_fields(self, path: Path, tree: ast.Module) -> None:
        aliases = import_aliases(tree)

        def raw_annotation(annotation: ast.expr | None) -> bool:
            if isinstance(annotation, ast.Constant) and isinstance(
                annotation.value, str
            ):
                try:
                    annotation = ast.parse(annotation.value, mode="eval").body
                except SyntaxError:
                    return False
            return (
                annotation is not None
                and resolved_dotted_name(annotation, aliases) == "httpx.AsyncClient"
            )

        def raw_constructor(
            value: ast.expr | None, local_aliases: dict[str, str]
        ) -> bool:
            return (
                isinstance(value, ast.Call)
                and resolved_dotted_name(value.func, local_aliases)
                == "httpx.AsyncClient"
            )

        raw_names = {
            "channel",
            "collector",
            "deliveries",
            "delivery_source",
            "exchange",
            "publisher",
            "queue",
            "raw_exchange",
            "rejected",
            "routing_key",
            "runtime",
            "worker",
        }
        for class_node in (
            node for node in tree.body if isinstance(node, ast.ClassDef)
        ):
            if class_node.name.startswith(("_", "Test")):
                continue
            named_client = path.name == "client.py" and any(
                token in class_node.name.lower()
                for token in ("client", "runner", "harness")
            )
            fields: dict[str, tuple[int, bool]] = {}
            for statement in class_node.body:
                field_name: str | None = None
                raw = False
                if isinstance(statement, ast.AnnAssign) and isinstance(
                    statement.target, ast.Name
                ):
                    field_name = statement.target.id
                    raw = raw_annotation(statement.annotation)
                elif (
                    isinstance(statement, ast.Assign)
                    and len(statement.targets) == 1
                    and isinstance(statement.targets[0], ast.Name)
                ):
                    field_name = statement.targets[0].id
                if field_name is not None:
                    raw = raw or raw_constructor(statement.value, aliases)
                    fields[field_name] = (statement.lineno, raw)
                if (
                    isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and statement.name == "__init__"
                ):
                    local_aliases = function_aliases(statement, aliases)
                    raw_arguments = {
                        argument.arg
                        for argument in function_arguments(statement)
                        if raw_annotation(argument.annotation)
                    }
                    for assignment in ast.walk(statement):
                        if not isinstance(assignment, (ast.Assign, ast.AnnAssign)):
                            continue
                        targets = (
                            assignment.targets
                            if isinstance(assignment, ast.Assign)
                            else [assignment.target]
                        )
                        for target in targets:
                            if not (
                                isinstance(target, ast.Attribute)
                                and isinstance(target.value, ast.Name)
                                and target.value.id == "self"
                            ):
                                continue
                            raw = (
                                (
                                    isinstance(assignment, ast.AnnAssign)
                                    and raw_annotation(assignment.annotation)
                                )
                                or raw_constructor(assignment.value, local_aliases)
                                or (
                                    isinstance(assignment.value, ast.Name)
                                    and assignment.value.id in raw_arguments
                                )
                            )
                            fields[target.attr] = (assignment.lineno, raw)
            for field_name, (line, raw) in fields.items():
                if not field_name.startswith("_") and (
                    raw or named_client and field_name in raw_names
                ):
                    self.add(
                        "WARNING",
                        "BOUND001",
                        path,
                        line,
                        f"public client field {field_name!r} exposes raw "
                        "runtime/transport mechanics; keep it private behind a domain "
                        "operation",
                    )

    def audit_cross_component_private_access(
        self,
        path: Path,
        tree: ast.Module,
    ) -> None:
        public_support_classes = (
            node
            for node in tree.body
            if isinstance(node, ast.ClassDef)
            and not node.name.startswith(("_", "Test"))
        )
        for class_node in public_support_classes:
            for method in class_node.body:
                if not isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                if method.name.startswith("__") and method.name.endswith("__"):
                    continue
                for node in ast.walk(method):
                    if not isinstance(node, ast.Call) or not isinstance(
                        node.func, ast.Attribute
                    ):
                        continue
                    if not node.func.attr.startswith("_") or node.func.attr.startswith(
                        "__"
                    ):
                        continue
                    owner = node.func.value
                    if isinstance(owner, ast.Name) and owner.id in {
                        "self",
                        "cls",
                        class_node.name,
                    }:
                        continue
                    self.add(
                        "ERROR",
                        "ENC001",
                        path,
                        node.lineno,
                        "public support component calls a collaborator's private "
                        "member; expose a truthful narrow public capability on the "
                        "owner or move the cohesive operation to an aggregate owner",
                    )

    def audit_matcher_bounds(self, path: Path, tree: ast.Module) -> None:
        relative_parts = path.relative_to(self.tests_dir).parts
        if "cmp" not in relative_parts:
            return
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.BinOp)
                and isinstance(node.op, ast.Pow)
                and isinstance(node.left, ast.Constant)
                and isinstance(node.left.value, int)
                and isinstance(node.right, ast.Constant)
                and isinstance(node.right.value, int)
            ):
                self.add(
                    "MANUAL",
                    "CMP001",
                    path,
                    node.lineno,
                    "numeric power used in matcher bounds; verify it is not a finite "
                    "sentinel for an unbounded constraint",
                )
                return

    def audit_temporal_matchers(
        self,
        path: Path,
        tree: ast.Module,
        aliases: dict[str, str],
    ) -> None:
        lower_bounds = {"after", "gt", "gte", "min", "minimum", "start"}
        upper_bounds = {"before", "end", "lt", "lte", "max", "maximum"}
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            name = resolved_dotted_name(node.func, aliases) or ""
            leaf = name.rsplit(".", 1)[-1].lower()
            if leaf not in {"anydatetime", "anyinstant", "anytimestamp"}:
                continue
            keywords = {keyword.arg for keyword in node.keywords if keyword.arg}
            if keywords & lower_bounds and keywords & upper_bounds:
                continue
            self.add(
                "ERROR",
                "TIME002",
                path,
                node.lineno,
                "expected-side timestamp matcher needs explicit lower and upper "
                "invocation bounds; a type-only timestamp does not protect when the "
                "application produced it",
            )

    def audit_production_settings_oracles(
        self,
        path: Path,
        functions: Sequence[ast.FunctionDef | ast.AsyncFunctionDef],
        fixtures: Sequence[ast.FunctionDef | ast.AsyncFunctionDef],
        tests: Sequence[TestNode],
        aliases: dict[str, str],
    ) -> None:
        test_ids = {id(test.node) for test in tests}
        fixture_ids = {id(fixture) for fixture in fixtures}
        all_functions = list(functions)
        known_ids = {id(function) for function in all_functions}
        for function in (*fixtures, *(test.node for test in tests)):
            if id(function) not in known_ids:
                all_functions.append(function)
                known_ids.add(id(function))
        for function in all_functions:
            settings_names = production_settings_arguments(
                function,
                aliases,
                self.tests_dir.name,
            )
            if not settings_names:
                continue
            tainted = tainted_names(function, settings_names)
            if id(function) in test_ids:
                leaking_assert = next(
                    (
                        candidate
                        for candidate in ast.walk(function)
                        if isinstance(candidate, ast.Assert)
                        and uses_any_name(candidate.test, tainted)
                    ),
                    None,
                )
                if leaking_assert is not None:
                    self.add(
                        "ERROR",
                        "ORC001",
                        path,
                        leaking_assert.lineno,
                        "expected assertion is derived from production Settings/config; "
                        "bind the configured input and independent expected truth in "
                        "test-owned parametrization/context",
                    )
                continue
            if id(function) in fixture_ids or function.name.startswith("_"):
                continue
            oracle_module = path.name in {
                "events.py",
                "frames.py",
                "responses.py",
                "urls.py",
            }
            oracle_callable = function.name.startswith("expected_") or (
                oracle_module
                and function.name.endswith(
                    ("_body", "_event", "_frame", "_headers", "_response")
                )
            )
            if not (oracle_module or oracle_callable):
                continue
            leaking_return = next(
                (
                    candidate
                    for candidate in ast.walk(function)
                    if isinstance(candidate, (ast.Return, ast.Yield))
                    and candidate.value is not None
                    and uses_any_name(candidate.value, tainted)
                ),
                None,
            )
            if leaking_return is not None:
                self.add(
                    "ERROR",
                    "ORC001",
                    path,
                    leaking_return.lineno,
                    "expected builder is derived from production Settings/config; "
                    "construct its oracle from independent test-owned values",
                )

    def audit_source_savepoints(self) -> None:
        for path in sorted(self.root.rglob("*.py")):
            if path.is_relative_to(self.tests_dir) or any(
                part in {".git", ".venv", "build", "dist"} for part in path.parts
            ):
                continue
            try:
                source = path.read_text(encoding="utf-8")
                tree = ast.parse(source, filename=str(path))
            except (OSError, UnicodeError, SyntaxError):
                continue
            self.record_noqa(path, source)
            for node in ast.walk(tree):
                if isinstance(node, ast.Dict):
                    for index, key in enumerate(node.keys):
                        value = node.values[index]
                        if (
                            isinstance(key, ast.Constant)
                            and key.value == "join_transaction_mode"
                            and isinstance(value, ast.Constant)
                            and value.value == "create_savepoint"
                        ):
                            self.add(
                                "MANUAL",
                                "DB002",
                                path,
                                node.lineno,
                                "create_savepoint appears in production binding; "
                                "verify it is selected only by an explicit test "
                                "opt-in, never the general session path",
                            )
                if not isinstance(node, ast.Call):
                    continue
                for keyword in node.keywords:
                    if (
                        keyword.arg == "join_transaction_mode"
                        and isinstance(keyword.value, ast.Constant)
                        and keyword.value.value == "create_savepoint"
                    ):
                        self.add(
                            "MANUAL",
                            "DB002",
                            path,
                            node.lineno,
                            "create_savepoint appears in production binding; verify it "
                            "is selected only by an explicit test opt-in, never the "
                            "general session path",
                        )

    def audit_imports(self, path: Path, tree: ast.Module) -> None:
        backend_modules = {
            "faker": "faker",
            "polyfactory": "polyfactory",
            "factory-boy": "factory_boy",
        }
        selected_backend_module = backend_modules.get(
            self.policy.generators_backend,
            self.policy.generators_backend.replace("-", "_"),
        )
        monitored_backend_modules = set(backend_modules.values()) | {
            selected_backend_module
        }
        relative_parts = path.relative_to(self.tests_dir).parts
        source_owner = source_test_owner(path, self.tests_dir)
        generator_facade = path.name in {"fake.py", "generators.py"} or any(
            part in {"data_generation", "factories", "fake", "generators"}
            for part in relative_parts[:-1]
        )
        for node in ast.walk(tree):
            modules: list[str] = []
            line = getattr(node, "lineno", 1)
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                modules = imported_modules(node, source_owner)
            if isinstance(node, ast.ImportFrom):
                imported = {alias.name for alias in node.names}
                if (node.module or "").startswith("sqlalchemy") and imported & {
                    "Session",
                    "AsyncSession",
                    "sessionmaker",
                    "async_sessionmaker",
                }:
                    self.add(
                        "ERROR",
                        "DB001",
                        path,
                        node.lineno,
                        "SQLAlchemy session APIs are forbidden in test support",
                    )
            dependency_modules = list(modules)
            if isinstance(node, ast.ImportFrom) and node.module is not None and modules:
                dependency_modules.extend(
                    f"{modules[0]}.{alias.name}"
                    for alias in node.names
                    if alias.name != "*"
                )
            dependency_violations = [
                module
                for module in sorted(
                    set(dependency_modules),
                    key=lambda item: (item.count("."), item),
                )
                if imports_narrow_test_group(
                    source_owner,
                    module,
                    self.tests_dir.name,
                )
            ]
            if dependency_violations:
                module = dependency_violations[0]
                self.add(
                    "ERROR",
                    "DEP001",
                    path,
                    line,
                    f"broader or sibling test support imports narrower group "
                    f"{module!r}; move composition to the narrowest owning "
                    "group or promote only the shared mechanism",
                )
            for module in modules:
                root_module = module.split(".", 1)[0]
                if path.name == "conftest.py" and root_module in {
                    "aio_pika",
                    "aioboto3",
                    "asyncpg",
                    "boto3",
                    "redis",
                }:
                    self.add(
                        "WARNING",
                        "CONF004",
                        path,
                        line,
                        f"conftest imports raw SDK {root_module!r}; delegate "
                        "topology/runtime/cleanup mechanics to an ordinary module",
                    )
                if (
                    root_module
                    in {"aioresponses", "requests_mock", "responses", "respx"}
                    and self.policy.configured
                    and self.policy.external_services == "testcontainers"
                ):
                    self.add(
                        "ERROR",
                        "ENV005",
                        path,
                        line,
                        f"{root_module} contradicts active external_services "
                        "'testcontainers'; select 'mixed' when different external "
                        "integrations intentionally use different backends",
                    )
                if module == "freezegun" or module.startswith("freezegun."):
                    self.add(
                        "ERROR", "TIME001", path, line, "time freezing is forbidden"
                    )
                if module in {"mock", "unittest.mock", "pytest_mock"}:
                    self.add(
                        "WARNING",
                        "MOCK002",
                        path,
                        line,
                        "generic mock tooling requires manual application-source "
                        "boundary review; prefer a typed performance double/Service",
                    )
                if root_module in monitored_backend_modules:
                    if (
                        self.policy.configured
                        and root_module != selected_backend_module
                    ):
                        self.add(
                            "ERROR",
                            "GEN001",
                            path,
                            line,
                            f"{root_module} contradicts active generators_backend "
                            f"{self.policy.generators_backend!r}",
                        )
                    elif not generator_facade:
                        self.add(
                            "ERROR"
                            if self.policy.configured
                            and self.policy.layout == "standard"
                            else "MANUAL",
                            "GEN002",
                            path,
                            line,
                            "generated-data backend import must stay behind the "
                            "project generator facade",
                        )
                if module == "testcontainers" or module.startswith("testcontainers."):
                    internal_tokens = {
                        "clickhouse",
                        "cockroachdb",
                        "elasticsearch",
                        "kafka",
                        "localstack",
                        "mongodb",
                        "mssql",
                        "mysql",
                        "neo4j",
                        "oracle",
                        "postgres",
                        "rabbitmq",
                        "redis",
                    }
                    parts = set(module.split("."))
                    internal_role = bool(parts & internal_tokens)
                    if not internal_role:
                        self.add(
                            "MANUAL",
                            "ENV001",
                            path,
                            line,
                            "classify generic Testcontainers usage as internal "
                            "infrastructure or an external mock server and confirm "
                            "the matching project policy",
                        )
                        continue
                    if self.policy.infrastructure == "testcontainers":
                        continue
                    severity = "ERROR" if self.policy.configured else "WARNING"
                    message = (
                        "internal Testcontainers usage contradicts active "
                        "infrastructure policy"
                        if self.policy.configured
                        else "confirm Testcontainers as the internal infrastructure provider"
                    )
                    self.add(severity, "ENV001", path, line, message)

    def audit_calls(
        self,
        path: Path,
        tree: ast.Module,
        aliases: dict[str, str],
        *,
        standalone: bool,
    ) -> None:
        call_names = resolved_call_names(tree)
        entrypoint_calls = standalone_calls(tree) if standalone else set()
        messaging = "messaging" in path.relative_to(self.tests_dir).parts
        forbidden_calls = {
            "time.sleep": ("WAIT001", "sleep is forbidden"),
            "asyncio.sleep": ("WAIT001", "sleep is forbidden"),
            "anyio.sleep": ("WAIT001", "sleep is forbidden"),
            "trio.sleep": ("WAIT001", "sleep is forbidden"),
            "asyncio.run": ("LOOP001", "manual event-loop driving is forbidden"),
            "asyncio.Runner": ("LOOP001", "manual event-loop creation is forbidden"),
            "asyncio.new_event_loop": ("LOOP001", "multiple event loops are forbidden"),
            "asyncio.set_event_loop": (
                "LOOP001",
                "manual event-loop setup is forbidden",
            ),
        }
        forbidden_leaf_calls = {
            "run_until_complete": (
                "LOOP002",
                "manual event-loop driving is forbidden",
            ),
            "freeze_time": ("TIME001", "time freezing is forbidden"),
        }
        forbidden_session_calls = {
            "sqlalchemy.ext.asyncio.AsyncSession",
            "sqlalchemy.ext.asyncio.async_sessionmaker",
            "sqlalchemy.orm.Session",
            "sqlalchemy.orm.sessionmaker",
        }
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            name = call_names.get(id(node), "")
            leaf = name.rsplit(".", 1)[-1]
            violation = forbidden_calls.get(name) or forbidden_leaf_calls.get(leaf)
            if violation:
                code, message = violation
                if (
                    code not in {"LOOP001", "LOOP002"}
                    or id(node) not in entrypoint_calls
                ):
                    self.add("ERROR", code, path, node.lineno, message)
            if name in forbidden_session_calls:
                self.add(
                    "ERROR",
                    "DB001",
                    path,
                    node.lineno,
                    "SQLAlchemy session APIs are forbidden in test support",
                )
            if leaf == "wait_for" and messaging:
                self.add(
                    "ERROR",
                    "WAIT002",
                    path,
                    node.lineno,
                    "messaging must use deterministic completion and no-wait collection",
                )
            if leaf == "get" and messaging:
                fail = next(
                    (
                        keyword.value
                        for keyword in node.keywords
                        if keyword.arg == "fail"
                    ),
                    None,
                )
                timeout = next(
                    (
                        keyword.value
                        for keyword in node.keywords
                        if keyword.arg == "timeout"
                    ),
                    None,
                )
                no_wait = isinstance(timeout, ast.Constant) and timeout.value == 0
                if (
                    isinstance(fail, ast.Constant)
                    and fail.value is False
                    and not no_wait
                ):
                    self.add(
                        "ERROR",
                        "WAIT003",
                        path,
                        node.lineno,
                        "messaging get(fail=False) still inherits a positive library "
                        "timeout; pass timeout=0 for a real no-wait drain",
                    )
            if name in {
                "patch",
                "mock.patch",
                "unittest.mock.patch",
            } or name.startswith(("monkeypatch.", "mocker.patch")):
                self.add(
                    "MANUAL",
                    "MOCK003",
                    path,
                    node.lineno,
                    "verify this mutation does not replace application source/internal calls",
                )
            if name in {
                "subprocess.run",
                "subprocess.call",
                "subprocess.Popen",
                "subprocess.check_call",
                "subprocess.check_output",
                "subprocess.getoutput",
                "subprocess.getstatusoutput",
            }:
                command = subprocess_command(node)
                shell = uses_shell(node) or leaf in {"getoutput", "getstatusoutput"}
                lifecycle = (
                    self.policy.compose_lifecycle == "enabled"
                    and path.is_relative_to(self.tests_dir / "environment")
                    and len(node.args) <= 1
                    and not shell
                    and command[:2] == ("docker", "compose")
                    and len(command) > 2
                    and command[2]
                    in {"up", "down", "start", "stop", "rm", "logs", "ps", "port"}
                )
                if not lifecycle:
                    self.add(
                        "WARNING" if shell or command and command[0] else "MANUAL",
                        "ENV002",
                        path,
                        node.lineno,
                        "verify the executable is the tested public CLI; otherwise "
                        "subprocess requires a documented no-library/API opt-in",
                    )
                literals = [
                    value.value.lower()
                    for value in ast.walk(node)
                    if isinstance(value, ast.Constant) and isinstance(value.value, str)
                ]
                joined = " ".join(literals)
                if (
                    "docker compose" in joined
                    and self.policy.compose_lifecycle == "disabled"
                ):
                    self.add(
                        "ERROR" if self.policy.configured else "WARNING",
                        "ENV003",
                        path,
                        node.lineno,
                        (
                            "Docker Compose contradicts active compose_lifecycle policy"
                            if self.policy.configured
                            else "confirm the Docker Compose lifecycle during onboarding"
                        ),
                    )
                if "alembic" in joined:
                    self.add(
                        "ERROR",
                        "ENV004",
                        path,
                        node.lineno,
                        "run Alembic through its in-process Python API",
                    )
            if leaf == "model_copy" and (
                path.name in {"settings.py", "conftest.py"}
                or "fixtures" in path.relative_to(self.tests_dir).parts
            ):
                deep = next(
                    (
                        keyword.value
                        for keyword in node.keywords
                        if keyword.arg == "deep"
                    ),
                    None,
                )
                if not (isinstance(deep, ast.Constant) and deep.value is True):
                    self.add(
                        "WARNING",
                        "CFG002",
                        path,
                        node.lineno,
                        "settings model_copy is shallow; verify recursive immutability "
                        "or use an explicit deep case copy",
                    )

    def audit_conftest(
        self,
        path: Path,
        tree: ast.Module,
        fixtures: Sequence[ast.FunctionDef | ast.AsyncFunctionDef],
    ) -> None:
        if path.name != "conftest.py":
            return
        if path.parent == self.tests_dir:
            for fixture in fixtures:
                self.add(
                    "ERROR",
                    "FIX002",
                    path,
                    fixture.lineno,
                    "root conftest.py may register plugins/hooks but not define fixtures",
                )
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                self.add(
                    "ERROR",
                    "CONF001",
                    path,
                    node.lineno,
                    "ordinary support classes do not belong in conftest.py",
                )
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if not is_fixture(node) and not node.name.startswith("pytest_"):
                    self.add(
                        "ERROR",
                        "CONF002",
                        path,
                        node.lineno,
                        "ordinary helper functions do not belong in conftest.py",
                    )
            elif isinstance(node, (ast.Assign, ast.AnnAssign)):
                names: set[str] = set()
                targets = (
                    node.targets if isinstance(node, ast.Assign) else [node.target]
                )
                for target in targets:
                    if isinstance(target, ast.Name):
                        names.add(target.id)
                if names and names != {"pytest_plugins"}:
                    self.add(
                        "ERROR",
                        "CONF003",
                        path,
                        node.lineno,
                        "ordinary constants/state do not belong in conftest.py",
                    )

    def record_fixture_plugins(self, tree: ast.Module) -> None:
        for node in tree.body:
            if not isinstance(node, (ast.Assign, ast.AnnAssign)):
                continue
            if "pytest_plugins" not in assigned_names(node):
                continue
            value = node.value
            if isinstance(value, ast.Constant) and isinstance(value.value, str):
                self.fixture_plugins.update(value.value.split(","))
            elif isinstance(value, (ast.List, ast.Tuple)):
                self.fixture_plugins.update(
                    item.value
                    for item in value.elts
                    if isinstance(item, ast.Constant) and isinstance(item.value, str)
                )

    def audit_fixture_module_ownership(
        self,
        path: Path,
        tree: ast.Module,
        aliases: dict[str, str],
    ) -> None:
        relative = path.relative_to(self.tests_dir)
        if relative.parts[0] != "fixtures" or path.name == "conftest.py":
            return

        # Leave mixed modules and explicit registration to semantic review.
        # Inspect conditional module declarations, not deferred function bodies.
        pending: list[ast.AST] = list(tree.body)
        while pending:
            node = pending.pop()
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if node.name.startswith("pytest_") or is_fixture(node, aliases):
                    return
                continue
            if isinstance(node, (ast.ClassDef, ast.Lambda)):
                continue
            if (
                isinstance(node, ast.Name)
                and isinstance(node.ctx, ast.Store)
                and node.id == "pytest_plugins"
            ):
                return
            if isinstance(node, ast.Call) and resolved_dotted_name(
                node.func, aliases
            ) in {"pytest.fixture", "pytest.yield_fixture", "pytest_asyncio.fixture"}:
                return
            pending.extend(ast.iter_child_nodes(node))

        definitions = [
            node
            for node in tree.body
            if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
        ]
        for node in definitions:
            decorators = {
                resolved_dotted_name(
                    decorator.func if isinstance(decorator, ast.Call) else decorator,
                    aliases,
                )
                for decorator in node.decorator_list
            }
            if decorators and not (
                isinstance(node, ast.ClassDef)
                and decorators == {"dataclasses.dataclass"}
            ):
                return  # An unknown decorator may register fixtures.

        for node in definitions:
            if not node.name.startswith("_"):
                self.fixture_free_support.append((path, node.name, node.lineno))

    def report_fixture_free_support(self) -> None:
        for path, name, line in self.fixture_free_support:
            parts = path.relative_to(self.tests_dir).with_suffix("").parts
            module_parts = parts[:-1] if parts[-1] == "__init__" else parts
            module = ".".join(module_parts)
            if {module, f"{self.tests_dir.name}.{module}"} & self.fixture_plugins:
                # Registered plugins may expose fixtures imported from elsewhere.
                continue
            self.add(
                "ERROR",
                "FIX006",
                path,
                line,
                f"ordinary support {name!r} belongs to its owning test-support "
                "module, not a fixture-free module under tests/fixtures/",
            )

    def audit_assertion_helpers(
        self,
        path: Path,
        tree: ast.Module,
        tests: Sequence[TestNode],
        fixtures: Sequence[ast.FunctionDef | ast.AsyncFunctionDef],
        assertion_exempt_ids: frozenset[int] = frozenset(),
    ) -> None:
        allowed_ids = {id(test.node) for test in tests} | {
            id(node) for node in fixtures
        }
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            if (
                id(node) in allowed_ids
                or id(node) in assertion_exempt_ids
                or node.name == "__eq__"
            ):
                continue
            if any(isinstance(candidate, ast.Assert) for candidate in ast.walk(node)):
                self.add(
                    "ERROR",
                    "AST001",
                    path,
                    node.lineno,
                    "assertion helper is forbidden; keep assert in the test and "
                    "extract a builder/matcher",
                )

    def audit_test_decorators(
        self,
        path: Path,
        test: ast.FunctionDef | ast.AsyncFunctionDef,
        decorators: Sequence[ast.expr],
        aliases: dict[str, str],
        constants: dict[str, ast.List | ast.Tuple],
    ) -> None:
        parametrized_names: set[str] = set()
        validation_expected_status = False
        validation_no_error_sentinel = False
        for decorator in decorators:
            if not isinstance(decorator, ast.Call):
                continue
            name = dotted_name(decorator.func) or ""
            if name.rsplit(".", 1)[-1] == "usefixtures":
                for argument in decorator.args:
                    if isinstance(argument, ast.Constant) and isinstance(
                        argument.value, str
                    ):
                        self.test_fixture_uses.append((path, {argument.value}))
            if name.rsplit(".", 1)[-1] != "parametrize" or len(decorator.args) < 2:
                continue
            parameter_names = self.parametrize_names(decorator.args[0])
            parametrized_names.update(parameter_names)
            rows = static_sequence(decorator.args[1], constants)
            if path.name == "test_validation.py":
                validation_expected_status = validation_expected_status or any(
                    parameter_name.lower().startswith("expected")
                    and "status" in parameter_name.lower()
                    for parameter_name in parameter_names
                )
                error_indexes = {
                    index
                    for index, parameter_name in enumerate(parameter_names)
                    if "error" in parameter_name.lower()
                }
                if error_indexes and isinstance(rows, (ast.List, ast.Tuple)):
                    validation_no_error_sentinel = validation_no_error_sentinel or any(
                        index < len(values) and self.is_none_sentinel(values[index])
                        for row in rows.elts
                        for values in (self.parametrize_row_values(row),)
                        for index in error_indexes
                    )
            if isinstance(rows, (ast.List, ast.Tuple)):
                ids_node = next(
                    (
                        keyword.value
                        for keyword in decorator.keywords
                        if keyword.arg == "ids"
                    ),
                    decorator.args[3] if len(decorator.args) > 3 else None,
                )
                if ids_node is None:
                    for row in rows.elts:
                        self.audit_param_row(path, row)
                elif (resolved_ids := static_sequence(ids_node, constants)) is not None:
                    valid_ids = all(
                        isinstance(value, ast.Constant)
                        and isinstance(value.value, str)
                        and bool(value.value.strip())
                        for value in resolved_ids.elts
                    )
                    if not valid_ids or len(resolved_ids.elts) != len(rows.elts):
                        self.add(
                            "ERROR",
                            "PAR005",
                            path,
                            ids_node.lineno,
                            "ids must provide one non-empty literal name per row",
                        )
                else:
                    self.add(
                        "MANUAL",
                        "PAR006",
                        path,
                        getattr(ids_node, "lineno", decorator.lineno),
                        "dynamic ids require manual readability/completeness review",
                    )
            else:
                self.add(
                    "MANUAL",
                    "PAR001",
                    path,
                    decorator.lineno,
                    "dynamic parametrization rows require manual ID/value review",
                )
            fresh = FreshValueVisitor(aliases)
            fresh.visit(rows or decorator.args[1])
            for call in fresh.calls:
                self.add(
                    "ERROR",
                    "PAR002",
                    path,
                    call.lineno,
                    "fresh value is created during collection; use an arrange-time factory",
                )

        scenario_names = {
            name
            for name in parametrized_names
            if "scenario" in name.lower()
            or name.lower().endswith("case")
            or "_case_" in name.lower()
        }
        if path.name == "test_validation.py" and (
            validation_expected_status or validation_no_error_sentinel
        ):
            self.add(
                "ERROR",
                "VAL001",
                path,
                test.lineno,
                "validation acceptance and rejection use separate homogeneous "
                "parametrizations; assert the fixed status directly and do not use "
                "a nullable/no-error parameter sentinel",
            )
        if not scenario_names:
            return
        for node in ast.walk(test):
            candidate: ast.AST | None = None
            if isinstance(node, ast.Match):
                candidate = node.subject
            elif isinstance(node, ast.If):
                candidate = node.test
            if candidate is None:
                continue
            visitor = NameUseVisitor(scenario_names)
            visitor.visit(candidate)
            if visitor.found:
                self.add(
                    "WARNING",
                    "PAR003",
                    path,
                    getattr(node, "lineno", 1),
                    "scenario label appears to drive control flow; parametrize values/factories",
                )

    @staticmethod
    def parametrize_names(node: ast.AST) -> tuple[str, ...]:
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return tuple(part.strip() for part in node.value.split(",") if part.strip())
        if isinstance(node, (ast.List, ast.Tuple)):
            return tuple(
                element.value
                for element in node.elts
                if isinstance(element, ast.Constant) and isinstance(element.value, str)
            )
        return ()

    @staticmethod
    def parametrize_row_values(row: ast.AST) -> tuple[ast.AST, ...]:
        if isinstance(row, ast.Call) and dotted_name(row.func) == "pytest.param":
            return tuple(row.args)
        if isinstance(row, (ast.List, ast.Tuple)):
            return tuple(row.elts)
        return (row,)

    @staticmethod
    def is_none_sentinel(node: ast.AST) -> bool:
        if isinstance(node, ast.Constant):
            return node.value is None
        return (
            isinstance(node, ast.Lambda)
            and isinstance(node.body, ast.Constant)
            and node.body.value is None
        )

    def audit_param_row(self, path: Path, row: ast.AST) -> None:
        if not isinstance(row, ast.Call) or dotted_name(row.func) != "pytest.param":
            self.add(
                "ERROR",
                "PAR004",
                path,
                getattr(row, "lineno", 1),
                "every variation needs pytest.param(..., id=...) or a complete "
                "parametrize ids list",
            )
            return
        ids = [keyword.value for keyword in row.keywords if keyword.arg == "id"]
        if (
            len(ids) != 1
            or not isinstance(ids[0], ast.Constant)
            or not isinstance(ids[0].value, str)
            or not ids[0].value.strip()
        ):
            self.add(
                "ERROR",
                "PAR005",
                path,
                row.lineno,
                "pytest.param row requires one non-empty literal id",
            )

    def audit_fixture_visibility(self) -> None:
        for name, path, line in sorted(
            self.fixtures,
            key=lambda item: (str(item[1]), item[2], item[0]),
        ):
            if name.startswith("_"):
                continue
            used_by_test = any(
                name in names and self.fixture_visible_from(path, use_path)
                for use_path, names in self.test_fixture_uses
            )
            if used_by_test:
                continue
            used_by_fixture = any(
                name in names and self.fixture_visible_from(path, use_path)
                for use_path, names in self.fixture_dependency_uses
            )
            if used_by_fixture:
                message = "fixture is used only by fixtures; prefix it with _"
            else:
                message = (
                    "public fixture is not requested by a test; verify or privatize it"
                )
            self.add("ERROR", "FIX004", path, line, message)

    def fixture_visible_from(self, definition: Path, consumer: Path) -> bool:
        if definition.name == "conftest.py":
            try:
                consumer.relative_to(definition.parent)
            except ValueError:
                return False
            return True
        relative = definition.relative_to(self.tests_dir)
        if relative.parts and relative.parts[0] == "fixtures":
            return True
        return definition == consumer
