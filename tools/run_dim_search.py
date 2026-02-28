# -*- coding: utf-8 -*-
"""搜索维度成员 + 找到I_Member"""
import sys, io, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from excel_reader import parse_dimension_file
from dim_member_search import search_members, find_member_row_in_sheet

dim_data = parse_dimension_file(r'..\templates\模板_维度交付件.xlsx')

# 搜索 "销售收入"
keyword = "销售收入"
results = search_members(dim_data, keyword, dim_code="Index", fuzzy=False)

print(f"搜索 '{keyword}' 结果: {len(results)} 个匹配\n")

for r in results:
    m = r["member"]
    row_num = find_member_row_in_sheet(dim_data, r["dimension_code"], m["alias"])
    print(f"  别名: {m['alias']}")
    print(f"  EOX编码: {m['eox_code']}")
    print(f"  中文名: {m['eox_name_cn']}")
    print(f"  英文名: {m['eox_name_en']}")
    print(f"  层级路径: {' → '.join(r['path'])}")
    print(f"  Level: {m['level']}")
    print(f"  父节点: {m['parent']}")
    print(f"  Sheet: {r['sheet_name']}")
    print(f"  Sheet行号: {row_num}")
    print(f"  Cube使用: {json.dumps(m.get('cube_usage', {}), ensure_ascii=False)}")
    print()

# 同时搜索 I_Member: "销售收入_I"
i_keyword = "销售收入_I"
i_results = search_members(dim_data, i_keyword, dim_code="Index", fuzzy=False)
print(f"搜索 I_Member '{i_keyword}' 结果: {len(i_results)} 个匹配\n")

for r in i_results:
    m = r["member"]
    row_num = find_member_row_in_sheet(dim_data, r["dimension_code"], m["alias"])
    print(f"  别名: {m['alias']}")
    print(f"  EOX编码: {m['eox_code']}")
    print(f"  Sheet行号: {row_num}")
    print(f"  属性1: {m['attribute1']}")
    print()

# 输出搜索结果JSON
all_results = {"main_member": results, "i_member": i_results}
with open(r'..\output\dim_search_result.json', 'w', encoding='utf-8') as f:
    json.dump(all_results, f, ensure_ascii=False, indent=2)
print("搜索结果已保存到 output/dim_search_result.json")
