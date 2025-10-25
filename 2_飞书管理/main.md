# 飞书多维表格数据读取与存储使用说明
https://open.feishu.cn/document/base-extensions/base-extension-introduction

## 简介

本文档详细介绍了如何使用 [飞书多维表格_sdk.py](file:///d:/TEMU%E7%9B%B8%E5%85%B3%E8%BD%AF%E4%BB%B6/TEMU-RPA%E8%BD%AF%E4%BB%B6/comfyuishengtu/%E9%A3%9E%E4%B9%A6%E5%A4%9A%E7%BB%B4%E8%A1%A8%E6%A0%BC_sdk.py) 实现飞书多维表格的数据读取和存储功能。

## 准备工作
1.获取APPID APP SECRET,飞书开发者平台创建应用。
2.权限配置，应用权限与文档权限不一致，需要在多维表格文档...更多->添加多维表格应用。

### 安装依赖

确保安装了必要的 Python 包：

```bash
pip install requests
pip install lark-oapi
```

### 获取必要凭证

要访问飞书多维表格，你需要准备以下信息：

<!-- APP ID: 飞书应用的唯一标识符，用于身份认证 -->
1. APP ID
<!-- APP SECRET: 飞书应用的密钥，用于获取访问令牌 -->
2. APP SECRET
<!-- APP TOKEN: 飞书多维表格的应用令牌，用于标识特定的多维表格应用 -->
3. APP TOKEN
<!-- TABLE ID: 多维表格中具体数据表的唯一标识符 -->
4. TABLE ID

这些信息可以从飞书开发者平台和多维表格的 URL 中获取。

## 配置文件说明

系统通过 `config.json` 文件进行配置，包含以下字段：

| 字段名 | 默认值 | 说明 |
|--------|--------|------|
| operation_mode | 1 | 操作模式：<br>• 1: 从飞书导出数据到文件<br>• 2: 从JSON文件导入数据到飞书<br>• 3: 导入并导出一体化流程 |
| APP_ID | "" | 飞书应用的App ID |
| APP_SECRET | "" | 飞书应用的App Secret |
| APP_TOKEN | "" | 飞书多维表格的应用令牌 |
| TABLE_ID | "" | 飞书多维表格中具体数据表的ID |
| prompt_field | "英文提示词" | 存储英文提示词的字段名 |
| title_field | "取标题" | 存储商品标题的字段名 |
| max_elements | 2 | 每个JSON文件最大处理元素数量 |
| character_field | "请输入人物/神兽" | 存储人物/神兽名称的字段名 |
| chinese_check_field | "判断是否有中文" | 判断内容是否包含中文的字段名 |
| title_chinese_check_field | "判断标题是否有中文" | 判断标题是否包含中文的字段名 |
| export_status_field | "导出状态" | 记录导出状态的字段名（0:未导出, 1:已导出） |
| output_path | "./2_飞书管理/outputs" | 导出文件的保存路径 |
| english_prompts_filename | "english_prompts.txt" | 英文提示词文件名（用于文生图） |
| product_titles_filename | "product_titles.csv" | 商品标题文件名（旧格式） |
| unified_csv_filename | "product_data.csv" | 统一格式CSV文件名 |
| json_folder_path | "" | JSON文件所在的文件夹路径 |

## 核心功能

### 操作模式

系统支持三种操作模式：

1. **模式1：导出数据到文件**
   - 从飞书多维表格获取数据
   - 检查数据完整性
   - 过滤包含中文的记录
   - 生成统一格式CSV文件和用于文生图的TXT文件
   - 更新导出状态

2. **模式2：从JSON文件导入数据**
   - 从指定文件夹读取JSON文件
   - 解析关键元素数据
   - 检查重复记录
   - 导入到飞书多维表格
   - 更新JSON文件状态

3. **模式3：导入并导出一体化流程**
   - 执行模式2（导入JSON数据到飞书）
   - 等待数据生成完成
   - 执行模式1（从飞书导出数据）

### 初始化导出器

```python
exporter = FeishuAutoExporter(
    app_id=YOUR_APP_ID,
    app_secret=YOUR_APP_SECRET,
    app_token=YOUR_APP_TOKEN,
    table_id=YOUR_TABLE_ID
)
```

### 获取访问令牌

```python
success = exporter.get_access_token()
```

该方法会自动获取访问令牌，这是访问飞书 API 的必要步骤。

### 获取所有记录

```python
records = exporter.get_all_records()
```

此方法会自动处理分页，获取表格中的所有记录。

### 字段检测

```python
field_names = exporter.detect_field_names(records)
```

自动检测表格中的所有字段名称。

### 数据提取

```python
values = exporter.extract_data_by_field(records, "字段名")
```

从指定字段中提取数据。

### 数据导出

#### 导出统一CSV文件

```python
success = exporter.export_unified_csv(records)
```

导出统一格式的CSV文件，包含四列：
- A列：图片名（预留，初始为空）
- B列：标题（对应"取标题"字段）
- C列：状态（预留，初始为空）
- D列：英文提示词（对应"英文提示词"字段）

#### 从CSV文件提取TXT文件

```python
success = exporter.extract_txt_from_csv()
```

从统一CSV文件中提取英文提示词生成TXT文件，用于文生图流程。

### 自动导出

```python
success = exporter.auto_export()
```

一键导出所有数据，包含完整的数据检查和过滤流程。

## 数据质量控制规则

### 数据完整性检查规则

1. 检查以下关键字段是否已生成完成：
   - 英文提示词字段
   - 商品标题字段
   - 中文检查字段
   - 标题中文检查字段
2. 如果数据不完整，系统会等待最多10分钟，并周期性重检

### 中文内容过滤规则

1. 直接检查英文提示词和标题字段内容是否包含中文字符
2. 检查英文提示词是否为空
3. 检查英文提示词是否包含"Note"字符串
4. 如果任一条件满足，则跳过该记录不导出

### 增量导出规则

1. 检查"导出状态"字段，如果值为1（已导出），则跳过该记录
2. 导出成功后更新对应记录的"导出状态"为1
3. 状态更新具有重试机制（最多3次，指数退避）

## JSON数据导入功能

### 功能说明

新增了从JSON文件读取关键元素并导入到飞书多维表格的功能。该功能可以：

1. 批量处理多个JSON文件
2. 自动检查重复数据，避免重复创建记录
3. 在JSON文件中标记处理状态（成功为1，失败为0）
4. 支持限制每个文件处理的元素数量

### JSON文件格式要求

JSON文件需要包含以下结构：

```json
{
  "书名": "书籍名称",
  "关键元素": [
    {
      "编号": 1,
      "名称": "关键元素名称",
      "说明": "关键元素说明"
    }
    // 更多元素...
  ]
}
```

处理后会自动添加状态字段：
```json
{
  "编号": 1,
  "名称": "关键元素名称",
  "说明": "关键元素说明",
  "状态": 1  // 1表示成功，0表示失败
}
```

### 使用方法

运行脚本后，会根据配置文件中的操作模式自动执行相应功能。

### 核心方法

#### 检查记录是否存在

```python
exists = exporter.is_record_exists("人物/神兽名称")
```

检查指定的人物/神兽是否已存在于表格中，用于去重检查。

#### 创建新记录

```python
success = exporter.create_record("书名", "人物/神兽名称")
```

在飞书多维表格中创建新的记录。

#### 处理单个JSON文件

```python
count = exporter.process_json_file("文件路径")
```

处理单个JSON文件，将关键元素写入飞书表格。

#### 批量处理JSON文件

```python
exporter.batch_process_json_files("文件夹路径")
```

批量处理指定文件夹中的JSON文件。

## 使用示例

```
# 配置信息
CONFIG = {
    "APP_ID": "your_app_id",
    "APP_SECRET": "your_app_secret",
    "APP_TOKEN": "your_app_token",
    "TABLE_ID": "your_table_id"
}

# 创建导出器实例
exporter = FeishuAutoExporter(
    app_id=CONFIG["APP_ID"],
    app_secret=CONFIG["APP_SECRET"],
    app_token=CONFIG["APP_TOKEN"],
    table_id=CONFIG["TABLE_ID"]
)

# 自动导出数据
success = exporter.auto_export()
```

## 输出文件

导出的数据将保存在项目目录下的 `output` 文件夹中：

- `product_data.csv`: 统一格式CSV文件
- `english_prompts.txt`: 英文提示词文本文件（从CSV文件中提取）

## 错误处理

SDK 内置了基本的错误处理机制，包括：

1. 网络请求超时处理
2. API 返回错误码解析
3. 异常捕获和日志输出
4. 重试机制（最多3次，指数退避）

如果遇到问题，请查看控制台输出的错误信息。

## 自定义配置

你可以通过修改以下参数来自定义导出行为：

1. 修改字段名称以匹配你的表格结构
2. 调整分页大小（默认为 100 条记录）
3. 更改输出文件路径和格式
4. 调整每个JSON文件处理的元素数量

## 注意事项

1. 确保网络连接正常
2. 检查凭证信息是否正确
3. 确认字段名称与表格中的一致
4. 注意 API 调用频率限制
5. 程序会自动检查重复数据，避免重复创建记录
6. 导出时会自动过滤包含中文的记录
7. 系统具有完善的日志记录功能，便于问题排查