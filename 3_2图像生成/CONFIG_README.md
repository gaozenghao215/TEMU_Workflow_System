# 3_2图像生成模块配置说明

## 配置文件结构

```json
{
  "server": {
    "address": "127.0.0.1:8188"
  },
  "workflows": {
    "shengtu": {
      "prompt_source": "file",
      "prompt_file": "D:\\TEMU_Workflow_System\\2_飞书管理\\outputs\\english_prompts.txt",
      "output_dir": "gzh生图"
    },
    "koutu": {
      "input_dir": "D:\\TEMU\\ComfyUI-CustomVip\\output\\gzh生图",
      "output_dir": "D:\\TEMU\\ComfyUI-CustomVip\\output\\gzh抠图"
    },
    "taotu": {
      "input_dir": "D:\\TEMU\\ComfyUI-CustomVip\\output\\gzh抠图",
      "output_dir": "D:\\TEMU\\ComfyUI-CustomVip\\output\\gzh套图"
    }
  },
  "pipeline": {
    "order": ["shengtu", "koutu", "taotu"],
    "shengtu": {
      "enabled": true
    },
    "koutu": {
      "enabled": true
    },
    "taotu": {
      "enabled": true
    }
  },
  "output": {
    "path": "./3_2图像生成/outputs"
  },
  "logging": {
    "level": "INFO",
    "file": "./3_2图像生成/logs/app.log"
  }
}
```

## 配置项说明

### server
- `address`: ComfyUI服务器地址

### workflows
#### shengtu (生图)
- `prompt_source`: 提示词来源，目前固定为"file"
- `prompt_file`: 提示词文件路径，指向飞书管理模块的输出文件
- `output_dir`: 生图输出目录名称，默认为"gzh生图"

#### koutu (抠图)
- `input_dir`: 抠图输入目录，即生图的输出目录
- `output_dir`: 抠图输出目录

#### taotu (套图)
- `input_dir`: 套图输入目录，即抠图的输出目录
- `output_dir`: 套图输出目录

### pipeline
- `order`: 工作流执行顺序，按列表顺序执行
- `shengtu.enabled`: 是否在管道中执行生图流程
- `koutu.enabled`: 是否在管道中执行抠图流程
- `taotu.enabled`: 是否在管道中执行套图流程

### output
- `path`: 本地输出路径

### logging
- `level`: 日志级别
- `file`: 日志文件路径

## 自动化处理机制

### 数量传递规则
1. 生图数量 = 提示词文件行数
2. 抠图数量 = 固定值100（不再依赖生图实际生成数量）
3. 套图数量 = 固定值3（不再依赖抠图实际生成数量）

### 起始位置计算规则
1. 生图模块：无起始位置概念，始终从0开始
2. 抠图模块：起始位置 = 抠图输出目录现有图片数量
3. 套图模块：起始位置 = 套图输出目录现有图片数量 ÷ 2

### 实时目录扫描机制
每个处理阶段开始时，通过实时扫描相关目录中的文件数量来确定起始位置，确保处理的连续性和准确性。

## 命令行使用说明

```
可以通过命令行参数来运行不同的流程：

```
python main.py --mode full        # 运行完整流程（默认）
python main.py --mode shengtu     # 仅运行生图流程
python main.py --mode koutu       # 仅运行抠图流程
python main.py --mode taotu       # 仅运行套图流程
```

对于独立运行特定流程，可以使用以下参数：

```
# 生图流程参数
python main.py --mode shengtu --prompt-file path/to/prompts.txt --prompt-count 50

# 抠图流程参数
python main.py --mode koutu --input-dir path/to/input --process-count 100 --start-index 0

# 套图流程参数
python main.py --mode taotu --input-dir path/to/input --process-count 3 --start-index 0
```

## 管道执行控制

在配置文件的 `pipeline` 部分，可以通过 `enabled` 参数控制各阶段是否在完整管道中执行：

```json
"pipeline": {
  "order": ["shengtu", "koutu", "taotu"],
  "shengtu": {
    "enabled": true
  },
  "koutu": {
    "enabled": true
  },
  "taotu": {
    "enabled": true
  }
}
```

将某个阶段的 `enabled` 设置为 `false` 可以跳过该阶段的执行，例如：

```json
"pipeline": {
  "order": ["shengtu", "koutu", "taotu"],
  "shengtu": {
    "enabled": true
  },
  "koutu": {
    "enabled": false
  },
  "taotu": {
    "enabled": true
  }
}
```

上述配置将跳过抠图阶段，直接从生图到套图。