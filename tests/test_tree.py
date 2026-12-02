from hypothesis import given, strategies as st

from jumpback.core.session import Session
from jumpback.core.tree import FoundFile, build_tree, group_files


@given(st.lists(st.tuples(st.sampled_from("abc"), st.integers(0, 5), st.integers(0, 3)), max_size=40))
def test_one_entry_per_real_file(found):
    # (config, link alias, real file): many aliases and configs may point at one real file
    files = [FoundFile(f"/cfg/{c}", f"/cfg/{c}/alias{a}/{r}.jsonl", f"/real/{r}.jsonl") for c, a, r in found]
    grouped = group_files(files)
    assert len(grouped) == len({f.real for f in files})
    for g in grouped:
        assert set(g.configs) == {f.config for f in files if f.real == g.real}


def S(key, project, ended, account="A"):
    return Session(key, key, f"/f/{key}", project, key, None, ended, None, (account,) if account else (), (), 1, 0, 0, None)


def test_tree_hierarchy_compression_and_order():
    tree = build_tree([
        S("s1", "/home/u/work/api", "2026-01-02", "A"),
        S("s2", "/home/u/work/web", "2026-01-03", "B"),
        S("s3", "/home/u/work/web", "2026-01-01", "A"),
        S("s4", "/opt/tool", "2026-01-04", None),
        S("s5", None, "2026-01-05"),
    ], home="/home/u")
    assert [f.label for f in tree] == ["", "/opt/tool", "~/work"]   # newest first; unknown project kept
    work = tree[2]
    assert [c.label for c in work.children] == ["web", "api"]
    assert work.children[0].sessions == ("s2", "s3")
    assert dict(work.accounts) == {"A": 2, "B": 1}
    assert tree[1].accounts == (("", 1),)


def test_home_itself_is_tilde():
    tree = build_tree([S("s1", "/home/u", "1"), S("s2", "/home/u/p", "2")], home="/home/u")
    assert tree[0].label == "~" and tree[0].children[0].label == "p"
