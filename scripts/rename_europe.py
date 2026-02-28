# -*- coding: utf-8 -*-
"""
维度成员改名脚本 - 直接执行版
"""
import openpyxl
from openpyxl.styles import PatternFill
import json

# 颜色定义
FILL_YELLOW = PatternFill(start_color="FFFF00", end_color="FFFF00", fill_type="solid")

def main():
    filepath = r"D:\Program Files\ClaudePrj\EPM-agent\templates\模板_维度交付件.xlsx"
    output_path = r"D:\Program Files\ClaudePrj\EPM-agent\output\dim_geo_renamed.xlsx"
    changes_json_path = r"D:\Program Files\ClaudePrj\EPM-agent\output\dimension_changes.json"
    
    wb = openpyxl.load_workbook(filepath)
    
    # 查找包含"地区"的Sheet
    target_sheet = None
    for name in wb.sheetnames:
        if "地区" in name or "Geography" in name or name.startswith("11-"):
            target_sheet = name
            break
    
    if not target_sheet:
        print("未找到地区维度Sheet")
        return
    
    print(f"找到Sheet: {target_sheet}")
    ws = wb[target_sheet]
    
    old_name = "欧洲地区部"
    new_name = "欧罗巴地区部"
    old_name_i = "欧洲地区部_I"
    new_name_i = "欧罗巴地区部_I"
    changes = []
    
    # 遍历查找
    for row_idx in range(3, ws.max_row + 1):
        alias_cell = ws.cell(row=row_idx, column=1)
        alias_value = str(alias_cell.value).strip() if alias_cell.value else ""
        
        # 同时匹配原名和 I_Member
        if alias_value == old_name or alias_value == old_name_i:
            target_new_name = new_name_i if alias_value == old_name_i else new_name
            # 找到了！
            print(f"在第 {row_idx} 行找到: {alias_value}")
            
            # 修改别名
            alias_cell.value = target_new_name
            alias_cell.fill = FILL_YELLOW
            
            # 修改中文名（第3列）
            cn_cell = ws.cell(row=row_idx, column=3)
            original_cn = str(cn_cell.value) if cn_cell.value else ""
            cn_cell.value = target_new_name
            cn_cell.fill = FILL_YELLOW
            
            # 修改英文名（第4列）
            en_cell = ws.cell(row=row_idx, column=4)
            original_en = str(en_cell.value) if en_cell.value else ""
            # I_Member 的英文名也要改
            if old_name_i in alias_value:
                new_en = original_en.replace("Europe Input", "Europa Input").replace("Europe_I", "Europa_I")
            else:
                new_en = original_en.replace("Europe", "Europa")
            en_cell.value = new_en
            en_cell.fill = FILL_YELLOW
            
            # 记录变更
            eox_code = str(ws.cell(row=row_idx, column=2).value)
            changes.append({
                "type": "rename",
                "row": row_idx,
                "old_alias": alias_value,
                "new_alias": target_new_name,
                "old_name_cn": original_cn,
                "new_name_cn": target_new_name,
                "old_name_en": original_en,
                "new_name_en": new_en,
                "eox_code": eox_code
            })
    
    if changes:
        # 保存Excel
        wb.save(output_path)
        wb.close()
        print(f"\nOK saved to: {output_path}")
        
        # 保存变更JSON
        result = {
            "dimension": "Geography",
            "sheet": target_sheet,
            "change_count": len(changes),
            "changes": changes
        }
        with open(changes_json_path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"OK change log: {changes_json_path}")
        print(f"\n变更详情:\n{json.dumps(changes, ensure_ascii=False, indent=2)}")
    else:
        print(f"未找到成员: {old_name}")
        wb.close()

if __name__ == "__main__":
    main()
