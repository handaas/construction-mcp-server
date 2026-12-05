"""HandaaS 建筑报建全流程监控 MCP 服务。"""

import json
import math
import os
import re
import sys
from datetime import date
from hashlib import md5
from pathlib import Path
from typing import Any, Literal, cast
from urllib.parse import quote

import requests
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
import threading
import time
from requests.adapters import HTTPAdapter


load_dotenv(Path(__file__).resolve().parents[1] / ".env")


def _server_port() -> int:
    """读取可选的 HTTP 监听端口，默认 8000。"""
    raw = os.environ.get("FASTMCP_PORT", "8000").strip()
    if not raw:
        return 8000
    try:
        port = int(raw)
    except ValueError:
        raise ValueError("FASTMCP_PORT 必须为 1 到 65535 之间的整数") from None
    if not 1 <= port <= 65535:
        raise ValueError("FASTMCP_PORT 必须为 1 到 65535 之间的整数")
    return port


mcp = FastMCP(
    "建筑报建全流程监控",
    instructions=(
        "覆盖企业建筑资信核查（企业关键词搜索、工程项目、建筑资质查询与证书、双随机抽查、注册人员概况/明细/详情）、"
        "四库建筑项目多维检索（项目基础、标讯、合同登记、施工许可、竣工验收）以及基于 sikuId 的项目报建全流程穿透"
        "（综合详情、合同信息、施工图审查、专业技术人员、违反强制性标准、施工许可明细与竣工信息）。"
        "企业简称应先经关键词搜索确认全称或稳定ID；项目详情与各阶段明细必须使用检索返回的项目 _id 作为 sikuId。"
    ),
    dependencies=["python-dotenv", "requests"],
    host="127.0.0.1",
    port=_server_port(),
)

GATEWAY_BASE_URL = "https://console.handaas.com/api/v1/integrator/call_api"
DEFAULT_TIMEOUT_SECONDS = 30.0

PRODUCT_IDS = {
    "enterprise_search": "675cea1f0e009a9ea37edaa1",
    "enterprise_projects": "66aba795520b164ce252e5e7",
    "enterprise_engineering_projects": "66d5b7e0537c3f61d646c352",
    "enterprise_qualifications": "669e5c3f4010ee49f06aeda2",
    "qualification_search": "670784f00d02f5e7bdb535cf",
    "random_inspections": "66bc9fdfac7a710765015e9f",
    "registered_staff_overview": "66c33eff3c0917a9a02feb92",
    "registered_staff_list": "66ed53be15858a879f4022f1",
    "registered_staff_detail": "66ed53be15858a879f4023f3",
    "project_search": "6707813f7427e966078e39ab",
    "project_bidding_search": "6707813f7427e966078e39d1",
    "project_contract_search": "6707813f7427e966078e3951",
    "project_permit_search": "6707813f7427e966078e397b",
    "project_completion_search": "6707813f7427e966078e39fd",
    "project_detail": "66aba795520b164ce252e5f3",
    "project_contract": "66aba795520b164ce252e60d",
    "project_drawing_review": "6b0ed449a9f57784ecced294",
    "project_technical_staff": "6b0ed415a9f57784ecced28e",
    "project_standard_violation": "6b0ed22da9f57784ecced262",
    "project_permit": "66e101f2963ba1ee6fbfc79d",
    "project_completion": "66aba795520b164ce252e623",
}

READ_ONLY_TOOL = ToolAnnotations(
    readOnlyHint=True,
    destructiveHint=False,
    idempotentHint=True,
    openWorldHint=True,
)

KeywordType = Literal["name", "nameId", "regNumber", "socialCreditCode"]
QualificationMatchScope = Literal[1, 2, 3]
ProjectType = Literal["房屋建筑工程", "市政工程", "其他"]
TotalInvestmentRange = Literal["5000万内", "5000万-1亿", "1亿-10亿", "10亿以上"]
CompletionAcceptanceFilter = Literal["可以没有", "必须有"]
ConstructionNature = Literal["新建", "改建", "扩建", "恢复", "迁建", "拆除", "其他", "修缮"]
DataGrade = Literal["A", "B", "C", "D"]

_KEYWORD_TYPES = frozenset({"name", "nameId", "regNumber", "socialCreditCode"})
_QUALIFICATION_SCOPES = frozenset({1, 2, 3})
_PROJECT_TYPES = frozenset({"房屋建筑工程", "市政工程", "其他"})
_TOTAL_INVESTMENTS = frozenset({"5000万内", "5000万-1亿", "1亿-10亿", "10亿以上"})
_COMPLETION_FILTERS = frozenset({"可以没有", "必须有"})
_CONSTRUCTION_NATURES = frozenset({"新建", "改建", "扩建", "恢复", "迁建", "拆除", "其他", "修缮"})
_DATA_GRADES = frozenset({"A", "B", "C", "D"})
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _request_timeout() -> float:
    raw = os.environ.get("HANDAAS_REQUEST_TIMEOUT", "").strip()
    try:
        value = float(raw) if raw else DEFAULT_TIMEOUT_SECONDS
    except ValueError:
        return DEFAULT_TIMEOUT_SECONDS
    return value if math.isfinite(value) and value > 0 else DEFAULT_TIMEOUT_SECONDS


def _credential(name: str) -> str | None:
    value = os.environ.get(name, "").strip()
    if not value or value.startswith("your_"):
        return None
    return value


def _compact_params(params: dict[str, Any]) -> dict[str, Any]:
    compacted: dict[str, Any] = {}
    for key, value in params.items():
        if value is None:
            continue
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                continue
            compacted[key] = stripped
        else:
            compacted[key] = value
    return compacted


def _build_signature(call_params: dict[str, str], secret_key: str) -> str:
    plain = "".join(str(call_params[key]) for key in sorted(call_params))
    return md5(f"{plain}{secret_key}".encode("utf-8")).hexdigest()


DEFAULT_PRODUCT_QPS = 5.0


def _resolve_product_qps(default: float = DEFAULT_PRODUCT_QPS) -> float:
    raw = os.environ.get("HANDAAS_PRODUCT_QPS")
    if raw is None or not str(raw).strip():
        return default
    try:
        val = float(str(raw).strip())
    except ValueError:
        return default
    if val != val or val == float("inf") or val == float("-inf"):
        return default
    return val


_RATE_LIMIT_SLEEP = time.sleep


class _ProductRateLimiter:
    """相同 product_id 的单机频率限制器（默认 5 QPS，不同商品互不阻塞）。"""

    def __init__(self, qps=None, sleep_fn=None):
        self._fixed_qps = qps
        self._sleep = sleep_fn or _RATE_LIMIT_SLEEP
        self._lock = threading.Lock()
        self._next_allowed = {}

    def _qps(self) -> float:
        return _resolve_product_qps() if self._fixed_qps is None else self._fixed_qps

    def acquire(self, product_id: str) -> float:
        qps = self._qps()
        if qps <= 0 or not product_id:
            return 0.0
        interval = 1.0 / qps
        with self._lock:
            now = time.monotonic()
            if len(self._next_allowed) > 1024:
                self._next_allowed = {k: v for k, v in self._next_allowed.items() if v > now}
            scheduled = self._next_allowed.get(product_id, now)
            if scheduled < now:
                scheduled = now
            self._next_allowed[product_id] = scheduled + interval
            wait = scheduled - now
        if wait > 0:
            self._sleep(wait)
        return wait

    def reset(self, product_id=None) -> None:
        with self._lock:
            if product_id is None:
                self._next_allowed.clear()
            else:
                self._next_allowed.pop(product_id, None)


_PRODUCT_RATE_LIMITER = _ProductRateLimiter()


_HTTP_SESSION_LOCK = threading.Lock()
_HTTP_SESSION = None


def _get_http_session():
    global _HTTP_SESSION
    if _HTTP_SESSION is None:
        with _HTTP_SESSION_LOCK:
            if _HTTP_SESSION is None:
                sess = requests.Session()
                adapter = HTTPAdapter(pool_connections=16, pool_maxsize=32)
                sess.mount("https://", adapter)
                sess.mount("http://", adapter)
                _HTTP_SESSION = sess
    return _HTTP_SESSION


def _is_unpatched_requests_post() -> bool:
    fn = getattr(requests, "post", None)
    return (
        callable(fn)
        and getattr(fn, "__module__", "") == "requests.api"
        and getattr(fn, "__name__", "") == "post"
    )


def _post_gateway(url, **kwargs):
    if not _is_unpatched_requests_post():
        return requests.post(url, **kwargs)
    return _get_http_session().post(url, **kwargs)


def call_api(product_id: str, params: dict[str, Any]) -> Any:
    """调用 HandaaS Integrator Gateway 并返回业务 data。"""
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
        _PRODUCT_RATE_LIMITER.acquire(product_id)
        response = _post_gateway(url, data=call_params, timeout=_request_timeout())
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

    code = payload.get("code")
    message = payload.get("msgCN") or payload.get("message")
    if str(code) == "10001":
        return {"total": 0, "resultList": []}
    if code is not None and str(code) not in {"1", "10000"}:
        return {"error": message or "HandaaS 网关返回业务错误", "code": code}
    if "data" in payload:
        return {"total": 0, "resultList": []} if payload["data"] is None else payload["data"]
    if message == "查询数据为空":
        return {"total": 0, "resultList": []}
    result: dict[str, Any] = {"error": message or "HandaaS 网关未返回 data"}
    if code is not None:
        result["code"] = code
    return result


def _unwrap_backend_data(result: Any) -> Any:
    """兼容 Product API 直接返回业务 data 或保留内部 stat/data 外层。"""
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


def _require_non_empty(value: str, name: str, hint: str) -> tuple[str | None, dict[str, Any] | None]:
    if not isinstance(value, str) or not value.strip():
        return None, {"error": hint, "parameter": name}
    return value.strip(), None


def _enum_error(value: Any, allowed: frozenset[Any], name: str, label: str) -> dict[str, Any] | None:
    if value is None:
        return None
    if isinstance(value, bool) or value not in allowed:
        choices = "、".join(str(item) for item in sorted(allowed, key=str))
        return {"error": f"{name} 必须是有效的{label}枚举值（{choices}）", "parameter": name}
    return None


def _pagination_error(page_index: int, page_size: int, maximum: int = 10) -> dict[str, Any] | None:
    if isinstance(page_index, bool) or not isinstance(page_index, int) or page_index < 1:
        return {"error": "pageIndex 必须为大于等于 1 的整数", "parameter": "pageIndex"}
    if (
        isinstance(page_size, bool)
        or not isinstance(page_size, int)
        or page_size < 1
        or page_size > maximum
    ):
        return {"error": f"pageSize 必须为 1 到 {maximum} 之间的整数", "parameter": "pageSize"}
    return None


def _number_range_error(
    minimum: int | float | None,
    maximum: int | float | None,
    minimum_name: str,
    maximum_name: str,
) -> dict[str, Any] | None:
    for value, name in ((minimum, minimum_name), (maximum, maximum_name)):
        if value is None:
            continue
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            return {"error": f"{name} 必须为有效数字", "parameter": name}
    if minimum is not None and maximum is not None and minimum > maximum:
        return {
            "error": f"{minimum_name} 不能大于 {maximum_name}",
            "parameter": minimum_name,
        }
    return None


def _date_error(value: str | None, name: str) -> dict[str, Any] | None:
    if value is None:
        return None
    if not isinstance(value, str):
        return {"error": f"{name} 必须为有效日期字符串，格式 YYYY-MM-DD", "parameter": name}
    text = value.strip()
    if not _DATE_RE.fullmatch(text):
        return {"error": f"{name} 必须为有效日期，格式 YYYY-MM-DD", "parameter": name}
    try:
        date.fromisoformat(text)
    except ValueError:
        return {"error": f"{name} 不是有效的日历日期，格式 YYYY-MM-DD", "parameter": name}
    return None


def _date_range_error(
    start: str | None,
    end: str | None,
    start_name: str,
    end_name: str,
    *,
    require_both: bool = False,
) -> dict[str, Any] | None:
    if error := _date_error(start, start_name):
        return error
    if error := _date_error(end, end_name):
        return error
    start_text = start.strip() if start is not None else None
    end_text = end.strip() if end is not None else None
    if require_both and ((start_text is None) ^ (end_text is None)):
        missing_name = end_name if start_text is not None else start_name
        return {
            "error": f"{start_name} 与 {end_name} 需要同时传参",
            "parameter": missing_name,
        }
    if start_text is not None and end_text is not None and start_text > end_text:
        return {
            "error": f"{start_name} 不能晚于 {end_name}",
            "parameter": start_name,
        }
    return None


def _normalize_paged(result: Any) -> dict[str, Any]:
    result = _unwrap_backend_data(result)
    if result is None:
        return {"total": 0, "resultList": []}
    if isinstance(result, list):
        return {"total": len(result), "resultList": result}
    if not isinstance(result, dict):
        return {"error": "上游分页数据格式异常"}
    if "error" in result:
        return result
    if isinstance(result.get("resultList"), list):
        records = result["resultList"]
        raw_total = result.get("total")
        total = raw_total if isinstance(raw_total, int) and not isinstance(raw_total, bool) else len(records)
        return {"total": total, "resultList": records}
    if isinstance(result.get("dataList"), list):
        records = result["dataList"]
        raw_total = result.get("dataTotal", result.get("dataCount"))
        total = raw_total if isinstance(raw_total, int) and not isinstance(raw_total, bool) else len(records)
        return {"total": total, "resultList": records}
    if not result:
        return {"total": 0, "resultList": []}
    return result


def _normalize_single(result: Any) -> dict[str, Any]:
    result = _unwrap_backend_data(result)
    if result is None:
        return {"total": 0, "resultList": []}
    if isinstance(result, list):
        return {"total": len(result), "resultList": result}
    if not isinstance(result, dict):
        return {"error": "上游详情数据格式异常"}
    if "error" in result:
        return result
    if set(result) == {"total", "resultList"} and isinstance(result.get("resultList"), list):
        return result
    if not result:
        return {"total": 0, "resultList": []}
    return {"total": 1, "resultList": [result]}


def _slice_domain_list(
    result: Any,
    list_key: str,
    count_key: str,
    page_index: int,
    page_size: int,
) -> dict[str, Any]:
    """标准化非分页上游领域列表，兼容网关别名键并执行本地分页切片。"""
    raw = _unwrap_backend_data(result)
    if raw is None:
        return {"total": 0, "resultList": []}
    if not isinstance(raw, dict):
        return {"error": "上游数据格式异常"}
    if "error" in raw:
        return raw

    start = (page_index - 1) * page_size
    if isinstance(raw.get(list_key), list):
        records = raw[list_key]
        raw_total = raw.get(count_key)
        total = raw_total if isinstance(raw_total, int) and not isinstance(raw_total, bool) else len(records)
        return {"total": total, "resultList": records[start : start + page_size]}
    if isinstance(raw.get("resultList"), list):
        records = raw["resultList"]
        raw_total = raw.get("total")
        total = raw_total if isinstance(raw_total, int) and not isinstance(raw_total, bool) else len(records)
        return {"total": total, "resultList": records[start : start + page_size]}
    if isinstance(raw.get("dataList"), list):
        records = raw["dataList"]
        raw_total = raw.get("dataTotal", raw.get("dataCount"))
        total = raw_total if isinstance(raw_total, int) and not isinstance(raw_total, bool) else len(records)
        return {"total": total, "resultList": records[start : start + page_size]}
    if not raw or list_key in raw or count_key in raw:
        raw_total = raw.get(count_key)
        total = raw_total if isinstance(raw_total, int) and not isinstance(raw_total, bool) else 0
        return {"total": total, "resultList": []}
    return {"error": "上游数据格式异常，缺少结果列表"}


def _validate_enterprise_query(
    match_keyword: str,
    keyword_type: str,
    page_index: int | None = None,
    page_size: int | None = None,
) -> tuple[str | None, dict[str, Any] | None]:
    cleaned_keyword, error = _require_non_empty(
        match_keyword,
        "matchKeyword",
        "matchKeyword 不能为空，请提供企业全称、nameId、注册号或统一社会信用代码",
    )
    if error:
        return None, error
    if error := _enum_error(keyword_type, _KEYWORD_TYPES, "keywordType", "主体类型"):
        return None, error
    if page_index is not None and page_size is not None:
        if error := _pagination_error(page_index, page_size):
            return None, error
    return cleaned_keyword, None


def _siku_search_base_params(
    *,
    projectNameInclude: str | None,
    projectNameExclude: str | None,
    projectType: str | None,
    biddingWinner: str | None,
    totalInvestment: str | None,
    region: str | None,
    hasCompletionAcceptance: str | None,
    use: str | None,
    constructionNature: str | None,
    dataGrade: str | None,
    minTotalArea: float | None,
    maxTotalArea: float | None,
    minTotalLength: float | None,
    maxTotalLength: float | None,
    pageIndex: int,
    pageSize: int,
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    if error := _pagination_error(pageIndex, pageSize):
        return None, error
    for value, allowed, name, label in (
        (projectType, _PROJECT_TYPES, "projectType", "项目类别"),
        (totalInvestment, _TOTAL_INVESTMENTS, "totalInvestment", "总投资"),
        (hasCompletionAcceptance, _COMPLETION_FILTERS, "hasCompletionAcceptance", "竣工备案"),
        (constructionNature, _CONSTRUCTION_NATURES, "constructionNature", "建设性质"),
        (dataGrade, _DATA_GRADES, "dataGrade", "数据等级"),
    ):
        if error := _enum_error(value, allowed, name, label):
            return None, error
    if error := _number_range_error(minTotalArea, maxTotalArea, "minTotalArea", "maxTotalArea"):
        return None, error
    if error := _number_range_error(minTotalLength, maxTotalLength, "minTotalLength", "maxTotalLength"):
        return None, error
    return {
        "projectNameInclude": projectNameInclude,
        "projectNameExclude": projectNameExclude,
        "projectType": projectType,
        "biddingWinner": biddingWinner,
        "totalInvestment": totalInvestment,
        "region": region,
        "hasCompletionAcceptance": hasCompletionAcceptance,
        "use": use,
        "constructionNature": constructionNature,
        "dataGrade": dataGrade,
        "minTotalArea": minTotalArea,
        "maxTotalArea": maxTotalArea,
        "minTotalLength": minTotalLength,
        "maxTotalLength": maxTotalLength,
        "pageIndex": pageIndex,
        "pageSize": pageSize,
    }, None


@mcp.tool(
    title="关键词查询企业",
    description=(
        "按企业简称、名称、品牌、产品或统一社会信用代码关键词搜索候选企业。"
        "用户只提供企业简称时应先调用本工具确认企业全称或 nameId，再传给建筑工程项目、资质或注册人员工具。"
        "pageIndex 从 1 开始，pageSize 默认和最大均为 10；返回 total 与 resultList。"
    ),
    annotations=READ_ONLY_TOOL,
)
def construction_enterprise_search(
    matchKeyword: str,
    pageIndex: int = 1,
    pageSize: int = 10,
) -> dict[str, Any]:
    """按企业简称或关键词分页查询候选企业。"""
    cleaned_keyword, error = _require_non_empty(
        matchKeyword,
        "matchKeyword",
        "matchKeyword 不能为空，请输入企业简称、名称或关键词",
    )
    if error:
        return error
    if error := _pagination_error(pageIndex, pageSize):
        return error
    return _normalize_paged(
        call_api(
            PRODUCT_IDS["enterprise_search"],
            {
                "matchKeyword": cleaned_keyword,
                "pageIndex": pageIndex,
                "pageSize": pageSize,
            },
        )
    )


@mcp.tool(
    title="建筑工程项目明细",
    description=(
        "按企业名称、nameId、注册号或统一社会信用代码查询该企业涉及的四库建筑工程项目明细。"
        "matchKeyword 必填，keywordType 支持 name、nameId、regNumber、socialCreditCode（默认 name）；"
        "pageIndex 从 1 开始，pageSize 默认和最大 10。返回项目 _id、名称、类型、地区与总投资（单位元），"
        "项目 _id 可作为后续项目的 sikuId。"
    ),
    annotations=READ_ONLY_TOOL,
)
def construction_enterprise_project_list(
    matchKeyword: str,
    keywordType: KeywordType = "name",
    pageIndex: int = 1,
    pageSize: int = 10,
) -> dict[str, Any]:
    """按企业稳定标识分页查询该企业涉及的建筑工程项目明细。"""
    cleaned_keyword, error = _validate_enterprise_query(matchKeyword, keywordType, pageIndex, pageSize)
    if error:
        return error
    return _normalize_paged(
        call_api(
            PRODUCT_IDS["enterprise_projects"],
            {
                "matchKeyword": cleaned_keyword,
                "keywordType": keywordType,
                "pageIndex": pageIndex,
                "pageSize": pageSize,
            },
        )
    )


@mcp.tool(
    title="企业工程项目",
    description=(
        "按企业名称、nameId、注册号或统一社会信用代码查询企业参与的工程项目概况（含建设单位名称、建设单位ID、"
        "项目编号、项目名称、项目类别与属地）。matchKeyword 必填，keywordType 默认 name；"
        "上游无分页参数，本工具按 pageIndex 和 pageSize（默认和最大 10）进行本地分页切片并返回 total 与 resultList。"
    ),
    annotations=READ_ONLY_TOOL,
)
def construction_enterprise_engineering_project_list(
    matchKeyword: str,
    keywordType: KeywordType = "name",
    pageIndex: int = 1,
    pageSize: int = 10,
) -> dict[str, Any]:
    """按企业稳定标识查询参与的工程项目概况并在本地分页切片。"""
    cleaned_keyword, error = _validate_enterprise_query(matchKeyword, keywordType, pageIndex, pageSize)
    if error:
        return error
    return _slice_domain_list(
        call_api(
            PRODUCT_IDS["enterprise_engineering_projects"],
            {
                "matchKeyword": cleaned_keyword,
                "keywordType": keywordType,
            },
        ),
        "epProjectList",
        "epProjectCount",
        pageIndex,
        pageSize,
    )


@mcp.tool(
    title="建筑资质证书",
    description=(
        "按企业名称、nameId、注册号或统一社会信用代码查询指定企业持有的建筑资质证书列表，"
        "返回资质类别、证书编号、发证机构、颁证日期、截止日期与证书状态。"
        "matchKeyword 必填，keywordType 支持 name、nameId、regNumber、socialCreditCode；"
        "pageIndex 从 1 开始，pageSize 默认和最大 10。"
    ),
    annotations=READ_ONLY_TOOL,
)
def construction_enterprise_qualification_list(
    matchKeyword: str,
    keywordType: KeywordType = "name",
    pageIndex: int = 1,
    pageSize: int = 10,
) -> dict[str, Any]:
    """按企业稳定标识分页查询建筑资质证书。"""
    cleaned_keyword, error = _validate_enterprise_query(matchKeyword, keywordType, pageIndex, pageSize)
    if error:
        return error
    return _normalize_paged(
        call_api(
            PRODUCT_IDS["enterprise_qualifications"],
            {
                "matchKeyword": cleaned_keyword,
                "keywordType": keywordType,
                "pageIndex": pageIndex,
                "pageSize": pageSize,
            },
        )
    )


@mcp.tool(
    title="建筑资质查询",
    description=(
        "按资质类别及等级、匹配范围 param（1同时具备/2包含任意/3有且仅有）、证书ID、发证机构、企业名称、"
        "省市地区、详细地址、社会信用代码、法定代表人、公司类型、注册资本区间（万元）及发证/截止日期区间（YYYY-MM-DD）"
        "筛选持证建筑企业。多选条件（certNameList、address）以分号分隔类目组合；pageSize 最大 10。"
    ),
    annotations=READ_ONLY_TOOL,
)
def construction_qualification_search(
    certNameList: str | None = None,
    param: QualificationMatchScope | None = None,
    certId: str | None = None,
    certAuthority: str | None = None,
    enterpriseName: str | None = None,
    address: str | None = None,
    addressValue: str | None = None,
    socialCreditCode: str | None = None,
    legalRepresentative: str | None = None,
    enterpriseType: str | None = None,
    minRegCapitalRmb: float | None = None,
    maxRegCapitalRmb: float | None = None,
    certPublishStartTime: str | None = None,
    certPublishEndTime: str | None = None,
    certExpireStartTime: str | None = None,
    certExpireEndTime: str | None = None,
    pageIndex: int = 1,
    pageSize: int = 10,
) -> dict[str, Any]:
    """按资质类别、地区、注册资本与证书日期分页检索建筑持证企业。"""
    if error := _pagination_error(pageIndex, pageSize):
        return error
    if error := _enum_error(param, _QUALIFICATION_SCOPES, "param", "资质搜索范围"):
        return error
    if error := _number_range_error(
        minRegCapitalRmb, maxRegCapitalRmb, "minRegCapitalRmb", "maxRegCapitalRmb"
    ):
        return error
    if error := _date_range_error(
        certPublishStartTime,
        certPublishEndTime,
        "certPublishStartTime",
        "certPublishEndTime",
        require_both=False,
    ):
        return error
    if error := _date_range_error(
        certExpireStartTime,
        certExpireEndTime,
        "certExpireStartTime",
        "certExpireEndTime",
        require_both=False,
    ):
        return error

    params = {
        "certNameList": certNameList,
        "param": param,
        "certId": certId,
        "certAuthority": certAuthority,
        "enterpriseName": enterpriseName,
        "address": address,
        "addressValue": addressValue,
        "socialCreditCode": socialCreditCode,
        "legalRepresentative": legalRepresentative,
        "enterpriseType": enterpriseType,
        "minRegCapitalRmb": minRegCapitalRmb,
        "maxRegCapitalRmb": maxRegCapitalRmb,
        "certPublishStartTime": certPublishStartTime,
        "certPublishEndTime": certPublishEndTime,
        "certExpireStartTime": certExpireStartTime,
        "certExpireEndTime": certExpireEndTime,
        "pageIndex": pageIndex,
        "pageSize": pageSize,
    }
    return _normalize_paged(call_api(PRODUCT_IDS["qualification_search"], params))


@mcp.tool(
    title="建筑双随机抽查",
    description=(
        "按企业名称、nameId、注册号或统一社会信用代码查询建筑企业在双随机抽查机制下的核查记录，"
        "包含核查资质列表、核查发布日期、整改截止日期、核查进度、核查结论与核查意见。"
        "上游无分页参数，本工具按 pageIndex 与 pageSize（默认和最大 10）进行本地分页切片并返回 total 与 resultList。"
    ),
    annotations=READ_ONLY_TOOL,
)
def construction_random_inspection_list(
    matchKeyword: str,
    keywordType: KeywordType = "name",
    pageIndex: int = 1,
    pageSize: int = 10,
) -> dict[str, Any]:
    """按企业稳定标识查询双随机抽查记录并在本地分页切片。"""
    cleaned_keyword, error = _validate_enterprise_query(matchKeyword, keywordType, pageIndex, pageSize)
    if error:
        return error
    return _slice_domain_list(
        call_api(
            PRODUCT_IDS["random_inspections"],
            {
                "matchKeyword": cleaned_keyword,
                "keywordType": keywordType,
            },
        ),
        "verifyList",
        "verifyCount",
        pageIndex,
        pageSize,
    )


@mcp.tool(
    title="企业注册人员概况",
    description=(
        "按企业名称、nameId、注册号或统一社会信用代码查询该企业建筑注册人员的分布概况，"
        "返回专业统计（certStaffMajorStats）与类别统计（certStaffTypeStats）中的人数及占比。"
        "本工具无分页参数，统一包装为 total 与 resultList 返回。"
    ),
    annotations=READ_ONLY_TOOL,
)
def construction_registered_staff_overview(
    matchKeyword: str,
    keywordType: KeywordType = "name",
) -> dict[str, Any]:
    """按企业稳定标识查询注册人员专业与类别统计概况。"""
    cleaned_keyword, error = _validate_enterprise_query(matchKeyword, keywordType)
    if error:
        return error
    return _normalize_single(
        call_api(
            PRODUCT_IDS["registered_staff_overview"],
            {
                "matchKeyword": cleaned_keyword,
                "keywordType": keywordType,
            },
        )
    )


@mcp.tool(
    title="企业注册人员明细",
    description=(
        "按企业名称、nameId、注册号或统一社会信用代码分页查询企业名下注册人员清单，"
        "返回人员姓名、证书类别/专业/执业印章号/有效期以及人员标识 certStaffId。"
        "取得 certStaffId 后可传入 construction_registered_staff_detail 查询个人业绩与证书详情；pageSize 最大 10。"
    ),
    annotations=READ_ONLY_TOOL,
)
def construction_registered_staff_list(
    matchKeyword: str,
    keywordType: KeywordType = "name",
    pageIndex: int = 1,
    pageSize: int = 10,
) -> dict[str, Any]:
    """按企业稳定标识分页查询企业注册人员明细。"""
    cleaned_keyword, error = _validate_enterprise_query(matchKeyword, keywordType, pageIndex, pageSize)
    if error:
        return error
    return _normalize_paged(
        call_api(
            PRODUCT_IDS["registered_staff_list"],
            {
                "matchKeyword": cleaned_keyword,
                "keywordType": keywordType,
                "pageIndex": pageIndex,
                "pageSize": pageSize,
            },
        )
    )


@mcp.tool(
    title="注册人员详情",
    description=(
        "根据注册人员 ID 查询个人详细信息，包括所属注册单位、证书明细、个人工程业绩列表、"
        "建筑业绩面积（平方米）与金额（万元）及求职记录。"
        "certStaffId 必填，必须取自 construction_registered_staff_list 返回的 certStaffId（或 _id），不可传人员姓名。"
    ),
    annotations=READ_ONLY_TOOL,
)
def construction_registered_staff_detail(certStaffId: str) -> dict[str, Any]:
    """按注册人员 ID 查询证书、业绩与执业详情。"""
    cleaned_id, error = _require_non_empty(
        certStaffId,
        "certStaffId",
        "certStaffId 不能为空，请先通过 construction_registered_staff_list 获取注册人员ID",
    )
    if error:
        return error
    return _normalize_single(
        call_api(PRODUCT_IDS["registered_staff_detail"], {"matchKeyword": cleaned_id})
    )


@mcp.tool(
    title="建筑项目查询",
    description=(
        "按项目名称包含/排除词、项目类别、中标企业、总投资分档、省级地区、竣工备案状态、工程用途（英文逗号多选）、"
        "建设性质、数据等级及总面积（平方米）/总长度区间检索四库建筑项目。"
        "返回的 _id 可作为 sikuId 传给详情、合同、图审、技术人员、强条、施工许可与竣工工具；pageSize 最大 10。"
    ),
    annotations=READ_ONLY_TOOL,
)
def construction_project_search(
    projectNameInclude: str | None = None,
    projectNameExclude: str | None = None,
    projectType: ProjectType | None = None,
    biddingWinner: str | None = None,
    totalInvestment: TotalInvestmentRange | None = None,
    region: str | None = None,
    hasCompletionAcceptance: CompletionAcceptanceFilter | None = None,
    use: str | None = None,
    constructionNature: ConstructionNature | None = None,
    dataGrade: DataGrade | None = None,
    minTotalArea: float | None = None,
    maxTotalArea: float | None = None,
    minTotalLength: float | None = None,
    maxTotalLength: float | None = None,
    pageIndex: int = 1,
    pageSize: int = 10,
) -> dict[str, Any]:
    """按项目基础属性与工程规模分页检索四库建筑项目。"""
    params, error = _siku_search_base_params(
        projectNameInclude=projectNameInclude,
        projectNameExclude=projectNameExclude,
        projectType=projectType,
        biddingWinner=biddingWinner,
        totalInvestment=totalInvestment,
        region=region,
        hasCompletionAcceptance=hasCompletionAcceptance,
        use=use,
        constructionNature=constructionNature,
        dataGrade=dataGrade,
        minTotalArea=minTotalArea,
        maxTotalArea=maxTotalArea,
        minTotalLength=minTotalLength,
        maxTotalLength=maxTotalLength,
        pageIndex=pageIndex,
        pageSize=pageSize,
    )
    if error:
        return error
    return _normalize_paged(call_api(PRODUCT_IDS["project_search"], cast(dict[str, Any], params)))


@mcp.tool(
    title="建筑项目标讯信息查询",
    description=(
        "围绕建筑项目标讯维度进行多条件检索：除四库项目基础条件外，还支持招标金额区间（万元）、"
        "招标面积区间（平方米）及中标时间区间（biddingWinningStartTime 与 biddingWinningEndTime 均为 YYYY-MM-DD 且必须成对同时传参）。"
        "返回符合标讯条件的项目列表，结果 _id 可继续作为 sikuId 穿透全流程；pageSize 最大 10。"
    ),
    annotations=READ_ONLY_TOOL,
)
def construction_project_bidding_search(
    projectNameInclude: str | None = None,
    projectNameExclude: str | None = None,
    projectType: ProjectType | None = None,
    biddingWinner: str | None = None,
    totalInvestment: TotalInvestmentRange | None = None,
    region: str | None = None,
    hasCompletionAcceptance: CompletionAcceptanceFilter | None = None,
    use: str | None = None,
    constructionNature: ConstructionNature | None = None,
    dataGrade: DataGrade | None = None,
    minTotalArea: float | None = None,
    maxTotalArea: float | None = None,
    minTotalLength: float | None = None,
    maxTotalLength: float | None = None,
    minWinningVolume: float | None = None,
    maxWinningVolume: float | None = None,
    biddingWinningStartTime: str | None = None,
    biddingWinningEndTime: str | None = None,
    minArea: float | None = None,
    maxArea: float | None = None,
    pageIndex: int = 1,
    pageSize: int = 10,
) -> dict[str, Any]:
    """按标讯金额、中标日期、招标面积及项目属性分页检索建筑项目。"""
    params, error = _siku_search_base_params(
        projectNameInclude=projectNameInclude,
        projectNameExclude=projectNameExclude,
        projectType=projectType,
        biddingWinner=biddingWinner,
        totalInvestment=totalInvestment,
        region=region,
        hasCompletionAcceptance=hasCompletionAcceptance,
        use=use,
        constructionNature=constructionNature,
        dataGrade=dataGrade,
        minTotalArea=minTotalArea,
        maxTotalArea=maxTotalArea,
        minTotalLength=minTotalLength,
        maxTotalLength=maxTotalLength,
        pageIndex=pageIndex,
        pageSize=pageSize,
    )
    if error:
        return error
    if error := _number_range_error(minWinningVolume, maxWinningVolume, "minWinningVolume", "maxWinningVolume"):
        return error
    if error := _number_range_error(minArea, maxArea, "minArea", "maxArea"):
        return error
    if error := _date_range_error(
        biddingWinningStartTime,
        biddingWinningEndTime,
        "biddingWinningStartTime",
        "biddingWinningEndTime",
        require_both=True,
    ):
        return error

    payload = cast(dict[str, Any], params)
    payload.update(
        {
            "minWinningVolume": minWinningVolume,
            "maxWinningVolume": maxWinningVolume,
            "biddingWinningStartTime": biddingWinningStartTime,
            "biddingWinningEndTime": biddingWinningEndTime,
            "minArea": minArea,
            "maxArea": maxArea,
        }
    )
    return _normalize_paged(call_api(PRODUCT_IDS["project_bidding_search"], payload))


@mcp.tool(
    title="建筑项目合同登记查询",
    description=(
        "围绕合同登记维度筛选四库建筑项目：支持四库项目基础条件、合同金额区间（万元）以及"
        "合同签订日期区间（signingStartDate 与 signingEndDate 均为 YYYY-MM-DD 且必须成对同时传参）。"
        "返回项目列表及 _id（可继续传给 construction_project_contract_list 查看具体合同明细）；pageSize 最大 10。"
    ),
    annotations=READ_ONLY_TOOL,
)
def construction_project_contract_search(
    projectNameInclude: str | None = None,
    projectNameExclude: str | None = None,
    projectType: ProjectType | None = None,
    biddingWinner: str | None = None,
    totalInvestment: TotalInvestmentRange | None = None,
    region: str | None = None,
    hasCompletionAcceptance: CompletionAcceptanceFilter | None = None,
    use: str | None = None,
    constructionNature: ConstructionNature | None = None,
    dataGrade: DataGrade | None = None,
    minTotalArea: float | None = None,
    maxTotalArea: float | None = None,
    minTotalLength: float | None = None,
    maxTotalLength: float | None = None,
    minContractAmount: float | None = None,
    maxContractAmount: float | None = None,
    signingStartDate: str | None = None,
    signingEndDate: str | None = None,
    pageIndex: int = 1,
    pageSize: int = 10,
) -> dict[str, Any]:
    """按合同金额、签订日期及项目基础属性分页检索建筑项目。"""
    params, error = _siku_search_base_params(
        projectNameInclude=projectNameInclude,
        projectNameExclude=projectNameExclude,
        projectType=projectType,
        biddingWinner=biddingWinner,
        totalInvestment=totalInvestment,
        region=region,
        hasCompletionAcceptance=hasCompletionAcceptance,
        use=use,
        constructionNature=constructionNature,
        dataGrade=dataGrade,
        minTotalArea=minTotalArea,
        maxTotalArea=maxTotalArea,
        minTotalLength=minTotalLength,
        maxTotalLength=maxTotalLength,
        pageIndex=pageIndex,
        pageSize=pageSize,
    )
    if error:
        return error
    if error := _number_range_error(minContractAmount, maxContractAmount, "minContractAmount", "maxContractAmount"):
        return error
    if error := _date_range_error(
        signingStartDate,
        signingEndDate,
        "signingStartDate",
        "signingEndDate",
        require_both=True,
    ):
        return error

    payload = cast(dict[str, Any], params)
    payload.update(
        {
            "minContractAmount": minContractAmount,
            "maxContractAmount": maxContractAmount,
            "signingStartDate": signingStartDate,
            "signingEndDate": signingEndDate,
        }
    )
    return _normalize_paged(call_api(PRODUCT_IDS["project_contract_search"], payload))


@mcp.tool(
    title="建筑项目施工许可查询",
    description=(
        "围绕施工许可维度筛选四库建筑项目：支持四库项目基础条件、合同金额区间（万元）、"
        "施工面积区间（平方米）、施工跨度区间（米）、施工长度区间（米）及施工许可日期区间"
        "（releaseCertStartTime 与 releaseCertEndTime 均为 YYYY-MM-DD 且必须成对同时传参）；pageSize 最大 10。"
    ),
    annotations=READ_ONLY_TOOL,
)
def construction_project_permit_search(
    projectNameInclude: str | None = None,
    projectNameExclude: str | None = None,
    projectType: ProjectType | None = None,
    biddingWinner: str | None = None,
    totalInvestment: TotalInvestmentRange | None = None,
    region: str | None = None,
    hasCompletionAcceptance: CompletionAcceptanceFilter | None = None,
    use: str | None = None,
    constructionNature: ConstructionNature | None = None,
    dataGrade: DataGrade | None = None,
    minTotalArea: float | None = None,
    maxTotalArea: float | None = None,
    minTotalLength: float | None = None,
    maxTotalLength: float | None = None,
    minContractAmount: float | None = None,
    maxContractAmount: float | None = None,
    releaseCertStartTime: str | None = None,
    releaseCertEndTime: str | None = None,
    minArea: float | None = None,
    maxArea: float | None = None,
    minSpan: float | None = None,
    maxSpan: float | None = None,
    minLength: float | None = None,
    maxLength: float | None = None,
    pageIndex: int = 1,
    pageSize: int = 10,
) -> dict[str, Any]:
    """按施工许可日期、施工规模及合同金额分页检索建筑项目。"""
    params, error = _siku_search_base_params(
        projectNameInclude=projectNameInclude,
        projectNameExclude=projectNameExclude,
        projectType=projectType,
        biddingWinner=biddingWinner,
        totalInvestment=totalInvestment,
        region=region,
        hasCompletionAcceptance=hasCompletionAcceptance,
        use=use,
        constructionNature=constructionNature,
        dataGrade=dataGrade,
        minTotalArea=minTotalArea,
        maxTotalArea=maxTotalArea,
        minTotalLength=minTotalLength,
        maxTotalLength=maxTotalLength,
        pageIndex=pageIndex,
        pageSize=pageSize,
    )
    if error:
        return error
    for minimum, maximum, min_name, max_name in (
        (minContractAmount, maxContractAmount, "minContractAmount", "maxContractAmount"),
        (minArea, maxArea, "minArea", "maxArea"),
        (minSpan, maxSpan, "minSpan", "maxSpan"),
        (minLength, maxLength, "minLength", "maxLength"),
    ):
        if error := _number_range_error(minimum, maximum, min_name, max_name):
            return error
    if error := _date_range_error(
        releaseCertStartTime,
        releaseCertEndTime,
        "releaseCertStartTime",
        "releaseCertEndTime",
        require_both=True,
    ):
        return error

    payload = cast(dict[str, Any], params)
    payload.update(
        {
            "minContractAmount": minContractAmount,
            "maxContractAmount": maxContractAmount,
            "releaseCertStartTime": releaseCertStartTime,
            "releaseCertEndTime": releaseCertEndTime,
            "minArea": minArea,
            "maxArea": maxArea,
            "minSpan": minSpan,
            "maxSpan": maxSpan,
            "minLength": minLength,
            "maxLength": maxLength,
        }
    )
    return _normalize_paged(call_api(PRODUCT_IDS["project_permit_search"], payload))


@mcp.tool(
    title="建筑项目竣工验收查询",
    description=(
        "围绕竣工验收环节筛选四库建筑项目：支持四库项目基础条件、实际造价金额区间（万元）、"
        "竣工面积区间（平方米）、竣工跨度区间（米）、竣工长度区间（米）及竣工日期区间"
        "（completionAcceptanceRecordStartDate 与 completionAcceptanceRecordEndDate 均为 YYYY-MM-DD 且必须成对同时传参）；"
        "pageSize 最大 10。"
    ),
    annotations=READ_ONLY_TOOL,
)
def construction_project_completion_search(
    projectNameInclude: str | None = None,
    projectNameExclude: str | None = None,
    projectType: ProjectType | None = None,
    biddingWinner: str | None = None,
    totalInvestment: TotalInvestmentRange | None = None,
    region: str | None = None,
    hasCompletionAcceptance: CompletionAcceptanceFilter | None = None,
    use: str | None = None,
    constructionNature: ConstructionNature | None = None,
    dataGrade: DataGrade | None = None,
    minTotalArea: float | None = None,
    maxTotalArea: float | None = None,
    minTotalLength: float | None = None,
    maxTotalLength: float | None = None,
    minActualCost: float | None = None,
    maxActualCost: float | None = None,
    completionAcceptanceRecordStartDate: str | None = None,
    completionAcceptanceRecordEndDate: str | None = None,
    minActualArea: float | None = None,
    maxActualArea: float | None = None,
    minSpan: float | None = None,
    maxSpan: float | None = None,
    minLength: float | None = None,
    maxLength: float | None = None,
    pageIndex: int = 1,
    pageSize: int = 10,
) -> dict[str, Any]:
    """按竣工日期、实际造价及竣工规模分页检索建筑项目。"""
    params, error = _siku_search_base_params(
        projectNameInclude=projectNameInclude,
        projectNameExclude=projectNameExclude,
        projectType=projectType,
        biddingWinner=biddingWinner,
        totalInvestment=totalInvestment,
        region=region,
        hasCompletionAcceptance=hasCompletionAcceptance,
        use=use,
        constructionNature=constructionNature,
        dataGrade=dataGrade,
        minTotalArea=minTotalArea,
        maxTotalArea=maxTotalArea,
        minTotalLength=minTotalLength,
        maxTotalLength=maxTotalLength,
        pageIndex=pageIndex,
        pageSize=pageSize,
    )
    if error:
        return error
    for minimum, maximum, min_name, max_name in (
        (minActualCost, maxActualCost, "minActualCost", "maxActualCost"),
        (minActualArea, maxActualArea, "minActualArea", "maxActualArea"),
        (minSpan, maxSpan, "minSpan", "maxSpan"),
        (minLength, maxLength, "minLength", "maxLength"),
    ):
        if error := _number_range_error(minimum, maximum, min_name, max_name):
            return error
    if error := _date_range_error(
        completionAcceptanceRecordStartDate,
        completionAcceptanceRecordEndDate,
        "completionAcceptanceRecordStartDate",
        "completionAcceptanceRecordEndDate",
        require_both=True,
    ):
        return error

    payload = cast(dict[str, Any], params)
    payload.update(
        {
            "minActualCost": minActualCost,
            "maxActualCost": maxActualCost,
            "completionAcceptanceRecordStartDate": completionAcceptanceRecordStartDate,
            "completionAcceptanceRecordEndDate": completionAcceptanceRecordEndDate,
            "minActualArea": minActualArea,
            "maxActualArea": maxActualArea,
            "minSpan": minSpan,
            "maxSpan": maxSpan,
            "minLength": minLength,
            "maxLength": maxLength,
        }
    )
    return _normalize_paged(call_api(PRODUCT_IDS["project_completion_search"], payload))


@mcp.tool(
    title="建筑工程项目详情",
    description=(
        "根据四库项目 ID 查询单个建筑项目的综合详情，包含建设单位、计划开竣工日期、资金来源、"
        "建设用地/工程规划许可证号、总投资（单位元）、总面积及参建单位与负责人列表。"
        "sikuId 必填，必须取自项目检索或企业工程项目明细返回的 _id，不可传项目名称。"
    ),
    annotations=READ_ONLY_TOOL,
)
def construction_project_detail(sikuId: str) -> dict[str, Any]:
    """按四库项目 ID 返回项目基本信息和参建主体。"""
    cleaned_id, error = _require_non_empty(
        sikuId,
        "sikuId",
        "sikuId 不能为空，请使用项目检索或企业项目列表返回的 _id",
    )
    if error:
        return error
    return _normalize_single(call_api(PRODUCT_IDS["project_detail"], {"matchKeyword": cleaned_id}))


@mcp.tool(
    title="建筑业项目合同信息",
    description=(
        "按四库项目 ID 分页查询建筑项目的合同登记明细，返回合同编号、合同类别、发包与承包单位、"
        "联合体承包单位、合同签订日期及合同金额对象（含币种、原始值、单位元与数值）。"
        "sikuId 必填且来自项目检索返回的 _id；pageIndex 从 1 开始，pageSize 最大 10。"
    ),
    annotations=READ_ONLY_TOOL,
)
def construction_project_contract_list(
    sikuId: str, pageIndex: int = 1, pageSize: int = 10
) -> dict[str, Any]:
    """按四库项目 ID 分页返回合同金额、发包与承包单位信息。"""
    cleaned_id, error = _require_non_empty(
        sikuId,
        "sikuId",
        "sikuId 不能为空，请使用项目检索或企业项目列表返回的 _id",
    )
    if error:
        return error
    if error := _pagination_error(pageIndex, pageSize):
        return error
    return _normalize_paged(
        call_api(
            PRODUCT_IDS["project_contract"],
            {"matchKeyword": cleaned_id, "pageIndex": pageIndex, "pageSize": pageSize},
        )
    )


@mcp.tool(
    title="施工图审查信息",
    description=(
        "按四库项目 ID 查询独立的施工图审查信息，返回工程名称、施工图审查合格书编号、审查机构、"
        "一次审查结果与强条统计、是否联合审查以及消防/人防审查信息。"
        "sikuId 必填；上游无分页参数，本工具按 pageIndex 与 pageSize（最大 10）进行本地分页切片。"
    ),
    annotations=READ_ONLY_TOOL,
)
def construction_project_drawing_review_list(
    sikuId: str, pageIndex: int = 1, pageSize: int = 10
) -> dict[str, Any]:
    """按四库项目 ID 查询独立施工图审查记录并在本地分页切片。"""
    cleaned_id, error = _require_non_empty(
        sikuId,
        "sikuId",
        "sikuId 不能为空，请使用项目检索或企业项目列表返回的 _id",
    )
    if error:
        return error
    if error := _pagination_error(pageIndex, pageSize):
        return error
    return _slice_domain_list(
        call_api(PRODUCT_IDS["project_drawing_review"], {"matchKeyword": cleaned_id}),
        "projectCensorList",
        "projectCensorCount",
        pageIndex,
        pageSize,
    )


@mcp.tool(
    title="专业技术人员名单",
    description=(
        "按四库项目 ID 查询建设项目施工图审查关联的专业技术人员名单，返回姓名、所属企业及信用代码、"
        "关联施工图审查合格书编号、承担角色、职称等级与注册类别。"
        "sikuId 必填；上游无分页参数，本工具按 pageIndex 与 pageSize（最大 10）进行本地分页切片。"
    ),
    annotations=READ_ONLY_TOOL,
)
def construction_project_technical_staff_list(
    sikuId: str, pageIndex: int = 1, pageSize: int = 10
) -> dict[str, Any]:
    """按四库项目 ID 查询施工图审查关联专业技术人员名单并在本地分页切片。"""
    cleaned_id, error = _require_non_empty(
        sikuId,
        "sikuId",
        "sikuId 不能为空，请使用项目检索或企业项目列表返回的 _id",
    )
    if error:
        return error
    if error := _pagination_error(pageIndex, pageSize):
        return error
    return _slice_domain_list(
        call_api(PRODUCT_IDS["project_technical_staff"], {"matchKeyword": cleaned_id}),
        "projectUserList",
        "projectUserCount",
        pageIndex,
        pageSize,
    )


@mcp.tool(
    title="违反强制性标准情况",
    description=(
        "按四库项目 ID 查询建设项目在施工图审查中发现的违反强制性标准记录，返回审查合格书编号、"
        "问题记录编号、审查专业、违规类型、涉及单位/人员及处理整改结果。"
        "sikuId 必填；上游无分页参数，本工具按 pageIndex 与 pageSize（最大 10）进行本地分页切片。"
    ),
    annotations=READ_ONLY_TOOL,
)
def construction_project_standard_violation_list(
    sikuId: str, pageIndex: int = 1, pageSize: int = 10
) -> dict[str, Any]:
    """按四库项目 ID 查询施工图审查违反强制性标准记录并在本地分页切片。"""
    cleaned_id, error = _require_non_empty(
        sikuId,
        "sikuId",
        "sikuId 不能为空，请使用项目检索或企业项目列表返回的 _id",
    )
    if error:
        return error
    if error := _pagination_error(pageIndex, pageSize):
        return error
    return _slice_domain_list(
        call_api(PRODUCT_IDS["project_standard_violation"], {"matchKeyword": cleaned_id}),
        "projectErrList",
        "projectErrCount",
        pageIndex,
        pageSize,
    )


@mcp.tool(
    title="建筑项目施工许可明细",
    description=(
        "按四库项目 ID 查询施工许可证编号、发证日期、合同金额（万元）、面积（平方米）、项目经理与总监理工程师、"
        "中标通知书与规划/图审编号及关联参建单位人员。"
        "sikuId 必填；上游无分页参数，本工具按 pageIndex 与 pageSize（最大 10）进行本地分页切片。"
    ),
    annotations=READ_ONLY_TOOL,
)
def construction_project_permit_list(
    sikuId: str, pageIndex: int = 1, pageSize: int = 10
) -> dict[str, Any]:
    """按四库项目 ID 返回施工许可明细及关联单位人员并在本地分页切片。"""
    cleaned_id, error = _require_non_empty(
        sikuId,
        "sikuId",
        "sikuId 不能为空，请使用项目检索或企业项目列表返回的 _id",
    )
    if error:
        return error
    if error := _pagination_error(pageIndex, pageSize):
        return error
    return _slice_domain_list(
        call_api(PRODUCT_IDS["project_permit"], {"matchKeyword": cleaned_id}),
        "constructionList",
        "constructionTotal",
        pageIndex,
        pageSize,
    )


@mcp.tool(
    title="建筑业项目竣工信息",
    description=(
        "按四库项目 ID 查询并合并竣工备案和竣工验收记录，返回实际面积（平方米）、实际造价（元）、"
        "实际开工/竣工验收/备案日期及施工许可证编号。resultList 中的 recordType 为 completion_record 或 "
        "completion_acceptance；sikuId 必填，上游无分页参数，按 pageIndex 与 pageSize（最大 10）本地分页切片。"
    ),
    annotations=READ_ONLY_TOOL,
)
def construction_project_completion_list(
    sikuId: str, pageIndex: int = 1, pageSize: int = 10
) -> dict[str, Any]:
    """合并竣工备案和竣工验收记录，以 recordType 区分并在本地分页切片。"""
    cleaned_id, error = _require_non_empty(
        sikuId,
        "sikuId",
        "sikuId 不能为空，请使用项目检索或企业项目列表返回的 _id",
    )
    if error:
        return error
    if error := _pagination_error(pageIndex, pageSize):
        return error
    raw = _unwrap_backend_data(
        call_api(PRODUCT_IDS["project_completion"], {"matchKeyword": cleaned_id})
    )
    if raw is None:
        return {"total": 0, "resultList": []}
    if not isinstance(raw, dict):
        return {"error": "上游数据格式异常"}
    if "error" in raw:
        return raw

    start = (pageIndex - 1) * pageSize
    if (
        set(raw) == {"total", "resultList"}
        and isinstance(raw.get("resultList"), list)
        and "completionRecordList" not in raw
        and "completionAcceptanceList" not in raw
    ):
        records = raw["resultList"]
        raw_total = raw.get("total")
        total = raw_total if isinstance(raw_total, int) and not isinstance(raw_total, bool) else len(records)
        return {"total": total, "resultList": records[start : start + pageSize]}

    record_items = raw.get("completionRecordList") if isinstance(raw.get("completionRecordList"), list) else []
    acceptance_items = raw.get("completionAcceptanceList") if isinstance(raw.get("completionAcceptanceList"), list) else []
    records = [
        {**item, "recordType": "completion_record"}
        for item in record_items
        if isinstance(item, dict)
    ] + [
        {**item, "recordType": "completion_acceptance"}
        for item in acceptance_items
        if isinstance(item, dict)
    ]

    record_count = raw.get("completionRecordCount")
    acceptance_count = raw.get("completionAcceptanceCount")
    total_records = (
        record_count
        if isinstance(record_count, int) and not isinstance(record_count, bool)
        else len(record_items)
    )
    total_acceptances = (
        acceptance_count
        if isinstance(acceptance_count, int) and not isinstance(acceptance_count, bool)
        else len(acceptance_items)
    )
    return {
        "total": total_records + total_acceptances,
        "resultList": records[start : start + pageSize],
    }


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
