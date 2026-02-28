# EPM Agent 系统详细设计

## 一、核心概念

### 1.1 交付件三件套

| 交付件 | 内容 | 格式 |
|--------|------|------|
| 维度交付件 | 维度目录 + 每个维度的成员树（层级、编码、属性、Cube使用情况） | Excel，Sheet1=目录，Sheet2-N=各维度 |
| 表单交付件 | 表单目录 + 每张表单的维度配置（视点维度固定值 + 行维 + 列维 + 数据区域） | Excel，Sheet1=目录，Sheet2-N=各表单 |
| 模型交付件 | Cube概览 + 维度相似性矩阵（哪些表单用哪些维度，归属哪个Cube） | Excel |

### 1.2 维度交付件结构（关键）

每个维度 Sheet 有统一表头（14列）：

| 列 | 字段名 | 说明 |
|----|--------|------|
| A | 别名 | 显示名称（中文），通过缩进表示层级 |
| B | EOX编码 | 系统内唯一标识 |
| C | EOX中文名称 | |
| D | EOX英文名称 | |
| E | 预算版本 | 如 BD2026 |
| F | 维值源 | 如 EPM、HR、经营活动相关维度 |
| G | 维度树编码 | 如 CUST_TREE、GEO_TREE |
| H | 数据类型 | 数值 |
| I | 存储类型 | 存储 / 动态计算 |
| J | 属性1 | I_Member（输入成员标记） |
| K | 属性2 | UAD1 |
| L | 是否使用 | 是/空 |
| M | 聚合方式 | +（加）/ -（减） |
| N | 存储类型 | 存储 |

**层级关系**：通过别名列（A列）的前导空格/缩进判断父子关系。

### 1.3 表单交付件结构（关键）

每张表单 Sheet 分三个区域：

**区域1：元信息（前3行）**
- 作业岛、所在维度模型（Cube名）、表单类型

**区域2：视点维度（POV）（第7-22行左右）**
- 每行一个维度，格式：维度编码 | 固定值
- 如：Year=2026, Scenario=别名, Currency=人民币, Geography=非区域

**区域3：布局+数据区域（第25行起）**
- 页面维、行维、列维的声明
- 行维展开：维度成员树（带缩进）
- 列维展开：期间（1-12月+合计）× 度量

### 1.4 颜色标注规则

| 颜色 | 含义 | 场景 |
|------|------|------|
| 🟢 绿色 | 新增 | 新增维度成员、新增表单行/列 |
| 🟡 黄色 | 修改 | 成员改名、属性修改、配置变更 |
| 🔴 红色 | 删除 | 成员删除、表单行/列移除 |

---

## 二、Agent 角色设计

### 2.1 需求分析 Agent

**输入**：用户自然语言描述 或 非标准Excel
**输出**：结构化需求 JSON

```json
{
  "request_id": "REQ-001",
  "intent": "dimension_rename",       // 意图分类
  "change_type": "modify",            // 变更类型：add/modify/delete/move
  "target_module": "dimension",       // 影响模块：dimension/form/model
  "details": {
    "dimension": "指标",              // 目标维度
    "member_current_name": "平均超期AR",
    "member_new_name": "平均超期发票应收",
    "member_code": null               // 如果用户没给，后续查
  },
  "downstream_impact": ["form"],      // 预判下游影响
  "confidence": 0.95
}
```

意图分类枚举（MVP阶段）：
- `dimension_rename` — 维度成员改名
- `dimension_add` — 新增维度成员
- `dimension_delete` — 删除维度成员
- `dimension_move` — 调整层级/父节点
- `version_adapt` — 版本适配（如新年度）
- `org_restructure` — 组织架构调整

### 2.2 Router 调度器

三层路由：

**第一层：规则预处理**
```
关键词匹配 → 快速标签
"改名/修改名称" → dimension_rename
"新增/添加" → dimension_add / form_add
"删除/移除" → dimension_delete
"版本/年度" → version_adapt
"合并/拆分/组织" → org_restructure
```

**第二层：LLM 语义分析**
- 确认意图分类
- 提取结构化字段
- 判断影响范围

**第三层：RAG 上下文校验**
- 检索现有维度清单：确认目标维度/成员是否存在
- 检索表单清单：预判影响范围
- 补全缺失编码

路由输出 → 编排指令：
```json
{
  "execution_plan": [
    {"agent": "dimension", "action": "rename_member", "params": {...}},
    {"agent": "form", "action": "refresh_impacted", "depends_on": "dimension"}
  ]
}
```

### 2.3 维度 Agent

**核心状态机：**
```
收到路由指令
    ↓
查找目标维度成员（在已解析的维度交付件中检索）
    ↓
├→ 找到 → 确认DIM是否已刷新？
│         ├→ 已刷新（BA确认）→ 执行变更 → 生成维度交付件草稿（黄色标注修改项）
│         └→ 未刷新 → 提示BA："请确认DIM系统已刷新后继续"（阻塞等待）
│
└→ 未找到 → 异常："未找到成员 XXX，请确认名称或编码"
    ↓
维度交付件草稿完成 → 输出变更清单 → 通知表单Agent
```

**变更清单格式：**
```json
{
  "dimension": "指标",
  "dim_code": "Index",
  "changes": [
    {
      "type": "rename",
      "eox_code": "IDX_AR_AVG",
      "old_name": "平均超期AR",
      "new_name": "平均超期发票应收",
      "old_name_en": "Avg Overdue AR",
      "new_name_en": "Avg Overdue Invoice Receivable",
      "affected_cubes": ["ICT_BG_F_PLBSCF", "ICT_BG_B_PLBSCF"]
    }
  ]
}
```

### 2.4 表单 Agent

**核心流程：**
```
收到维度变更清单
    ↓
扫描所有表单的维度配置
    ↓
├→ 视点维度（POV）：固定值是否引用了被修改的成员？
├→ 行维成员列表：是否包含被修改的成员？
└→ 列维成员列表：是否包含被修改的成员？
    ↓
生成受影响表单清单
    ↓
对每张受影响表单：
├→ 更新引用（改名 → 替换旧名为新名）
├→ 黄色标注修改位置
└→ 生成表单交付件草稿
    ↓
输出影响分析报告
```

### 2.5 方案整合 Agent

**MVP阶段简化为：**
- 汇总维度变更清单 + 表单影响报告
- 生成变更摘要（markdown）
- 输出待确认清单

---

## 三、MVP 执行链路（维度改名场景）

```
用户输入："把指标维度里的'平均超期AR'改成'平均超期发票应收'"
    ↓
[需求分析Agent] 解析 → intent=dimension_rename, dim=指标, old=平均超期AR, new=平均超期发票应收
    ↓
[Router] 规则命中"改名" → LLM确认 → RAG查维度清单确认成员存在 → 生成执行计划
    ↓
[维度Agent] 
  1. 在维度交付件中查找"平均超期AR" → 找到，EOX编码=IDX_AR_AVG
  2. 询问BA："DIM系统是否已刷新？" → BA确认"是"
  3. 执行变更：修改别名+中文名 → 黄色标注
  4. 输出变更清单
    ↓
[表单Agent]
  1. 扫描所有表单 → 发现3张表单行维引用了"平均超期AR"
  2. 替换为"平均超期发票应收" → 黄色标注
  3. 输出影响报告
    ↓
[方案整合Agent]
  1. 汇总：维度变更1处 + 表单影响3处
  2. 生成变更摘要.md
  3. 生成待确认清单.md
    ↓
输出：
  - 维度交付件（已标注）
  - 表单交付件（已标注）
  - 变更摘要
  - 待确认清单
```

---

## 四、Tool 设计

### 4.1 excel_reader.py — 交付件解析

功能：
- 解析维度交付件 → 结构化 JSON（维度目录 + 成员树）
- 解析表单交付件 → 结构化 JSON（表单目录 + 维度配置 + 布局）
- 解析模型交付件 → 结构化 JSON（Cube列表 + 维度矩阵）

核心难点：
- 维度成员层级通过缩进（前导空格数）判断
- 表单数据区域的行维成员也有缩进层级
- 合并单元格处理

### 4.2 excel_writer.py — 交付件写入

功能：
- 读取原始交付件 Excel
- 按变更清单修改指定单元格
- 添加颜色标注（绿=新增，黄=修改，红=删除）
- 保存为新文件（不覆盖原始）

### 4.3 dim_member_search.py — 维度成员检索

功能：
- 在已解析的维度数据中搜索成员（支持模糊匹配）
- 返回：成员信息 + 层级路径 + 所属Cube

### 4.4 form_impact_scan.py — 表单影响扫描

功能：
- 输入：变更清单（哪个维度的哪些成员发生了什么变化）
- 输出：受影响的表单列表 + 具体影响位置（POV/行维/列维）

---

## 五、OpenClaw 实现映射

### 5.1 Skill 映射

| Skill | 对应Agent职责 | 触发条件 |
|-------|--------------|---------|
| requirement-parser | 需求分析 | 用户发起新需求 |
| dimension-delivery | 维度交付件生成 | 路由指向维度变更 |
| form-delivery | 表单交付件生成 | 维度变更完成后 |
| impact-analysis | 影响分析 | 维度变更后扫描表单 |

### 5.2 Sub-Agent 编排

主 Agent（Supervisor）通过 sessions_spawn 创建子 Agent：
1. 需求分析 → mode=run，返回结构化需求
2. 维度处理 → mode=session（可能需要BA交互确认DIM状态）
3. 表单处理 → mode=run，依赖维度产出
4. 方案整合 → mode=run，汇总所有产出

### 5.3 数据流

```
用户输入
    ↓ (NL text)
[需求分析 sub-agent] → structured_requirement.json
    ↓
[维度 sub-agent] 
    读取 templates/模板_维度交付件.xlsx
    执行变更
    写出 output/维度交付件_已标注.xlsx
    输出 dimension_changes.json
    ↓
[表单 sub-agent]
    读取 templates/模板_表单交付件.xlsx
    读取 dimension_changes.json
    扫描影响
    写出 output/表单交付件_已标注.xlsx
    输出 form_impact_report.json
    ↓
[整合]
    读取所有 JSON
    生成 output/变更摘要.md
    生成 output/待确认清单.md
```
