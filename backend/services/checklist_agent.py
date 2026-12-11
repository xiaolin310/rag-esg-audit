import pandas as pd

from services.audit_response import REFUSAL, extract_json_object, normalize_audit
from services.eval_metrics import build_eval_query

MAX_STEPS = 4
MAX_ROWS = 20
REQUIRED_CHECKLIST_COLUMNS = ("ID", "Disclosure Requirement")


def has_evidence(results: list[dict]) -> bool:
    return any(str(item.get("text", "")).strip() for item in results)


def _parse(raw) -> dict | None:
    try:
        return extract_json_object(raw)
    except ValueError:
        return None


def _finding(requirement_id: str, query: str, audit: dict, steps: int, results: list) -> dict:
    return {
        "id": requirement_id,
        "requirement": query,
        "query": query,
        "sufficient": audit["sufficient"],
        "conclusion": audit["conclusion"],
        "evidence": audit["evidence"],
        "citations": audit["citations"],
        "steps": steps,
        "results": results,
    }


async def run_requirement(
    requirement_id: str,
    requirement: str,
    search_tool,
    write_tool,
    max_steps: int = MAX_STEPS,
) -> dict:
    query = build_eval_query(requirement)
    steps = 0

    def tick() -> None:
        nonlocal steps
        steps += 1
        if steps > max_steps:
            raise RuntimeError(f"step limit {max_steps} exceeded")

    tick()
    results = (await search_tool(query)).get("results", [])

    tick()
    if not has_evidence(results):
        refusal = {"sufficient": False, "conclusion": REFUSAL, "evidence": "", "citations": []}
        return _finding(requirement_id, query, refusal, steps, results)

    tick()
    payload = _parse(await write_tool(query, results))
    if payload is None:
        tick()
        payload = _parse(await write_tool(query, results))

    return _finding(requirement_id, query, normalize_audit(payload, results), steps, results)


def validate_checklist(df: pd.DataFrame) -> list[tuple[str, str]]:
    missing = [column for column in REQUIRED_CHECKLIST_COLUMNS if column not in df.columns]
    if missing:
        raise ValueError(f"missing columns: {', '.join(missing)}")
    if df.empty:
        raise ValueError("checklist is empty")
    if len(df) > MAX_ROWS:
        raise ValueError(f"checklist exceeds {MAX_ROWS} rows")
    rows = []
    for _, row in df.iterrows():
        requirement_id = str(row["ID"])
        try:
            query = build_eval_query(row["Disclosure Requirement"])
        except ValueError:
            raise ValueError(f"row {requirement_id}: Disclosure Requirement is empty") from None
        rows.append((requirement_id, query))
    return rows


async def run_checklist(df: pd.DataFrame, search_tool, write_tool) -> dict:
    rows = validate_checklist(df)
    findings = [
        await run_requirement(requirement_id, query, search_tool, write_tool)
        for requirement_id, query in rows
    ]
    return {"total": len(findings), "findings": findings}
