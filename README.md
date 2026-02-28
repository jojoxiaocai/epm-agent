# EPM 实施设计助手 Agent 系统

> 基于 OpenClaw Agent/Skill 体系构建的 EPM 实施方案设计辅助系统

## 项目目标

把实施 BA 的"需求分析 → 方案设计 → 交付件生成"链路半自动化。
Agent 出草稿，人做关键判断。

## 当前 MVP

**维度刷新链路**：维度名称修改 → 查编码 → 刷新维度交付件 → 定位受影响表单 → 刷新表单交付件

## 架构

```
输入层（NL / Excel）
    ↓
Supervisor 总控 Agent
    ↓
子 Agent 层（需求分析 → Router → 维度 → 表单 → 整合）
    ↓
Skill 策略层（维度交付/表单交付/校验规则）
    ↓
Tool 执行层（Excel解析/写入/标注/diff）
    ↓
交付产出层（标注后的 Excel + 变更摘要）
```

## 目录结构

```
EPM-agent/
├── README.md
├── DESIGN.md                    # 详细设计文档
├── knowledge/                   # 知识库（方法论、红线、默认值）
│   ├── dimension-rules.md       # 维度设计方法论 & 红线
│   ├── form-rules.md            # 表单设计方法论 & 红线
│   └── field-defaults.md        # 字段默认值策略
├── skills/                      # OpenClaw Skills
│   ├── requirement-parser/      # 需求解析 Skill
│   ├── dimension-delivery/      # 维度交付件 Skill
│   ├── form-delivery/           # 表单交付件 Skill
│   └── impact-analysis/         # 影响分析 Skill
├── tools/                       # 确定性执行工具
│   ├── excel_reader.py          # Excel 交付件解析
│   ├── excel_writer.py          # Excel 交付件写入（含颜色标注）
│   ├── dim_member_search.py     # 维度成员检索
│   └── form_impact_scan.py      # 表单影响扫描
├── templates/                   # 交付件模板（从 delivery file 复制）
│   ├── 模板_维度交付件.xlsx
│   ├── 模板_表单交付件.xlsx
│   └── 模板_模型交付件.xlsx
├── output/                      # Agent 产出目录
└── tests/                       # 测试用例
    └── test_cases/              # 测试场景
        └── case01_rename_dim_member.md
```
