
import asyncio
import importlib.util
import os
from pathlib import Path
from unittest import TestCase
from unittest.mock import Mock, patch

SERVER_PATH = Path(__file__).parents[1] / "server" / "mcp_server.py"
SPEC = importlib.util.spec_from_file_location("construction_mcp_server", SERVER_PATH)
assert SPEC and SPEC.loader
server = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(server)


class ContractTests(TestCase):
    def test_registered_tools_and_annotations(self) -> None:
        tools = asyncio.run(server.mcp.list_tools())
        self.assertEqual(server.mcp.name, '建筑：建筑报建全流程监控')
        self.assertEqual(
            {tool.name for tool in tools},
            {
                "construction_enterprise_search",
                "construction_enterprise_project_list",
                "construction_project_search",
                "construction_project_detail",
                "construction_project_bidding_list",
                "construction_project_contract_list",
                "construction_project_drawing_review_list",
                "construction_project_permit_list",
                "construction_project_completion_list",
            },
        )
        for tool in tools:
            self.assertEqual(tool.outputSchema.get("type"), "object")
            self.assertTrue(tool.annotations.readOnlyHint)
            self.assertFalse(tool.annotations.destructiveHint)
            self.assertTrue(tool.annotations.idempotentHint)
            self.assertGreaterEqual(len(tool.description or ""), 50)
            self.assertTrue(tool.annotations.openWorldHint)

    def test_product_ids_include_enterprise_project_chain(self) -> None:
        self.assertEqual(
            server.PRODUCT_IDS,
            {
                "enterprise_search": "675cea1f0e009a9ea37edaa1",
                "enterprise_projects": "66aba795520b164ce252e5e7",
                "project_search": "6707813f7427e966078e39ab",
                "project_detail": "66aba795520b164ce252e5f3",
                "project_bidding": "66bf124bf134a4c21b4fc34c",
                "project_contract": "66aba795520b164ce252e60d",
                "project_permit": "66e101f2963ba1ee6fbfc79d",
                "project_completion": "66aba795520b164ce252e623",
            },
        )

    def test_missing_credentials_blocks_http(self) -> None:
        with patch.dict(os.environ, {}, clear=True), patch.object(server.requests, "post") as post:
            result = server.call_api("product", {})
        self.assertEqual(result, {"error": "INTEGRATOR_ID 未配置"})
        post.assert_not_called()

    def test_backend_envelope_and_pagination_are_normalized(self) -> None:
        wrapped = {"stat": 1, "data": {"dataList": [{"id": 1}], "dataTotal": 3}}
        self.assertEqual(server._normalize_paged(wrapped), {"total": 3, "resultList": [{"id": 1}]})
        self.assertEqual(server._normalize_single({"stat": 1, "data": {"id": 1}}), {"total": 1, "resultList": [{"id": 1}]})
        self.assertEqual(server._normalize_single({"stat": 1, "data": {}}), {"total": 0, "resultList": []})

    def test_invalid_pagination_is_actionable(self) -> None:
        error = server._pagination_error(0, 10)
        self.assertEqual(error["parameter"], "pageIndex")
        error = server._pagination_error(1, 51)
        self.assertEqual(error["parameter"], "pageSize")

    def test_empty_business_response_is_normalized(self) -> None:
        response = Mock(status_code=200)
        response.json.return_value = {"code": "10001", "msgCN": "查询数据为空"}
        credentials = {"INTEGRATOR_ID": "integrator", "SECRET_ID": "secret-id", "SECRET_KEY": "secret-key"}
        with patch.dict(os.environ, credentials, clear=True), patch.object(server.requests, "post", return_value=response):
            result = server.call_api("product", {})
        self.assertEqual(result, {"total": 0, "resultList": []})


class RoutingTests(TestCase):
    def test_enterprise_search_and_project_list_routes(self) -> None:
        with patch.object(
            server,
            "call_api",
            return_value={"total": 1, "resultList": [{"name": "企业A全称"}]},
        ) as call:
            result = server.construction_enterprise_search("企业A", pageSize=5)
        self.assertEqual(result["total"], 1)
        call.assert_called_once_with(
            server.PRODUCT_IDS["enterprise_search"],
            {"matchKeyword": "企业A", "pageIndex": 1, "pageSize": 5},
        )

        with patch.object(
            server,
            "call_api",
            return_value={"total": 1, "resultList": [{"_id": "project-1"}]},
        ) as call:
            result = server.construction_enterprise_project_list(
                "enterprise-1",
                keywordType="nameId",
                pageIndex=2,
                pageSize=20,
            )
        self.assertEqual(result["resultList"][0]["_id"], "project-1")
        call.assert_called_once_with(
            server.PRODUCT_IDS["enterprise_projects"],
            {
                "matchKeyword": "enterprise-1",
                "keywordType": "nameId",
                "pageIndex": 2,
                "pageSize": 20,
            },
        )

        with patch.object(server, "call_api") as call:
            invalid = server.construction_enterprise_project_list("企业A", pageSize=51)
        self.assertEqual(invalid["parameter"], "pageSize")
        call.assert_not_called()

    def test_primary_product_routes(self) -> None:
        cases = [
            (lambda: server.construction_project_search(projectNameInclude="产业园"), "project_search"),
            (lambda: server.construction_project_detail("siku-1"), "project_detail"),
            (lambda: server.construction_project_bidding_list("产业园"), "project_bidding"),
            (lambda: server.construction_project_contract_list("siku-1"), "project_contract"),
        ]
        for invoke, route in cases:
            with self.subTest(route=route), patch.object(server, "call_api", return_value={"resultList": [], "total": 0}) as call:
                invoke()
            self.assertEqual(call.call_args.args[0], server.PRODUCT_IDS[route])

    def test_drawing_review_and_permit_projection(self) -> None:
        upstream = {
            "constructionTotal": 2,
            "constructionList": [
                {"projectName": "项目", "censorNum": "审查-1", "constructionPermitNum": "许可-1"},
                {"projectName": "项目", "censorNum": "", "constructionPermitNum": "许可-2"},
            ],
        }
        with patch.object(server, "call_api", return_value=upstream):
            reviews = server.construction_project_drawing_review_list("siku-1")
            permits = server.construction_project_permit_list("siku-1")
        self.assertEqual(reviews["total"], 1)
        self.assertEqual(reviews["resultList"][0]["censorNum"], "审查-1")
        self.assertEqual(permits["total"], 2)

    def test_completion_records_are_merged_with_type(self) -> None:
        upstream = {
            "completionRecordCount": 1,
            "completionRecordList": [{"id": "record"}],
            "completionAcceptanceCount": 1,
            "completionAcceptanceList": [{"id": "acceptance"}],
        }
        with patch.object(server, "call_api", return_value=upstream):
            result = server.construction_project_completion_list("siku-1")
        self.assertEqual(result["total"], 2)
        self.assertEqual({item["recordType"] for item in result["resultList"]}, {"completion_record", "completion_acceptance"})
