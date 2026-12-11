import pandas as pd
import pytest

from services.audit_response import REFUSAL
from services.checklist_agent import MAX_ROWS, has_evidence, run_checklist, run_requirement

EVIDENCE_RESULTS = {"results": [{
    "text": "Scope 1 emissions were 12 kt.",
    "score": 0.8,
    "metadata": {"page": "4", "source": "report.pdf"},
}]}

GOOD_JSON = (
    '{"sufficient": true, "conclusion": "已披露", '
    '"evidence": "Scope 1 emissions were 12 kt.", '
    '"citations": [{"page": 4, "source": "report.pdf"}]}'
)


async def never_search(query):
    raise AssertionError("search should not run")


async def never_write(query, results):
    raise AssertionError("write should not run")


def test_has_evidence_requires_non_empty_text():
    assert has_evidence([{"text": "  "}]) is False
    assert has_evidence([{"text": "Scope 1"}]) is True


async def test_run_requirement_refuses_without_calling_writer():
    async def search_tool(query):
        assert query == "Describe Scope 1 emissions"
        return {"results": []}

    finding = await run_requirement("E1", "Describe Scope 1 emissions", search_tool, never_write)
    assert finding["steps"] == 2
    assert finding["sufficient"] is False
    assert finding["conclusion"] == REFUSAL
    assert finding["query"] == "Describe Scope 1 emissions"


async def test_run_requirement_writes_when_evidence_exists():
    async def search_tool(query):
        return EVIDENCE_RESULTS

    async def write_tool(query, results):
        return GOOD_JSON

    finding = await run_requirement("E1", "Describe Scope 1 emissions", search_tool, write_tool)
    assert finding["steps"] == 3
    assert finding["sufficient"] is True
    assert finding["citations"] == [{"page": 4, "source": "report.pdf"}]


async def test_run_requirement_retries_once_when_output_has_no_json():
    outputs = ["抱歉，我先解释一下", GOOD_JSON]

    async def search_tool(query):
        return EVIDENCE_RESULTS

    async def write_tool(query, results):
        return outputs.pop(0)

    finding = await run_requirement("E1", "Describe Scope 1 emissions", search_tool, write_tool)
    assert outputs == []
    assert finding["steps"] == 4
    assert finding["sufficient"] is True


async def test_run_requirement_does_not_retry_explicit_refusal():
    calls = []

    async def search_tool(query):
        return EVIDENCE_RESULTS

    async def write_tool(query, results):
        calls.append(query)
        return '{"sufficient": false}'

    finding = await run_requirement("E1", "Describe Scope 1 emissions", search_tool, write_tool)
    assert len(calls) == 1
    assert finding["steps"] == 3
    assert finding["conclusion"] == REFUSAL


async def test_run_checklist_rejects_too_many_rows_before_search():
    df = pd.DataFrame([
        {"ID": f"E{i}", "Disclosure Requirement": f"Requirement {i}"}
        for i in range(MAX_ROWS + 1)
    ])
    with pytest.raises(ValueError, match="20"):
        await run_checklist(df, never_search, never_write)


async def test_run_checklist_rejects_blank_requirement_before_search():
    df = pd.DataFrame([
        {"ID": "E1", "Disclosure Requirement": "Describe Scope 1 emissions"},
        {"ID": "E2", "Disclosure Requirement": "  "},
    ])
    with pytest.raises(ValueError, match="E2"):
        await run_checklist(df, never_search, never_write)


async def test_run_checklist_rejects_missing_column():
    df = pd.DataFrame([{"ID": "E1"}])
    with pytest.raises(ValueError, match="Disclosure Requirement"):
        await run_checklist(df, never_search, never_write)
