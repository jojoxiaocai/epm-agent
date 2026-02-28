# -*- coding: utf-8 -*-
"""根据影响扫描结果，定位表单中的具体行号，生成excel_writer变更清单并执行"""
import sys, io, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import openpyxl

def find_cell_in_sheet(ws, target_text, col=2, start_row=25):
    """在表单Sheet中搜索指定文本，返回行号"""
    results = []
    for row in ws.iter_rows(min_row=start_row, max_row=ws.max_row, values_only=False):
        cell = row[col - 1]  # 0-indexed
        if cell.value and str(cell.value).strip() == target_text:
            results.append(cell.row)
    return results

# 打开原始表单交付件
wb = openpyxl.load_workbook(r'..\templates\模板_表单交付件.xlsx', data_only=True)

# 读取变更清单
with open(r'..\output\form_changes_list.json', 'r', encoding='utf-8') as f:
    form_changes = json.load(f)

# 为每个变更定位具体行号
excel_changes = []

for change in form_changes:
    sheet_name = change['sheet']
    old_value = change['old_value']
    new_value = change['new_value']
    
    if sheet_name not in wb.sheetnames:
        print(f"⚠️ Sheet '{sheet_name}' 不存在，跳过")
        continue
    
    ws = wb[sheet_name]
    
    # 在B列搜索（行维成员在B列，col=2）
    rows_found = find_cell_in_sheet(ws, old_value, col=2, start_row=25)
    
    if not rows_found:
        # 也尝试搜索带缩进的版本
        for row in ws.iter_rows(min_row=25, max_row=ws.max_row, values_only=False):
            cell = row[1]  # B列
            if cell.value and old_value in str(cell.value):
                rows_found.append(cell.row)
    
    for row_num in rows_found:
        # 获取原始值（保留缩进）
        original = str(ws.cell(row=row_num, column=2).value)
        # 替换名称但保留缩进
        new_val = original.replace(old_value, new_value)
        
        excel_changes.append({
            "sheet": sheet_name,
            "type": "rename",
            "row": row_num,
            "columns": {
                "2": new_val
            }
        })
        print(f"✅ {sheet_name} 行{row_num}: '{original.strip()}' → '{new_val.strip()}'")

wb.close()

# 保存变更清单
output_changes = {
    "file_type": "form",
    "changes": excel_changes
}

with open(r'..\output\form_excel_changes.json', 'w', encoding='utf-8') as f:
    json.dump(output_changes, f, ensure_ascii=False, indent=2)

print(f"\n共定位到 {len(excel_changes)} 处变更，已保存到 output/form_excel_changes.json")

# 执行写入（直接调用，避免import时stdout冲突）
from openpyxl.styles import PatternFill

FILL_YELLOW = PatternFill(start_color="FFFF00", end_color="FFFF00", fill_type="solid")

wb2 = openpyxl.load_workbook(r'..\templates\模板_表单交付件.xlsx')
applied = 0
for change in excel_changes:
    ws2 = wb2[change["sheet"]]
    for col_str, new_value in change["columns"].items():
        col = int(col_str)
        cell = ws2.cell(row=change["row"], column=col)
        cell.value = new_value
        cell.fill = FILL_YELLOW
        applied += 1

wb2.save(r'..\output\表单交付件_已标注.xlsx')
wb2.close()
print(f"\n✅ 表单交付件已写入 {applied} 处变更，保存至 output/表单交付件_已标注.xlsx")
