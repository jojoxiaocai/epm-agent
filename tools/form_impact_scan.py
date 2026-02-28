"""
表单影响扫描工具

功能：
1. 输入：维度变更清单 + 表单交付件
2. 输出：受影响的表单列表 + 具体影响位置

用法：
    python form_impact_scan.py <表单交付件路径> <变更清单JSON>

变更清单 JSON 格式：
{
  "dimension_code": "Index",
  "changes": [
    {
      "type": "rename",
      "eox_code": "IDX_AR_AVG",
      "old_name": "平均超期AR",
      "new_name": "平均超期发票应收"
    }
  ]
}
"""

import json
import sys
from excel_reader import parse_form_file


def scan_form_impact(form_data: dict, change_list: dict) -> dict:
    """扫描表单受影响情况"""
    dim_code = change_list.get("dimension_code", "")
    changes = change_list.get("changes", [])

    impact_report = {
        "dimension_code": dim_code,
        "total_forms_scanned": len(form_data.get("forms", {})),
        "impacted_forms": [],
        "summary": ""
    }

    for form_name, form_info in form_data.get("forms", {}).items():
        form_impacts = []

        for change in changes:
            old_name = change.get("old_name", "")
            new_name = change.get("new_name", "")
            change_type = change.get("type", "")

            # 1. 检查 POV 视点维度
            for pov_dim, pov_value in form_info.get("pov", {}).items():
                if old_name and old_name in pov_value:
                    form_impacts.append({
                        "location": "pov",
                        "dim_code": pov_dim,
                        "current_value": pov_value,
                        "change_type": change_type,
                        "old_name": old_name,
                        "new_name": new_name,
                        "description": f"视点维度 {pov_dim} 的固定值引用了 '{old_name}'"
                    })

            # 2. 检查行维成员
            if dim_code in form_info.get("row_dims", []):
                for i, row_member in enumerate(form_info.get("row_members", [])):
                    member_name = row_member.get("name", "")
                    if old_name and old_name == member_name:
                        form_impacts.append({
                            "location": "row",
                            "row_index": i,
                            "current_value": member_name,
                            "change_type": change_type,
                            "old_name": old_name,
                            "new_name": new_name,
                            "level": row_member.get("level", 0),
                            "description": f"行维成员 '{old_name}' 被引用"
                        })

            # 3. 检查列维成员
            if dim_code in form_info.get("col_dims", []):
                for i, col_member in enumerate(form_info.get("col_members", [])):
                    if old_name and old_name == col_member:
                        form_impacts.append({
                            "location": "col",
                            "col_index": i,
                            "current_value": col_member,
                            "change_type": change_type,
                            "old_name": old_name,
                            "new_name": new_name,
                            "description": f"列维成员 '{old_name}' 被引用"
                        })

        if form_impacts:
            impact_report["impacted_forms"].append({
                "form_name": form_name,
                "cube_name": form_info.get("cube_name", ""),
                "impact_count": len(form_impacts),
                "impacts": form_impacts
            })

    # 生成摘要
    total_impacted = len(impact_report["impacted_forms"])
    total_impacts = sum(f["impact_count"] for f in impact_report["impacted_forms"])
    impact_report["summary"] = (
        f"共扫描 {impact_report['total_forms_scanned']} 张表单，"
        f"{total_impacted} 张受影响，"
        f"共 {total_impacts} 处需要更新"
    )

    return impact_report


def generate_form_changes(impact_report: dict, form_data: dict) -> list[dict]:
    """根据影响报告生成表单变更清单（供 excel_writer 使用）"""
    changes = []

    for impacted_form in impact_report.get("impacted_forms", []):
        form_name = impacted_form["form_name"]
        form_info = form_data.get("forms", {}).get(form_name, {})

        for impact in impacted_form.get("impacts", []):
            if impact["change_type"] == "rename":
                if impact["location"] == "pov":
                    # POV 修改：需要知道具体行号
                    # POV 区域在第8-22行，需要找到对应维度的行
                    changes.append({
                        "sheet": form_name,
                        "type": "rename",
                        "location": "pov",
                        "dim_code": impact.get("dim_code", ""),
                        "old_value": impact["old_name"],
                        "new_value": impact["new_name"],
                    })
                elif impact["location"] == "row":
                    changes.append({
                        "sheet": form_name,
                        "type": "rename",
                        "location": "row",
                        "row_index": impact["row_index"],
                        "old_value": impact["old_name"],
                        "new_value": impact["new_name"],
                        "level": impact.get("level", 0),
                    })
                elif impact["location"] == "col":
                    changes.append({
                        "sheet": form_name,
                        "type": "rename",
                        "location": "col",
                        "col_index": impact["col_index"],
                        "old_value": impact["old_name"],
                        "new_value": impact["new_name"],
                    })

    return changes


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)

    form_path = sys.argv[1]
    changes_json = sys.argv[2]

    # 解析表单交付件
    form_data = parse_form_file(form_path)

    # 读取变更清单
    if changes_json.endswith('.json'):
        with open(changes_json, 'r', encoding='utf-8') as f:
            change_list = json.load(f)
    else:
        change_list = json.loads(changes_json)

    # 扫描影响
    report = scan_form_impact(form_data, change_list)

    print(f"\n{report['summary']}\n")

    for form in report["impacted_forms"]:
        print(f"📋 {form['form_name']} (Cube: {form['cube_name']})")
        for impact in form["impacts"]:
            print(f"   - [{impact['location']}] {impact['description']}")
        print()

    # 输出 JSON
    print("---JSON---")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
