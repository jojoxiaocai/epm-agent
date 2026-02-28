# Skill: impact-analysis（影响分析）

## 触发条件
维度变更完成后，自动执行影响分析，输出受影响的下游对象清单。

## 执行流程

### Step 1: 读取变更上下文
- 维度变更清单 (`dimension_changes.json`)
- 维度目录（哪些 Cube 使用了变更的维度）
- 表单列表

### Step 2: Cube 级过滤
```
变更维度 = Index
Index 被以下 Cube 使用：
  - ICT_BG_F_PLBSCF（预测）
  - ICT_BG_B_PLBSCF（预算）
  
→ 只需扫描关联这些 Cube 的表单
```

### Step 3: 表单级扫描
对每张关联表单检查三处：
1. POV 固定值是否引用了变更成员
2. 行维展开列表是否包含变更成员
3. 列维展开列表是否包含变更成员

### Step 4: 输出影响矩阵

```json
{
  "impact_matrix": {
    "dimension_changes": 2,
    "cubes_affected": ["ICT_BG_F_PLBSCF", "ICT_BG_B_PLBSCF"],
    "forms_affected": [
      {
        "form": "收入预算录入表",
        "impact_locations": ["row_member"],
        "risk_level": "low"
      }
    ],
    "total_impact_points": 8
  }
}
```

### Step 5: 风险评估
| 风险等级 | 条件 |
|---------|------|
| 低 | 改名操作，影响 <5 张表单 |
| 中 | 新增/移动操作，或影响 5-20 张表单 |
| 高 | 删除操作，或影响 >20 张表单，或涉及 POV 固定值变更 |

## 输出产物
1. `output/impact_report.json` — 结构化影响报告
2. `output/impact_summary.md` — 可读影响摘要
