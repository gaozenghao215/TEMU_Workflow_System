# 3_2图像生成模块代码说明文档

## 项目概述

本项目是一个基于ComfyUI的自动化图像生成系统，支持三个主要工作流的自动化执行：
1. 生图（shengtu）- 根据提示词生成图像
2. 抠图（koutu）- 对生成的图像进行抠图处理
3. 套图（taotu）- 对抠图结果进行套图处理

项目通过与ComfyUI的API交互，动态修改工作流参数，实现端到端的自动化图像处理流程。

## 项目结构

```
3_2图像生成/
├── main.py                 # 主程序文件
├── config.json             # 配置文件
├── config.template.json    # 配置文件模板
├── CODE_README.md          # 代码说明文档
├── CONFIG_README.md        # 配置说明文档
├── workflows/              # 工作流定义文件目录
│   ├── shengtu.json        # 生图工作流
│   ├── koutu.json          # 抠图工作流
│   └── taotu.json          # 套图工作流
├── logs/                   # 日志目录
└── outputs/                # 输出目录
```

## 核心类说明

### ComfyUIClient 类

负责与ComfyUI服务器进行API通信的客户端类。

#### 主要方法：

- `__init__(self, server_address)`: 初始化客户端，设置服务器地址
- `get_workflow(self, workflow_name)`: 从本地文件加载工作流定义
- `queue_prompt(self, prompt)`: 提交工作流到ComfyUI执行队列
- `get_history(self, prompt_id)`: 获取工作流执行历史
- `get_images(self, prompt_id)`: 获取生成的图像信息
- `wait_for_completion(self, prompt_id, timeout)`: 等待工作流执行完成

### ComfyUIAutomation 类

自动化管理器，负责整个图像处理流程的协调和控制。

#### 主要方法：

- `__init__(self, config)`: 初始化自动化管理器
- `load_workflows(self)`: 加载所有工作流定义
- `select_file(self, title, filetypes)`: 图形界面文件选择器
- `_count_images_in_directory(self, directory)`: 统计目录中图片数量
- `_load_process_status(self, status_file)`: 加载处理状态文件
- `_save_process_status(self, status_file, status_data)`: 保存处理状态文件
- `execute_shengtu(self, custom_prompt, prompt_file, prompt_count)`: 执行生图工作流
- `execute_koutu(self, input_directory, process_count, start_index)`: 执行抠图工作流
- `execute_taotu(self, input_directory, process_count, start_index)`: 执行套图工作流
- `execute_full_pipeline(self, custom_prompt, prompt_file, prompt_count)`: 执行完整管道流程

## 工作流详解

### 生图工作流 (shengtu)

生图工作流根据提示词文件生成图像。主要处理逻辑：

1. 读取提示词文件，统计提示词数量
2. 根据提示词数量设置生图数量
3. 将所有提示词合并为一个字符串设置到工作流中
4. 动态修改保存路径前缀
5. 提交工作流并等待完成
6. 更新处理状态文件

关键节点修改：
- RandomPrompt节点：设置max_count和mutable_prompt
- SaveImage节点：修改filename_prefix参数

### 抠图工作流 (koutu)

抠图工作流对输入目录中的图像进行抠图处理。主要处理逻辑：

1. 根据输出目录中现有图片数量计算起始位置
2. 处理数量固定为100（根据项目规范）
3. 动态修改输入目录路径
4. 设置处理数量和起始位置参数
5. 提交工作流并等待完成
6. 更新处理状态文件

关键节点修改：
- StringConstant节点：修改输入目录路径
- Primitive integer节点（255）：设置处理数量
- Primitive integer节点（256）：设置起始位置

### 套图工作流 (taotu)

套图工作流对抠图结果进行套图处理。主要处理逻辑：

1. 根据输出目录中现有图片数量除以2计算起始位置
2. 处理数量固定为3（根据项目规范）
3. 动态修改输入目录路径
4. 设置处理数量和起始位置参数
5. 提交工作流并等待完成
6. 更新处理状态文件

关键节点修改：
- StringConstant节点：修改输入目录路径
- Primitive integer节点（398）：设置处理数量
- Primitive integer节点（399）：设置起始位置

## 配置文件说明

配置文件采用JSON格式，包含以下主要部分：

### server
配置ComfyUI服务器地址。

### workflows
配置各工作流的相关参数：
- shengtu: prompt_source, prompt_file, output_dir
- koutu: input_dir, output_dir
- taotu: input_dir, output_dir

### pipeline
配置管道执行顺序和各阶段是否启用。

### output
配置输出路径。

### logging
配置日志级别和日志文件路径。

## 命令行使用

程序支持通过命令行参数运行不同模式：

```
python main.py --mode full        # 运行完整流程（默认）
python main.py --mode shengtu     # 仅运行生图流程
python main.py --mode koutu       # 仅运行抠图流程
python main.py --mode taotu       # 仅运行套图流程
```

各模式支持的参数：
- `--prompt-file`: 生图提示词文件路径
- `--prompt-count`: 生图数量
- `--input-dir`: 输入目录路径
- `--process-count`: 处理数量
- `--start-index`: 起始索引

## 数量和路径传递机制

### 数量传递
1. 生图数量 = 提示词文件行数
2. 抠图数量 = 固定值100（不再依赖生图实际生成数量）
3. 套图数量 = 固定值3（不再依赖抠图实际生成数量）

### 起始位置计算
1. 生图模块：无起始位置概念，始终从0开始
2. 抠图模块：起始位置 = 抠图输出目录现有图片数量
3. 套图模块：起始位置 = 套图输出目录现有图片数量 ÷ 2

### 路径传递
1. 生图输出目录通过配置文件中的output_dir设置
2. 抠图输入目录 = 生图输出目录（从配置中获取）
3. 套图输入目录 = 抠图输出目录（从配置中获取）

## 状态文件机制

每个处理阶段都会在输出目录中生成process_status.json状态文件，记录：
- last_processed_time: 上次处理时间
- last_processed_count: 上次处理数量
- last_start_index: 上次起始位置（抠图和套图）
- total_files: 当前目录总文件数

状态文件用于支持增量处理，确保在程序中断后能够从上次中断的位置继续处理。

## 日志系统

程序使用Python内置logging模块记录日志，支持文件和控制台双重输出。日志级别可通过配置文件调整。

## 异常处理

程序对各种可能的异常情况进行处理：
- 文件不存在
- 目录不存在
- 网络通信异常
- 工作流执行失败

所有异常都会被记录到日志中，确保程序的稳定性和可调试性。

## 代码优化说明

### 目录配置一致性优化
修复了execute_full_pipeline方法中目录配置不一致的问题，现在从workflows配置中正确获取各阶段的输入输出目录。

### 配置更新逻辑优化
移除了execute_shengtu方法中不必要的配置更新代码，避免了动态修改config中的koutu和taotu数量配置项。

### 处理数量逻辑优化
根据项目规范，固定了koutu和taotu的处理数量（分别为100和3），不再依赖前一阶段的实际输出数量。

### 路径处理优化
优化了路径处理逻辑，确保从正确的配置项中获取输入输出目录路径。