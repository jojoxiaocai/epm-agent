# Skill: form-delivery（表单交付件处理）

## 触发条件
当维度 Agent 完成变更后，自动触发表单影响扫描和刷新。

## 工具依赖
- `tools/excel_reader.py` — 解析表单交付件
- `tools/form_impact_scan.py` — 表单影响扫描
- `tools/excel_writer.py` — 写入变更（含颜色标注）

## 知识依赖
- `knowledge/form-rules.md` — 表单设计方法论 & 红线

## 执行流程

### Step 1: 读取维度变更清单
读取维度 Agent 输出的 `dimension_changes.json`。

### Step 2: 解析表单交付件
```bash
cd tools
python excel_reader.py form ../templates/模板_表单交付件.xlsx > ../output/form_parsed.json
```

### Step 3: 影响扫描
```bash
python form_impact_scan.py ../templates/模板_表单交付件.xlsx ../output/dimension_changes.json
```

输出受影响表单列表 + 具体影响位置（POV / 行维 / 列维）。

### Step 4: 生成表单变更清单
根据影响扫描结果，生成表单变更清单 JSON。

**改名场景：**
找到表单中引用旧名的位置 → 替换为新名 → 黄色标注。

**新增场景：**
在行维/列维中插入新成员 → 绿色标注。
注意保持层级缩进与维度交付件一致。

**删除场景：**
标红被删成员所在行/列 → 需人工确认。

### Step 5: 应用变更
```bash
python excel_writer.py apply ../templates/模板_表单交付件.xlsx form_changes.json ../output/表单交付件_已标注.xlsx
```

### Step 6: 输出影响报告
生成 `form_impact_report.json` 和可读的影响摘要。

## 扫描策略
1. 先检查表单关联的 Cube 是否使用了变更的维度（从模型交付件/维度目录获取）
2. 不使用 → 跳过
3. 使用 → 详细检查 POV + 行维 + 列维

## 红线
- ❌ 不改模板排版结构
- ❌ 不改表单类型和 Cube 关联
- ✅ 可改 POV 固定值
- ✅ 可改行维/列维成员名称
- ⚠️ 行维成员层级缩进必须与维度交付件一致

## 输出产物
1. `output/表单交付件_已标注.xlsx` — 标注后的表单交付件
2. `output/form_impact_report.json` — 影响分析报告
3. 影响摘要文本
