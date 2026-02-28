"""
EPM 交付件 Excel 写入工具（含颜色标注）

功能：
1. 读取原始交付件 Excel
2. 按变更清单修改指定单元格
3. 添加颜色标注（绿=新增，黄=修改，红=删除）
4. 保存为新文件（不覆盖原始）

用法：
    python excel_writer.py apply <原始Excel路径> <变更清单JSON路径> <输出路径>

变更清单 JSON 格式：
{
  "file_type": "dimension" | "form",
  "changes": [
    {
      "sheet": "5-指标",
      "type": "rename",           // rename / add / delete
      "row": 15,                  // 行号（1-indexed）
      "col": 1,                   // 列号（1-indexed），可选
      "old_value": "平均超期AR",
      "new_value": "平均超期发票应收",
      "columns": {                // 可选：同时修改多列
        "1": "平均超期发票应收",   // A列：别名
        "3": "平均超期发票应收"    // C列：EOX中文名称
      }
    }
  ]
}
"""

import openpyxl
from openpyxl.styles import PatternFill
import json
import sys
import io
from pathlib import Path
from copy import copy

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')


# 颜色定义
FILL_GREEN = PatternFill(start_color="92D050", end_color="92D050", fill_type="solid")   # 新增
FILL_YELLOW = PatternFill(start_color="FFFF00", end_color="FFFF00", fill_type="solid")  # 修改
FILL_RED = PatternFill(start_color="FF6B6B", end_color="FF6B6B", fill_type="solid")     # 删除


def get_fill_by_type(change_type: str) -> PatternFill:
    """根据变更类型返回对应颜色"""
    mapping = {
        "add": FILL_GREEN,
        "rename": FILL_YELLOW,
        "modify": FILL_YELLOW,
        "delete": FILL_RED,
    }
    return mapping.get(change_type, FILL_YELLOW)


def apply_changes(source_path: str, changes_json: str, output_path: str):
    """应用变更到 Excel 文件"""

    # 读取变更清单
    if changes_json.endswith('.json'):
        with open(changes_json, 'r', encoding='utf-8') as f:
            changes_data = json.load(f)
    else:
        changes_data = json.loads(changes_json)

    # 打开原始文件（非 read_only，因为要修改）
    wb = openpyxl.load_workbook(source_path)

    changes = changes_data.get("changes", [])
    applied_count = 0

    for change in changes:
        sheet_name = change.get("sheet")
        change_type = change.get("type", "modify")
        row = change.get("row")

        if sheet_name not in wb.sheetnames:
            print(f"⚠️ Sheet '{sheet_name}' 不存在，跳过")
            continue

        ws = wb[sheet_name]
        fill = get_fill_by_type(change_type)

        if change_type in ("rename", "modify"):
            # 修改指定单元格
            columns = change.get("columns", {})
            if not columns and change.get("col"):
                # 单列修改
                col = change["col"]
                cell = ws.cell(row=row, column=col)
                cell.value = change.get("new_value", cell.value)
                cell.fill = fill
                applied_count += 1
            else:
                # 多列修改
                for col_str, new_value in columns.items():
                    col = int(col_str)
                    cell = ws.cell(row=row, column=col)
                    cell.value = new_value
                    cell.fill = fill
                    applied_count += 1

        elif change_type == "add":
            # 新增行（在指定行后插入）
            ws.insert_rows(row)
            columns = change.get("columns", {})
            for col_str, value in columns.items():
                col = int(col_str)
                cell = ws.cell(row=row, column=col)
                cell.value = value
                cell.fill = fill
                applied_count += 1

        elif change_type == "delete":
            # 删除标记（不实际删除行，只标红）
            max_col = change.get("max_col", ws.max_column)
            for col in range(1, max_col + 1):
                cell = ws.cell(row=row, column=col)
                cell.fill = fill
            applied_count += 1

    # 保存
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    wb.save(str(output))
    wb.close()

    print(f"✅ 已应用 {applied_count} 处变更，保存至: {output}")
    return applied_count


def main():
    if len(sys.argv) < 5 or sys.argv[1] != "apply":
        print(__doc__)
        sys.exit(1)

    source = sys.argv[2]
    changes = sys.argv[3]
    output = sys.argv[4]

    apply_changes(source, changes, output)


if __name__ == "__main__":
    main()
