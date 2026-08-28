
"""HandaaS 建筑报建全流程监控 MCP 服务。"""

import json
import os
import sys
from hashlib import md5
from typing import Any, Literal
from urllib.parse import quote

import requests
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations


load_dotenv()

mcp = FastMCP(
    "建筑：建筑报建全流程监控",
    instructions=(
        "企业简称先通过企业关键词搜索确认全称或稳定ID，再查询该企业的建筑工程项目；"
        "也可直接检索建筑项目，并使用返回的 sikuId 查询详情、合同、施工图审查、"
        "施工许可和竣工信息；招投标信息按项目名称检索。"
    ),
    dependencies=["python-dotenv", "requests"],
)

GATEWAY_BASE_URL = "https://console.handaas.com/api/v1/integrator/call_api"
DEFAULT_TIMEOUT_SECONDS = 30.0

PRODUCT_IDS = {
    "enterprise_search": "675cea1f0e009a9ea37edaa1",
    "enterprise_projects": "66aba795520b164ce252e5e7",
    "project_search": "6707813f7427e966078e39ab",
    "project_detail": "66aba795520b164ce252e5f3",
    "project_bidding": "66bf124bf134a4c21b4fc34c",
    "project_contract": "66aba795520b164ce252e60d",
    "project_permit": "66e101f2963ba1ee6fbfc79d",
    "project_completion": "66aba795520b164ce252e623",
}

READ_ONLY_TOOL = ToolAnnotations(
    readOnlyHint=True,
    destructiveHint=False,
    idempotentHint=True,
    openWorldHint=True,
)


def _request_timeout() -> float:
    raw = os.environ.get("HANDAAS_REQUEST_TIMEOUT", "")
    try:
        value = float(raw) if raw else DEFAULT_TIMEOUT_SECONDS
    except ValueError:
        return DEFAULT_TIMEOUT_SECONDS
    return value if value > 0 else DEFAULT_TIMEOUT_SECONDS


def _credential(name: str) -> str | None:
    value = os.environ.get(name, "").strip()
    if not value or value.startswith("your_"):
        return None
    return value


def _compact_params(params: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in params.items() if value is not None}


def _build_signature(call_params: dict[str, str], secret_key: str) -> str:
    plain = "".join(str(call_params[key]) for key in sorted(call_params))
    return md5(f"{plain}{secret_key}".encode("utf-8")).hexdigest()


def call_api(product_id: str, params: dict[str, Any]) -> Any:
    """调用 HandaaS Integrator Gateway并返回业务 data。"""
    integrator_id = _credential("INTEGRATOR_ID")
    secret_id = _credential("SECRET_ID")
    secret_key = _credential("SECRET_KEY")
    if not integrator_id:
        return {"error": "INTEGRATOR_ID 未配置"}
    if not secret_id:
        return {"error": "SECRET_ID 未配置"}
    if not secret_key:
        return {"error": "SECRET_KEY 未配置"}
    if not product_id:
        return {"error": "Product ID 不能为空"}

    call_params = {
        "product_id": product_id,
        "secret_id": secret_id,
        "params": json.dumps(
            _compact_params(params), ensure_ascii=False, separators=(",", ":")
        ),
    }
    call_params["signature"] = _build_signature(call_params, secret_key)
    url = f"{GATEWAY_BASE_URL}/{quote(integrator_id, safe='')}"
    try:
        response = requests.post(url, data=call_params, timeout=_request_timeout())
    except requests.RequestException:
        return {"error": "HandaaS 网关请求失败，请稍后重试"}
    if response.status_code != 200:
        return {
            "error": "HandaaS 网关返回非成功状态",
            "statusCode": response.status_code,
        }
    try:
        payload = response.json()
    except (ValueError, requests.exceptions.JSONDecodeError):
        return {"error": "HandaaS 网关返回了无法解析的响应"}
    if not isinstance(payload, dict):
        return {"error": "HandaaS 网关返回格式异常"}
    if "data" in payload:
        return payload["data"]
    error = payload.get("msgCN") or payload.get("message") or "HandaaS 网关未返回 data"
    if str(payload.get("code")) == "10001" or error == "查询数据为空":
        return {"total": 0, "resultList": []}
    result = {"error": error}
    if payload.get("code") is not None:
        result["code"] = payload["code"]
    return result


def _unwrap_backend_data(result: Any) -> Any:
    """兼容 Product API直接返回业务 data或保留内部 stat/data 外层。"""
    if not isinstance(result, dict) or "error" in result:
        return result
    if "stat" not in result:
        return result
    if result.get("stat") != 1:
        return {
            "error": result.get("msg") or "上游数据接口返回失败",
            "code": result.get("err"),
        }
    return result.get("data")


def _pagination_error(page_index: int, page_size: int, maximum: int = 10) -> dict[str, Any] | None:
    if page_index < 1:
        return {"error": "pageIndex 必须大于等于 1", "parameter": "pageIndex"}
    if page_size < 1 or page_size > maximum:
        return {"error": f"pageSize 必须在 1 到 {maximum} 之间", "parameter": "pageSize"}
    return None


def _normalize_paged(result: Any) -> Any:
    result = _unwrap_backend_data(result)
    if not isinstance(result, dict) or "error" in result:
        return result
    if isinstance(result.get("resultList"), list):
        records = result["resultList"]
        total = result.get("total", len(records))
        return {"total": total, "resultList": records}
    if isinstance(result.get("dataList"), list):
        records = result["dataList"]
        total = result.get("dataTotal", result.get("dataCount", len(records)))
        return {"total": total, "resultList": records}
    return result


def _normalize_single(result: Any) -> Any:
    result = _unwrap_backend_data(result)
    if not isinstance(result, dict) or "error" in result:
        return result
    if set(result) == {"total", "resultList"} and isinstance(result.get("resultList"), list):
        return result
    if not result:
        return {"total": 0, "resultList": []}
    return {"total": 1, "resultList": [result]}


def _number_range_error(
    minimum: int | float | None,
    maximum: int | float | None,
    minimum_name: str,
    maximum_name: str,
) -> dict[str, Any] | None:
    if minimum is not None and maximum is not None and minimum > maximum:
        return {
            "error": f"{minimum_name} 不能大于 {maximum_name}",
            "parameter": minimum_name,
        }
    return None


def _date_range_error(
    start: str | None,
    end: str | None,
    start_name: str,
    end_name: str,
) -> dict[str, Any] | None:
    if start and end and start > end:
        return {
            "error": f"{start_name} 不能晚于 {end_name}",
            "parameter": start_name,
        }
    return None


KeywordType = Literal["name", "nameId", "regNumber", "socialCreditCode"]


@mcp.tool(
    title="关键词查询企业",
    description=(
        "按企业简称、企业名称、品牌、产品或其他关键词查询候选企业。"
        "用户只提供简称时先调用本工具，再将返回的企业全称、nameId 或统一社会信用代码"
        "传给 construction_enterprise_project_list。pageIndex 从 1 开始，pageSize 最大 10；"
        "返回 total 与 resultList。"
    ),
    annotations=READ_ONLY_TOOL,
)
def construction_enterprise_search(
    matchKeyword: str,
    pageIndex: int = 1,
    pageSize: int = 10,
) -> dict[str, Any]:
    """按企业简称或关键词分页查询候选企业。"""
    if error := _pagination_error(pageIndex, pageSize):
        return error
    return _normalize_paged(
        call_api(
            PRODUCT_IDS["enterprise_search"],
            {
                "matchKeyword": matchKeyword,
                "pageIndex": pageIndex,
                "pageSize": pageSize,
            },
        )
    )


@mcp.tool(
    title="建筑工程项目明细",
    description=(
        "按企业名称、企业ID、注册号或统一社会信用代码查询该企业涉及的建筑工程项目。"
        "matchKeyword 必填，keywordType 支持 name、nameId、regNumber、socialCreditCode；"
        "返回项目ID、名称、类型、地区和总投资，pageSize 最大 10。项目 _id 可继续作为 sikuId"
        "查询项目详情、合同、许可和竣工信息。"
    ),
    annotations=READ_ONLY_TOOL,
)
def construction_enterprise_project_list(
    matchKeyword: str,
    keywordType: KeywordType = "name",
    pageIndex: int = 1,
    pageSize: int = 10,
) -> dict[str, Any]:
    """按企业稳定标识分页查询该企业涉及的建筑工程项目。"""
    if error := _pagination_error(pageIndex, pageSize):
        return error
    return _normalize_paged(
        call_api(
            PRODUCT_IDS["enterprise_projects"],
            {
                "matchKeyword": matchKeyword,
                "keywordType": keywordType,
                "pageIndex": pageIndex,
                "pageSize": pageSize,
            },
        )
    )

@mcp.tool(
    title="建筑报建项目检索",
    description=(
        "用于发现建筑报建项目并取得后续查询所需的 sikuId。可按项目名称包含词/排除词、"
        "中标单位、地区、投资、用途、建设性质、项目类型、面积和长度筛选。"
        "pageIndex 从 1 开始，pageSize 最大 10；返回 total 与 resultList。"
    ),
    annotations=READ_ONLY_TOOL,
)
def construction_project_search(
    projectNameInclude: str | None = None,
    projectNameExclude: str | None = None,
    biddingWinner: str | None = None,
    totalInvestment: str | None = None,
    region: str | None = None,
    hasCompletionAcceptance: str | None = None,
    use: str | None = None,
    constructionNature: str | None = None,
    dataGrade: str | None = None,
    projectType: str | None = None,
    minTotalArea: float | None = None,
    maxTotalArea: float | None = None,
    minTotalLength: float | None = None,
    maxTotalLength: float | None = None,
    pageIndex: int = 1,
    pageSize: int = 10,
) -> dict[str, Any]:
    """按项目名称、企业、地区、投资和工程属性分页检索建筑项目。"""
    if error := _pagination_error(pageIndex, pageSize): return error
    if error := _number_range_error(minTotalArea, maxTotalArea, "minTotalArea", "maxTotalArea"): return error
    if error := _number_range_error(minTotalLength, maxTotalLength, "minTotalLength", "maxTotalLength"): return error
    return _normalize_paged(call_api(PRODUCT_IDS["project_search"], locals()))


@mcp.tool(
    title="建筑项目综合详情",
    description=(
        "查询单个建筑项目的基本信息、建设单位和参建主体。sikuId 必须取自 "
        "construction_project_search 的结果；详情也统一返回 total 与 resultList。"
    ),
    annotations=READ_ONLY_TOOL,
)
def construction_project_detail(sikuId: str) -> dict[str, Any]:
    """按四库项目 ID返回项目基本信息和参建主体。"""
    return _normalize_single(call_api(PRODUCT_IDS["project_detail"], {"matchKeyword": sikuId}))


@mcp.tool(
    title="建筑项目招投标信息查询",
    description=(
        "按完整或具有辨识度的建筑项目名称全文检索招标、采购和中标信息。"
        "projectName 建议使用项目检索返回的名称，支持分页，返回 total 与 resultList。"
    ),
    annotations=READ_ONLY_TOOL,
)
def construction_project_bidding_list(projectName: str, pageIndex: int = 1, pageSize: int = 10) -> dict[str, Any]:
    """按建筑项目名称检索相关招投标公告、中标和采购主体。"""
    if error := _pagination_error(pageIndex, pageSize): return error
    return _normalize_paged(call_api(PRODUCT_IDS["project_bidding"], {"matchKeyword": projectName, "searchMode": "全文匹配", "pageIndex": pageIndex, "pageSize": pageSize}))


@mcp.tool(
    title="建筑项目合同信息查询",
    description=(
        "按 sikuId 查询建筑项目合同、合同金额、发包单位和承包单位。"
        "sikuId 来自项目检索结果，支持分页，返回 total 与 resultList。"
    ),
    annotations=READ_ONLY_TOOL,
)
def construction_project_contract_list(sikuId: str, pageIndex: int = 1, pageSize: int = 10) -> dict[str, Any]:
    """按四库项目 ID分页返回合同、金额、发包和承包单位。"""
    if error := _pagination_error(pageIndex, pageSize): return error
    return _normalize_paged(call_api(PRODUCT_IDS["project_contract"], {"matchKeyword": sikuId, "pageIndex": pageIndex, "pageSize": pageSize}))


@mcp.tool(
    title="建筑项目施工图审查查询",
    description=(
        "按 sikuId 从施工许可记录中提取施工图审查合格书编号、工程名称、施工许可证号和发证时间。"
        "只返回存在 censorNum 的记录，支持分页，返回 total 与 resultList。"
    ),
    annotations=READ_ONLY_TOOL,
)
def construction_project_drawing_review_list(sikuId: str, pageIndex: int = 1, pageSize: int = 10) -> dict[str, Any]:
    """从施工许可明细中提取施工图审查合格书编号和关联工程信息。"""
    if error := _pagination_error(pageIndex, pageSize): return error
    raw = _unwrap_backend_data(call_api(PRODUCT_IDS["project_permit"], {"matchKeyword": sikuId}))
    if not isinstance(raw, dict) or "error" in raw: return raw
    records = raw.get("constructionList") if isinstance(raw.get("constructionList"), list) else []
    projected = [
        {key: item.get(key) for key in ("projectName", "engineeringName", "censorNum", "constructionPermitNum", "releaseCertTime")}
        for item in records if isinstance(item, dict) and item.get("censorNum")
    ]
    start = (pageIndex - 1) * pageSize
    return {"total": len(projected), "resultList": projected[start:start + pageSize]}


@mcp.tool(
    title="建筑项目施工许可查询",
    description=(
        "按 sikuId 查询施工许可、关联工程、参建单位和人员信息。"
        "sikuId 来自项目检索结果，支持分页，返回 total 与 resultList。"
    ),
    annotations=READ_ONLY_TOOL,
)
def construction_project_permit_list(sikuId: str, pageIndex: int = 1, pageSize: int = 10) -> dict[str, Any]:
    """按四库项目 ID返回施工许可及关联单位人员。"""
    if error := _pagination_error(pageIndex, pageSize): return error
    raw = _unwrap_backend_data(call_api(PRODUCT_IDS["project_permit"], {"matchKeyword": sikuId}))
    if not isinstance(raw, dict) or "error" in raw: return raw
    records = raw.get("constructionList") if isinstance(raw.get("constructionList"), list) else []
    start = (pageIndex - 1) * pageSize
    return {"total": raw.get("constructionTotal", len(records)), "resultList": records[start:start + pageSize]}


@mcp.tool(
    title="建筑项目竣工信息查询",
    description=(
        "按 sikuId 查询并合并竣工备案和竣工验收记录。resultList 中的 recordType 为 "
        "completion_record 或 completion_acceptance，支持分页并返回 total。"
    ),
    annotations=READ_ONLY_TOOL,
)
def construction_project_completion_list(sikuId: str, pageIndex: int = 1, pageSize: int = 10) -> dict[str, Any]:
    """合并竣工备案和竣工验收记录，并以 recordType 区分。"""
    if error := _pagination_error(pageIndex, pageSize): return error
    raw = _unwrap_backend_data(call_api(PRODUCT_IDS["project_completion"], {"matchKeyword": sikuId}))
    if not isinstance(raw, dict) or "error" in raw: return raw
    records=[]
    for item in raw.get("completionRecordList", []) or []:
        if isinstance(item, dict): records.append({**item, "recordType": "completion_record"})
    for item in raw.get("completionAcceptanceList", []) or []:
        if isinstance(item, dict): records.append({**item, "recordType": "completion_acceptance"})
    start=(pageIndex-1)*pageSize
    total=raw.get("completionRecordCount", 0)+raw.get("completionAcceptanceCount", 0)
    return {"total": total, "resultList": records[start:start + pageSize]}


def main(argv: list[str] | None = None) -> int:
    arguments = sys.argv[1:] if argv is None else argv
    transport = arguments[0] if arguments else "stdio"
    if transport not in {"stdio", "sse", "streamable-http"}:
        print("启动方式必须是 stdio、sse 或 streamable-http", file=sys.stderr)
        return 2
    mcp.run(transport=transport)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
