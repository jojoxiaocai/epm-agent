# HANDOFF.md - Supervisor 与子 Agent 交接协议

## 1) Supervisor -> Dimension Agent

```json
{
  "task_type": "dimension_change",
  "request_id": "req-20260228-001",
  "priority": "high",
  "change_items": [
    {
      "action": "rename",
      "dimension": "地区",
      "target_member": "欧洲地区部",
      "new_name": "欧罗巴地区部",
      "parent_member": "国际大区",
      "constraints": ["不改EOX", "不改层级"]
    }
  ],
  "requires_manual_confirm": ["delete"],
  "expected_outputs": [
    "output/维度交付件_已标注.xlsx",
    "output/dimension_changes.json"
  ]
}
```

## 2) Dimension Agent -> Supervisor 回传

```json
{
  "request_id": "req-20260228-001",
  "status": "done",
  "summary": "维度改名已完成",
  "changed_count": 1,
  "artifacts": [
    "output/维度交付件_已标注.xlsx",
    "output/dimension_changes.json"
  ],
  "pending_confirmations": [],
  "risks": []
}
```

## 3) Supervisor -> Form Agent

```json
{
  "task_type": "form_refresh_by_dimension_change",
  "request_id": "req-20260228-001",
  "input_changes_file": "output/dimension_changes.json",
  "scan_scope": ["POV", "ROW_DIM", "COL_DIM"],
  "expected_outputs": [
    "output/表单交付件_已标注.xlsx",
    "output/form_impact_report.json"
  ]
}
```

## 4) Form Agent -> Supervisor 回传

```json
{
  "request_id": "req-20260228-001",
  "status": "done",
  "summary": "表单影响扫描与刷新完成",
  "impacted_forms": 3,
  "changed_cells": 9,
  "artifacts": [
    "output/表单交付件_已标注.xlsx",
    "output/form_impact_report.json"
  ],
  "pending_confirmations": [],
  "risks": []
}
```

## 5) Supervisor 最终对用户输出模板

```json
{
  "summary": "已完成维度与表单联动刷新",
  "confirmed_changes": ["欧洲地区部 -> 欧罗巴地区部"],
  "pending_confirmations": [],
  "risks": [],
  "artifacts": [
    "output/维度交付件_已标注.xlsx",
    "output/dimension_changes.json",
    "output/表单交付件_已标注.xlsx",
    "output/form_impact_report.json"
  ]
}
```
