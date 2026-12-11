import pytest

from services.audit_response import (
    REFUSAL,
    build_audit_prompt,
    extract_json_object,
    normalize_audit,
)


RESULTS = [
    {
        "text": "Scope 1 emissions\nwere 12 kt.",
        "score": 0.8,
        "metadata": {"page": "4", "source": "report.pdf"},
    },
    {
        "text": "The board meets quarterly.",
        "score": 0.7,
        "metadata": {"page": "7", "source": "report.pdf"},
    },
]


def test_prompt_includes_page_and_requirement():
    prompt = build_audit_prompt("Describe Scope 1 emissions", RESULTS)
    assert "Describe Scope 1 emissions" in prompt
    assert "page=4" in prompt
    assert "Scope 1 emissions" in prompt
    assert REFUSAL in prompt


def test_extract_json_object_from_wrapped_text():
    payload = extract_json_object('说明\n{"sufficient": true, "conclusion": "有"}\n尾注')
    assert payload["sufficient"] is True


def test_extract_json_object_handles_fence_and_braces_inside_strings():
    payload = extract_json_object('```json\n{"sufficient": true, "evidence": "见 {表 3}"}\n```')
    assert payload["evidence"] == "见 {表 3}"


def test_extract_json_object_rejects_plain_text():
    with pytest.raises(ValueError):
        extract_json_object("没有 JSON")


def test_normalize_refusal_when_parse_failed():
    assert normalize_audit(None, RESULTS) == {
        "sufficient": False,
        "conclusion": REFUSAL,
        "evidence": "",
        "citations": [],
    }


def test_normalize_keeps_citation_on_evidence_page():
    audit = normalize_audit(
        {
            "sufficient": True,
            "conclusion": "报告披露了范围一排放",
            "evidence": "Scope 1 emissions were 12 kt.",
            "citations": [
                {"page": 4, "source": "report.pdf"},
                {"page": 7, "source": "report.pdf"},
            ],
        },
        RESULTS,
    )
    assert audit["sufficient"] is True
    assert audit["citations"] == [{"page": 4, "source": "report.pdf"}]


def test_normalize_refuses_when_cited_page_was_not_retrieved():
    audit = normalize_audit(
        {
            "sufficient": True,
            "conclusion": "有证据",
            "evidence": "Scope 1 emissions were 12 kt.",
            "citations": [{"page": 9, "source": "report.pdf"}],
        },
        RESULTS,
    )
    assert audit["sufficient"] is False
    assert audit["conclusion"] == REFUSAL
    assert audit["citations"] == []


def test_normalize_refuses_fabricated_evidence():
    audit = normalize_audit(
        {
            "sufficient": True,
            "conclusion": "有证据",
            "evidence": "Scope 1 emissions fell by 40%.",
            "citations": [{"page": 4, "source": "report.pdf"}],
        },
        RESULTS,
    )
    assert audit["sufficient"] is False
    assert audit["evidence"] == ""
