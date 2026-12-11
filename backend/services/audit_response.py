import json

from services.eval_metrics import found_pages

REFUSAL = "证据不足，无法判断"


def _refusal() -> dict:
    return {
        "sufficient": False,
        "conclusion": REFUSAL,
        "evidence": "",
        "citations": [],
    }


def _squash(text: str) -> str:
    return " ".join(str(text).split())


def build_audit_prompt(query: str, search_results: list[dict]) -> str:
    blocks = []
    for index, result in enumerate(search_results, start=1):
        metadata = result.get("metadata") or {}
        blocks.append(
            f"[Source {index} | page={metadata.get('page', '')} | "
            f"source={metadata.get('source', '')}]\n{result.get('text', '')}"
        )
    context = "\n\n".join(blocks)
    return f"""你是ESG披露审计员。只依据给定片段判断这条披露要求是否有证据。
只输出一个 JSON 对象，不要输出其它文字。字段：
- sufficient: true 或 false
- conclusion: 一句话结论
- evidence: 从某一个片段中逐字复制的原句，不改写、不翻译；不够则为空字符串
- citations: 数组，元素为 {{"page": 证据所在片段的页码整数, "source": 文件名}}
证据不够、片段与要求无关、或无法指出页码时，sufficient 必须为 false，conclusion 必须为「{REFUSAL}」，evidence 为 ""，citations 为 []。

披露要求：{query}

片段：
{context}
"""


def extract_json_object(text: str) -> dict:
    if not isinstance(text, str):
        raise ValueError("model output is not text")
    decoder = json.JSONDecoder()
    for index, char in enumerate(text):
        if char != "{":
            continue
        try:
            payload, _ = decoder.raw_decode(text, index)
        except ValueError:
            continue
        if isinstance(payload, dict):
            return payload
    raise ValueError("no json object in model output")


def normalize_audit(payload: dict | None, results: list[dict]) -> dict:
    if not isinstance(payload, dict) or payload.get("sufficient") is not True:
        return _refusal()
    conclusion = str(payload.get("conclusion") or "").strip()
    evidence = str(payload.get("evidence") or "").strip()
    if not conclusion or not evidence:
        return _refusal()

    needle = _squash(evidence)
    evidence_pages = set(found_pages([
        result for result in results
        if needle in _squash(result.get("text", ""))
    ]))
    if not evidence_pages:
        return _refusal()

    citations = []
    for item in payload.get("citations") or []:
        if not isinstance(item, dict):
            continue
        page_text = str(item.get("page", "")).strip()
        if page_text.isdigit() and int(page_text) in evidence_pages:
            citations.append({
                "page": int(page_text),
                "source": str(item.get("source") or ""),
            })
    if not citations:
        return _refusal()
    return {
        "sufficient": True,
        "conclusion": conclusion,
        "evidence": evidence,
        "citations": citations,
    }
