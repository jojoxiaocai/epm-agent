"""
维度成员改名脚本
用法: python rename_member.py <维度Sheet名> <旧名称> <新名称>
"""

import openpyxl
from openpyxl.styles import PatternFill
import sys
import json

# 颜色定义
FILL_YELLOW = PatternFill(start_color="FFFF00", end_color="FFFF00", fill_type="solid")  # 修改

def rename_member(filepath, sheet_name, old_name, new_name):
    """在指定维度中改名成员"""
    wb = openpyxl.load_workbook(filepath)
    
    if sheet_name not in wb.sheetnames:
        print(f"错误: Sheet '{sheet_name}' 不存在")
        return None
    
    ws = wb[sheet_name]
    changes = []
    
    # 遍历查找（从第3行开始，前两行是标题）
    for row_idx in range(3, ws.max_row + 1):
        alias_cell = ws.cell(row=row_idx, column=1)
        alias_value = str(alias_cell.value).strip() if alias_cell.value else ""
        
        if alias_value == old_name:
            # 找到了，修改别名和中文名
            alias_cell.value = new_name
            alias_cell.fill = FILL_YELLOW
            
            # 修改中文名（第3列）
            cn_cell = ws.cell(row=row_idx, column=3)
            if cn_cell.value:
                cn_cell.value = new_name
                cn_cell.fill = FILL_YELLOW
            
            # 修改英文名（第4列）- 添加 Europe 改为 Europa 的逻辑
            en_cell = ws.cell(row=row_idx, column=4)
            if en_cell.value:
                old_en = str(en_cell.value)
                # 简单替换 Europe -> Europa
                new_en = old_en.replace("Europe", "Europa")
                en_cell.value = new_en
                en_cell.fill = FILL_YELLOW
            
            changes.append({
                "row": row_idx,
                "alias": old_name,
                "new_alias": new_name,
                "eox_code": str(ws.cell(row=row_idx, column=2).value)
            })
    
    if not changes:
        print(f"未找到成员: {old_name}")
        return None
    
    return wb, changes

if __name__ == "__main__":
    if len(sys.argv) < 4:
        print(__doc__)
        sys.exit(1)
    
    filepath = "D:\\Program Files\\ClaudePrj\\EPM-agent\\templates\\模板_维度交付件.xlsx"
    sheet = sys.argv[1]
    old_name = sys.argv[2]
    new_name = sys.argv[3]
    
    result = rename_member(filepath, sheet, old_name, new_name)
    
    if result:
        wb, changes = result
        output_path = f"D:\\Program Files\\ClaudePrj\\EPM-agent\\output\\维度交付件_已标注.xlsx"
        wb.save(output_path)
        wb.close()
        
        print(f"✅ 已完成改名，保存到: {output_path}")
        print(f"变更详情: {json.dumps(changes, ensure_ascii=False, indent=2)}")
        
        # 同时保存变更 JSON
        changes_json = {
            "dimension": sheet,
            "changes": changes,
            "output_file": output_path
        }
        with open("D:\\Program Files\\ClaudePrj\\EPM-agent\\output\\dimension_changes.json", "w", encoding="utf-8") as f:
            json.dump(changes_json, f, ensure_ascii=False, indent=2)
    else:
        sys.exit(1)
