# 飞书管理模块配置说明

## 基本配置项

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| operation_mode | 1 | 操作模式：<br>• 1: 从飞书导出数据到文件<br>• 2: 从JSON文件导入数据到飞书<br>• 3: 导入并导出一体化流程 |
| APP_ID | "" | 飞书应用的App ID |
| APP_SECRET | "" | 飞书应用的App Secret |
| APP_TOKEN | "" | 飞书多维表格的应用令牌 |
| TABLE_ID | "" | 飞书多维表格中具体数据表的ID |

## 字段配置项

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| prompt_field | "英文提示词" | 存储英文提示词的字段名 |
| title_field | "取标题" | 存储商品标题的字段名 |
| character_field | "请输入人物/神兽" | 存储人物/神兽名称的字段名 |
| chinese_check_field | "判断是否有中文" | 判断内容是否包含中文的字段名 |
| title_chinese_check_field | "判断标题是否有中文" | 判断标题是否包含中文的字段名 |
| export_status_field | "导出状态" | 记录导出状态的字段名（0:未导出, 1:已导出） |

## 导出配置项

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| max_elements | null | 每个JSON文件最大处理元素数量 |
| output_path | "./2_飞书管理/outputs" | 导出文件的保存路径 |
| english_prompts_filename | "english_prompts.txt" | 英文提示词文件名（用于文生图） |
| product_titles_filename | "product_titles.csv" | 商品标题文件名（旧格式） |
| unified_csv_filename | "product_data.csv" | 统一格式CSV文件名 |

## 导入配置项

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| json_folder_path | "" | JSON文件所在的文件夹路径 |