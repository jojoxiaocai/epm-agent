# Skill: dimension-delivery（维度交付件处理）

## 触发条件
当需求涉及维度变更时激活：维度成员改名、新增、删除、移动、属性修改。

## 工具依赖
- `tools/excel_reader.py` — 解析维度交付件
- `tools/dim_member_search.py` — 搜索维度成员
- `tools/excel_writer.py` — 写入变更（含颜色标注）

## 知识依赖
- `knowledge/dimension-rules.md` — 维度设计方法论 & 红线
- `knowledge/field-defaults.md` — 字段默认值策略

## 执行流程

### Step 1: 解析维度交付件
```bash
cd tools
python excel_reader.py dimension ../templates/模板_维度交付件.xlsx > ../output/dim_parsed.json
```

### Step 2: 搜索目标成员
```bash
python dim_member_search.py ../templates/模板_维度交付件.xlsx "目标成员名" --fuzzy
```

### Step 3: 确认 DIM 系统状态
向 BA 询问："请确认 DIM 系统中 {维度编码} 是否已刷新？"
- 已刷新 → 继续
- 未刷新 → 阻塞等待，提示 BA 去刷新

### Step 4: 执行变更
根据变更类型生成变更清单 JSON：

**改名（rename）：**
```json
{
  "file_type": "dimension",
  "changes": [
    {
      "sheet": "5-指标",
      "type": "rename",
      "row": 5,
      "columns": {
        "1": "新别名",
        "3": "新中文名"
      }
    }
  ]
}
```

**新增（add）：**
需要确定插入位置（父节点下方），填充所有必填字段。
参考 `knowledge/field-defaults.md` 补齐默认值。

**删除（delete）：**
高风险！标红但不实际删除行，需人工二次确认。

### Step 5: 应用变更
```bash
python excel_writer.py apply ../templates/模板_维度交付件.xlsx changes.json ../output/维度交付件_已标注.xlsx
```

### Step 6: 输出变更清单
生成 `dimension_changes.json` 供下游表单 Agent 使用。

## 红线
- ❌ 不改 EOX 编码
- ❌ 不改层级结构（除非是 move 操作）
- ❌ I_Member 必须与父成员同步变更
- ✅ 可改别名、中英文名称、属性
- ⚠️ 删除操作必须人工确认

## 输出产物
1. `output/维度交付件_已标注.xlsx` — 标注后的维度交付件
2. `output/dimension_changes.json` — 结构化变更清单（供表单Agent消费）
3. 变更摘要文本
