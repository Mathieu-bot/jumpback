"""Structure rules from docs/architecture.md, checked instead of trusted."""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "jumpback"
EFFECT_MODULES = {"os", "subprocess", "socket", "sqlite3", "shutil", "signal", "pathlib", "io", "tempfile", "webview", "urllib", "http"}


def imported_roots(path: Path) -> set[str]:
    tree = ast.parse(path.read_text())
    roots = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            roots.add(node.module.split(".")[0])
            if node.module.startswith("jumpback.shell"):
                roots.add("jumpback.shell")
        elif isinstance(node, ast.ImportFrom) and node.level > 0 and node.module and node.module.startswith("shell"):
            roots.add("jumpback.shell")
        elif isinstance(node, ast.Call) and getattr(node.func, "id", None) == "open":
            roots.add("open()")
    return roots


def test_core_has_no_side_effects():
    for path in (ROOT / "core").glob("*.py"):
        bad = imported_roots(path) & (EFFECT_MODULES | {"open()", "jumpback.shell"})
        assert not bad, f"{path.name} imports effect modules: {bad}"
