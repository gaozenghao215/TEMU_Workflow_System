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

## 核心功能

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

#### 导出英文提示词

```python
success = exporter.export_english_prompts(records, "英文提示词")
```

将英文提示词导出到 txt 文件。

#### 导出商品标题

```python
success = exporter.export_product_titles(records, "商品标题")
```

将商品标题导出到 CSV 文件。

### 自动导出

```python
success = exporter.auto_export(
    prompt_field="英文提示词",
    title_field="商品标题"
)
```

一键导出所有数据。

## JSON数据导入功能

### 功能说明

新增了从JSON文件读取关键元素并导入到飞书多维表格的功能。该功能可以：

1. 批量处理多个JSON文件
2. 自动检查重复数据，避免重复创建记录
3. 在JSON文件中标记处理状态（成功为1，失败为0）
4. 支持限制每个文件处理的元素数量（测试阶段默认为2个）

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

运行脚本后，会出现菜单选择：
```
请选择操作模式:
1. 导出飞书表格数据到txt/csv文件
2. 从JSON文件导入数据到飞书表格
```

选择选项2后：
1. 弹出文件夹选择对话框
2. 选择包含JSON文件的文件夹
3. 程序会处理所有JSON文件（每个文件默认只处理2个元素）
4. 将关键元素写入飞书多维表格
5. 自动更新JSON文件中的状态标记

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
count = exporter.process_json_file("文件路径", max_elements=2)
```

处理单个JSON文件，将关键元素写入飞书表格，默认每个文件最多处理2个元素。

#### 批量处理JSON文件

```python
exporter.batch_process_json_files("文件夹路径", max_elements=2)
```

批量处理指定文件夹中的JSON文件，默认每个文件最多处理2个元素。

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
success = exporter.auto_export(
    prompt_field="英文提示词",
    title_field="取标题"
)
```

## 输出文件

导出的数据将保存在项目目录下的 `output` 文件夹中：

- `english_prompts.txt`: 英文提示词文本文件
- `product_titles.csv`: 取标题 CSV 文件（保存在 B 列）

## 错误处理

SDK 内置了基本的错误处理机制，包括：

1. 网络请求超时处理
2. API 返回错误码解析
3. 异常捕获和日志输出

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
5. JSON文件导入功能测试阶段每个文件只处理2个元素，如需处理更多元素请修改max_elements参数
6. 程序会自动检查重复数据，避免重复创建记录