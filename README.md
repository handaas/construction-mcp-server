# 建筑报建全流程监控

[该 MCP 服务封装《建筑大数据》专题全部 20 个建筑接口与企业关键词检索入口，共提供 21 个只读工具，覆盖企业建筑资信核查、四库建筑项目多维检索以及项目报建全流程穿透查询。](https://www.handaas.com/)

## 主要功能

- **企业资信、资质与注册人员（9 个工具）**：支持企业简称/关键词确认、四库工程项目明细、企业参与工程项目概况、企业持证清单、18 参数全国建筑资质筛查、建筑双随机抽查，以及企业注册人员专业/类别分布概况、注册人员明细和个人执业业绩详情。
- **四库建筑项目多维检索（5 个工具）**：分别围绕项目基础属性、标讯信息、合同登记、施工许可和竣工验收 5 个核心阶段进行多维条件筛选，并输出四库项目 `_id` 供全流程穿透。
- **报建全流程穿透与图审合规（7 个工具）**：基于项目 `_id`（即 `sikuId`）逐项核查建筑工程项目详情、项目合同明细、独立施工图审查信息（含消防/人防/一次审查）、施工图专业技术人员名单、违反强制性标准情况、施工许可明细与竣工备案/验收信息。

> 本服务全量只读查询，共 **21 个 Tool 一一对应 21 个 HandaaS 数据产品**；所有分页工具的 `pageSize` 默认值和上限均统一为 `10`。

## 工具速览（共 21 个）

| 序号 | Tool 名称 | 对应上游产品 | Product ID | 所属模块 | 关键入参 / 关联 ID | 分页支持 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `construction_enterprise_search` | 关键词查询企业 | `675cea1f0e009a9ea37edaa1` | 企业与人员 | `matchKeyword`（简称/名称/关键词） | 上游分页（最大 10） |
| 2 | `construction_enterprise_project_list` | 建筑工程项目明细 | `66aba795520b164ce252e5e7` | 企业与人员 | `matchKeyword`、`keywordType` | 上游分页（最大 10） |
| 3 | `construction_enterprise_engineering_project_list` | 企业工程项目 | `66d5b7e0537c3f61d646c352` | 企业与人员 | `matchKeyword`、`keywordType` | 本地分页切片（最大 10） |
| 4 | `construction_enterprise_qualification_list` | 建筑资质证书 | `669e5c3f4010ee49f06aeda2` | 企业与人员 | `matchKeyword`、`keywordType` | 上游分页（最大 10） |
| 5 | `construction_qualification_search` | 建筑资质查询 | `670784f00d02f5e7bdb535cf` | 企业与人员 | `certNameList`、`param`、`address` 等 18 参 | 上游分页（最大 10） |
| 6 | `construction_random_inspection_list` | 建筑双随机抽查 | `66bc9fdfac7a710765015e9f` | 企业与人员 | `matchKeyword`、`keywordType` | 本地分页切片（最大 10） |
| 7 | `construction_registered_staff_overview` | 企业注册人员概况 | `66c33eff3c0917a9a02feb92` | 企业与人员 | `matchKeyword`、`keywordType` | 无分页（单对象包装） |
| 8 | `construction_registered_staff_list` | 企业注册人员明细 | `66ed53be15858a879f4022f1` | 企业与人员 | `matchKeyword`、`keywordType` | 上游分页（最大 10） |
| 9 | `construction_registered_staff_detail` | 注册人员详情 | `66ed53be15858a879f4023f3` | 企业与人员 | `certStaffId`（来自工具 8） | 无分页（单对象包装） |
| 10 | `construction_project_search` | 建筑项目查询 | `6707813f7427e966078e39ab` | 四库项目检索 | 14 项项目基础/规模条件 | 上游分页（最大 10） |
| 11 | `construction_project_bidding_search` | 建筑项目标讯信息查询 | `6707813f7427e966078e39d1` | 四库项目检索 | 基础条件 + 标讯金额/面积/中标日期 | 上游分页（最大 10） |
| 12 | `construction_project_contract_search` | 建筑项目合同登记查询 | `6707813f7427e966078e3951` | 四库项目检索 | 基础条件 + 合同金额/签订日期 | 上游分页（最大 10） |
| 13 | `construction_project_permit_search` | 建筑项目施工许可查询 | `6707813f7427e966078e397b` | 四库项目检索 | 基础条件 + 合同额/施工规模/许可日期 | 上游分页（最大 10） |
| 14 | `construction_project_completion_search` | 建筑项目竣工验收查询 | `6707813f7427e966078e39fd` | 四库项目检索 | 基础条件 + 造价/竣工规模/竣工日期 | 上游分页（最大 10） |
| 15 | `construction_project_detail` | 建筑工程项目详情 | `66aba795520b164ce252e5f3` | 全流程穿透 | `sikuId`（来自项目 `_id`） | 无分页（单对象包装） |
| 16 | `construction_project_contract_list` | 建筑业项目合同信息 | `66aba795520b164ce252e60d` | 全流程穿透 | `sikuId`（来自项目 `_id`） | 上游分页（最大 10） |
| 17 | `construction_project_drawing_review_list` | 施工图审查信息 | `6b0ed449a9f57784ecced294` | 全流程穿透 | `sikuId`（来自项目 `_id`） | 本地分页切片（最大 10） |
| 18 | `construction_project_technical_staff_list` | 专业技术人员名单 | `6b0ed415a9f57784ecced28e` | 全流程穿透 | `sikuId`（来自项目 `_id`） | 本地分页切片（最大 10） |
| 19 | `construction_project_standard_violation_list` | 违反强制性标准情况 | `6b0ed22da9f57784ecced262` | 全流程穿透 | `sikuId`（来自项目 `_id`） | 本地分页切片（最大 10） |
| 20 | `construction_project_permit_list` | 建筑项目施工许可明细 | `66e101f2963ba1ee6fbfc79d` | 全流程穿透 | `sikuId`（来自项目 `_id`） | 本地分页切片（最大 10） |
| 21 | `construction_project_completion_list` | 建筑业项目竣工信息 | `66aba795520b164ce252e623` | 全流程穿透 | `sikuId`（来自项目 `_id`） | 合并列表本地切片（最大 10） |

## 环境要求

- Python 3.10+
- 依赖包：`python-dotenv`、`requests`、`mcp`（见 [`requirements.txt`](requirements.txt)）

## 本地快速启动

### 1. 克隆项目

```bash
git clone https://github.com/handaas/construction-mcp-server.git
cd construction-mcp-server
```

### 2. 创建虚拟环境并安装依赖

```bash
python -m venv mcp_env && source mcp_env/bin/activate
pip install -r requirements.txt
```

### 3. 环境配置

复制环境变量模板并填写对接器凭据：

```bash
cp .env.example .env
```

编辑 `.env` 文件：

```env
INTEGRATOR_ID=your_integrator_id
SECRET_ID=your_secret_id
SECRET_KEY=your_secret_key
HANDAAS_REQUEST_TIMEOUT=30
FASTMCP_PORT=8000
```

- `HANDAAS_REQUEST_TIMEOUT`：可选，上游请求超时秒数，默认 `30`。
- `FASTMCP_PORT`：可选，本地 HTTP/SSE 监听端口，默认 `8000`；默认 `8000` 端口被占用时可修改为 `8001` 等未占用端口。
- 进程环境变量优先级高于 `.env`；服务自动读取项目根目录 `.env`，即使从其他工作目录启动 `stdio` 也可正常加载。

### 4. 启动服务

支持 `stdio`（默认）、`sse` 和 `streamable-http` 三种方式：

```bash
# Streamable HTTP（默认端口 8000，端点 http://127.0.0.1:8000/mcp）
python server/mcp_server.py streamable-http

# 或使用启动脚本（省略参数默认 streamable-http）
./start_mcp_server.sh streamable-http
./start_mcp_server.sh stdio
```

### 5. Cursor / Cherry Studio MCP 配置（Streamable HTTP）

```json
{
  "mcpServers": {
    "construction-mcp-server": {
      "type": "streamableHttp",
      "url": "http://127.0.0.1:8000/mcp"
    }
  }
}
```

## STDIO 版安装部署

### 方式一：直接通过虚拟环境 Python 拉起（推荐）

将 `{workdir}` 替换为 `construction-mcp-server` 目录的绝对路径：

```json
{
  "mcpServers": {
    "construction-mcp-server": {
      "command": "{workdir}/mcp_env/bin/python",
      "args": ["{workdir}/server/mcp_server.py", "stdio"],
      "env": {
        "INTEGRATOR_ID": "your_integrator_id",
        "SECRET_ID": "your_secret_id",
        "SECRET_KEY": "your_secret_key"
      }
    }
  }
}
```

### 方式二：使用 `uv run mcp run`

```json
{
  "mcpServers": {
    "construction-mcp-server": {
      "command": "uv",
      "args": ["run", "mcp", "run", "{workdir}/server/mcp_server.py"],
      "env": {
        "PATH": "{workdir}/mcp_env/bin:$PATH",
        "PYTHONPATH": "{workdir}/mcp_env",
        "INTEGRATOR_ID": "your_integrator_id",
        "SECRET_ID": "your_secret_id",
        "SECRET_KEY": "your_secret_key"
      }
    }
  }
}
```

## 使用官方 Remote 服务

### 直接配置 Cursor / Cherry Studio

```json
{
  "mcpServers": {
    "construction-mcp-server": {
      "type": "streamableHttp",
      "url": "https://mcp.handaas.com/construction/construction_bigdata?token={token}"
    }
  }
}
```

> **提示**：`INTEGRATOR_ID`、`SECRET_ID`、`SECRET_KEY` 及 Remote `token` 均需登录 <https://www.handaas.com/> 注册并开通对应产品后获取；切勿将真实凭据或带 token 的链接提交到仓库。

## 推荐调用链路

### 链路 1：企业维度建筑资信全穿透

1. 用户仅提供企业简称或品牌词时，先调用 `construction_enterprise_search` 确认企业全称、`nameId` 或统一社会信用代码。
2. 按需并发或分步查询该企业的：
   - 四库项目明细：`construction_enterprise_project_list`（返回项目 `_id` 可直接作 `sikuId`）
   - 企业工程项目概况：`construction_enterprise_engineering_project_list`
   - 企业持证清单：`construction_enterprise_qualification_list`
   - 双随机抽查合规记录：`construction_random_inspection_list`
   - 注册人员结构与名单：`construction_registered_staff_overview`、`construction_registered_staff_list`

### 链路 2：四库项目多维发现 → `sikuId` 报建全流程穿透

1. 按业务问题选择对应阶段检索工具获取候选项目 `_id`：
   - 通用项目属性/面积/用途：`construction_project_search`
   - 标讯金额与中标日期：`construction_project_bidding_search`
   - 合同金额与签订日期：`construction_project_contract_search`
   - 施工许可日期与施工面积/跨度/长度：`construction_project_permit_search`
   - 竣工日期、造价与实际竣工面积：`construction_project_completion_search`
2. 取出检索结果中的项目 `_id`，将其作为 `sikuId` 传入全流程明细工具：`construction_project_detail`、`construction_project_contract_list`、`construction_project_drawing_review_list`、`construction_project_technical_staff_list`、`construction_project_standard_violation_list`、`construction_project_permit_list`、`construction_project_completion_list`。

### 链路 3：资质条件反查企业 → 注册人员背调

1. 调用 `construction_qualification_search` 按资质类别及等级、地区和注册资本筛选持证企业，获取 `enterpriseName`、`nameId` 或 `socialCreditCode`。
2. 调用 `construction_registered_staff_list` 查询目标企业的注册人员明细，获取人员 `certStaffId`（部分网关返回别名 `_id`）。
3. 将 `certStaffId` 传入 `construction_registered_staff_detail` 查询个人注册单位、证书明细、个人工程业绩和求职信息。

### 链路 4：施工图审查合规深挖

1. 通过项目 `_id` 调用 `construction_project_drawing_review_list` 获取施工图审查合格书编号、审查机构、一次审查结论及消防/人防审查信息。
2. 同一个 `sikuId` 继续调用 `construction_project_technical_staff_list` 核查图审关联专业技术人员与所属单位分工，并调用 `construction_project_standard_violation_list` 核查违反强制性标准的记录、涉及人员/单位与整改结果。

## 统一响应与参数约定

### 响应格式与错误结构

所有 21 个工具均返回统一的对象结构（`total` 与 `resultList`）；未命中时返回 `{"total": 0, "resultList": []}`：

```json
{
  "total": 1,
  "resultList": [
    {
      "_id": "synthetic-siku-id",
      "projectName": "示例建筑工程项目",
      "totalInvestment": 12000.0
    }
  ]
}
```

参数校验失败、未配置凭据或网关异常时返回包含 `error` 的对象（校验失败还会附带 `parameter` 字段）：

```json
{
  "error": "biddingWinningStartTime 与 biddingWinningEndTime 需要同时传参",
  "parameter": "biddingWinningEndTime"
}
```

### 跨接口金额单位对照

不同上游接口的金额字段单位并不一致，汇总分析或跨表对比时切勿直接相加：

| 工具 / 字段 | 参数方向 | 单位 | 说明 |
| --- | --- | --- | --- |
| `construction_qualification_search`（`minRegCapitalRmb` / `maxRegCapitalRmb`） | 入参 | **万元** | 响应 `regCapitalRmb` 为浮点数值，保留上游原值 |
| `construction_registered_staff_detail`（`grossInvestment`） | 出参 | **万元** | 建筑业绩面积 `grossArea` 单位为平方米 |
| 四库检索 5 个工具（`totalInvestment` 筛选枚举） | 入参 | **分档枚举** | `5000万内`、`5000万-1亿`、`1亿-10亿`、`10亿以上` |
| 四库检索 5 个工具（`minWinningVolume`/`minContractAmount`/`minActualCost` 等） | 入参 | **万元** | 与标讯、合同、造价最大值参数同口径 |
| 四库检索 5 个工具响应 `resultList.totalInvestment` | 出参 | **万元** | 与企业项目明细出参单位不同，注意区分 |
| `construction_enterprise_project_list` 响应 `totalInvestment` | 出参 | **元** | 与四库详情接口同为元 |
| `construction_project_detail` 响应 `totalInvestment` | 出参 | **元** | `totalArea` 为平方米 |
| `construction_project_permit_list` 响应 `contractAmount` | 出参 | **万元（标注）** | 对象含 `coinType`、`origin`、`unit`、`value` |
| `construction_project_contract_list` 响应 `contractAmount`、`construction_project_completion_list` 响应 `actualCost` | 出参 | **元（对象含 `unit`）** | 以对象内实际 `unit` 与 `coinType` 为准 |

### 日期格式与成对传参规则

所有日期筛选参数统一使用 `YYYY-MM-DD` 格式，但两类接口传参要求不同：

- **必须成对同时传参**（只传开始或只传结束会被参数校验拦截，报错提示缺失另一边界）：
  - `construction_project_bidding_search`：`biddingWinningStartTime` + `biddingWinningEndTime`
  - `construction_project_contract_search`：`signingStartDate` + `signingEndDate`
  - `construction_project_permit_search`：`releaseCertStartTime` + `releaseCertEndTime`
  - `construction_project_completion_search`：`completionAcceptanceRecordStartDate` + `completionAcceptanceRecordEndDate`
- **支持单边或双边传参**：
  - `construction_qualification_search`：`certPublishStartTime` / `certPublishEndTime`、`certExpireStartTime` / `certExpireEndTime`

### 工程用途（`use`）标准附表（29 项）

四库项目检索系列工具的 `use` 参数支持多选，多个值之间用英文逗号 `,` 分隔（如 `"公共建筑,旅游建筑"`）：

| | | | | |
| --- | --- | --- | --- | --- |
| `居住建筑` | `旅游建筑` | `商住楼` | `轨道交通` | `房屋建筑` |
| `居住建筑配套工程` | `公共建筑` | `办公建筑` | `商业建筑` | `科教文卫建筑` |
| `交通运输类` | `通信建筑` | `公共建筑配套工程` | `农业建筑` | `农业建筑配套工程` |
| `工业建筑` | `工业建筑配套工程` | `给水` | `排水` | `热力` |
| `综合管廊` | `桥梁` | `园林绿化` | `环境卫生` | `公共交通` |
| `隧道` | `燃气` | `道路` | `其他` | |

---

## 可用工具

### 1. construction_enterprise_search
- **功能**：关键词查询企业
- **Product ID**：`675cea1f0e009a9ea37edaa1`
- **参数**：
  - `matchKeyword`（必需）：企业简称、全称、品牌、产品、专利或统一社会信用代码关键词
  - `pageIndex`（可选）：页码，从 1 开始，默认 1
  - `pageSize`（可选）：每页条数，默认 10，最大 10
- **返回值**：`total`、`resultList`（含 `name`、`nameId`、`formerNames`、`legalRepresentative`、`enterpriseType`、`operStatus`、`foundTime`、`regCapitalValue`、`regCapitalCoinType`、`annualTurnover`、`address`、`homepage`、`catchReason`）

### 2. construction_enterprise_project_list
- **功能**：建筑工程项目明细
- **Product ID**：`66aba795520b164ce252e5e7`
- **参数**：
  - `matchKeyword`（必需）：企业全称、企业 ID、注册号或统一社会信用代码
  - `keywordType`（可选）：`name`（默认）、`nameId`、`regNumber`、`socialCreditCode`
  - `pageIndex`（可选）：页码，从 1 开始，默认 1
  - `pageSize`（可选）：每页条数，默认 10，最大 10
- **返回值**：`total`、`resultList`（含 `_id`（可作 `sikuId`）、`projectName`、`projectType`、`region`、`totalInvestment`（单位元））

### 3. construction_enterprise_engineering_project_list
- **功能**：企业工程项目
- **Product ID**：`66d5b7e0537c3f61d646c352`
- **说明**：上游无分页参数，本工具在服务端按 `pageIndex` 与 `pageSize` 本地分页切片（兼容网关 `epProjectList` 与 `resultList`）。
- **参数**：
  - `matchKeyword`（必需）：企业全称、企业 ID、注册号或统一社会信用代码
  - `keywordType`（可选）：`name`（默认）、`nameId`、`regNumber`、`socialCreditCode`
  - `pageIndex`（可选）：页码，默认 1
  - `pageSize`（可选）：每页条数，默认 10，最大 10
- **返回值**：`total`（原 `epProjectCount`）、`resultList`（含 `epBuildCorpName`、`epBuildCorpNameId`、`epProjectId`、`epProjectName`、`epProjectType`、`epRegion`）

### 4. construction_enterprise_qualification_list
- **功能**：建筑资质证书
- **Product ID**：`669e5c3f4010ee49f06aeda2`
- **参数**：
  - `matchKeyword`（必需）：企业全称、企业 ID、注册号或统一社会信用代码
  - `keywordType`（可选）：`name`（默认）、`nameId`、`regNumber`、`socialCreditCode`
  - `pageIndex`（可选）：页码，默认 1
  - `pageSize`（可选）：每页条数，默认 10，最大 10
- **返回值**：`total`、`resultList`（含 `certId`、`certType`、`certStatus`、`certAuthority`、`certPublishTime`、`certExpireTime`）

### 5. construction_qualification_search
- **功能**：建筑资质查询
- **Product ID**：`670784f00d02f5e7bdb535cf`
- **参数**（全部筛选条件均为可选）：
  - `certNameList`：资质类别及等级，单条内部采用英文逗号分隔层级，多选采用分号 `;` 分隔，示例：`"建筑业企业资质,施工总承包,电力工程施工总承包,特级;工程设计,工程设计专业资质,工程设计电力行业变电工程专业,甲级"`
  - `param`：多资质匹配范围整数枚举：`1`（同时具备）、`2`（包含任意）、`3`（有且仅有）
  - `certId`：证书 ID
  - `certAuthority`：发证机构
  - `enterpriseName`：企业名称
  - `address`：省市地区，类目采用英文逗号，多选采用分号，示例：`"广东省,广州市;福建省,厦门市"`
  - `addressValue`：详细地址包含关键词
  - `socialCreditCode`：统一社会信用代码
  - `legalRepresentative`：法定代表人
  - `enterpriseType`：公司类型，可具体到二级，英文逗号分隔，示例：`"民营,股份有限公司分公司(上市)"`
  - `minRegCapitalRmb` / `maxRegCapitalRmb`：注册资本区间（单位：万元）
  - `certPublishStartTime` / `certPublishEndTime`：发证日期区间（格式 `YYYY-MM-DD`，支持单边或双边传参）
  - `certExpireStartTime` / `certExpireEndTime`：截止日期区间（格式 `YYYY-MM-DD`，支持单边或双边传参）
  - `pageIndex`（默认 1）、`pageSize`（默认 10，最大 10）
- **返回值**：`total`、`resultList`（含 `enterpriseName`、`nameId`、`legalRepresentative`、`regCapitalRmb`、`socialCreditCode`、`enterpriseType`、`addressValue`、`certType`、`certId`、`certNameList`、`certAuthority`、`certPublishTime`、`certExpireTime`）

### 6. construction_random_inspection_list
- **功能**：建筑双随机抽查
- **Product ID**：`66bc9fdfac7a710765015e9f`
- **说明**：上游无分页参数（最多返回 100 条），本工具按 `pageIndex` 与 `pageSize` 本地分页切片。
- **参数**：
  - `matchKeyword`（必需）：企业全称、企业 ID、注册号或统一社会信用代码
  - `keywordType`（可选）：`name`（默认）、`nameId`、`regNumber`、`socialCreditCode`
  - `pageIndex`（可选）：页码，默认 1
  - `pageSize`（可选）：每页条数，默认 10，最大 10
- **返回值**：`total`（原 `verifyCount`）、`resultList`（含 `_id`、`qualificationNameList`、`verAnnouncementDate`、`resultAnnouncementDate`、`verProgress`、`conclusion`、`verSuggestion`）

### 7. construction_registered_staff_overview
- **功能**：企业注册人员概况
- **Product ID**：`66c33eff3c0917a9a02feb92`
- **参数**：
  - `matchKeyword`（必需）：企业全称、企业 ID、注册号或统一社会信用代码
  - `keywordType`（可选）：`name`（默认）、`nameId`、`regNumber`、`socialCreditCode`
- **返回值**：`total`、`resultList` 包装单个概况对象，含 `certStaffMajorStats`（专业统计列表：`type`、`count`、`ratio`）与 `certStaffTypeStats`（类别统计列表：`type`、`count`、`ratio`）

### 8. construction_registered_staff_list
- **功能**：企业注册人员明细
- **Product ID**：`66ed53be15858a879f4022f1`
- **参数**：
  - `matchKeyword`（必需）：企业全称、企业 ID、注册号或统一社会信用代码
  - `keywordType`（可选）：`name`（默认）、`nameId`、`regNumber`、`socialCreditCode`
  - `pageIndex`（可选）：页码，默认 1
  - `pageSize`（可选）：每页条数，默认 10，最大 10
- **返回值**：`total`、`resultList`（含 `certStaffId`（部分网关别名 `_id`，供 `construction_registered_staff_detail` 使用）、`certStaffName`、`certificateList`（`certStaffType`、`certStaffMajor`、`certStaffRegNumber`、`certExpireTime`））

### 9. construction_registered_staff_detail
- **功能**：注册人员详情
- **Product ID**：`66ed53be15858a879f4023f3`
- **参数**：
  - `certStaffId`（必需）：注册人员 ID，必须来自 `construction_registered_staff_list`
- **返回值**：`total`、`resultList` 包装单个人员详情对象，含 `name`、`gender`、`certEntName`、`certEntId`、`earliestRegDate`、`projectCount`、`grossArea`（平方米）、`grossInvestment`（万元）、`certInfoTotal`/`certInfoList`、`projectTotal`/`projectList`、`recruitInfoTotal`/`recruitInfoList`

---

#### 四库项目多维检索共同基础参数（工具 10–14 共享）

以下 14 个筛选条件 + 分页参数为工具 10–14 共同支持：
- `projectNameInclude` / `projectNameExclude`（可选）：项目名称包含词 / 不包含词
- `projectType`（可选）：`房屋建筑工程`、`市政工程`、`其他`
- `biddingWinner`（可选）：中标企业名称
- `totalInvestment`（可选）：`5000万内`、`5000万-1亿`、`1亿-10亿`、`10亿以上`
- `region`（可选）：省份名称（单选，如 `"广东省"`）
- `hasCompletionAcceptance`（可选）：竣工备案状态，枚举 `可以没有`、`必须有`
- `use`（可选）：工程用途，多选英文逗号分隔（详见工程用途附表）
- `constructionNature`（可选）：`新建`、`改建`、`扩建`、`恢复`、`迁建`、`拆除`、`其他`、`修缮`
- `dataGrade`（可选）：数据等级，`A`、`B`、`C`、`D`
- `minTotalArea` / `maxTotalArea`（可选）：总面积区间（平方米）
- `minTotalLength` / `maxTotalLength`（可选）：总长度区间（上游文档标注为平方米，数值按项目总长度筛选）
- `pageIndex`（默认 1）、`pageSize`（默认 10，最大 10）

**工具 10–14 共同返回值字段**：
`total`、`resultList`（含 `_id`（可作后续全流程工具的 `sikuId`）、`projectId`、`projectName`、`projectType`、`constructionNature`、`buildCorpName`、`buildCorpNameId`、`region`、`source`、`dataGrade`、`totalArea`（平方米）、`totalLength`（米）、`totalInvestment`（万）、`use`、`biddingCount`、`completionCount`、`constructionCount`、`constructionDrawingCount`）。

> **上游字段说明提示**：在 6707813f 系列上游接口文档中，`completionCount` 的中文名被标注为“合同登记信息数量”、`constructionDrawingCount` 的中文名被标注为“竣工验收数量”，存在文档标签错位；分析阶段数量时建议直接调用对应的合同/图审/竣工明细工具核实。

### 10. construction_project_search
- **功能**：建筑项目查询
- **Product ID**：`6707813f7427e966078e39ab`
- **参数**：仅上述 14 项四库共同基础筛选条件 + `pageIndex`、`pageSize`（共 16 个参数）。

### 11. construction_project_bidding_search
- **功能**：建筑项目标讯信息查询
- **Product ID**：`6707813f7427e966078e39d1`
- **参数**：14 项基础参数 + 6 项标讯专属筛选 + 分页（共 22 个参数）：
  - `minWinningVolume` / `maxWinningVolume`（可选）：招标金额区间（万元）
  - `biddingWinningStartTime` / `biddingWinningEndTime`（可选）：中标开始与结束日期（`YYYY-MM-DD`，**必须成对同时传参**）
  - `minArea` / `maxArea`（可选）：招标面积区间（平方米）

### 12. construction_project_contract_search
- **功能**：建筑项目合同登记查询
- **Product ID**：`6707813f7427e966078e3951`
- **参数**：14 项基础参数 + 4 项合同专属筛选 + 分页（共 20 个参数）：
  - `minContractAmount` / `maxContractAmount`（可选）：合同金额区间（万元）
  - `signingStartDate` / `signingEndDate`（可选）：合同签订开始与结束日期（`YYYY-MM-DD`，**必须成对同时传参**）

### 13. construction_project_permit_search
- **功能**：建筑项目施工许可查询
- **Product ID**：`6707813f7427e966078e397b`
- **参数**：14 项基础参数 + 10 项施工许可专属筛选 + 分页（共 26 个参数）：
  - `minContractAmount` / `maxContractAmount`（可选）：合同金额区间（万元）
  - `releaseCertStartTime` / `releaseCertEndTime`（可选）：施工许可开始与结束日期（`YYYY-MM-DD`，**必须成对同时传参**）
  - `minArea` / `maxArea`（可选）：施工面积区间（平方米）
  - `minSpan` / `maxSpan`（可选）：施工跨度区间（米）
  - `minLength` / `maxLength`（可选）：施工长度区间（米）

### 14. construction_project_completion_search
- **功能**：建筑项目竣工验收查询
- **Product ID**：`6707813f7427e966078e39fd`
- **参数**：14 项基础参数 + 10 项竣工验收专属筛选 + 分页（共 26 个参数）：
  - `minActualCost` / `maxActualCost`（可选）：造价金额区间（万元）
  - `completionAcceptanceRecordStartDate` / `completionAcceptanceRecordEndDate`（可选）：竣工开始与结束日期（`YYYY-MM-DD`，**必须成对同时传参**）
  - `minActualArea` / `maxActualArea`（可选）：竣工面积区间（平方米）
  - `minSpan` / `maxSpan`（可选）：竣工跨度区间（米）
  - `minLength` / `maxLength`（可选）：竣工长度区间（米）

---

### 15. construction_project_detail
- **功能**：建筑工程项目详情
- **Product ID**：`66aba795520b164ce252e5f3`
- **参数**：
  - `sikuId`（必需）：四库项目 ID，来自项目检索或企业建筑工程项目明细的 `_id`
- **返回值**：`total`、`resultList` 包装单个项目详情对象（含 `projectName`、`projectId`、`provincialPrjId`、`projectType`、`constructionNature`、`constructionScale`、`use`、`buildCorpName`、`buildCorpNameId`、`capitalSource`、`nationalPercentage`、`totalArea`（平方米）、`totalInvestment`（元）、`plannedBeginTime`、`plannedEndTime`、`buildPlanNum`、`projectPlanNum`、`region`、`enterpriseDirectorList`（参建单位及负责人，最多 50 条））

### 16. construction_project_contract_list
- **功能**：建筑业项目合同信息
- **Product ID**：`66aba795520b164ce252e60d`
- **参数**：
  - `sikuId`（必需）：四库项目 ID
  - `pageIndex`（可选）：页码，默认 1
  - `pageSize`（可选）：每页条数，默认 10，最大 10
- **返回值**：`total`、`resultList`（含 `contractId`、`contractNum`、`contractRegistrationNum`、`provincialContractFilingNum`、`contractType`、`projectName`、`engineeringName`、`proprietor`、`proprietorSocialCreditCode`、`contractingUnit`、`contractingUnitSocialCreditCode`、`consortiumContractor`、`consortiumContractorId`、`consortiumContractorSocialCreditCode`、`signingDate`、`recordTime`、`constructionScale`、`contractAmount`（含 `coinType`、`origin`、`unit`、`value`））

### 17. construction_project_drawing_review_list
- **功能**：施工图审查信息
- **Product ID**：`6b0ed449a9f57784ecced294`
- **说明**：直接调用独立的《施工图审查信息》上游接口（不再从施工许可数据裁剪），上游无分页参数，按 `pageIndex` 与 `pageSize` 本地分页切片。
- **参数**：
  - `sikuId`（必需）：四库项目 ID
  - `pageIndex`（可选）：页码，默认 1
  - `pageSize`（可选）：每页条数，默认 10，最大 10
- **返回值**：`total`（原 `projectCensorCount`）、`resultList`（含 `projectName`、`engineeringName`、`censorNum`、`provinceCensorNum`、`reviewCompleteTime`、`constructionScaleDescription`、`onceReviewPass`、`oneCensorWfqtCount`、`oneCensorWfqtContent`、`recordTime`、`isJointReview`、`censorCorpName`、`censorCorpSocialCreditCode`、`fireDesignReviewTime`、`fireInspectionCertNum`、`fireInspectionUnit`、`airDefenseDesignReviewTime`、`airDefenseDesignCertNum`、`airDefenseDesignUnit`、`dataSource`、`dataGrade`）

### 18. construction_project_technical_staff_list
- **功能**：专业技术人员名单
- **Product ID**：`6b0ed415a9f57784ecced28e`
- **说明**：上游无分页参数，本工具按 `pageIndex` 与 `pageSize` 本地分页切片。
- **参数**：
  - `sikuId`（必需）：四库项目 ID
  - `pageIndex`（可选）：页码，默认 1
  - `pageSize`（可选）：每页条数，默认 10，最大 10
- **返回值**：`total`（原 `projectUserCount`）、`resultList`（含 `name`、`enterpriseName`、`enterpriseNameId`、`corpCode`、`workType`、`censorNum`、`techTitleLevel`、`techTitleSpeName`、`specialType`、`speciality`）

### 19. construction_project_standard_violation_list
- **功能**：违反强制性标准情况
- **Product ID**：`6b0ed22da9f57784ecced262`
- **说明**：上游无分页参数，本工具按 `pageIndex` 与 `pageSize` 本地分页切片。
- **参数**：
  - `sikuId`（必需）：四库项目 ID
  - `pageIndex`（可选）：页码，默认 1
  - `pageSize`（可选）：每页条数，默认 10，最大 10
- **返回值**：`total`（原 `projectErrCount`）、`resultList`（含 `censorNum`、`designErrNum`、`reviewSpecialty`、`errPersonName`、`designErrType`、`errCorpName`、`errCorpSocialCreditCode`、`recordTime`、`errDealwith`、`errModify`、`errResult`）

### 20. construction_project_permit_list
- **功能**：建筑项目施工许可明细
- **Product ID**：`66e101f2963ba1ee6fbfc79d`
- **说明**：上游无分页参数，本工具按 `pageIndex` 与 `pageSize` 本地分页切片。
- **参数**：
  - `sikuId`（必需）：四库项目 ID
  - `pageIndex`（可选）：页码，默认 1
  - `pageSize`（可选）：每页条数，默认 10，最大 10
- **返回值**：`total`（原 `constructionTotal`）、`resultList`（含 `constructionPermitNum`、`provincialConstructionPermitNum`、`censorNum`、`biddingAcceptNoticeNum`、`constructionLandPlanningPermitNum`、`constructionProjectPlanningPermitNum`、`engineeringName`、`area`（平方米）、`length`（米）、`span`（米）、`contractDuration`（天）、`contractAmount`（`coinType`、`origin`、`unit`、`value`）、`manager`、`enterpriseOfManager`、`enterpriseOfManagerNameId`、`chiefSupervisionEngineer`、`enterpriseOfCfe`、`enterpriseOfCfeNameId`、`releaseCertTime`、`recordTime`、`relevantEnterpriseAndPersonnelInfo`）。其中上游文档对 `enterpriseOfCfeNameId` 与 `enterpriseOfManagerNameId` 的中文标注存在交叉错位，具体请结合名称字段核实。

### 21. construction_project_completion_list
- **功能**：建筑业项目竣工信息
- **Product ID**：`66aba795520b164ce252e623`
- **说明**：上游无分页参数（两类子列表最多各返回 50 条），本工具合并竣工备案与竣工验收记录后按 `pageIndex` 与 `pageSize` 本地分页切片。
- **参数**：
  - `sikuId`（必需）：四库项目 ID
  - `pageIndex`（可选）：页码，默认 1
  - `pageSize`（可选）：每页条数，默认 10，最大 10
- **返回值**：`total`（`completionRecordCount + completionAcceptanceCount`）、`resultList`（通过 `recordType` 区分 `completion_record` 竣工备案与 `completion_acceptance` 竣工验收，含 `actualArea`、`actualConstructionScale`、`actualCost`、`actualStartTime`、`completionAcceptanceRecordDate`/`completionAcceptanceRecordNum`、`completionAcceptanceNum`/`actualCompletionAcceptanceTime`、`constructionPermitNum`、`length`、`span`、`structuralSystem`）

## 使用注意事项

1. **企业简称前置确认**：不要把企业简称直接传给企业工程项目、建筑资质或注册人员查询，请先调用 `construction_enterprise_search`。
2. **业务 ID 严格区分**：`sikuId` 必须来自项目列表或四库检索的 `_id`，`certStaffId` 必须来自 `construction_registered_staff_list`，切勿与产品 ID 或企业 `nameId` 混用。
3. **成对日期与分页上限**：4 个四库阶段检索工具的开始/结束日期必须成对同时传入；所有分页接口 `pageSize` 上限统一为 `10`。
4. **本地分页切片边界**：工具 3、6、17、18、19、20、21 的上游接口不接受分页参数，翻页是在单次网关返回列表内切片；超出上游最大条数限制的记录需通过上游搜索条件进一步收窄范围。
5. **合法空结果与字段保留**：未命中时统一返回 `total=0`、`resultList=[]`，不代表项目不存在或工程未合规；缺失字段保留原始缺失或 `null`，不自行补零。
6. **只读边界**：“监控”由调用方按需重复查询实现，本服务不存储任务状态，也不主动推送消息。

## 使用提问示例

### 企业资信、资质与注册人员
1. “中建三局”对应的准确企业名称和 `nameId` 是什么？它近期有哪些建筑工程项目和建筑资质证书？
2. 帮我用 `construction_qualification_search` 查找广东省广州市同时具备特级施工总承包且注册资本在 1 亿元以上的建筑企业。
3. 查一下这家企业近年的建筑双随机抽查记录与核查结论，以及它的注册人员专业分布和人员明细。
4. 取出第一位注册建造师的 `certStaffId`，查看他近年的个人工程业绩面积和金额。

### 四库项目多维检索
5. 用 `construction_project_bidding_search` 查询江苏省 2025 年内中标且招标金额在 5000 万元以上的“医院”项目。
6. 用 `construction_project_contract_search` 检索广东省 2025 年签订、合同金额超过 1 亿元的“产业园”项目。
7. 用 `construction_project_permit_search` 查找 2025 年取得施工许可、施工面积大于 5 万平方米的公共建筑项目。
8. 用 `construction_project_completion_search` 查找已完成竣工验收且竣工面积在 1 万平方米以上的市政工程项目。

### 报建全流程穿透
9. 取上述命中项目的 `_id` 作为 `sikuId`，查看其综合详情和参建单位列表。
10. 查询该项目的合同登记明细、施工许可明细与竣工备案/验收记录。
11. 查看该项目的施工图审查信息、参与图审的专业技术人员名单以及是否存在违反强制性标准情况。

## 测试验证

在 `construction-mcp-server` 目录中运行语法检查与离线单元测试：

```bash
python -m py_compile server/mcp_server.py tests/test_mcp_server.py
python -m unittest discover -s tests -p 'test_*.py' -v
```

当前包含 13 个离线单元测试方法，使用 `unittest.mock` 覆盖全部 21 个工具的注册注解、Product ID 映射、网关错误/空结果处理、区间及成对日期校验、非分页领域列表切片和路由转发。真实线上调用需在本地 `.env` 配置有效凭据后执行，不得提交真实业务响应或凭据。
