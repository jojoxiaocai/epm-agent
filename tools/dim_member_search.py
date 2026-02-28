"""
维度成员检索工具

功能：
1. 在已解析的维度数据中搜索成员（精确匹配 + 模糊匹配）
2. 返回：成员信息 + 层级路径 + 所属Cube

用法：
    python dim_member_search.py <维度交付件路径> <搜索关键词> [--dim <维度编码>] [--fuzzy]
"""

import json
import sys
from excel_reader import parse_dimension_file


def search_members(dim_data: dict, keyword: str, dim_code: str = None, fuzzy: bool = False) -> list[dict]:
    """搜索维度成员"""
    results = []

    dimensions_to_search = {}
    if dim_code:
        if dim_code in dim_data["dimensions"]:
            dimensions_to_search[dim_code] = dim_data["dimensions"][dim_code]
    else:
        dimensions_to_search = dim_data["dimensions"]

    for code, dim_info in dimensions_to_search.items():
        for member in dim_info["members"]:
            # 搜索范围：别名、EOX编码、中文名、英文名
            fields = [
                member.get("alias", ""),
                member.get("eox_code", ""),
                member.get("eox_name_cn", ""),
                member.get("eox_name_en", ""),
            ]

            matched = False
            if fuzzy:
                matched = any(keyword.lower() in f.lower() for f in fields if f)
            else:
                matched = any(keyword == f for f in fields if f)

            if matched:
                # 构建层级路径
                path = build_member_path(dim_info["members"], member)

                results.append({
                    "dimension_code": code,
                    "dimension_name": dim_info["dim_name"],
                    "member": member,
                    "path": path,
                    "sheet_name": dim_info["sheet_name"],
                })

    return results


def build_member_path(members: list, target: dict) -> list[str]:
    """构建成员的层级路径（从根到目标）"""
    path = [target["alias"]]
    current = target

    while current.get("parent"):
        parent_name = current["parent"]
        parent = next((m for m in members if m["alias"] == parent_name), None)
        if parent:
            path.insert(0, parent["alias"])
            current = parent
        else:
            break

    return path


def find_member_row_in_sheet(dim_data: dict, dim_code: str, member_alias: str) -> int | None:
    """查找成员在 Sheet 中的行号（用于 excel_writer）"""
    if dim_code not in dim_data["dimensions"]:
        return None

    members = dim_data["dimensions"][dim_code]["members"]
    for idx, member in enumerate(members):
        if member["alias"] == member_alias:
            return idx + 3  # 第1行标题，第2行表头，第3行起数据
    return None


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)

    filepath = sys.argv[1]
    keyword = sys.argv[2]
    dim_code = None
    fuzzy = "--fuzzy" in sys.argv

    for i, arg in enumerate(sys.argv):
        if arg == "--dim" and i + 1 < len(sys.argv):
            dim_code = sys.argv[i + 1]

    dim_data = parse_dimension_file(filepath)
    results = search_members(dim_data, keyword, dim_code, fuzzy)

    if results:
        print(f"找到 {len(results)} 个匹配结果：\n")
        for r in results:
            m = r["member"]
            print(f"  维度: {r['dimension_name']} ({r['dimension_code']})")
            print(f"  别名: {m['alias']}")
            print(f"  EOX编码: {m['eox_code']}")
            print(f"  中文名: {m['eox_name_cn']}")
            print(f"  英文名: {m['eox_name_en']}")
            print(f"  层级路径: {' → '.join(r['path'])}")
            print(f"  层级: Level {m['level']}")
            print(f"  Sheet: {r['sheet_name']}")
            print()
    else:
        print(f"未找到匹配 '{keyword}' 的成员")

    # 同时输出 JSON
    print("---JSON---")
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
