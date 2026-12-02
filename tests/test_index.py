import json
import unicodedata

from hypothesis import given, settings, strategies as st

from jumpback.core.tree import SessionFile
from jumpback.shell.files import file_stat, read_lines
from jumpback.shell.index import HIT_END, HIT_START, Index, search_terms


def write_session(path, texts, sid="0325b892-84dc-4ec6-8234-063252d40cb8"):
    lines = [json.dumps({"type": "user", "uuid": f"u{i}", "parentUuid": f"u{i-1}" if i else None, "sessionId": sid,
                         "cwd": "/p", "timestamp": f"2026-01-0{i+1}", "message": {"content": t}})
             for i, t in enumerate(texts)]
    path.write_text("\n".join(lines) + "\n")


def make(tmp_path):
    return Index(str(tmp_path / "cache" / "index.sqlite"))


def refresh(index, *paths):
    return index.refresh([SessionFile(str(p), ("/cfg",)) for p in paths], file_stat, read_lines)


def test_reindex_only_what_changed(tmp_path):
    a, b = tmp_path / "a.jsonl", tmp_path / "b.jsonl"
    write_session(a, ["Réparer la connexion"])
    write_session(b, ["deploy the api"], sid="11111111-1111-1111-1111-111111111111")
    index = make(tmp_path)
    assert refresh(index, a, b) == 2
    assert refresh(index, a, b) == 0
    write_session(a, ["Réparer la connexion", "et le cache aussi"])
    assert refresh(index, a, b) == 1
    assert [r[3] for r in index.search("cache")] == [1]
    assert refresh(index, b) == 0 and len(index.sessions()) == 1 and index.search("connexion") == []


def test_search_ignores_case_and_accents_and_marks_hits(tmp_path):
    a = tmp_path / "a.jsonl"
    write_session(a, ["Réparer la CONNEXION du serveur"])
    index = make(tmp_path)
    refresh(index, a)
    (key, uuid, snippet, hits), = index.search("reparer connex")
    assert uuid == "u0" and f"{HIT_START}Réparer{HIT_END}" in snippet


def fold(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s.casefold()) if not unicodedata.combining(c))


WORDS = ["login", "Café", "deploy", "api", "naïve", "test"]


@settings(max_examples=40, deadline=None)
@given(docs=st.lists(st.lists(st.sampled_from(WORDS), min_size=1, max_size=4), min_size=1, max_size=4),
       query=st.sampled_from(WORDS + ["log", "caf", "dep"]))
def test_oracle_word_prefix(tmp_path_factory, docs, query):
    """C8 oracle: a session matches iff one of its messages has a word starting with the query (folded)."""
    tmp = tmp_path_factory.mktemp("o")
    paths = []
    for i, words in enumerate(docs):
        p = tmp / f"{i}.jsonl"
        write_session(p, [" ".join(words)], sid=f"{i:08d}-0000-0000-0000-000000000000")
        paths.append(p)
    index = make(tmp)
    refresh(index, *paths)
    got = {r[0].split(":")[0] for r in index.search(query)}
    want = {f"{i:08d}-0000-0000-0000-000000000000" for i, words in enumerate(docs)
            if any(fold(w).startswith(fold(query)) for w in words)}
    assert got == want


@given(st.text(max_size=30))
def test_any_query_is_quoted(query):
    terms = search_terms(query)
    assert terms is None or terms.count('"') % 2 == 0


def test_hostile_queries_do_not_crash(tmp_path):
    a = tmp_path / "a.jsonl"
    write_session(a, ["hello"])
    index = make(tmp_path)
    refresh(index, a)
    for q in ['"', 'a OR b', 'NEAR(', '*', 'hello"); DROP TABLE files; --', "-x", "col:val", "^"]:
        index.search(q)


def test_corrupted_cache_is_rebuilt(tmp_path):
    path = tmp_path / "cache" / "index.sqlite"
    path.parent.mkdir()
    path.write_bytes(b"not a database at all" * 100)
    index = Index(str(path))
    a = tmp_path / "a.jsonl"
    write_session(a, ["back again"])
    refresh(index, a)
    assert index.search("again")


def test_a_file_that_breaks_parsing_skips_only_itself(tmp_path):
    good, bad = tmp_path / "good.jsonl", tmp_path / "bad.jsonl"
    write_session(good, ["deploy the api"])
    write_session(bad, ["anything"], sid="11111111-1111-1111-1111-111111111111")

    def read(path):
        if path == str(bad):
            raise RuntimeError("shape nobody expected")
        return read_lines(path)

    index = make(tmp_path)
    assert index.refresh([SessionFile(str(p), ("/cfg",)) for p in (good, bad)], file_stat, read) == 2
    assert len(index.sessions()) == 1 and index.search("deploy")
