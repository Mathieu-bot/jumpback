"""C7: a well-formed JSON line of an unexpected shape never breaks reading (it would empty the whole app)."""
import json

from hypothesis import given, settings, strategies as st

from jumpback.core.details import build_details
from jumpback.core.records import USED_TYPES, parse_line
from jumpback.core.session import build_session
from jumpback.core.thread import build_thread

values = st.recursive(
    st.none() | st.booleans() | st.integers() | st.text(max_size=5) | st.sampled_from(["u1", "t1", "text", "tool_use", "tool_result", "image"]),
    lambda inner: st.lists(inner, max_size=3) | st.dictionaries(
        st.sampled_from(["type", "text", "id", "tool_use_id", "content", "input", "name", "source", "is_error", "thinking",
                         "model", "usage", "data", "media_type"]), inner, max_size=4),
    max_leaves=12)
records = st.fixed_dictionaries({"type": st.sampled_from(sorted(USED_TYPES))}, optional={
    k: values for k in ("uuid", "parentUuid", "logicalParentUuid", "sessionId", "message", "subtype", "cwd", "timestamp",
                        "gitBranch", "toolUseResult", "content", "title", "aiTitle", "agentName", "prUrl", "prNumber",
                        "accountUuid", "costUSD", "version", "isSidechain", "isCompactSummary", "compactMetadata")})


@settings(max_examples=300, deadline=None)
@given(st.lists(records, min_size=1, max_size=6))
def test_odd_shapes_never_raise(objs):
    lines = [parse_line(json.dumps(o).encode()) for o in objs]
    build_session("/p/s.jsonl", lines, "s")
    build_thread(lines)
    build_details(lines)
