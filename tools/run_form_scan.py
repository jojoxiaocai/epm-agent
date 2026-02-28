# -*- coding: utf-8 -*-
"""表单影响扫描 + 生成变更"""
import sys, io, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from excel_reader import parse_form_file
from form_impact_scan import scan_form_impact, generate_form_changes

# 解析表单交付件
form_data = parse_form_file(r'..\templates\模板_表单交付件.xlsx')

# 读取维度变更清单
with open(r'..\output\dimension_changes.json', 'r', encoding='utf-8') as f:
    change_list = json.load(f)

# 扫描影响
report = scan_form_impact(form_data, change_list)

print(f"\n{'='*60}")
print(f"表单影响扫描结果")
print(f"{'='*60}")
print(f"\n{report['summary']}\n")

for form in report["impacted_forms"]:
    print(f"📋 {form['form_name']} (Cube: {form['cube_name']})")
    for impact in form["impacts"]:
        print(f"   - [{impact['location']}] {impact['description']}")
        print(f"     变更: '{impact['old_name']}' → '{impact['new_name']}'")
    print()

# 保存影响报告
with open(r'..\output\form_impact_report.json', 'w', encoding='utf-8') as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
print("影响报告已保存到 output/form_impact_report.json")

# 生成表单变更清单
form_changes = generate_form_changes(report, form_data)
print(f"\n需要执行 {len(form_changes)} 处表单变更")
for c in form_changes:
    print(f"  Sheet: {c['sheet']}, 位置: {c['location']}, '{c['old_value']}' → '{c['new_value']}'")

with open(r'..\output\form_changes_list.json', 'w', encoding='utf-8') as f:
    json.dump(form_changes, f, ensure_ascii=False, indent=2)
print("\n表单变更清单已保存到 output/form_changes_list.json")
