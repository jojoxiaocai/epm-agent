# -*- coding: utf-8 -*-
import sys, io, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from excel_reader import parse_dimension_file, parse_form_file

# 测试维度解析
print("=" * 60)
print("测试维度交付件解析")
print("=" * 60)
dim_data = parse_dimension_file(r'..\templates\模板_维度交付件.xlsx')

print(f"维度目录: {len(dim_data['catalog'])} 个维度")
for cat in dim_data['catalog']:
    print(f"  {cat['sort_order']}. {cat['dim_name_cn']} ({cat['dim_code']})")

print(f"\n解析到 {len(dim_data['dimensions'])} 个维度详情:")
for code, dim in dim_data['dimensions'].items():
    print(f"  {code}: {dim['dim_name']} - {dim['member_count']} 个成员")
    # 打印前3个成员作为样例
    for m in dim['members'][:3]:
        indent = "  " * m['level']
        print(f"    {indent}{m['alias']} ({m['eox_code']}) level={m['level']} parent={m['parent']}")

# 测试表单解析
print("\n" + "=" * 60)
print("测试表单交付件解析")
print("=" * 60)
form_data = parse_form_file(r'..\templates\模板_表单交付件.xlsx')

print(f"表单目录: {len(form_data['catalog'])} 张表单")
for cat in form_data['catalog']:
    print(f"  {cat['form_name_cn']} ({cat['form_code']}) -> {cat['related_cube']}")

print(f"\n解析到 {len(form_data['forms'])} 张表单详情:")
for name, form in form_data['forms'].items():
    print(f"\n  表单: {form['form_name']}")
    print(f"  Cube: {form['cube_name']}")
    print(f"  类型: {form['form_type']}")
    print(f"  行维: {form['row_dims']}")
    print(f"  列维: {form['col_dims']}")
    print(f"  POV: {json.dumps(form['pov'], ensure_ascii=False)}")
    print(f"  行成员数: {len(form['row_members'])}")
    if form['row_members']:
        print(f"  行成员示例:")
        for m in form['row_members'][:5]:
            indent = "  " * m['level']
            print(f"    {indent}{m['name']}")
