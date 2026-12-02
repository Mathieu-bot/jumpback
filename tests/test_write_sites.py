"""R1, static half: only the modules that write in our own folders may contain a write."""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "jumpback"
# store: settings, userdata, exports · instance: the pid file · index: the search cache
ALLOWED = {"shell/store.py", "shell/instance.py", "shell/index.py"}
WRITE_CALLS = {"unlink", "remove", "replace", "rename", "renames", "rmdir", "removedirs", "rmtree", "utime", "truncate",
               "mkstemp", "mkdtemp", "fdopen", "move", "copy", "copy2", "copyfile", "copytree", "write_text",
               "write_bytes", "touch", "symlink", "link", "chmod", "chown", "mkdir", "makedirs", "connect"}
# Names that are also str, list or set methods count only when called on a module that writes.
AMBIGUOUS = {"replace", "remove", "rename", "copy", "move", "truncate", "link", "connect"}
MODULES = {"os", "shutil", "tempfile", "sqlite3"}


def writes(tree):
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")
        receiver = getattr(getattr(node.func, "value", None), "id", "")
        if name in AMBIGUOUS and receiver not in MODULES:
            continue
        if name in WRITE_CALLS or (isinstance(node.func, ast.Attribute) and name == "open"
                                   and getattr(node.func.value, "id", "") == "os"):
            yield name
        elif name == "open":
            mode = node.args[1] if len(node.args) > 1 else next((k.value for k in node.keywords if k.arg == "mode"), None)
            if mode is not None and not (isinstance(mode, ast.Constant) and not set(str(mode.value)) & set("wax+")):
                yield "open for writing"


def test_no_write_outside_the_modules_that_write_in_our_folders():
    found = {}
    for path in ROOT.rglob("*.py"):
        rel = path.relative_to(ROOT).as_posix()
        calls = sorted(set(writes(ast.parse(path.read_text()))))
        if calls and rel not in ALLOWED:
            found[rel] = calls
    assert found == {}


def test_the_check_sees_writes():
    assert list(writes(ast.parse("open(p, 'w')\nos.open(p, 0)\nopen(p, mode='a')\nopen(p, m)"))) == \
        ["open for writing", "open", "open for writing", "open for writing"]
    assert list(writes(ast.parse("os.replace(a, b)\nshutil.move(a, b)\nsqlite3.connect(p)"))) == ["replace", "move", "connect"]
    assert list(writes(ast.parse("open(p, 'rb')\nopen(p)\nwith open(p, mode='r'): pass\ns.replace('a', 'b')\nx.remove(1)"))) == []
