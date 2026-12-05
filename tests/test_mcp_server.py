import asyncio
import importlib.util
import math
import os
from pathlib import Path
from unittest import TestCase
from unittest.mock import Mock, patch

SERVER_PATH = Path(__file__).parents[1] / "server" / "mcp_server.py"
SPEC = importlib.util.spec_from_file_location("construction_mcp_server", SERVER_PATH)
assert SPEC and SPEC.loader
server = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(server)


EXPECTED_PRODUCT_IDS = {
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

EXPECTED_TOOL_NAMES = {
    "construction_enterprise_search",
    "construction_enterprise_project_list",
    "construction_enterprise_engineering_project_list",
    "construction_enterprise_qualification_list",
    "construction_qualification_search",
    "construction_random_inspection_list",
    "construction_registered_staff_overview",
    "construction_registered_staff_list",
    "construction_registered_staff_detail",
    "construction_project_search",
    "construction_project_bidding_search",
    "construction_project_contract_search",
    "construction_project_permit_search",
    "construction_project_completion_search",
    "construction_project_detail",
    "construction_project_contract_list",
    "construction_project_drawing_review_list",
    "construction_project_technical_staff_list",
    "construction_project_standard_violation_list",
    "construction_project_permit_list",
    "construction_project_completion_list",
}


class ContractTests(TestCase):
    def test_registered_tools_and_annotations(self) -> None:
        tools = asyncio.run(server.mcp.list_tools())
        self.assertEqual(server.mcp.name, "建筑报建全流程监控")
        self.assertEqual(len(tools), 21)
        self.assertEqual({tool.name for tool in tools}, EXPECTED_TOOL_NAMES)
        for tool in tools:
            self.assertEqual((tool.outputSchema or {}).get("type"), "object")
            self.assertTrue(tool.annotations.readOnlyHint)
            self.assertFalse(tool.annotations.destructiveHint)
            self.assertTrue(tool.annotations.idempotentHint)
            self.assertTrue(tool.annotations.openWorldHint)
            self.assertGreaterEqual(len(tool.description or ""), 50)

    def test_product_ids_match_construction_bigdata_catalog(self) -> None:
        self.assertEqual(len(server.PRODUCT_IDS), 21)
        self.assertEqual(server.PRODUCT_IDS, EXPECTED_PRODUCT_IDS)
        self.assertNotIn("66bf124bf134a4c21b4fc34c", server.PRODUCT_IDS.values())
        self.assertEqual(server.PRODUCT_IDS["project_bidding_search"], "6707813f7427e966078e39d1")
        self.assertEqual(server.PRODUCT_IDS["project_drawing_review"], "6b0ed449a9f57784ecced294")
        self.assertEqual(server.PRODUCT_IDS["project_technical_staff"], "6b0ed415a9f57784ecced28e")
        self.assertEqual(server.PRODUCT_IDS["project_standard_violation"], "6b0ed22da9f57784ecced262")

    def test_missing_credentials_blocks_http(self) -> None:
        with patch.dict(os.environ, {}, clear=True), patch.object(server.requests, "post") as post:
            result = server.call_api("product", {})
        self.assertEqual(result, {"error": "INTEGRATOR_ID 未配置"})
        post.assert_not_called()

    def test_gateway_business_error_is_not_masked_by_null_data(self) -> None:
        response = Mock(status_code=200)
        response.json.return_value = {"code": "11014", "msgCN": "产品不存在", "data": None}
        credentials = {
            "INTEGRATOR_ID": "integrator",
            "SECRET_ID": "secret-id",
            "SECRET_KEY": "secret-key",
        }
        with (
            patch.dict(os.environ, credentials, clear=True),
            patch.object(server.requests, "post", return_value=response),
        ):
            result = server.call_api("product", {})
        self.assertEqual(result, {"error": "产品不存在", "code": "11014"})

    def test_empty_business_response_is_normalized(self) -> None:
        response = Mock(status_code=200)
        response.json.return_value = {"code": "10001", "msgCN": "查询数据为空"}
        credentials = {
            "INTEGRATOR_ID": "integrator",
            "SECRET_ID": "secret-id",
            "SECRET_KEY": "secret-key",
        }
        with (
            patch.dict(os.environ, credentials, clear=True),
            patch.object(server.requests, "post", return_value=response),
        ):
            result = server.call_api("product", {})
        self.assertEqual(result, {"total": 0, "resultList": []})

    def test_backend_envelope_and_pagination_are_normalized(self) -> None:
        wrapped = {"stat": 1, "data": {"dataList": [{"id": 1}], "dataTotal": 3}}
        self.assertEqual(server._normalize_paged(wrapped), {"total": 3, "resultList": [{"id": 1}]})
        self.assertEqual(
            server._normalize_single({"stat": 1, "data": {"id": 1}}),
            {"total": 1, "resultList": [{"id": 1}]},
        )
        self.assertEqual(
            server._normalize_single({"stat": 1, "data": {}}),
            {"total": 0, "resultList": []},
        )

    def test_validation_guards_block_invalid_inputs(self) -> None:
        self.assertEqual(server._pagination_error(0, 10)["parameter"], "pageIndex")
        self.assertEqual(server._pagination_error(1, 11)["parameter"], "pageSize")
        self.assertEqual(server._pagination_error(True, 10)["parameter"], "pageIndex")
        self.assertEqual(server._pagination_error(1, False)["parameter"], "pageSize")

        self.assertEqual(
            server._number_range_error(100, 50, "minTotalArea", "maxTotalArea")["parameter"],
            "minTotalArea",
        )
        self.assertEqual(
            server._number_range_error(math.nan, 50, "minTotalArea", "maxTotalArea")["parameter"],
            "minTotalArea",
        )
        self.assertEqual(
            server._number_range_error(True, 50, "minTotalArea", "maxTotalArea")["parameter"],
            "minTotalArea",
        )

        self.assertEqual(
            server._date_error("2025/01/01", "signingStartDate")["parameter"],
            "signingStartDate",
        )
        self.assertEqual(
            server._date_error("2025-02-30", "signingStartDate")["parameter"],
            "signingStartDate",
        )
        self.assertEqual(
            server._date_range_error(
                "2025-01-01",
                None,
                "biddingWinningStartTime",
                "biddingWinningEndTime",
                require_both=True,
            )["parameter"],
            "biddingWinningEndTime",
        )
        self.assertEqual(
            server._date_range_error(
                "2025-05-01",
                "2025-01-01",
                "signingStartDate",
                "signingEndDate",
                require_both=True,
            )["parameter"],
            "signingStartDate",
        )
        self.assertIsNone(
            server._date_range_error(
                "2025-01-01",
                None,
                "certPublishStartTime",
                "certPublishEndTime",
                require_both=False,
            )
        )

        with patch.object(server, "call_api") as call:
            self.assertEqual(server.construction_enterprise_search("   ")["parameter"], "matchKeyword")
            self.assertEqual(server.construction_project_detail("")["parameter"], "sikuId")
            self.assertEqual(server.construction_registered_staff_detail(" ")["parameter"], "certStaffId")
        call.assert_not_called()


class RoutingTests(TestCase):
    def test_enterprise_and_staff_routes(self) -> None:
        with patch.object(
            server,
            "call_api",
            return_value={"total": 1, "resultList": [{"name": "企业A全称"}]},
        ) as call:
            result = server.construction_enterprise_search(" 企业A ", pageSize=5)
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
                pageSize=10,
            )
        self.assertEqual(result["resultList"][0]["_id"], "project-1")
        call.assert_called_once_with(
            server.PRODUCT_IDS["enterprise_projects"],
            {
                "matchKeyword": "enterprise-1",
                "keywordType": "nameId",
                "pageIndex": 2,
                "pageSize": 10,
            },
        )

        with patch.object(
            server,
            "call_api",
            return_value={"total": 1, "resultList": [{"certId": "D100001"}]},
        ) as call:
            result = server.construction_enterprise_qualification_list("企业A", pageIndex=1, pageSize=5)
        self.assertEqual(result["resultList"][0]["certId"], "D100001")
        call.assert_called_once_with(
            server.PRODUCT_IDS["enterprise_qualifications"],
            {"matchKeyword": "企业A", "keywordType": "name", "pageIndex": 1, "pageSize": 5},
        )

        with patch.object(
            server,
            "call_api",
            return_value={"certStaffMajorStats": [{"type": "房建", "count": 3}], "certStaffTypeStats": []},
        ) as call:
            overview = server.construction_registered_staff_overview("企业A", keywordType="name")
        self.assertEqual(overview["total"], 1)
        self.assertEqual(overview["resultList"][0]["certStaffMajorStats"][0]["count"], 3)
        call.assert_called_once_with(
            server.PRODUCT_IDS["registered_staff_overview"],
            {"matchKeyword": "企业A", "keywordType": "name"},
        )

        with patch.object(
            server,
            "call_api",
            return_value={"total": 1, "resultList": [{"certStaffId": "staff-1"}]},
        ) as call:
            staff_list = server.construction_registered_staff_list("企业A", pageSize=8)
        self.assertEqual(staff_list["resultList"][0]["certStaffId"], "staff-1")
        call.assert_called_once_with(
            server.PRODUCT_IDS["registered_staff_list"],
            {"matchKeyword": "企业A", "keywordType": "name", "pageIndex": 1, "pageSize": 8},
        )

        with patch.object(
            server,
            "call_api",
            return_value={"name": "张工", "certEntName": "企业A"},
        ) as call:
            staff_detail = server.construction_registered_staff_detail(" staff-1 ")
        self.assertEqual(staff_detail, {"total": 1, "resultList": [{"name": "张工", "certEntName": "企业A"}]})
        call.assert_called_once_with(
            server.PRODUCT_IDS["registered_staff_detail"],
            {"matchKeyword": "staff-1"},
        )

    def test_qualification_search_validation_and_route(self) -> None:
        with patch.object(server, "call_api") as call:
            invalid_capital = server.construction_qualification_search(
                minRegCapitalRmb=5000, maxRegCapitalRmb=1000
            )
            invalid_scope = server.construction_qualification_search(param=9)  # type: ignore[arg-type]
        self.assertEqual(invalid_capital["parameter"], "minRegCapitalRmb")
        self.assertEqual(invalid_scope["parameter"], "param")
        call.assert_not_called()

        with patch.object(
            server,
            "call_api",
            return_value={"total": 1, "resultList": [{"enterpriseName": "企业A"}]},
        ) as call:
            result = server.construction_qualification_search(
                certNameList="建筑业企业资质,施工总承包,建筑工程施工总承包,特级",
                param=1,
                address="广东省,广州市",
                minRegCapitalRmb=1000,
                maxRegCapitalRmb=50000,
                certPublishStartTime="2024-01-01",
                pageSize=5,
            )
        self.assertEqual(result["total"], 1)
        call.assert_called_once()
        self.assertEqual(call.call_args.args[0], server.PRODUCT_IDS["qualification_search"])
        self.assertEqual(call.call_args.args[1]["param"], 1)
        self.assertEqual(call.call_args.args[1]["certPublishStartTime"], "2024-01-01")

    def test_siku_five_search_routes_and_paired_date_guards(self) -> None:
        cases = [
            (
                lambda: server.construction_project_search(projectNameInclude="产业园"),
                "project_search",
            ),
            (
                lambda: server.construction_project_bidding_search(
                    projectNameInclude="产业园",
                    minWinningVolume=100,
                    maxWinningVolume=5000,
                    biddingWinningStartTime="2025-01-01",
                    biddingWinningEndTime="2025-12-31",
                    minArea=1000,
                    maxArea=20000,
                ),
                "project_bidding_search",
            ),
            (
                lambda: server.construction_project_contract_search(
                    projectNameInclude="产业园",
                    minContractAmount=500,
                    maxContractAmount=5000,
                    signingStartDate="2025-01-01",
                    signingEndDate="2025-12-31",
                ),
                "project_contract_search",
            ),
            (
                lambda: server.construction_project_permit_search(
                    projectNameInclude="产业园",
                    releaseCertStartTime="2025-01-01",
                    releaseCertEndTime="2025-12-31",
                    minArea=100,
                    maxArea=5000,
                    minSpan=10,
                    maxSpan=80,
                    minLength=50,
                    maxLength=500,
                ),
                "project_permit_search",
            ),
            (
                lambda: server.construction_project_completion_search(
                    projectNameInclude="产业园",
                    minActualCost=100,
                    maxActualCost=3000,
                    completionAcceptanceRecordStartDate="2025-01-01",
                    completionAcceptanceRecordEndDate="2025-12-31",
                    minActualArea=500,
                    maxActualArea=10000,
                ),
                "project_completion_search",
            ),
        ]
        for invoke, route in cases:
            with (
                self.subTest(route=route),
                patch.object(server, "call_api", return_value={"resultList": [], "total": 0}) as call,
            ):
                result = invoke()
            self.assertEqual(result, {"total": 0, "resultList": []})
            self.assertEqual(call.call_args.args[0], server.PRODUCT_IDS[route])

        with patch.object(server, "call_api") as call:
            err_bid = server.construction_project_bidding_search(biddingWinningStartTime="2025-01-01")
            err_contract = server.construction_project_contract_search(signingEndDate="2025-12-31")
            err_permit = server.construction_project_permit_search(releaseCertStartTime="2025-01-01")
            err_comp = server.construction_project_completion_search(
                completionAcceptanceRecordStartDate="2025-05-01",
                completionAcceptanceRecordEndDate="2025-01-01",
            )
        self.assertEqual(err_bid["parameter"], "biddingWinningEndTime")
        self.assertEqual(err_contract["parameter"], "signingStartDate")
        self.assertEqual(err_permit["parameter"], "releaseCertEndTime")
        self.assertEqual(err_comp["parameter"], "completionAcceptanceRecordStartDate")
        call.assert_not_called()

    def test_siku_detail_and_contract_routes(self) -> None:
        with patch.object(server, "call_api", return_value={"projectName": "产业园项目"}) as call:
            detail = server.construction_project_detail(" siku-1 ")
        self.assertEqual(detail, {"total": 1, "resultList": [{"projectName": "产业园项目"}]})
        call.assert_called_once_with(server.PRODUCT_IDS["project_detail"], {"matchKeyword": "siku-1"})

        with patch.object(
            server,
            "call_api",
            return_value={"total": 1, "resultList": [{"contractId": "c-1"}]},
        ) as call:
            contracts = server.construction_project_contract_list("siku-1", pageIndex=1, pageSize=5)
        self.assertEqual(contracts["total"], 1)
        call.assert_called_once_with(
            server.PRODUCT_IDS["project_contract"],
            {"matchKeyword": "siku-1", "pageIndex": 1, "pageSize": 5},
        )

    def test_non_paginated_upstream_domain_lists_and_aliases(self) -> None:
        cases = [
            (
                lambda: server.construction_enterprise_engineering_project_list("企业A", pageIndex=2, pageSize=1),
                "enterprise_engineering_projects",
                {"matchKeyword": "企业A", "keywordType": "name"},
                "epProjectList",
                "epProjectCount",
            ),
            (
                lambda: server.construction_random_inspection_list("企业A", pageIndex=2, pageSize=1),
                "random_inspections",
                {"matchKeyword": "企业A", "keywordType": "name"},
                "verifyList",
                "verifyCount",
            ),
            (
                lambda: server.construction_project_drawing_review_list("siku-1", pageIndex=2, pageSize=1),
                "project_drawing_review",
                {"matchKeyword": "siku-1"},
                "projectCensorList",
                "projectCensorCount",
            ),
            (
                lambda: server.construction_project_technical_staff_list("siku-1", pageIndex=2, pageSize=1),
                "project_technical_staff",
                {"matchKeyword": "siku-1"},
                "projectUserList",
                "projectUserCount",
            ),
            (
                lambda: server.construction_project_standard_violation_list("siku-1", pageIndex=2, pageSize=1),
                "project_standard_violation",
                {"matchKeyword": "siku-1"},
                "projectErrList",
                "projectErrCount",
            ),
            (
                lambda: server.construction_project_permit_list("siku-1", pageIndex=2, pageSize=1),
                "project_permit",
                {"matchKeyword": "siku-1"},
                "constructionList",
                "constructionTotal",
            ),
        ]
        for invoke, route, expected_params, list_key, count_key in cases:
            upstream = {count_key: 2, list_key: [{"idx": 1}, {"idx": 2}]}
            with self.subTest(route=route, mode="domain"), patch.object(
                server, "call_api", return_value=upstream
            ) as call:
                result = invoke()
            call.assert_called_once_with(server.PRODUCT_IDS[route], expected_params)
            self.assertEqual(result, {"total": 2, "resultList": [{"idx": 2}]})

            alias_upstream = {"total": 2, "resultList": [{"idx": 1}, {"idx": 2}]}
            with self.subTest(route=route, mode="alias"), patch.object(
                server, "call_api", return_value=alias_upstream
            ):
                alias_result = invoke()
            self.assertEqual(alias_result, {"total": 2, "resultList": [{"idx": 2}]})

    def test_completion_records_are_merged_with_type_and_empty_compatible(self) -> None:
        upstream = {
            "completionRecordCount": 1,
            "completionRecordList": [{"id": "record"}],
            "completionAcceptanceCount": 1,
            "completionAcceptanceList": [{"id": "acceptance"}],
        }
        with patch.object(server, "call_api", return_value=upstream) as call:
            result = server.construction_project_completion_list("siku-1", pageIndex=1, pageSize=10)
        call.assert_called_once_with(server.PRODUCT_IDS["project_completion"], {"matchKeyword": "siku-1"})
        self.assertEqual(result["total"], 2)
        self.assertEqual(
            {item["recordType"] for item in result["resultList"]},
            {"completion_record", "completion_acceptance"},
        )

        with patch.object(server, "call_api", return_value={"total": 0, "resultList": []}):
            empty_result = server.construction_project_completion_list("siku-1")
        self.assertEqual(empty_result, {"total": 0, "resultList": []})
