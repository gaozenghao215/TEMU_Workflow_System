#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
自动生成书籍关键元素模块

该模块用于自动生成书籍的关键元素，支持本地Ollama模型和硅基流动API两种方式。
主要功能包括：
1. 支持从JSON配置文件读取模型类型和书名列表
2. 支持从JSON配置文件读取硅基流动API密钥
3. 支持用户选择模型类型
4. 支持输入单本或多本书籍
5. 分批次生成关键元素（每批50个）
6. 实时显示生成的元素
7. 保存为JSON格式文件
"""

import json
import logging
import os
import time
from typing import List, Dict, Any, Optional

import requests


# 配置日志
# 设置日志的基本配置，包括日志级别和格式
# 日志文件应存储在与配置文件相同的目录下
script_dir = os.path.dirname(os.path.abspath(__file__))
log_file_path = os.path.join(script_dir, 'app.log')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file_path, encoding='utf-8'),
        logging.StreamHandler()
    ]
)

# 创建日志记录器实例
logger = logging.getLogger(__name__)


def load_config(config_file: str = "config.json") -> Dict[str, Any]:
    # 获取脚本所在目录
    script_dir = os.path.dirname(os.path.abspath(__file__))
    # 构建配置文件的绝对路径
    config_path = os.path.join(script_dir, config_file)
    # 日志文件路径与配置文件在同一目录下
    log_file_path = os.path.join(script_dir, 'app.log')
    
    try:
        if os.path.exists(config_path):
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            logger.info(f"配置文件加载成功: {config_path}")
            logger.info(f"日志文件路径: {log_file_path}")
            return config
        else:
            # 如果配置文件不存在，创建默认配置文件
            default_config = {
                "model_type": 1,
                "book_names": ["道德经", "傲慢与偏见"],
                "siliconflow_api_key": "",
                "target_count": 30,
                "output_path": "./1_文本生成/outputs",
                "output_filename": "",
                "batch_size": 50
            }
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(default_config, f, ensure_ascii=False, indent=2)
            logger.info(f"默认配置文件已创建: {config_path}")
            logger.info(f"日志文件路径: {log_file_path}")
            return default_config
    except Exception as e:
        logger.error(f"加载配置文件时出错: {e}")
        return {
            "model_type": 1,
            "book_names": ["道德经"],
            "siliconflow_api_key": "",
            "target_count": 30,
            "output_path": "./1_文本生成/outputs",
            "output_filename": "",
            "batch_size": 50
        }


def save_config(config: Dict[str, Any], config_file: str = "config.json"):
    """
    保存配置信息到JSON文件
    
    Args:
        config (Dict[str, Any]): 配置信息字典
        config_file (str): 配置文件路径，默认为"config.json"
    """
    # 获取脚本所在目录
    script_dir = os.path.dirname(os.path.abspath(__file__))
    # 构建配置文件的绝对路径
    config_path = os.path.join(script_dir, config_file)
    try:
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
        logger.info(f"配置已保存到: {config_path}")
    except Exception as e:
        logger.error(f"保存配置文件时出错: {e}")



# 硅基流动API密钥 - 已通过配置文件和环境变量方式管理
# 安全规范：禁止在代码中硬编码API密钥，应通过环境变量或配置文件管理
# API密钥优先级：函数参数 > 环境变量(SILICONFLOW_API_KEY) > 配置文件 > 硬编码（不推荐）
SILICONFLOW_API_KEY = ""  # 不推荐使用硬编码，仅供兼容性考虑


def is_service_available(url: str, timeout: int = 10) -> bool:
    """
    检查模型服务是否可用
    
    Args:
        url (str): 服务地址
        timeout (int): 超时时间（秒），设置为10秒以平衡响应速度与网络波动容忍度
        
    Returns:
        bool: 服务是否可用
    """
    try:
        logger.info(f"正在测试连接到: {url}")
        logger.info(f"设置超时时间: {timeout} 秒")
        # 使用较短的超时时间进行快速探测，避免卡顿主流程
        response = requests.get(url, timeout=timeout)
        logger.info(f"连接成功，收到响应")
        is_available = response.status_code == 200
        logger.info(f"服务检查返回状态码: {response.status_code}")
        if not is_available:
            logger.warning(f"服务不可用，期望状态码200，实际收到: {response.status_code}")
            if response.status_code == 401:
                logger.error("401错误表示认证失败，请检查API密钥是否正确")
            elif response.status_code == 403:
                logger.error("403错误表示禁止访问，请检查API密钥权限")
            elif response.status_code == 404:
                logger.error("404错误表示服务地址不存在，请检查URL是否正确")
        return is_available
    except requests.exceptions.ConnectionError as e:
        logger.warning(f"服务连接错误: {url}, 错误: {e}")
        logger.warning(f"服务连接错误: {e}")
        logger.warning("可能的原因:")
        logger.warning("  1. 网络连接问题")
        logger.warning("  2. 防火墙阻止了连接")
        logger.warning("  3. DNS解析问题")
        logger.warning("  4. 服务器不可达")
        return False
    except requests.exceptions.Timeout as e:
        logger.warning(f"服务检查超时: {url}, 错误: {e}")
        logger.warning(f"服务检查超时 ({timeout}秒): {e}")
        logger.warning("可能的原因:")
        logger.warning("  1. 网络延迟过高")
        logger.warning("  2. 服务器响应缓慢")
        logger.warning("  3. 网络连接不稳定")
        return False
    except requests.exceptions.RequestException as e:
        logger.warning(f"服务检查失败: {url}, 错误: {e}")
        logger.warning(f"服务检查失败: {e}")
        return False
    except Exception as e:
        logger.warning(f"服务检查未知错误: {url}, 错误: {e}")
        logger.warning(f"服务检查未知错误: {e}")
        return False


def call_siliconflow_api(prompt: str, 
                        api_key: Optional[str] = None,
                        model: str = "deepseek-ai/DeepSeek-V3",
                        max_retries: int = 5) -> str:
    """
    调用硅基流动API获取响应
    
    Args:
        prompt (str): 发送给模型的提示词
        api_key (str, optional): 硅基流动API密钥
        model (str): 使用的模型名称
        max_retries (int): 最大重试次数，增加到5次以提高成功率
        
    Returns:
        str: 模型生成的文本内容，如果调用失败则返回错误信息
    """
    url = "https://api.siliconflow.cn/v1/chat/completions"
    base_url = "https://api.siliconflow.cn"
    
    # 设置请求头
    headers = {
        "Content-Type": "application/json"
    }
    
    # 确定使用的API密钥优先级：
    # 1. 函数参数传入的api_key（最高优先级）
    # 2. 环境变量中的API密钥
    # 3. 代码中预设的API密钥（最低优先级）
    actual_api_key = api_key or os.environ.get("SILICONFLOW_API_KEY") or SILICONFLOW_API_KEY
    
    logger.info(f"API密钥来源检查:")
    if api_key:
        logger.info(f"  - 来自函数参数: {'已提供' if api_key else '未提供'}")
    if os.environ.get("SILICONFLOW_API_KEY"):
        env_key_preview = os.environ.get("SILICONFLOW_API_KEY")[:10] + "..." if len(os.environ.get("SILICONFLOW_API_KEY")) > 10 else os.environ.get("SILICONFLOW_API_KEY")
        logger.info(f"  - 来自环境变量: {env_key_preview}")
    if SILICONFLOW_API_KEY:
        code_key_preview = SILICONFLOW_API_KEY[:10] + "..." if len(SILICONFLOW_API_KEY) > 10 else SILICONFLOW_API_KEY
        logger.info(f"  - 来自代码硬编码: {code_key_preview}")
    
    logger.info(f"实际使用的API密钥: {'已设置' if actual_api_key else '未设置'}")
    
    if actual_api_key:
        headers["Authorization"] = f"Bearer {actual_api_key}"
        # 显示API密钥的部分信息用于调试（仅前10位）
        key_preview = actual_api_key[:10] + "..." if len(actual_api_key) > 10 else actual_api_key
        logger.info(f"使用的API密钥预览: {key_preview}")
    else:
        return "错误：未提供API密钥，请提供有效的硅基流动API密钥"
    
    
    # 构造请求载荷
    payload = {
        "model": model,
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "stream": False
    }
    
    logger.info(f"准备发送请求到 {url}")
    logger.info(f"请求负载大小: {len(str(payload))} 字符")
    
    # 实现重试机制，增加超时时间以适应大模型响应
    for attempt in range(max_retries):
        try:
            logger.info(f"开始第 {attempt + 1} 次尝试...")
            # 设置超时时间为None，表示无限等待直到请求完成
            response = requests.post(url, json=payload, headers=headers, timeout=None)
            logger.info(f"收到响应，状态码: {response.status_code}")
            logger.info(f"响应头: {dict(response.headers)}")
            
            # 打印响应内容的前500个字符用于调试
            response_text_preview = response.text[:500] + ("..." if len(response.text) > 500 else "")
            logger.info(f"响应内容预览: {response_text_preview}")
            
            # 检查状态码
            if response.status_code == 401:
                return "认证错误：API密钥无效或已过期，请检查您的硅基流动API密钥"
            elif response.status_code == 403:
                return "权限错误：API密钥没有访问该模型的权限"
            elif response.status_code == 404:
                return "模型错误：指定的模型未找到，请检查模型名称"
            elif response.status_code == 429:
                return "频率限制错误：请求过于频繁，请稍后再试"
            
            response.raise_for_status()
            data = response.json()
            result = data["choices"][0]["message"]["content"].strip()
            logger.info(f"解析响应完成，结果长度: {len(result)} 字符")
            
            # 打印结果的前500个字符用于调试
            result_preview = result[:500] + ("..." if len(result) > 500 else "")
            logger.info(f"结果内容预览: {result_preview}")
            
            logger.info(f"硅基流动API调用成功，尝试次数: {attempt + 1}")
            return result
        except requests.exceptions.ConnectionError:
            logger.warning(f"硅基流动API连接错误，尝试次数: {attempt + 1}")
            if attempt < max_retries - 1:
                time.sleep(10)  # 增加等待时间到10秒后重试
            else:
                return "连接错误：无法连接到硅基流动API"
        except requests.exceptions.Timeout:
            # 这个异常实际上不会被触发，因为我们设置了timeout=None
            logger.warning(f"硅基流动API超时错误，尝试次数: {attempt + 1}")
            if attempt < max_retries - 1:
                time.sleep(15)  # 增加等待时间到15秒后重试
            else:
                return "超时错误：请求超时，请检查网络连接或稍后重试"
        except requests.exceptions.RequestException:
            logger.warning(f"硅基流动API连接错误，尝试次数: {attempt + 1}")
            if attempt < max_retries - 1:
                time.sleep(10)  # 增加等待时间到10秒后重试
            else:
                return "连接错误：无法连接到硅基流动API"
        except requests.exceptions.Timeout:
            logger.warning(f"硅基流动API超时错误，尝试次数: {attempt + 1}")
            if attempt < max_retries - 1:
                time.sleep(15)  # 增加等待时间到15秒后重试
            else:
                return "超时错误：请求超时，请检查网络连接或稍后重试"
        except requests.exceptions.RequestException as e:
            logger.warning(f"硅基流动API请求失败，尝试次数: {attempt + 1}, 错误: {e}")
            if attempt < max_retries - 1:
                time.sleep(10)  # 增加等待时间到10秒后重试
            else:
                return f"请求失败：网络错误 - {e}"
        except KeyError as e:
            logger.error(f"硅基流动API响应解析错误: {e}")
            logger.error(f"响应数据结构: {data}")
            return "响应解析错误：返回数据格式不正确"
        except Exception as e:
            logger.error(f"硅基流动API未知错误: {e}")
            return f"请求失败：未知错误 - {e}"
    
    return "请求失败：达到最大重试次数"


def call_model(prompt: str,
               model: str = "deepseek-r1:8b",
               base_url: str = "http://localhost:11434",
               max_retries: int = 5) -> str:
    """
    调用AI模型获取响应
    
    Args:
        prompt (str): 发送给模型的提示词
        model (str): 使用的模型名称
        base_url (str): Ollama服务的基础URL
        max_retries (int): 最大重试次数，增加到5次以提高成功率
        
    Returns:
        str: 模型生成的文本内容，如果调用失败则返回错误信息
    """
    url = f"{base_url}/api/generate"
    
    
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False
    }
    
    logger.info(f"准备发送请求到 {url}")
    logger.info(f"请求负载大小: {len(str(payload))} 字符")
    
    # 实现重试机制，设置超时时间为None（无限等待）
    for attempt in range(max_retries):
        try:
            logger.info(f"开始第 {attempt + 1} 次尝试...")
            # 设置超时时间为None，表示无限等待直到请求完成
            response = requests.post(url, json=payload, timeout=None)
            logger.info(f"收到响应，状态码: {response.status_code}")
            response.raise_for_status()
            data = response.json()
            result = data["response"].strip()
            logger.info(f"解析响应完成，结果长度: {len(result)} 字符")
            logger.info(f"本地模型调用成功，尝试次数: {attempt + 1}")
            return result
        except requests.exceptions.ConnectionError:
            logger.warning(f"本地模型连接错误，尝试次数: {attempt + 1}")
            if attempt < max_retries - 1:
                logger.warning(f"连接错误，等待10秒后重试...")
                time.sleep(10)  # 增加等待时间到10秒后重试
            else:
                return "连接错误：无法连接到模型服务"
        except requests.exceptions.Timeout:
            # 这个异常实际上不会被触发，因为我们设置了timeout=None
            logger.warning(f"本地模型超时错误，尝试次数: {attempt + 1}")
            if attempt < max_retries - 1:
                logger.warning(f"超时错误，等待15秒后重试...")
                time.sleep(15)  # 增加等待时间到15秒后重试
            else:
                return "超时错误：请求超时，请检查服务状态或稍后重试"
        except requests.exceptions.RequestException as e:
            logger.warning(f"本地模型请求失败，尝试次数: {attempt + 1}, 错误: {e}")
            if attempt < max_retries - 1:
                logger.warning(f"请求失败，等待10秒后重试...")
                time.sleep(10)  # 增加等待时间到10秒后重试
            else:
                return f"请求失败：网络错误 - {e}"
        except Exception as e:
            logger.error(f"本地模型未知错误: {e}")
            return f"请求失败：未知错误 - {e}"
    
    return "请求失败：达到最大重试次数"


def generate_elements_in_batches(book_name: str, model_type: str, target_count: int, 
                                batch_size: int, api_key: str = None) -> List[Dict[str, Any]]:
    """
    分批次生成书籍关键元素，每批次固定生成指定数量的元素，不重试，最后追加批次直到达到目标数量
    确保批次间编号连续不间断
    
    Args:
        book_name (str): 书籍名称
        model_type (str): 模型类型 ("local" 或 "siliconflow")
        target_count (int): 目标元素数量，默认1000
        batch_size (int): 每批次元素数量，默认50
        api_key (str): 硅基流动API密钥，可选参数
        
    Returns:
        List[Dict[str, Any]]: 所有生成的关键元素列表，每个元素包含编号和名称
        或者错误信息字符串（以"错误"开头）
    """
    all_elements = []
    batch_num = 1
    used_numbers = set()  # 跟踪已使用的编号
    
    logger.info(f"开始生成《{book_name}》的关键元素，目标数量: {target_count}，每批生成{batch_size}个元素")
    
    # 持续生成批次直到达到目标数量
    max_attempts = target_count * 3  # 设置最大尝试次数，防止无限循环
    attempts = 0
    
    while len(all_elements) < target_count and attempts < max_attempts:
        # 计算当前批次的起始和结束编号
        start_num = len(all_elements) + 1
        # 确保最后一个批次不会超过目标数量
        remaining_count = target_count - len(all_elements)
        current_batch_size = min(batch_size, remaining_count)
        end_num = start_num + current_batch_size - 1
        
        # 检查是否有缺失的编号需要重新生成
        missing_numbers = [i for i in range(1, start_num) if i not in used_numbers]
        
        # 如果有缺失的编号，优先生成这些编号
        if missing_numbers:
            actual_start_num = min(missing_numbers)
            actual_end_num = min(actual_start_num + current_batch_size - 1, max(missing_numbers))
            actual_batch_size = actual_end_num - actual_start_num + 1
            
            # 确保不超过当前批次大小
            if actual_batch_size > current_batch_size:
                actual_end_num = actual_start_num + current_batch_size - 1
                actual_batch_size = current_batch_size
        else:
            # 正常情况，按顺序生成
            actual_start_num = start_num
            actual_end_num = end_num
            actual_batch_size = current_batch_size
        
        logger.info(f"\n正在生成第{batch_num}批次元素（{actual_start_num}-{actual_end_num}），批次大小: {actual_batch_size}...")
        logger.info(f"当前已累计元素数量: {len(all_elements)}")
        if missing_numbers:
            logger.info(f"检测到缺失编号: {missing_numbers[:10]}{'...' if len(missing_numbers) > 10 else ''}")
        
        # 定义发送给模型的提示词（针对当前批次）
        prompt = f"""
        请为《{book_name}》生成关键元素列表的第{batch_num}批次，严格按照以下格式要求输出：
        
        【格式要求】
        1. 生成{actual_start_num}到{actual_end_num}编号的关键元素，共{actual_batch_size}个
        2. 每行一个元素，严格按以下格式：编号. 元素名称 - 说明
        3. 严格示例格式：
           {actual_start_num}. 雨中玫瑰 - 舞会场景与爱情象征
           {actual_start_num + 1}. 书信裂痕 - 达西信件的情绪表达
           {actual_start_num + 2}. 阶梯光影 - 社会阶层的视觉隐喻
           ...
           {actual_end_num}. 永恒羽笔 - 简·奥斯汀的文学遗产，羽毛笔尖流淌的叙事
        
        【内容要求】
        提取书籍中的关键场景、象征物、经典台词、人物特征、隐喻元素等，
        确保每个元素都具备作为创意设计（如T恤印花）的价值。
        
        【重要说明】
        1. 编号从{actual_start_num}到{actual_end_num}连续，不能中断或重复
        2. 必须完整输出全部{actual_batch_size}个元素，不能中途停止或截断
        3. 严格按照示例格式输出，不要包含任何其他内容
        4. 只输出元素列表，不要包含任何解释、前言或总结
        5. 确保元素内容与书籍主题相关且具有创意价值
        6. 本次生成是连续编号的一部分，请确保与前序元素风格一致
        
        请严格按照以上要求，完整生成《{book_name}》第{batch_num}批次（编号{actual_start_num}-{actual_end_num}）的关键元素："""
        
        logger.info(f"正在调用{model_type}模型...")
        
        # 调用模型获取结果
        result = ""
        try:
            if model_type == "siliconflow":
                # 硅基流动API需要提供API密钥
                result = call_siliconflow_api(prompt, api_key)
            else:
                result = call_model(prompt)
            
            # 检查是否有错误信息
            if isinstance(result, str) and (result.startswith("错误代码") or result.startswith("错误：")):
                return result
            
            logger.info(f"模型调用完成，开始解析结果...")
            logger.info(f"模型返回结果长度: {len(result)} 字符")
        except Exception as e:
            logger.error(f"模型调用过程中发生异常: {e}")
            result = f"错误：模型调用失败 - {e}"
            return result
        
        # 解析当前批次的关键元素
        batch_elements = parse_numbered_elements(result)
        
        # 进一步处理元素，确保编号不重复
        filtered_elements = []
        duplicate_in_batch = 0
        for element in batch_elements:
            if element["编号"] not in used_numbers:
                filtered_elements.append(element)
                used_numbers.add(element["编号"])
            else:
                duplicate_in_batch += 1
        
        if duplicate_in_batch > 0:
            logger.warning(f"在当前批次中发现 {duplicate_in_batch} 个编号重复的元素，已过滤")
        
        logger.info(f"第{batch_num}批次解析完成，获得{len(filtered_elements)}个元素（过滤后）")
        
        # 显示前5个元素用于调试
        if filtered_elements:
            logger.info(f"前5个元素:")
            for i, elem in enumerate(filtered_elements[:5]):
                logger.info(f"  {elem['编号']}. {elem['名称']} - {elem['说明']}")
        else:
            logger.warning("警告：当前批次未提取到任何元素")
            # 显示部分模型返回结果用于调试
            result_lines = result.split('\n')
            logger.warning(f"模型返回结果前10行:")
            for i, line in enumerate(result_lines[:10]):
                logger.warning(f"  [{i+1:2d}] {line}")
        
        # 添加到总元素列表中
        all_elements.extend(filtered_elements)
        
        # 保存当前批次的结果到临时文件
        save_batch_to_temp_file(book_name, batch_num, filtered_elements)
        
        logger.info(f"第{batch_num}批次处理完成，当前总元素数: {len(all_elements)}")
        
        batch_num += 1
        attempts += 1
        
        # 如果已达到目标数量，停止生成
        if len(all_elements) >= target_count:
            break
        
        # 如果尝试次数过多，停止生成
        if attempts >= max_attempts:
            logger.warning(f"已达到最大尝试次数 ({max_attempts})，停止生成")
            break
    
    # 如果元素数量超过目标数量，截取前target_count个
    if len(all_elements) > target_count:
        logger.info(f"元素数量超过目标数量，截取前{target_count}个元素")
        all_elements = all_elements[:target_count]
        # 更新used_numbers集合
        used_numbers.clear()
        for element in all_elements:
            used_numbers.add(element["编号"])
    
    # 最终去重处理
    unique_elements = []
    seen_keys = set()
    final_duplicates = 0
    for element in all_elements:
        key = (element["编号"], element["名称"])
        if key not in seen_keys:
            seen_keys.add(key)
            unique_elements.append(element)
        else:
            final_duplicates += 1
    
    if final_duplicates > 0:
        logger.info(f"最终去重处理中发现 {final_duplicates} 个重复元素")
    
    return unique_elements


def parse_numbered_elements(response_text: str) -> List[Dict[str, Any]]:
    """
    从模型响应中解析带编号的关键元素
    
    Args:
        response_text (str): 模型生成的响应文本
        
    Returns:
        List[Dict[str, Any]]: 带编号的关键元素列表，每个元素包含编号和名称
    """
    elements = []
    lines = response_text.split('\n')
    
    logger.info(f"开始解析响应文本，共 {len(lines)} 行")
    logger.info(f"响应文本长度: {len(response_text)} 字符")
    
    # 打印前20行用于调试
    logger.info("响应文本前20行:")
    for i, line in enumerate(lines[:20]):
        logger.info(f"  [{i+1:2d}] {line}")
    
    if len(lines) > 20:
        logger.info("  ... (省略后续行)")
    
    for i, line in enumerate(lines):
        line = line.strip()
        # 严格按照示例格式解析：数字. 元素名称 - 说明
        if line and line[0].isdigit():
            # 查找第一个点的位置
            dot_index = line.find('. ')
            if dot_index != -1:
                try:
                    # 提取编号
                    number_str = line[:dot_index].strip()
                    number = int(number_str)
                    
                    # 提取点之后的内容
                    element_part = line[dot_index + 2:]
                    # 查找第一个" - "的位置
                    dash_index = element_part.find(' - ')
                    if dash_index != -1:
                        # 提取元素名称部分（" - "之前的内容）
                        element_name = element_part[:dash_index].strip()
                        element_desc = element_part[dash_index + 3:].strip()
                        if element_name:
                            elements.append({
                                "编号": number,
                                "名称": element_name,
                                "说明": element_desc
                            })
                            logger.info(f"成功解析元素 [{number}]: {element_name}")
                    else:
                        # 如果没有找到" - "，则整行作为元素名称
                        element_name = element_part.strip()
                        if element_name:
                            elements.append({
                                "编号": number,
                                "名称": element_name,
                                "说明": ""
                            })
                            logger.info(f"成功解析元素(无说明) [{number}]: {element_name}")
                except ValueError:
                    # 编号不是有效整数，跳过该行
                    logger.warning(f"警告：第 {i+1} 行编号无效: {line[:20]}...")
                    continue
            else:
                logger.warning(f"警告：第 {i+1} 行格式不正确（缺少点号）: {line[:20]}...")
        else:
            if line:  # 只打印非空行的警告
                logger.warning(f"跳过第 {i+1} 行（非数字开头）: {line[:30]}...")
    
    logger.info(f"解析完成，共提取 {len(elements)} 个有效元素")
    
    if elements:
        # 按编号排序
        elements.sort(key=lambda x: x["编号"])
        logger.info(f"元素已按编号排序，编号范围: {elements[0]['编号']}-{elements[-1]['编号']}")
        
        # 检查编号连续性
        if len(elements) > 1:
            start_num = elements[0]['编号']
            end_num = elements[-1]['编号']
            expected_count = end_num - start_num + 1
            if expected_count != len(elements):
                logger.warning(f"警告：编号不连续，期望数量 {expected_count}，实际数量 {len(elements)}")
        
        # 去重但保持顺序（基于编号和名称的组合）
        seen_elements = set()
        unique_elements = []
        duplicate_count = 0
        for element in elements:
            # 使用编号和名称的组合作为唯一标识
            element_key = (element["编号"], element["名称"])
            if element_key not in seen_elements:
                seen_elements.add(element_key)
                unique_elements.append(element)
            else:
                duplicate_count += 1
        
        if duplicate_count > 0:
            logger.info(f"发现 {duplicate_count} 个重复元素，已去除")
        
        return unique_elements
    else:
        logger.warning("未提取到任何有效元素")
        # 打印完整响应文本，如果文本不太长的话
        if len(response_text) < 2000:
            logger.warning("完整响应文本:")
            logger.warning(response_text)
        else:
            logger.warning("响应文本过长，仅显示前2000字符:")
            logger.warning(response_text[:2000])
        return elements


def save_batch_to_temp_file(book_name: str, batch_num: int, elements: List[Dict[str, Any]]):
    """
    保存当前批次的结果到临时文件
    
    Args:
        book_name (str): 书籍名称
        batch_num (int): 批次编号
        elements (List[Dict[str, Any]]): 当前批次的元素列表
    """
    # 使用书籍名称作为文件名，替换非法字符
    safe_book_name = "".join(c for c in book_name if c.isalnum() or c in (' ', '-', '_')).rstrip()
    filename = f"{safe_book_name}_第{batch_num}批元素.json"
    
    # 创建要保存的数据结构
    data = {
        "书名": book_name,
        "批次": batch_num,
        "关键元素": elements
    }
    
    # 保存为JSON文件
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        logger.info(f"✅ 第{batch_num}批元素已成功保存至临时文件: {filename}")
    except Exception as e:
        logger.error(f"❌ 保存第{batch_num}批元素到临时文件失败 ({filename}): {e}")


def save_to_json(book_name: str, elements: List[Dict[str, Any]], filename: str = None, output_path: str = None):
    """
    将书籍关键元素保存为JSON文件
    
    Args:
        book_name (str): 书籍名称
        elements (List[Dict[str, Any]]): 关键元素列表
        filename (str): 输出文件名，如果为None则使用配置文件中的设置或自动生成
        output_path (str): 输出路径
    """
    # 如果没有提供output_path，则使用默认路径
    if output_path is None:
        output_path = "./1_文本生成/outputs"
    
    # 确保输出路径存在
    if not os.path.exists(output_path):
        os.makedirs(output_path, exist_ok=True)
        
    # 如果没有提供filename，则先检查配置文件中的设置，否则自动生成
    if filename is None or filename == "":
        # 使用书籍名称作为文件名，替换非法字符
        safe_book_name = "".join(c for c in book_name if c.isalnum() or c in (' ', '-', '_')).rstrip()
        filename = f"{safe_book_name}_关键元素.json"
    
    # 完整的文件路径 - 使用os.path.join确保跨平台兼容性
    full_path = os.path.join(output_path, filename)
    
    # 创建要保存的数据结构，严格按照要求的格式
    data = {
        "书名": book_name,
        "关键元素总数": len(elements),
        "关键元素": elements
    }
    
    # 保存为JSON文件
    try:
        with open(full_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        logger.info(f"✅ 完整元素列表已成功保存至文件: {full_path}")
    except Exception as e:
        logger.error(f"❌ 保存完整元素列表到文件失败 ({full_path}): {e}")


def cleanup_temp_files(book_name: str, max_batch: int):
    """
    清理临时批次文件
    
    Args:
        book_name (str): 书籍名称
        max_batch (int): 最大批次号
    """
    logger.info("正在清理临时批次文件...")
    for batch_num in range(1, max_batch + 1):
        safe_book_name = "".join(c for c in book_name if c.isalnum() or c in (' ', '-', '_')).rstrip()
        filename = f"{safe_book_name}_第{batch_num}批元素.json"
        try:
            if os.path.exists(filename):
                os.remove(filename)
                logger.info(f"已删除临时文件: {filename}")
        except Exception as e:
            logger.error(f"删除临时文件 {filename} 时出错: {e}")
    logger.info("临时批次文件清理完成")


def cleanup_all_temp_files(book_name: str):
    """
    清理所有临时批次文件（不仅限于指定数量）
    
    Args:
        book_name (str): 书籍名称
    """
    logger.info("正在清理所有临时批次文件...")
    safe_book_name = "".join(c for c in book_name if c.isalnum() or c in (' ', '-', '_')).rstrip()
    
    # 查找所有匹配的临时文件并删除
    batch_file_pattern = f"{safe_book_name}_第*_批元素.json"
    deleted_count = 0
    
    # 遍历当前目录下的所有文件
    for filename in os.listdir('.'):
        if filename.startswith(safe_book_name) and filename.endswith("批元素.json"):
            try:
                os.remove(filename)
                logger.info(f"已删除临时文件: {filename}")
                deleted_count += 1
            except Exception as e:
                logger.error(f"删除临时文件 {filename} 时出错: {e}")
    
    logger.info(f"临时批次文件清理完成，共删除 {deleted_count} 个文件")


def main():
    """
    主函数 - 自动生成书籍关键元素
    """
    # 加载配置文件
    config = load_config()
    model_type_code = config.get("model_type", 1)
    book_names = config.get("book_names", ["道德经"])
    siliconflow_api_key = config.get("siliconflow_api_key", "")
    target_count = config.get("target_count")  # 确保从配置文件中读取，不设置默认值
    # 获取脚本所在目录作为基础路径
    script_dir = os.path.dirname(os.path.abspath(__file__))
    default_output_path = os.path.join(script_dir, "outputs")
    output_path = config.get("output_path", default_output_path)
    output_filename = config.get("output_filename", "")
    batch_size = config.get("batch_size", 50)
    
    # 将数字形式的model_type转换为字符串
    if model_type_code == 1:
        model_type = "local"
    elif model_type_code == 2:
        model_type = "siliconflow"
    else:
        model_type = "local"  # 默认使用本地模型
    
    logger.info(f"配置加载完成:")
    logger.info(f"  模型类型: {model_type} ({model_type_code})")
    logger.info(f"  书名列表: {book_names}")
    logger.info(f"  目标数量: {target_count}")  # 显示实际的目标数量
    logger.info(f"  输出路径: {output_path}")
    logger.info(f"  输出文件名: {output_filename}")
    if siliconflow_api_key:
        key_preview = siliconflow_api_key[:10] + "..." if len(siliconflow_api_key) > 10 else siliconflow_api_key
        logger.info(f"  API密钥预览: {key_preview}")
    else:
        logger.info(f"  API密钥: 未配置")
    
    # 不再询问用户选择，直接使用配置文件中的设置
    logger.info(f"直接使用配置文件中的设置运行程序...")
    
    # 更新配置（确保配置文件是最新的）
    config["model_type"] = model_type_code
    config["book_names"] = book_names
    config["siliconflow_api_key"] = siliconflow_api_key
    config["target_count"] = target_count
    config["output_path"] = output_path
    config["output_filename"] = output_filename
    save_config(config)
    
    logger.info(f"处理书籍列表: {book_names}")
    logger.info(f"书籍总数: {len(book_names)}")
    
    # 为每本书生成相应的关键元素
    for i, book_name in enumerate(book_names):
        logger.info(f"\n处理第 {i+1}/{len(book_names)} 本书: 《{book_name}》")
        logger.info(f"开始为《{book_name}》生成关键元素...")
        
        # 分批次生成元素，每批50个，直到达到目标数量
        if model_type == "siliconflow":
            logger.info(f"调用硅基流动API，使用模型类型: {model_type}")
            elements_with_numbers = generate_elements_in_batches(book_name, model_type, target_count, batch_size, siliconflow_api_key)
        else:
            logger.info(f"调用本地模型，使用模型类型: {model_type}")
            elements_with_numbers = generate_elements_in_batches(book_name, model_type, target_count, batch_size)
        
        # 检查是否有错误信息（以"错误代码"或"错误："开头）
        if isinstance(elements_with_numbers, str) and (elements_with_numbers.startswith("错误代码") or elements_with_numbers.startswith("错误：")):
            logger.error(f"处理《{book_name}》时发生错误: {elements_with_numbers}")
            logger.warning("程序将跳过当前书籍并继续处理下一本书...")
            continue
        
        # 最终去重处理（基于编号和名称的组合）
        seen_keys = set()
        unique_elements = []
        duplicate_count = 0
        
        for element in elements_with_numbers:
            key = (element["编号"], element["名称"])
            if key not in seen_keys:
                seen_keys.add(key)
                unique_elements.append(element)
            else:
                duplicate_count += 1
                
        if duplicate_count > 0:
            logger.info(f"最终去重完成，发现并移除了 {duplicate_count} 个重复元素")
            
        # 使用去重后的元素列表
        elements_with_numbers = unique_elements
        
        # 按编号排序
        elements_with_numbers.sort(key=lambda x: x["编号"])
        
        # 检查编号连续性
        if elements_with_numbers:
            start_num = elements_with_numbers[0]["编号"]
            end_num = elements_with_numbers[-1]["编号"]
            expected_count = end_num - start_num + 1
            actual_count = len(elements_with_numbers)
            
            logger.info(f"\n编号连续性检查:")
            logger.info(f"  起始编号: {start_num}")
            logger.info(f"  结束编号: {end_num}")
            logger.info(f"  期望数量: {expected_count}")
            logger.info(f"  实际数量: {actual_count}")
            
            if expected_count != actual_count:
                logger.warning(f"  警告: 编号可能不连续，缺少 {expected_count - actual_count} 个元素")
            elif start_num == 1 and end_num == actual_count:
                logger.info(f"  编号连续性良好，从1到{actual_count}连续")
            else:
                logger.info(f"  编号范围检查: 从{start_num}到{end_num}")
        
        # 保存最终结果到JSON文件
        save_to_json(book_name, elements_with_numbers, output_filename, output_path)
        
        logger.info(f"\n《{book_name}》的关键元素全部生成完成！")
        logger.info(f"共生成 {len(elements_with_numbers)} 个关键元素。")
        
        # 清理所有临时批次文件
        cleanup_all_temp_files(book_name)
        
        # 如果生成的元素数量不足目标数量，给出提示
        if len(elements_with_numbers) < target_count:
            logger.warning(f"提示：生成的元素数量不足{target_count}个。")
            logger.info("建议：如需完整列表请重新运行程序。")
    
    # 保存配置文件
    save_config(config)


if __name__ == "__main__":
    # 程序入口点
    main()