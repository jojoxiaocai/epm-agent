"""
EPM 交付件 Excel 解析工具

功能：
1. 解析维度交付件 → 结构化 JSON
2. 解析表单交付件 → 结构化 JSON
3. 解析模型交付件 → 结构化 JSON

用法：
    python excel_reader.py dimension <path>   解析维度交付件
    python excel_reader.py form <path>        解析表单交付件
    python excel_reader.py model <path>       解析模型交付件
    python excel_reader.py all <dim> <form> <model>  解析全部
"""

import openpyxl
import json
import sys
import re
from pathlib import Path


def get_indent_level(text: str) -> int:
    """通过前导空格判断层级深度，每2个空格一级"""
    if not text:
        return 0
    stripped = text.lstrip()
    spaces = len(text) - len(stripped)
    return spaces // 2


def parse_dimension_catalog(ws) -> list[dict]:
    """解析维度目录 Sheet"""
    catalog = []

    # 第1行是合并标题，第2行是表头，第3行起是数据
    # 先解析 Cube 名称（从 F 列起，每2列一组）
    cube_names = []
    header_row = list(ws.iter_rows(min_row=1, max_row=1, values_only=True))[0]
    for i in range(4, len(header_row), 2):
        val = header_row[i]
        if val and isinstance(val, str) and 'Cube' in val:
            # 格式如 "Cube1：ICT_BG_F_PLBSCF"
            match = re.search(r'[：:]\s*(\S+)', val)
            if match:
                cube_names.append(match.group(1))
            else:
                cube_names.append(val)
        elif val:
            cube_names.append(str(val))

    # 解析数据行
    for row in ws.iter_rows(min_row=3, values_only=True):
        if not row[0]:  # 序号为空则跳过
            continue
        entry = {
            "sort_order": int(row[0]) if row[0] else None,
            "dim_name_cn": str(row[1]).strip() if row[1] else "",
            "dim_name_en": str(row[2]).strip() if row[2] else "",
            "dim_code": str(row[3]).strip() if row[3] else "",
            "description": str(row[4]).strip() if row[4] else "",
            "cube_usage": {}
        }

        # 解析 Cube 使用情况
        for ci, cube_name in enumerate(cube_names):
            col_idx = 5 + ci * 2
            if col_idx < len(row):
                is_used = str(row[col_idx]).strip() == "是" if row[col_idx] else False
                dim_order = int(row[col_idx + 1]) if col_idx + 1 < len(row) and row[col_idx + 1] else None
                entry["cube_usage"][cube_name] = {
                    "is_used": is_used,
                    "dim_order": dim_order
                }

        catalog.append(entry)

    return catalog


def parse_dimension_members(ws, sheet_name: str) -> dict:
    """解析单个维度成员 Sheet"""
    # 提取维度序号和名称
    match = re.match(r'(\d+)-(.+)', sheet_name)
    dim_order = int(match.group(1)) if match else None
    dim_name = match.group(2) if match else sheet_name

    # 第1行合并标题，第2行字段表头，第3行起数据
    # 同时检测 Cube 列（从 L 列起）
    header1 = list(ws.iter_rows(min_row=1, max_row=1, values_only=True))[0]
    cube_names = []
    for i in range(11, len(header1)):
        val = header1[i]
        if val and isinstance(val, str) and val.strip():
            cube_names.append(val.strip())

    members = []
    parent_stack = [None]  # 用栈追踪父节点

    for row in ws.iter_rows(min_row=3, values_only=True):
        alias = str(row[0]) if row[0] else None
        if not alias or not alias.strip():
            continue

        level = get_indent_level(alias)
        alias_clean = alias.strip()

        member = {
            "alias": alias_clean,
            "eox_code": str(row[1]).strip() if row[1] else "",
            "eox_name_cn": str(row[2]).strip() if row[2] else "",
            "eox_name_en": str(row[3]).strip() if row[3] else "",
            "budget_version": str(row[4]).strip() if row[4] else "",
            "value_source": str(row[5]).strip() if row[5] else "",
            "tree_code": str(row[6]).strip() if row[6] else "",
            "data_type": str(row[7]).strip() if row[7] else "",
            "storage_type": str(row[8]).strip() if row[8] else "",
            "attribute1": str(row[9]).strip() if row[9] else "",
            "attribute2": str(row[10]).strip() if row[10] else "",
            "level": level,
            "parent": None,
            "cube_usage": {}
        }

        # 解析 Cube 使用列
        for ci in range(0, len(cube_names)):
            base_col = 11 + ci * 3  # 每个 Cube 有3列：是否使用、聚合方式、存储类型
            if base_col < len(row):
                is_used = str(row[base_col]).strip() == "是" if row[base_col] else False
                aggregation = str(row[base_col + 1]).strip() if base_col + 1 < len(row) and row[base_col + 1] else ""
                storage = str(row[base_col + 2]).strip() if base_col + 2 < len(row) and row[base_col + 2] else ""
                member["cube_usage"][cube_names[ci]] = {
                    "is_used": is_used,
                    "aggregation": aggregation,
                    "storage": storage
                }

        # 处理父子关系
        while len(parent_stack) > level + 1:
            parent_stack.pop()
        if level < len(parent_stack):
            member["parent"] = parent_stack[level]
        parent_stack = parent_stack[:level + 1]
        parent_stack.append(alias_clean)

        members.append(member)

    return {
        "dim_order": dim_order,
        "dim_name": dim_name,
        "sheet_name": sheet_name,
        "members": members,
        "member_count": len(members)
    }


def parse_dimension_file(filepath: str) -> dict:
    """解析完整的维度交付件"""
    wb = openpyxl.load_workbook(filepath, read_only=True, data_only=True)

    result = {
        "file": filepath,
        "catalog": [],
        "dimensions": {}
    }

    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        if sheet_name == "维度目录":
            result["catalog"] = parse_dimension_catalog(ws)
        elif re.match(r'\d+-', sheet_name):
            dim_data = parse_dimension_members(ws, sheet_name)
            # 用维度编码做 key（从目录中查找）
            dim_code = None
            for cat in result["catalog"]:
                if cat["dim_name_cn"] == dim_data["dim_name"]:
                    dim_code = cat["dim_code"]
                    break
            key = dim_code or dim_data["dim_name"]
            result["dimensions"][key] = dim_data

    wb.close()
    return result


def parse_form_sheet(ws, sheet_name: str) -> dict:
    """解析单个表单 Sheet"""
    rows = list(ws.iter_rows(values_only=True))
    if len(rows) < 10:
        return None

    form = {
        "sheet_name": sheet_name,
        "form_name": "",
        "task_name": "",
        "cube_name": "",
        "form_type": "",
        "pov": {},
        "row_dims": [],
        "col_dims": [],
        "row_members": [],
        "col_members": []
    }

    # 区域1: 元信息
    form["task_name"] = str(rows[0][2]).strip() if rows[0][2] else ""
    form["cube_name"] = str(rows[1][2]).strip() if rows[1][2] else ""
    form["form_type"] = str(rows[2][2]).strip() if rows[2][2] else ""
    form["form_name"] = str(rows[4][2]).strip() if len(rows) > 4 and rows[4][2] else sheet_name

    # 区域2: 视点维度 POV
    pov_dims = [
        "Year", "Period", "Scenario", "Version", "Index",
        "Currency", "Measurement", "View", "TransactionModel",
        "Product", "Geography", "Customer", "ReportCategory",
        "Miscellaneous1", "Miscellaneous2"
    ]

    for row in rows[7:23]:  # POV 区域大致在第8-22行
        if row[1] and str(row[1]).strip() in pov_dims:
            dim_code = str(row[1]).strip()
            value = str(row[2]).strip() if row[2] else ""
            form["pov"][dim_code] = value

    # 区域3: 布局声明
    for row in rows[24:28]:
        if not row[1]:
            continue
        label = str(row[1]).strip()
        if label == "页面维":
            pass  # 通常为空
        elif label == "行维":
            form["row_dims"] = [str(row[2]).strip()] if row[2] else []
        elif label == "列维":
            raw = str(row[2]).strip() if row[2] else ""
            form["col_dims"] = [d.strip() for d in re.split(r'[、,，]', raw) if d.strip()]

    # 行维成员（数据区域的行）
    data_start = None
    for i, row in enumerate(rows):
        if i > 25 and row[1] and str(row[1]).strip() and str(row[1]).strip() not in ["页面维", "行维", "列维", ""]:
            # 跳过列头行（如 "别名"、月份行等）
            val = str(row[1]).strip()
            if val in ["别名", "1月", "原值"] or val.startswith("ICT"):
                continue
            if data_start is None:
                data_start = i
            level = get_indent_level(str(row[1])) if row[1] else 0
            form["row_members"].append({
                "name": val,
                "level": level
            })

    # 列维成员（数据区域的列头）
    if data_start and data_start > 0:
        col_header_row = rows[data_start - 1] if data_start > 0 else None
        if col_header_row:
            for c in range(2, len(col_header_row)):
                val = col_header_row[c]
                if val:
                    form["col_members"].append(str(val).strip())

    return form


def parse_form_catalog(ws) -> list[dict]:
    """解析表单目录 Sheet"""
    catalog = []
    for row in ws.iter_rows(min_row=3, values_only=True):
        if not row[1]:
            continue
        entry = {
            "category_l1_cn": str(row[1]).strip() if row[1] else "",
            "category_l1_en": str(row[2]).strip() if row[2] else "",
            "category_l2_cn": str(row[3]).strip() if row[3] else "",
            "category_l2_en": str(row[4]).strip() if row[4] else "",
            "category_l3_cn": str(row[5]).strip() if row[5] else "",
            "category_l3_en": str(row[6]).strip() if row[6] else "",
            "category_l4_cn": str(row[7]).strip() if row[7] else "",
            "category_l4_en": str(row[8]).strip() if row[8] else "",
            "form_name_cn": str(row[9]).strip() if row[9] else "",
            "form_name_en": str(row[10]).strip() if row[10] else "",
            "form_code": str(row[11]).strip() if row[11] else "",
            "form_type": str(row[12]).strip() if row[12] else "",
            "related_cube": str(row[13]).strip() if row[13] else "",
            "notes": str(row[14]).strip() if len(row) > 14 and row[14] else "",
        }
        catalog.append(entry)

    return catalog


def parse_form_file(filepath: str) -> dict:
    """解析完整的表单交付件"""
    wb = openpyxl.load_workbook(filepath, read_only=True, data_only=True)

    result = {
        "file": filepath,
        "catalog": [],
        "forms": {}
    }

    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        if sheet_name == "目录":
            result["catalog"] = parse_form_catalog(ws)
        else:
            form_data = parse_form_sheet(ws, sheet_name)
            if form_data:
                result["forms"][sheet_name] = form_data

    wb.close()
    return result


def parse_model_file(filepath: str) -> dict:
    """解析模型交付件"""
    wb = openpyxl.load_workbook(filepath, read_only=True, data_only=True)

    result = {
        "file": filepath,
        "cubes": [],
        "similarity_matrix": []
    }

    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        if "概览" in sheet_name or "Cube" in sheet_name:
            for row in ws.iter_rows(min_row=2, values_only=True):
                if row[0] and row[1]:
                    result["cubes"].append({
                        "sort_order": int(row[0]) if row[0] else None,
                        "cube_name": str(row[1]).strip(),
                        "description": str(row[2]).strip() if row[2] else "",
                        "dim_count": int(row[3]) if row[3] else None
                    })
        elif "相似性" in sheet_name or "Step1" in sheet_name:
            headers = None
            for row in ws.iter_rows(min_row=3, values_only=True):
                if not headers:
                    headers = [str(c).strip() if c else "" for c in row]
                    continue
                if row[0]:
                    entry = {"scenario": str(row[0]).strip() if row[0] else ""}
                    entry["theme"] = str(row[1]).strip() if row[1] else ""
                    entry["form_name"] = str(row[2]).strip() if row[2] else ""
                    entry["target_cube"] = str(row[-1]).strip() if row[-1] else ""
                    # 维度使用情况
                    dims_used = []
                    for i in range(5, len(row) - 1):
                        if row[i] and str(row[i]).strip() == "√" and i < len(headers):
                            dims_used.append(headers[i])
                    entry["dimensions_used"] = dims_used
                    result["similarity_matrix"].append(entry)

    wb.close()
    return result


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)

    command = sys.argv[1]
    output_encoding = "utf-8"

    if command == "dimension":
        result = parse_dimension_file(sys.argv[2])
        print(json.dumps(result, ensure_ascii=False, indent=2))

    elif command == "form":
        result = parse_form_file(sys.argv[2])
        print(json.dumps(result, ensure_ascii=False, indent=2))

    elif command == "model":
        result = parse_model_file(sys.argv[2])
        print(json.dumps(result, ensure_ascii=False, indent=2))

    elif command == "all":
        if len(sys.argv) < 5:
            print("用法: python excel_reader.py all <dim_path> <form_path> <model_path>")
            sys.exit(1)
        result = {
            "dimension": parse_dimension_file(sys.argv[2]),
            "form": parse_form_file(sys.argv[3]),
            "model": parse_model_file(sys.argv[4])
        }
        print(json.dumps(result, ensure_ascii=False, indent=2))

    else:
        print(f"未知命令: {command}")
        print(__doc__)
        sys.exit(1)


if __name__ == "__main__":
    main()
