# Skill: requirement-parser（需求解析）

## 触发条件
用户发起新需求时激活（自然语言描述 或 上传非标准Excel）。

## 执行流程

### Step 1: 识别输入类型
- 纯文本 → 直接进入 NL 解析
- Excel 文件 → 先提取关键信息，再转为结构化需求

### Step 2: 意图分类
从用户输入中提取：

```json
{
  "request_id": "REQ-{timestamp}",
  "intent": "<意图>",
  "change_type": "add | modify | delete | move",
  "target_module": "dimension | form | model",
  "details": {
    "dimension": "目标维度名",
    "member_current_name": "当前成员名（如适用）",
    "member_new_name": "新成员名（如适用）",
    "member_code": "EOX编码（如用户提供）",
    "parent": "父节点（如适用）",
    "position": "插入位置（如适用）"
  },
  "downstream_impact": ["form", "model"],
  "confidence": 0.0-1.0,
  "ambiguities": ["需确认的点"]
}
```

### Step 3: 意图枚举（MVP）

| 意图 | 关键词 | 说明 |
|------|--------|------|
| dimension_rename | 改名/修改名称/更名/替换 | 维度成员改名 |
| dimension_add | 新增/添加/增加/补充 | 新增维度成员 |
| dimension_delete | 删除/移除/去掉/取消 | 删除维度成员 |
| dimension_move | 移动/调整层级/归属/迁移 | 调整成员父节点 |
| version_adapt | 版本/年度/适配/切换 | 新年度版本适配 |
| org_restructure | 合并/拆分/组织/重组 | 组织架构调整 |

### Step 4: 置信度判断
- 高（>0.8）：关键词明确 + 目标明确 → 直接路由
- 中（0.5-0.8）：意图清楚但细节缺失 → 补充确认
- 低（<0.5）：无法判断 → 请求用户澄清

### Step 5: 输出路由指令

```json
{
  "execution_plan": [
    {
      "agent": "dimension",
      "action": "rename_member",
      "params": {
        "dimension": "Index",
        "old_name": "销售收入",
        "new_name": "产品销售收入"
      }
    },
    {
      "agent": "form",
      "action": "refresh_impacted",
      "depends_on": "dimension"
    }
  ]
}
```

## 模糊处理规则
- 用户说"指标"→ dim_code = "Index"
- 用户说"产品"→ dim_code = "Product"
- 用户说"区域/地区"→ dim_code = "Geography"
- 用户说"客户"→ dim_code = "Customer"
- 用户说"部门/组织"→ dim_code = "Department"

## 维度中英文映射表
参见 `knowledge/dimension-rules.md` 或从维度目录动态获取。
