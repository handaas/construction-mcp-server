# 建筑报建全流程监控

[该MCP服务提供全面的建筑行业大数据与报建全流程查询功能，包括企业工程项目、建筑资质、双随机抽查、注册人员执业信息，以及建筑项目标讯、合同登记、施工图审查、施工许可和竣工验收等全生命周期数据。](https://www.handaas.com/)


## 主要功能

- 🔍 企业关键词模糊搜索
- 🏢 企业建筑工程项目查询
- 📜 企业建筑资质与全国资质检索
- 🛡️ 建筑企业双随机抽查核验
- 👷 企业注册人员概况与执业详情
- 🏗️ 建筑项目基础与标讯多维检索
- 📝 建筑项目合同登记与合同明细
- 📐 施工图审查与专业人员/强条合规
- 🏭 建筑项目施工许可查询与明细
- ✅ 建筑项目竣工验收与备案信息

## 环境要求

- Python 3.10+
- 依赖包：python-dotenv, requests, mcp

## 本地快速启动

### 1. 克隆项目
```bash
git clone https://github.com/handaas/construction-mcp-server
cd construction-mcp-server
```

### 2. 创建虚拟环境&安装依赖

```bash
python -m venv mcp_env && source mcp_env/bin/activate
pip install -r requirements.txt
```

### 3. 环境配置

复制环境变量模板并配置：

```bash
cp .env.example .env
```

编辑 `.env` 文件，配置以下环境变量：

```env
INTEGRATOR_ID=your_integrator_id
SECRET_ID=your_secret_id
SECRET_KEY=your_secret_key
```

### 4. streamable-http启动服务

```bash
python server/mcp_server.py streamable-http
```

服务将在 `http://localhost:8000` 启动。

#### 支持启动方式 stdio 或 sse 或 streamable-http

### 5. Cursor / Cherry Studio MCP配置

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

## STDIO版安装部署

### 设置Cursor / Cherry Studio MCP配置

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

## 使用官方Remote服务

### 1. 直接设置Cursor / Cherry Studio MCP配置

```json
{
  "mcpServers": {
    "construction-mcp-server":{
      "type": "streamableHttp",
      "url": "https://mcp.handaas.com/construction/construction_bigdata?token={token}"
      }
  }
}
```

### 注意：integrator_id、secret_id、secret_key及token需要登录 https://www.handaas.com/ 进行注册开通平台获取


## 可用工具

### 1. construction_enterprise_search
**功能**: 关键词查询企业

根据提供的企业简称、企业名称、品牌、产品或其他关键词模糊查询候选企业列表，为企业工程项目、资质证书及注册人员查询提供准确的企业全称或稳定标识。

**参数**:
- `matchKeyword` (必需): 匹配关键词 - 企业简称、名称、品牌、产品或其他关键词
- `pageIndex` (可选): 页码 - 从1开始，默认1
- `pageSize` (可选): 分页大小 - 默认10，一页最多获取10条数据

**返回值**:
- `total`: 候选企业总数
- `resultList`: 候选企业列表
  - `name`: 企业名称
  - `nameId`: 企业id
  - `formerNames`: 曾用名
  - `catchReason`: 命中原因
  - `enterpriseType`: 企业主体类型
  - `operStatus`: 企业状态
  - `legalRepresentative`: 法定代表人
  - `foundTime`: 成立时间
  - `regCapitalValue`: 注册资本金额
  - `regCapitalCoinType`: 注册资本币种
  - `annualTurnover`: 年营业额
  - `address`: 注册地址
  - `homepage`: 企业官网

### 2. construction_enterprise_project_list
**功能**: 建筑工程项目明细查询

根据企业名称、企业ID、注册号或统一社会信用代码，分页查询该企业涉及的四库建筑工程项目明细，返回的 `_id` 可作为后续项目详情和各阶段明细查询的 `sikuId`。

**参数**:
- `matchKeyword` (必需): 企业名称/注册号/统一社会信用代码/企业id
- `keywordType` (可选): 主体类型 - name：企业名称，nameId：企业id，regNumber：注册号，socialCreditCode：统一社会信用代码，默认 `name`
- `pageIndex` (可选): 页码 - 从1开始，默认1
- `pageSize` (可选): 分页大小 - 默认10，一页最多获取10条数据

**返回值**:
- `total`: 项目总数
- `resultList`: 建筑工程项目列表
  - `_id`: 建筑项目id（可作为后续工具的 `sikuId`）
  - `projectName`: 项目名称
  - `projectType`: 项目类型
  - `region`: 项目地区
  - `totalInvestment`: 总投资（单位：元）

### 3. construction_enterprise_engineering_project_list
**功能**: 企业工程项目查询

根据企业标识查询该企业所参与的工程项目概况，包括建设单位、项目编号、项目名称、项目类别与项目属地。

**参数**:
- `matchKeyword` (必需): 企业名称/注册号/统一社会信用代码/企业id
- `keywordType` (可选): 主体类型 - name：企业名称，nameId：企业id，regNumber：注册号，socialCreditCode：统一社会信用代码，默认 `name`
- `pageIndex` (可选): 页码 - 从1开始，默认1（服务端本地分页切片）
- `pageSize` (可选): 分页大小 - 默认10，一页最多获取10条数据

**返回值**:
- `total`: 工程项目数量
- `resultList`: 工程项目列表
  - `epBuildCorpName`: 建设单位
  - `epBuildCorpNameId`: 建设单位id
  - `epProjectId`: 项目编号
  - `epProjectName`: 项目名称
  - `epProjectType`: 项目类别
  - `epRegion`: 项目属地

### 4. construction_enterprise_qualification_list
**功能**: 企业建筑资质证书查询

根据企业标识查询企业持有的建筑资质证书详细信息，包括证书编号、资质类别、发证机构、颁证日期、截止日期与证书状态。

**参数**:
- `matchKeyword` (必需): 企业名称/注册号/统一社会信用代码/企业id
- `keywordType` (可选): 主体类型 - name：企业名称，nameId：企业id，regNumber：注册号，socialCreditCode：统一社会信用代码，默认 `name`
- `pageIndex` (可选): 页码 - 从1开始，默认1
- `pageSize` (可选): 分页大小 - 默认10，一页最多获取10条数据

**返回值**:
- `total`: 资质证书总数
- `resultList`: 建筑资质证书列表
  - `certId`: 证书编号
  - `certType`: 资质类别
  - `certStatus`: 证书状态
  - `certAuthority`: 发证机构
  - `certPublishTime`: 颁证日期
  - `certExpireTime`: 截止日期

### 5. construction_qualification_search
**功能**: 建筑资质多维查询

根据资质类别及等级、匹配范围、证书编号、发证机构、地区、企业类型、注册资本及发证/截止日期筛选符合条件的建筑持证企业。

**参数**:
- `certNameList` (可选): 资质类别及等级 - 支持多选，类目用英文逗号分隔，多选用分号分隔，示例：`"建筑业企业资质,施工总承包,电力工程施工总承包,特级;工程设计,工程设计专业资质,工程设计电力行业变电工程专业,甲级"`
- `param` (可选): 搜索范围枚举 - `1`（同时具备）、`2`（包含任意）、`3`（有且仅有）
- `certId` (可选): 证书id
- `certAuthority` (可选): 发证机构
- `enterpriseName` (可选): 企业名称
- `address` (可选): 地区 - 支持多选，类目用英文逗号分隔，多选用分号分隔，示例：`"广东省,广州市;福建省,厦门市"`
- `addressValue` (可选): 详细地址关键词
- `socialCreditCode` (可选): 统一社会信用代码
- `legalRepresentative` (可选): 法定代表人
- `enterpriseType` (可选): 公司类型 - 可具体到二级，英文逗号分隔，示例：`"民营,股份有限公司分公司(上市)"`
- `minRegCapitalRmb` / `maxRegCapitalRmb` (可选): 注册资本区间（单位：万元）
- `certPublishStartTime` / `certPublishEndTime` (可选): 发证日期区间 - 格式 `YYYY-MM-DD`
- `certExpireStartTime` / `certExpireEndTime` (可选): 截止日期区间 - 格式 `YYYY-MM-DD`
- `pageIndex` (可选): 页码 - 从1开始，默认1
- `pageSize` (可选): 分页大小 - 默认10，一页最多获取10条数据

**返回值**:
- `total`: 匹配企业总数
- `resultList`: 建筑资质企业列表
  - `enterpriseName`: 企业名称
  - `nameId`: 企业id
  - `legalRepresentative`: 法定代表人
  - `regCapitalRmb`: 注册资本
  - `socialCreditCode`: 统一社会信用代码
  - `enterpriseType`: 公司类型
  - `addressValue`: 详细地址
  - `certType`: 资质证书
  - `certId`: 资质证书编号
  - `certNameList`: 资质类别及等级列表
  - `certAuthority`: 发证机构
  - `certPublishTime`: 发证日期
  - `certExpireTime`: 截止日期

### 6. construction_random_inspection_list
**功能**: 建筑双随机抽查查询

查询指定建筑企业在双随机抽查机制下的核查记录、核查资质、整改截止日期、核查进度、核查结果与核查意见。

**参数**:
- `matchKeyword` (必需): 企业名称/注册号/统一社会信用代码/企业id
- `keywordType` (可选): 主体类型 - name：企业名称，nameId：企业id，regNumber：注册号，socialCreditCode：统一社会信用代码，默认 `name`
- `pageIndex` (可选): 页码 - 从1开始，默认1（服务端本地分页切片）
- `pageSize` (可选): 分页大小 - 默认10，一页最多获取10条数据

**返回值**:
- `total`: 双随机抽查数量
- `resultList`: 双随机抽查列表
  - `_id`: 核查id
  - `qualificationNameList`: 核查资质列表
  - `verAnnouncementDate`: 核查发布日期
  - `resultAnnouncementDate`: 整改截止日期
  - `verProgress`: 核查进度
  - `conclusion`: 核查结果
  - `verSuggestion`: 核查意见

### 7. construction_registered_staff_overview
**功能**: 企业注册人员概况查询

获取指定企业注册人员在不同专业与类别中的人数统计及占比分布。

**参数**:
- `matchKeyword` (必需): 企业名称/注册号/统一社会信用代码/企业id
- `keywordType` (可选): 主体类型 - name：企业名称，nameId：企业id，regNumber：注册号，socialCreditCode：统一社会信用代码，默认 `name`

**返回值**:
- `total`: 记录数量（命中为1，空结果为0）
- `resultList`: 注册人员概况列表
  - `certStaffMajorStats`: 专业统计列表
    - `type`: 专业类型
    - `count`: 总数
    - `ratio`: 百分比
  - `certStaffTypeStats`: 类别统计列表
    - `type`: 注册类别
    - `count`: 总数
    - `ratio`: 百分比

### 8. construction_registered_staff_list
**功能**: 企业注册人员明细查询

分页查询指定企业名下注册人员的详细信息及所持证书列表，返回的 `certStaffId` 可传入 `construction_registered_staff_detail` 查询个人执业详情。

**参数**:
- `matchKeyword` (必需): 企业名称/注册号/统一社会信用代码/企业id
- `keywordType` (可选): 主体类型 - name：企业名称，nameId：企业id，regNumber：注册号，socialCreditCode：统一社会信用代码，默认 `name`
- `pageIndex` (可选): 页码 - 从1开始，默认1
- `pageSize` (可选): 分页大小 - 默认10，一页最多获取10条数据

**返回值**:
- `total`: 注册人员总数
- `resultList`: 注册人员列表
  - `certStaffId`: 注册人员id（部分网关返回别名 `_id`）
  - `certStaffName`: 姓名
  - `certificateList`: 证书列表
    - `certStaffType`: 注册类别
    - `certStaffMajor`: 注册专业
    - `certStaffRegNumber`: 注册编号（执业印章号）
    - `certExpireTime`: 资格有效期

### 9. construction_registered_staff_detail
**功能**: 注册人员详情查询

根据注册人员 ID 查询个人所属注册单位、证书明细、个人工程业绩和求职信息。

**参数**:
- `certStaffId` (必需): 注册人员id - 必须使用 `construction_registered_staff_list` 返回的 `certStaffId`（或 `_id`）

**返回值**:
- `total`: 记录数量（命中为1，空结果为0）
- `resultList`: 注册人员详情列表
  - `name`: 人员名称
  - `gender`: 性别
  - `certEntName`: 注册单位
  - `certEntId`: 注册单位id
  - `earliestRegDate`: 最新注册时间
  - `projectCount`: 建筑业绩数量
  - `grossArea`: 建筑业绩面积（单位：平方米）
  - `grossInvestment`: 建筑业绩金额（单位：万元）
  - `certInfoTotal` / `certInfoList`: 证书信息数量与证书明细列表
  - `projectTotal` / `projectList`: 个人工程业绩数量与业绩列表
  - `recruitInfoTotal` / `recruitInfoList`: 求职信息数量与求职列表

### 10. construction_project_search
**功能**: 建筑项目基础查询

按项目名称、项目类别、中标企业、总投资、地区、竣工备案、工程用途、建设性质、数据等级及工程面积/长度多维检索四库建筑项目，返回的 `_id` 可作为 `sikuId` 穿透全流程明细。

**参数**:
- `projectNameInclude` / `projectNameExclude` (可选): 项目名称包含词 / 不包含词
- `projectType` (可选): 项目类别枚举 - `房屋建筑工程`、`市政工程`、`其他`
- `biddingWinner` (可选): 中标企业名称
- `totalInvestment` (可选): 总投资枚举 - `5000万内`、`5000万-1亿`、`1亿-10亿`、`10亿以上`
- `region` (可选): 项目地区 - 单选省份，例如 `"广东省"`
- `hasCompletionAcceptance` (可选): 竣工备案枚举 - `可以没有`、`必须有`
- `use` (可选): 工程用途 - 多选用英文逗号分隔，例如 `"公共建筑,旅游建筑"`
- `constructionNature` (可选): 建设性质枚举 - `新建`、`改建`、`扩建`、`恢复`、`迁建`、`拆除`、`其他`、`修缮`
- `dataGrade` (可选): 数据等级枚举 - `A`、`B`、`C`、`D`
- `minTotalArea` / `maxTotalArea` (可选): 总面积区间（单位：平方米）
- `minTotalLength` / `maxTotalLength` (可选): 总长度区间
- `pageIndex` (可选): 页码 - 从1开始，默认1
- `pageSize` (可选): 分页大小 - 默认10，一页最多获取10条数据

**返回值**:
- `total`: 项目总数
- `resultList`: 四库建筑项目列表
  - `_id`: 建筑项目id（后续全流程查询的 `sikuId`）
  - `projectId`: 项目编号
  - `projectName`: 建筑项目名称
  - `projectType`: 项目类别
  - `constructionNature`: 建设性质
  - `buildCorpName`: 建设单位
  - `buildCorpNameId`: 建设单位id
  - `region`: 项目地区
  - `source`: 项目来源
  - `dataGrade`: 数据等级
  - `totalArea`: 项目面积（单位：平方米）
  - `totalLength`: 项目长度（单位：米）
  - `totalInvestment`: 项目投资（单位：万元）
  - `use`: 工程用途
  - `biddingCount` / `completionCount` / `constructionCount` / `constructionDrawingCount`: 各阶段关联数量

### 11. construction_project_bidding_search
**功能**: 建筑项目标讯信息查询

针对建筑项目标讯维度进行多条件筛选，除支持 `construction_project_search` 的全部基础条件外，还可按招标金额、中标时间和招标面积精准检索。

**参数**:
- 基础项目参数同 `construction_project_search`（14项可选条件 + `pageIndex`、`pageSize`）
- `minWinningVolume` / `maxWinningVolume` (可选): 招标金额区间（单位：万元）
- `biddingWinningStartTime` / `biddingWinningEndTime` (可选): 中标开始与结束时间 - 格式 `YYYY-MM-DD`（需成对同时传参）
- `minArea` / `maxArea` (可选): 招标面积区间（单位：平方米）

**返回值**:
- `total`: 命中项目总数
- `resultList`: 四库建筑项目列表（字段同 `construction_project_search`，返回 `_id` 供全流程穿透）

### 12. construction_project_contract_search
**功能**: 建筑项目合同登记查询

针对合同登记环节进行多条件筛选，除支持项目基础条件外，还可按合同金额区间与合同签订日期区间检索建筑项目。

**参数**:
- 基础项目参数同 `construction_project_search`（14项可选条件 + `pageIndex`、`pageSize`）
- `minContractAmount` / `maxContractAmount` (可选): 合同金额区间（单位：万元）
- `signingStartDate` / `signingEndDate` (可选): 合同签订开始与结束日期 - 格式 `YYYY-MM-DD`（需成对同时传参）

**返回值**:
- `total`: 命中项目总数
- `resultList`: 四库建筑项目列表（字段同 `construction_project_search`，返回 `_id` 供全流程穿透）

### 13. construction_project_permit_search
**功能**: 建筑项目施工许可查询

针对施工许可环节进行多条件筛选，除支持项目基础条件外，还可按合同金额、施工许可日期、施工面积、施工跨度和施工长度检索建筑项目。

**参数**:
- 基础项目参数同 `construction_project_search`（14项可选条件 + `pageIndex`、`pageSize`）
- `minContractAmount` / `maxContractAmount` (可选): 合同金额区间（单位：万元）
- `releaseCertStartTime` / `releaseCertEndTime` (可选): 施工许可开始与结束时间 - 格式 `YYYY-MM-DD`（需成对同时传参）
- `minArea` / `maxArea` (可选): 施工面积区间（单位：平方米）
- `minSpan` / `maxSpan` (可选): 施工跨度区间（单位：米）
- `minLength` / `maxLength` (可选): 施工长度区间（单位：米）

**返回值**:
- `total`: 命中项目总数
- `resultList`: 四库建筑项目列表（字段同 `construction_project_search`，返回 `_id` 供全流程穿透）

### 14. construction_project_completion_search
**功能**: 建筑项目竣工验收查询

针对竣工验收环节进行多条件筛选，除支持项目基础条件外，还可按实际造价金额、竣工日期、竣工面积、竣工跨度和竣工长度检索建筑项目。

**参数**:
- 基础项目参数同 `construction_project_search`（14项可选条件 + `pageIndex`、`pageSize`）
- `minActualCost` / `maxActualCost` (可选): 造价金额区间（单位：万元）
- `completionAcceptanceRecordStartDate` / `completionAcceptanceRecordEndDate` (可选): 竣工开始与结束时间 - 格式 `YYYY-MM-DD`（需成对同时传参）
- `minActualArea` / `maxActualArea` (可选): 竣工面积区间（单位：平方米）
- `minSpan` / `maxSpan` (可选): 竣工跨度区间（单位：米）
- `minLength` / `maxLength` (可选): 竣工长度区间（单位：米）

**返回值**:
- `total`: 命中项目总数
- `resultList`: 四库建筑项目列表（字段同 `construction_project_search`，返回 `_id` 供全流程穿透）

### 15. construction_project_detail
**功能**: 建筑工程项目详情查询

根据四库项目 ID 查询单个建筑项目的基本信息、建设单位、资金来源、规划许可证编号、计划工期及参建单位与负责人列表。

**参数**:
- `sikuId` (必需): 四库项目id - 必须使用项目检索或企业建筑工程项目明细返回的 `_id`

**返回值**:
- `total`: 记录数量（命中为1，空结果为0）
- `resultList`: 项目综合详情列表
  - `projectName`: 项目名称
  - `projectId` / `provincialPrjId`: 部级/省级项目编号
  - `projectType`: 项目类型
  - `constructionNature`: 建设性质
  - `constructionScale`: 建设规模
  - `use`: 工程用途
  - `buildCorpName` / `buildCorpNameId`: 建设单位名称与id
  - `capitalSource` / `nationalPercentage`: 资金来源与国有资金出资比例
  - `totalArea`: 总面积（单位：平方米）
  - `totalInvestment`: 总投资（单位：元）
  - `plannedBeginTime` / `plannedEndTime`: 计划开工/竣工日期
  - `buildPlanNum` / `projectPlanNum`: 建设用地/建设工程规划许可证编号
  - `region`: 项目地区（含 `province`、`city`、`district`、`value`）
  - `enterpriseDirectorList`: 参与单位及负责人列表（含 `name`、`nameId`、`socialCreditCode`、`type`、`director`）

### 16. construction_project_contract_list
**功能**: 建筑业项目合同信息查询

按四库项目 ID 分页查询项目关联的合同明细，包括合同编号、合同类别、合同金额、发包单位、承包单位、联合体承包单位与签订日期。

**参数**:
- `sikuId` (必需): 四库项目id - 来自项目检索或企业项目列表返回的 `_id`
- `pageIndex` (可选): 页码 - 从1开始，默认1
- `pageSize` (可选): 分页大小 - 默认10，一页最多获取10条数据

**返回值**:
- `total`: 合同总数
- `resultList`: 项目合同列表
  - `contractId`: 合同id
  - `contractNum` / `contractRegistrationNum` / `provincialContractFilingNum`: 合同编号/合同登记编号/省级合同备案编号
  - `contractType`: 合同类别
  - `projectName` / `engineeringName`: 项目名称/工程名称
  - `proprietor` / `proprietorSocialCreditCode`: 发包单位名称与统一社会信用代码
  - `contractingUnit` / `contractingUnitSocialCreditCode`: 承包单位名称与统一社会信用代码
  - `consortiumContractor` / `consortiumContractorId` / `consortiumContractorSocialCreditCode`: 联合体承包单位信息
  - `contractAmount`: 合同金额（含 `value`、`unit`、`coinType`、`origin`）
  - `constructionScale`: 建设规模
  - `signingDate` / `recordTime`: 合同签订日期/记录登记时间

### 17. construction_project_drawing_review_list
**功能**: 施工图审查信息查询

按四库项目 ID 查询建设项目的独立施工图审查记录，包括审查合格书编号、审查机构、一次审查结论、强条统计以及消防/人防设计审查信息。

**参数**:
- `sikuId` (必需): 四库项目id - 来自项目检索或企业项目列表返回的 `_id`
- `pageIndex` (可选): 页码 - 从1开始，默认1（服务端本地分页切片）
- `pageSize` (可选): 分页大小 - 默认10，一页最多获取10条数据

**返回值**:
- `total`: 施工图审查信息总数
- `resultList`: 施工图审查信息列表
  - `projectName` / `engineeringName`: 项目名称/工程名称
  - `censorNum` / `provinceCensorNum`: 施工图审查合格书编号/省级审查合格书编号
  - `reviewCompleteTime` / `recordTime`: 审查完成时间/记录登记日期
  - `constructionScaleDescription`: 建设规模描述
  - `onceReviewPass`: 一次审查通过情况
  - `oneCensorWfqtCount` / `oneCensorWfqtContent`: 一次审查时违反强制性标准数与条目
  - `isJointReview`: 是否联合审查
  - `censorCorpName` / `censorCorpSocialCreditCode`: 施工图审查机构名称与统一社会信用代码
  - `fireDesignReviewTime` / `fireInspectionCertNum` / `fireInspectionUnit`: 消防审查时间/合格书编号/机构
  - `airDefenseDesignReviewTime` / `airDefenseDesignCertNum` / `airDefenseDesignUnit`: 人防审查时间/合格书编号/机构
  - `dataSource` / `dataGrade`: 数据来源/数据等级

### 18. construction_project_technical_staff_list
**功能**: 施工图专业技术人员名单查询

按四库项目 ID 查询施工图审查记录关联的专业技术人员名单，包括人员姓名、所属企业、承担角色、职称、从事专业及注册类型和等级。

**参数**:
- `sikuId` (必需): 四库项目id - 来自项目检索或企业项目列表返回的 `_id`
- `pageIndex` (可选): 页码 - 从1开始，默认1（服务端本地分页切片）
- `pageSize` (可选): 分页大小 - 默认10，一页最多获取10条数据

**返回值**:
- `total`: 专业技术人员总数
- `resultList`: 专业技术人员列表
  - `name`: 姓名
  - `enterpriseName` / `enterpriseNameId` / `corpCode`: 所属企业名称、企业id与统一社会信用代码
  - `censorNum`: 施工图审查合格书编号
  - `workType`: 承担角色
  - `speciality`: 从事专业名称
  - `techTitleLevel` / `techTitleSpeName`: 职称等级/职称专业
  - `specialType`: 注册类型及等级

### 19. construction_project_standard_violation_list
**功能**: 施工图违反强制性标准情况查询

按四库项目 ID 查询建设项目在施工图审查中发现的违反强制性标准记录，包括问题编号、审查专业、违规类型、涉及单位/人员及处理整改结果。

**参数**:
- `sikuId` (必需): 四库项目id - 来自项目检索或企业项目列表返回的 `_id`
- `pageIndex` (可选): 页码 - 从1开始，默认1（服务端本地分页切片）
- `pageSize` (可选): 分页大小 - 默认10，一页最多获取10条数据

**返回值**:
- `total`: 违反强制性标准情况总数
- `resultList`: 违反强制性标准情况列表
  - `censorNum`: 施工图审查合格书编号
  - `designErrNum`: 违反强制性标准情况编号
  - `reviewSpecialty`: 审查专业
  - `designErrType`: 违反强制性标准类型
  - `errPersonName`: 强制性标准涉及人员
  - `errCorpName` / `errCorpSocialCreditCode`: 涉及单位名称与统一社会信用代码
  - `recordTime`: 记录登记日期
  - `errDealwith`: 处理情况
  - `errModify`: 整改情况
  - `errResult`: 造成后果

### 20. construction_project_permit_list
**功能**: 建筑项目施工许可明细查询

按四库项目 ID 查询施工许可证编号、发证日期、合同金额与工期、项目经理、总监理工程师、中标通知书及关联参建单位人员信息。

**参数**:
- `sikuId` (必需): 四库项目id - 来自项目检索或企业项目列表返回的 `_id`
- `pageIndex` (可选): 页码 - 从1开始，默认1（服务端本地分页切片）
- `pageSize` (可选): 分页大小 - 默认10，一页最多获取10条数据

**返回值**:
- `total`: 施工许可总数
- `resultList`: 施工许可明细列表
  - `projectName` / `engineeringName` / `projectId` / `projectCode`: 项目/工程名称与编号代码
  - `constructionPermitNum` / `provincialConstructionPermitNum`: 施工许可证编号/省级施工许可证编号
  - `censorNum` / `biddingAcceptNoticeNum`: 施工图审查合格书编号/中标通知书编号
  - `constructionLandPlanningPermitNum` / `constructionProjectPlanningPermitNum`: 建设用地/建设工程规划许可证编号
  - `area` / `length` / `span` / `constructionScale`: 面积（平方米）、长度/跨度（米）与建设规模
  - `contractAmount` / `contractDuration`: 合同金额对象与合同工期（天）
  - `manager` / `enterpriseOfManager` / `chiefSupervisionEngineer` / `enterpriseOfCfe`: 项目经理、总监理工程师及所属单位
  - `releaseCertTime` / `recordTime`: 发证日期/记录登记日期
  - `relevantEnterpriseAndPersonnelInfo`: 关联企业与人员列表（含 `enterpriseRole`、`name`、`nameId`、`staffName`、`staffRole`）

### 21. construction_project_completion_list
**功能**: 建筑业项目竣工信息查询

按四库项目 ID 查询并合并竣工备案和竣工验收记录，返回实际开工与验收备案日期、实际造价、实际面积及施工许可证编号。

**参数**:
- `sikuId` (必需): 四库项目id - 来自项目检索或企业项目列表返回的 `_id`
- `pageIndex` (可选): 页码 - 从1开始，默认1（服务端本地分页切片）
- `pageSize` (可选): 分页大小 - 默认10，一页最多获取10条数据

**返回值**:
- `total`: 竣工备案与验收记录总数
- `resultList`: 合并后的竣工记录列表
  - `recordType`: 记录类型 - `completion_record`（竣工备案）或 `completion_acceptance`（竣工验收）
  - `projectName` / `engineeringName`: 项目名称/工程名称
  - `constructionPermitNum`: 施工许可证编号
  - `completionAcceptanceRecordNum` / `provincialCompletionRecordNum` / `completionAcceptanceNum`: 竣工备案编号/省级备案编号/竣工验收编号
  - `actualStartTime` / `completionAcceptanceRecordDate` / `actualCompletionAcceptanceTime` / `recordRegTime`: 实际开工/竣工备案/竣工验收/登记日期
  - `actualArea` / `actualConstructionScale` / `length` / `span` / `structuralSystem`: 实际面积（平方米）、建设规模、长度、跨度与结构体系
  - `actualCost`: 实际造价（含 `value`、`unit`、`coinType`、`origin`）

## 使用场景

1. **项目全流程跟踪**: 从标讯、合同登记、施工图审查、施工许可到竣工验收，全链路掌握建筑项目进展
2. **建筑企业尽调**: 核查施工、设计、监理企业的资质证书、工程业绩、注册人员配置与双随机抽查记录
3. **招投标与商机挖掘**: 按地区、投资规模、工程用途与中标时间筛选目标建筑项目，辅助市场拓展
4. **资质与人员核验**: 按资质类别及等级反查持证企业，并核对注册建造师与项目专业技术人员执业背景
5. **工程质量与合规监管**: 查询施工图审查结果、消防/人防审查及违反强制性标准整改情况，识别工程合规风险
6. **行业与区域分析**: 统计指定省份、用途和规模的建筑工程与竣工项目动态，辅助行业研究与决策

## 使用注意事项

1. **企业全称要求**: 在调用需要企业标识的接口时，如果仅掌握企业简称或关键词，请先调用 `construction_enterprise_search` 获取企业全称、`nameId` 或统一社会信用代码。
2. **业务ID来源**: 项目详情、合同、施工图审查、专业技术人员、违反强制性标准、施工许可明细和竣工信息查询必须使用项目列表或四库检索返回的 `_id` 作为 `sikuId`；注册人员详情必须使用 `construction_registered_staff_list` 返回的 `certStaffId`（或 `_id`）。
3. **分页限制**: 所有分页查询的 `pageIndex` 从 1 开始，`pageSize` 默认和上限均为 10 条。企业工程项目、双随机抽查、施工图审查、专业技术人员名单、违反强制性标准、施工许可明细和竣工信息在上游无分页参数，由服务端在单次返回列表内切片。
4. **时间格式与成对传参**: 所有日期参数均使用 `YYYY-MM-DD` 格式。四库阶段检索工具（`construction_project_bidding_search`、`construction_project_contract_search`、`construction_project_permit_search`、`construction_project_completion_search`）的开始与结束日期必须成对同时传参；`construction_qualification_search` 的发证/截止日期支持单边或双边传参。
5. **金额单位差异**: 四库项目检索的筛选金额与返回 `totalInvestment`、`construction_qualification_search` 的注册资本筛选及 `construction_registered_staff_detail` 的 `grossInvestment` 单位均为**万元**；`construction_enterprise_project_list` 与 `construction_project_detail` 返回的 `totalInvestment` 单位为**元**；合同、施工许可与竣工记录中的金额对象自带 `unit` 与 `coinType`，请以实际返回字段为准。
6. **工程用途多选**: 四库项目检索的 `use` 参数支持英文逗号分隔多选，可选枚举为：`居住建筑`、`居住建筑配套工程`、`旅游建筑`、`商住楼`、`轨道交通`、`房屋建筑`、`公共建筑`、`办公建筑`、`商业建筑`、`科教文卫建筑`、`交通运输类`、`通信建筑`、`公共建筑配套工程`、`农业建筑`、`农业建筑配套工程`、`工业建筑`、`工业建筑配套工程`、`给水`、`排水`、`热力`、`综合管廊`、`桥梁`、`园林绿化`、`环境卫生`、`公共交通`、`隧道`、`燃气`、`道路`、`其他`。
7. **错误处理与空结果**: 所有接口均包含参数校验与错误处理；未命中数据时统一返回 `total=0` 和 `resultList=[]`，不作为系统错误。

## 使用提问示例

### construction_enterprise_search (企业关键词模糊搜索)
1. 帮我查找包含"中建"关键词的企业信息
2. 搜索与"中铁"相关的企业列表
3. 查询名称中包含"上海建工"的公司

### construction_enterprise_project_list (建筑工程项目明细查询)
1. 中国建筑股份有限公司承建过哪些建筑工程项目？
2. 帮我查一下江苏南通三建集团股份有限公司的建筑工程项目和总投资
3. 上海建工集团最近参与了哪些工程项目？

### construction_enterprise_engineering_project_list (企业工程项目查询)
1. 中铁山桥集团有限公司参与过哪些工程项目？建设单位分别是谁？
2. 查一下中建三局参与的工程项目主要分布在哪些地区
3. 中国中铁名下的工程项目有哪些类别？

### construction_enterprise_qualification_list (企业建筑资质证书查询)
1. 中国建筑股份有限公司目前有哪些建筑资质证书？
2. 帮我查一下中建三局的建筑资质证书有效期到什么时候
3. 上海建工的建筑资质都是哪些机构颁发的？

### construction_qualification_search (建筑资质多维查询)
1. 广东省广州市有哪些拥有建筑工程施工总承包特级资质的企业？
2. 帮我找一下注册资本在 1 亿元以上、具备电力工程施工总承包资质的公司
3. 福建省厦门市有哪些同时具备施工和设计资质的建筑企业？

### construction_random_inspection_list (建筑双随机抽查查询)
1. 中交海洋建设开发有限公司接受过建筑双随机抽查吗？结果怎么样？
2. 帮我查一下这家施工企业历次双随机抽查的核查意见和整改情况
3. 看看这家建筑公司最近有没有双随机抽查不合格的记录

### construction_registered_staff_overview (企业注册人员概况查询)
1. 中铁山桥集团有限公司的注册人员主要分布在哪些专业？
2. 统计一下中国建筑股份有限公司各类注册人员的人数和占比
3. 这家建筑公司的注册建造师和注册监理工程师大概各占多少比例？

### construction_registered_staff_list (企业注册人员明细查询)
1. 中铁山桥集团有限公司名下有哪些注册建造师和注册工程师？
2. 帮我查一下这家施工企业的注册人员名单以及他们的证书专业和有效期
3. 这家公司都有哪些持证的注册人员？执业印章号分别是多少？

### construction_registered_staff_detail (注册人员详情查询)
1. 帮我查一下这位注册建造师目前注册在哪家单位，持有哪几本证书？
2. 这位项目经理过往参与过哪些工程项目？累计业绩面积和金额是多少？
3. 查一下这位注册人员详细的执业履历和个人工程业绩

### construction_project_search (建筑项目基础查询)
1. 帮我找一下广东省名称里带"产业园"的建筑项目
2. 查一下中国建筑中标过的房屋建筑工程项目有哪些
3. 找一些总面积超过 5 万平方米、用途为公共建筑或科教文卫建筑的项目

### construction_project_bidding_search (建筑项目标讯信息查询)
1. 查一下 2025 年江苏省中标金额在 5000 万元以上的医院建设项目
2. 搜一下与"宁德时代"相关的建筑项目标讯有哪些
3. 找一下去年中标、招标面积超过 2 万平方米的新建项目

### construction_project_contract_search (建筑项目合同登记查询)
1. 帮我查一下广东省 2025 年签订合同的幕墙相关建筑项目
2. 找一下合同金额在 1 亿元以上的市政工程项目有哪些
3. 查一下去年下半年新签合同的商业建筑项目

### construction_project_permit_search (建筑项目施工许可查询)
1. 帮我查一下 2025 年刚拿到施工许可证、面积超过 3 万平方米的住宅或商业项目
2. 找一下去年获批施工许可的桥梁或隧道工程有哪些
3. 广东省近期新发放施工许可的大型房屋建筑工程有哪些？

### construction_project_completion_search (建筑项目竣工验收查询)
1. 查一下 2025 年完成竣工验收、实际造价超过 5000 万元的工程项目
2. 广东省去年竣工的工业厂房和产业园项目有哪些？
3. 找一下已经完成竣工验收的市政道路工程项目

### construction_project_detail (建筑工程项目详情查询)
1. 这个产业园项目的建设单位是谁？总投资和资金来源是什么？
2. 查一下这个医院项目的计划开工日期、计划竣工日期和建设规模
3. 这个项目的勘察、设计、施工和监理单位及负责人分别是谁？

### construction_project_contract_list (建筑业项目合同信息查询)
1. 这个建筑项目签了哪些工程合同？合同金额分别是多少？
2. 帮我查一下这个项目的发包单位、承包单位以及合同签订时间
3. 这个项目有没有联合体承包的情况？合同登记编号是多少？

### construction_project_drawing_review_list (施工图审查信息查询)
1. 这个项目的施工图审查通过了吗？审图机构是哪家？
2. 查一下这个项目一次审查有没有发现违反强制性标准的问题
3. 这个项目的消防设计和人防设计审查合格书编号及审查机构分别是什么？

### construction_project_technical_staff_list (施工图专业技术人员名单查询)
1. 这个项目施工图审查涉及的专业技术人员都有谁？分别来自哪家单位？
2. 帮我看看这个项目结构、建筑、给排水等各专业的负责人员和职称情况
3. 核对一下这个项目图审技术人员的承担角色和注册执业资格

### construction_project_standard_violation_list (施工图违反强制性标准情况查询)
1. 这个项目在施工图审查中有没有违反强制性标准的记录？
2. 查一下违规问题涉及哪个专业、哪家设计单位以及具体整改情况
3. 这些违反强制性标准的问题是怎么处理的？有没有造成不良后果？

### construction_project_permit_list (建筑项目施工许可明细查询)
1. 这个项目的施工许可证编号是什么？什么时候发的证？
2. 查一下这个项目施工许可登记的项目经理和总监理工程师分别是谁
3. 这个工程的合同工期是几天？参建的设计、勘察、施工和监理单位都有哪些？

### construction_project_completion_list (建筑业项目竣工信息查询)
1. 这个项目什么时候实际开工的？现在完成竣工验收和备案了吗？
2. 查一下这个项目竣工后的实际面积、实际造价和结构体系
3. 帮我核对一下这个项目的竣工验收编号和竣工验收备案编号

## 测试验证

```bash
python -m py_compile server/mcp_server.py
python -m unittest discover -s tests -v
```

当前服务包含 13 个离线单元测试，用于验证全部 21 个工具的接口定义、参数校验、路由映射与返回结构。
