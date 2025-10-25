#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ComfyUI工作流自动化脚本
支持生图、抠图、套图三个工作流的自动化执行
2025-10-5 测试可行版本
"""

import json
import requests
import time
import os
import uuid
from typing import Dict, Any, Optional, List
import threading
from queue import Queue
import logging
import tkinter as tk
from tkinter import filedialog

# 获取当前脚本所在目录
script_dir = os.path.dirname(os.path.abspath(__file__))

# 配置日志
def setup_logging(config):
    """设置日志系统"""
    log_config = config.get("logging", {})
    log_level = getattr(logging, log_config.get("level", "INFO").upper())
    log_file = log_config.get("file", "./3_2图像生成/app.log")
    
    # 确保日志目录存在
    log_dir = os.path.dirname(log_file)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)
    
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler()
        ]
    )
    return logging.getLogger(__name__)

def load_config(config_file: str = "config.json"):
    """加载配置文件"""
    config_path = os.path.join(script_dir, config_file)
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        logger.error(f"配置文件不存在: {config_path}")
        return {}
    except Exception as e:
        logger.error(f"加载配置文件时出错: {e}")
        return {}

# 加载配置
config = load_config()
logger = setup_logging(config)

class ComfyUIClient:
    """ComfyUI API客户端"""
    
    def __init__(self, server_address: str = "127.0.0.1:8188"):
        self.server_address = server_address
        self.client_id = str(uuid.uuid4())
        self.session = requests.Session()
        
    def get_workflow(self, workflow_name: str) -> Dict[str, Any]:
        """获取工作流配置"""
        # 获取当前脚本所在目录
        script_dir = os.path.dirname(os.path.abspath(__file__))
        # 构建工作流文件的绝对路径
        workflow_file = os.path.join(script_dir, "workflows", f"{workflow_name}.json")
        if not os.path.exists(workflow_file):
            raise FileNotFoundError(f"工作流文件不存在: {workflow_file}")
            
        with open(workflow_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def queue_prompt(self, prompt: Dict[str, Any]) -> str:
        """提交工作流到队列"""
        p = {"prompt": prompt, "client_id": self.client_id}
        data = json.dumps(p).encode('utf-8')
        
        response = self.session.post(
            f"http://{self.server_address}/prompt",
            data=data,
            headers={'Content-Type': 'application/json'}
        )
        
        if response.status_code == 200:
            result = response.json()
            return result['prompt_id']
        else:
            raise Exception(f"提交工作流失败: {response.status_code} - {response.text}")
    
    def get_history(self, prompt_id: str) -> Dict[str, Any]:
        """获取工作流执行历史"""
        response = self.session.get(f"http://{self.server_address}/history/{prompt_id}")
        if response.status_code == 200:
            return response.json()
        else:
            raise Exception(f"获取历史失败: {response.status_code}")
    
    def get_images(self, prompt_id: str) -> List[Dict[str, Any]]:
        """获取生成的图像"""
        history = self.get_history(prompt_id)
        if prompt_id in history:
            outputs = history[prompt_id].get('outputs', {})
            images = []
            for node_id, node_output in outputs.items():
                if 'images' in node_output:
                    for image_info in node_output['images']:
                        images.append({
                            'filename': image_info['filename'],
                            'subfolder': image_info.get('subfolder', ''),
                            'type': image_info.get('type', 'output')
                        })
            return images
        return []
    
    def wait_for_completion(self, prompt_id: str, timeout: int = 10000) -> bool:#
        """等待工作流完成"""
        start_time = time.time()
        while time.time() - start_time < timeout:
            try:
                history = self.get_history(prompt_id)
                if prompt_id in history:
                    status = history[prompt_id].get('status', {})
                    if status.get('status_str') == 'success':
                        return True
                    elif status.get('status_str') == 'error':
                        logger.error(f"工作流执行失败: {status}")
                        return False
                time.sleep(2)
            except Exception as e:
                logger.error(f"检查状态时出错: {e}")
                time.sleep(2)
        return False
class ComfyUIAutomation:
    """ComfyUI自动化管理器"""
    
    def __init__(self, config: dict = None):
        # 如果没有传入配置，则加载默认配置
        if config is None:
            config = load_config()
        
        # 从配置中获取服务器地址
        server_config = config.get("server", {})
        server_address = server_config.get("address", "127.0.0.1:8188")
        
        self.client = ComfyUIClient(server_address)
        self.workflows = {}
        self.config = config
        self.load_workflows()
    
    def select_file(self, title: str = "选择文件", filetypes: List[tuple] = None) -> Optional[str]:
        """使用图形界面选择文件"""
        if filetypes is None:
            filetypes = [("文本文件", "*.txt"), ("所有文件", "*.*")]
        
        root = tk.Tk()
        root.withdraw()  # 隐藏主窗口
        
        file_path = filedialog.askopenfilename(
            title=title,
            filetypes=filetypes
        )
        
        root.destroy()  # 销毁窗口
        
        return file_path if file_path else None
    
    def load_workflows(self):
        """加载所有工作流"""
        # 获取当前脚本所在目录
        script_dir = os.path.dirname(os.path.abspath(__file__))
        # 构建工作流目录的绝对路径
        workflows_dir = os.path.join(script_dir, "workflows")
        
        # 确保workflows目录存在
        if not os.path.exists(workflows_dir):
            raise FileNotFoundError(f"工作流目录不存在: {workflows_dir}")
            
        # 加载所有工作流配置
        workflow_names = ['shengtu', 'koutu', 'taotu']
        for name in workflow_names:
            try:
                self.workflows[name] = self.client.get_workflow(name)
                logger.info(f"成功加载工作流: {name}")
            except Exception as e:
                logger.error(f"加载工作流 {name} 失败: {e}")
    
    def _count_images_in_directory(self, directory: str) -> int:
        """计算目录中图片文件的数量"""
        if not os.path.exists(directory):
            logger.warning(f"目录不存在: {directory}")
            return 0
        
        count = 0
        for filename in os.listdir(directory):
            if filename.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.gif')):
                count += 1
        
        logger.info(f"目录 {directory} 中找到 {count} 张图片")
        return count
    
    def _load_process_status(self, status_file: str) -> dict:
        """加载处理状态文件"""
        if os.path.exists(status_file):
            try:
                with open(status_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"读取状态文件失败: {e}")
        return {}
    
    def _save_process_status(self, status_file: str, status_data: dict):
        """保存处理状态文件"""
        try:
            # 确保目录存在
            status_dir = os.path.dirname(status_file)
            if status_dir and not os.path.exists(status_dir):
                os.makedirs(status_dir, exist_ok=True)
                
            with open(status_file, 'w', encoding='utf-8') as f:
                json.dump(status_data, f, ensure_ascii=False, indent=2)
            logger.info(f"状态文件已保存: {status_file}")
        except Exception as e:
            logger.error(f"保存状态文件失败: {e}")
    
    def execute_shengtu(self, custom_prompt: Optional[str] = None, prompt_file: Optional[str] = None, 
                       prompt_count: Optional[int] = None) -> str:
        """执行生图工作流
        Args:
            custom_prompt: 自定义提示词
            prompt_file: 提示词文件路径
            prompt_count: 自定义生图数量，仅在使用prompt_file时有效
        """
        logger.info("开始执行生图工作流...")
        
        workflow = self.workflows['shengtu'].copy()
        
        # 如果没有提供提示词文件，则从配置中获取
        if not prompt_file:
            workflows_config = self.config.get("workflows", {})
            shengtu_config = workflows_config.get("shengtu", {})
            prompt_file = shengtu_config.get("prompt_file", "")
        
        # 如果提供了提示词文件，读取并处理
        if prompt_file and os.path.exists(prompt_file):
            try:
                with open(prompt_file, 'r', encoding='utf-8') as f:
                    prompts = [line.strip() for line in f.readlines() if line.strip()]
                
                if prompts:
                    # 统计提示词数量
                    file_prompt_count = len(prompts)
                    logger.info(f"从文件 {prompt_file} 读取到 {file_prompt_count} 个提示词")
                    
                    # 确定实际使用的生图数量
                    if prompt_count is not None:
                        actual_prompt_count = prompt_count
                        logger.info(f"使用自定义生图数量: {prompt_count}")
                    else:
                        actual_prompt_count = file_prompt_count
                        logger.info(f"使用文件行数作为生图数量: {file_prompt_count}")
                    
                    # 更新配置中的koutu和taotu数量
                    if "workflows" in self.config:
                        # 更新koutu配置
                        if "koutu" in self.config["workflows"]:
                            self.config["workflows"]["koutu"]["count"] = actual_prompt_count
                            logger.info(f"更新koutu配置数量为: {actual_prompt_count}")
                        else:
                            self.config["workflows"]["koutu"] = {"count": actual_prompt_count}
                            logger.info(f"创建koutu配置，数量为: {actual_prompt_count}")
                        
                        # 更新taotu配置
                        if "taotu" in self.config["workflows"]:
                            # 套图数量与生图数量一致
                            taotu_count = actual_prompt_count
                            self.config["workflows"]["taotu"]["count"] = taotu_count
                            logger.info(f"更新taotu配置数量为: {taotu_count}")
                        else:
                            # 套图数量与生图数量一致
                            taotu_count = actual_prompt_count
                            self.config["workflows"]["taotu"] = {"count": taotu_count}
                            logger.info(f"创建taotu配置，数量为: {taotu_count}")
                    
                    # 修改RandomPrompt节点的max_count和mutable_prompt
                    for node_id, node_data in workflow.items():
                        if node_data.get('class_type') == 'RandomPrompt':
                            if 'inputs' in node_data and 'max_count' in node_data['inputs']:
                                workflow[node_id]['inputs']['max_count'] = actual_prompt_count
                                logger.info(f"设置生图数量为: {actual_prompt_count}")
                            # 将所有提示词连接成一个字符串设置到mutable_prompt
                            if 'inputs' in node_data and 'mutable_prompt' in node_data['inputs']:
                                # 使用换行符连接所有提示词
                                combined_prompts = "\n".join(prompts)
                                workflow[node_id]['inputs']['mutable_prompt'] = combined_prompts
                                logger.info(f"设置提示词内容，共 {len(prompts)} 行")
                            break
                    
                    # 使用第一个提示词作为示例显示
                    logger.info(f"示例提示词: {prompts[0][:100]}...")
                else:
                    logger.warning(f"文件 {prompt_file} 为空或没有有效提示词")
                    
            except Exception as e:
                logger.error(f"读取提示词文件失败: {e}")
                return None
        
        # 如果提供了自定义提示词，修改工作流
        elif custom_prompt:
            # 找到RandomPrompt节点并修改提示词
            for node_id, node_data in workflow.items():
                if node_data.get('class_type') == 'RandomPrompt':
                    # 修改mutable_prompt
                    if 'inputs' in node_data and 'mutable_prompt' in node_data['inputs']:
                        workflow[node_id]['inputs']['mutable_prompt'] = custom_prompt
                        logger.info(f"使用自定义提示词: {custom_prompt[:100]}...")
                    break
        
        # 修改保存图像节点的filename_prefix
        workflows_config = self.config.get("workflows", {})
        shengtu_config = workflows_config.get("shengtu", {})
        output_dir = shengtu_config.get("output_dir", "gzh生图")
        for node_id, node_data in workflow.items():
            if node_data.get('class_type') == 'SaveImage':
                if 'inputs' in node_data and 'filename_prefix' in node_data['inputs']:
                    old_prefix = workflow[node_id]['inputs']['filename_prefix']
                    new_prefix = f"{output_dir}/A"
                    workflow[node_id]['inputs']['filename_prefix'] = new_prefix
                    logger.info(f"修改保存路径前缀: {old_prefix} -> {new_prefix}")
                    break
        
        # 提交工作流
        prompt_id = self.client.queue_prompt(workflow)
        logger.info(f"生图工作流已提交，ID: {prompt_id}")
        
        # 等待完成
        if self.client.wait_for_completion(prompt_id):
            images = self.client.get_images(prompt_id)
            logger.info(f"生图完成，生成 {len(images)} 张图片")
            
            # 确定实际处理数量
            actual_process_count = actual_prompt_count if 'actual_prompt_count' in locals() else len(images)
            logger.info(f"实际处理数量: {actual_process_count}")
            
            # 如果配置中存在状态文件设置，则更新状态文件
            if "status_files" in self.config and "output" in self.config:
                try:
                    status_config = self.config["status_files"]
                    output_config = self.config["output"]
                    
                    # 获取状态文件路径和输出目录
                    shengtu_status_file = status_config.get("shengtu")
                    shengtu_dir = output_config.get("shengtu_dir")
                    
                    # 只有当两个路径都存在时才更新状态文件
                    if shengtu_status_file and shengtu_dir:
                        shengtu_status = {
                            "last_processed_time": time.strftime("%Y-%m-%d %H:%M:%S"),
                            "last_processed_count": actual_process_count,
                            "total_files": self._count_images_in_directory(shengtu_dir)
                        }
                        self._save_process_status(shengtu_status_file, shengtu_status)
                except Exception as e:
                    logger.warning(f"更新状态文件时出现异常，跳过: {e}")
            
            return prompt_id
        else:
            logger.error("生图工作流执行失败")
            return None
    
    def execute_koutu(self, input_directory: str = None, 
                     process_count: int = None, start_index: int = None) -> str:
        """执行抠图工作流"""
        logger.info("开始执行抠图工作流...")
        
        # 如果没有提供参数，则从配置中获取
        if input_directory is None or process_count is None or start_index is None:
            workflows_config = self.config.get("workflows", {})
            koutu_config = workflows_config.get("koutu", {})
            
            if input_directory is None:
                input_directory = koutu_config.get("input_dir", "D:\\TEMU\\ComfyUI-CustomVip\\output\\gzh生图")
            
            if process_count is None:
                # 从配置中读取处理数量，如果配置中没有则使用默认值100
                process_count = koutu_config.get("count", 100)
                logger.info(f"使用配置文件中的处理数量: {process_count}")
            
            if start_index is None:
                # 根据抠图输出目录中的图片数量计算起始位置
                output_directory = koutu_config.get("output_dir", "D:\\TEMU\\ComfyUI-CustomVip\\output\\gzh抠图")
                start_index = self._count_images_in_directory(output_directory)
                logger.info(f"基于抠图输出目录图片数量计算抠图起始位置: {start_index}")
        
        # 验证输入目录是否存在且包含图片
        if not os.path.exists(input_directory):
            logger.error(f"输入目录不存在: {input_directory}")
            return None
            
        input_image_count = self._count_images_in_directory(input_directory)
        logger.info(f"输入目录 {input_directory} 中找到 {input_image_count} 张图片")
        
        if input_image_count == 0:
            logger.warning("输入目录中没有图片文件，跳过抠图流程")
            return "skip"
        
        # 调整处理数量，不能超过实际图片数量
        if process_count > input_image_count:
            logger.info(f"指定处理数量 {process_count} 超过实际图片数量 {input_image_count}，调整为 {input_image_count}")
            process_count = input_image_count
        
        workflow = self.workflows['koutu'].copy()
        
        # 修改输入目录
        for node_id, node_data in workflow.items():
            if node_data.get('class_type') == 'StringConstant':
                # 找到输入目录节点
                if 'inputs' in node_data and 'string' in node_data['inputs']:
                    if 'gzh生图' in node_data['inputs']['string']:
                        workflow[node_id]['inputs']['string'] = input_directory
                        logger.info(f"设置抠图输入目录: {input_directory}")
                        break
        
        # 修改处理数量和起始位置
        logger.info(f"开始修改抠图参数 - 处理数量: {process_count}, 起始位置: {start_index}")
        for node_id, node_data in workflow.items():
            if node_data.get('class_type') == 'Primitive integer [Crystools]':
                logger.info(f"找到节点 {node_id}: {node_data}")
                # 节点255: 处理数量
                if node_id == '255':
                    old_value = workflow[node_id]['inputs']['int']
                    workflow[node_id]['inputs']['int'] = process_count
                    logger.info(f"节点255 - 原值: {old_value}, 新值: {process_count}")
                # 节点256: 起始位置
                elif node_id == '256':
                    old_value = workflow[node_id]['inputs']['int']
                    workflow[node_id]['inputs']['int'] = start_index
                    logger.info(f"节点256 - 原值: {old_value}, 新值: {start_index}")
        
        # 验证修改结果
        logger.info("验证抠图参数修改结果:")
        for node_id in ['255', '256']:
            if node_id in workflow:
                logger.info(f"节点{node_id}最终值: {workflow[node_id]['inputs']['int']}")
        
        # 提交工作流
        prompt_id = self.client.queue_prompt(workflow)
        logger.info(f"抠图工作流已提交，ID: {prompt_id}")
        
        # 等待完成
        if self.client.wait_for_completion(prompt_id, timeout=10000):  # 抠图可能需要更长时间，设置为30分钟
            images = self.client.get_images(prompt_id)
            logger.info(f"抠图完成，处理 {len(images)} 张图片")
            
            # 更新状态文件
            if self.config.get("status_files", {}):
                status_config = self.config.get("status_files", {})
                koutu_status_file = status_config.get("koutu", "D:\\TEMU\\ComfyUI-CustomVip\\output\\gzh抠图\\process_status.json")
                koutu_dir = koutu_config.get("output_dir", "D:\\TEMU\\ComfyUI-CustomVip\\output\\gzh抠图")  # 抠图的输出目录
                koutu_status = {
                    "last_processed_time": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "last_processed_count": len(images),
                    "last_start_index": start_index,
                    "total_files": self._count_images_in_directory(koutu_dir)
                }
                self._save_process_status(koutu_status_file, koutu_status)
            
            return prompt_id
        else:
            logger.error("抠图工作流执行失败")
            return None
    
    def execute_taotu(self, input_directory: str = None, 
                     process_count: int = None, start_index: int = None) -> str:
        """执行套图工作流"""
        logger.info("开始执行套图工作流...")
        
        # 如果没有提供参数，则从配置中获取
        if input_directory is None or process_count is None or start_index is None:
            workflows_config = self.config.get("workflows", {})
            taotu_config = workflows_config.get("taotu", {})
            
            if input_directory is None:
                input_directory = taotu_config.get("input_dir", "D:\\TEMU\\ComfyUI-CustomVip\\output\\gzh抠图")
            
            if process_count is None:
                # 从配置中读取处理数量，如果配置中没有则使用默认值3
                process_count = taotu_config.get("count", 3)
                logger.info(f"使用配置文件中的处理数量: {process_count}")
            
            if start_index is None:
                # 根据套图输出目录中的图片数量计算起始位置（除以2）
                output_directory = taotu_config.get("output_dir", "D:\\TEMU\\ComfyUI-CustomVip\\output\\gzh套图")
                image_count = self._count_images_in_directory(output_directory)
                start_index = image_count // 2
                logger.info(f"基于套图输出目录图片数量计算套图起始位置: {image_count} // 2 = {start_index}")
        
        # 验证输入目录是否存在且包含图片
        if not os.path.exists(input_directory):
            logger.error(f"输入目录不存在: {input_directory}")
            return None
            
        input_image_count = self._count_images_in_directory(input_directory)
        logger.info(f"输入目录 {input_directory} 中找到 {input_image_count} 张图片")
        
        if input_image_count == 0:
            logger.warning("输入目录中没有图片文件，跳过套图流程")
            return "skip"
        
        # 调整处理数量，不能超过实际图片数量
        if process_count > input_image_count:
            logger.info(f"指定处理数量 {process_count} 超过实际图片数量 {input_image_count}，调整为 {input_image_count}")
            process_count = input_image_count
        
        workflow = self.workflows['taotu'].copy()
        
        # 修改输入目录（节点402）
        for node_id, node_data in workflow.items():
            if node_data.get('class_type') == 'StringConstant':
                # 找到输入目录节点（节点402）
                if 'inputs' in node_data and 'string' in node_data['inputs']:
                    if 'gzh抠图' in node_data['inputs']['string']:
                        workflow[node_id]['inputs']['string'] = input_directory
                        logger.info(f"设置套图输入目录: {input_directory}")
                        break
        
        # 修改处理数量和起始位置
        logger.info(f"开始修改套图参数 - 处理数量: {process_count}, 起始位置: {start_index}")
        for node_id, node_data in workflow.items():
            if node_data.get('class_type') == 'Primitive integer [Crystools]':
                logger.info(f"找到节点 {node_id}: {node_data}")
                # 节点398: 处理数量
                if node_id == '398':
                    old_value = workflow[node_id]['inputs']['int']
                    workflow[node_id]['inputs']['int'] = process_count
                    logger.info(f"节点398 - 原值: {old_value}, 新值: {process_count}")
                # 节点399: 起始位置
                elif node_id == '399':
                    old_value = workflow[node_id]['inputs']['int']
                    workflow[node_id]['inputs']['int'] = start_index
                    logger.info(f"节点399 - 原值: {old_value}, 新值: {start_index}")
        
        # 验证修改结果
        logger.info("验证套图参数修改结果:")
        for node_id in ['398', '399']:
            if node_id in workflow:
                logger.info(f"节点{node_id}最终值: {workflow[node_id]['inputs']['int']}")
        
        # 提交工作流
        prompt_id = self.client.queue_prompt(workflow)
        logger.info(f"套图工作流已提交，ID: {prompt_id}")
        
        # 等待完成
        if self.client.wait_for_completion(prompt_id, timeout=10000):
            images = self.client.get_images(prompt_id)
            logger.info(f"套图完成，生成 {len(images)} 张图片")
            
            # 更新状态文件
            if self.config.get("status_files", {}):
                status_config = self.config.get("status_files", {})
                taotu_status_file = status_config.get("taotu", "D:\\TEMU\\ComfyUI-CustomVip\\output\\gzh套图\\process_status.json")
                taotu_dir = taotu_config.get("output_dir", "D:\\TEMU\\ComfyUI-CustomVip\\output\\gzh套图")  # 套图的输出目录
                taotu_status = {
                    "last_processed_time": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "last_processed_count": len(images),
                    "last_start_index": start_index,
                    "total_files": self._count_images_in_directory(taotu_dir)
                }
                self._save_process_status(taotu_status_file, taotu_status)
            
            return prompt_id
        else:
            logger.error("套图工作流执行失败")
            return None
    
    def execute_full_pipeline(self, custom_prompt: Optional[str] = None, prompt_file: Optional[str] = None,
                            prompt_count: Optional[int] = None) -> List[str]:
        """执行完整的工作流管道：生图 -> 抠图 -> 套图"""
        logger.info("开始执行完整工作流管道...")
        
        results = []
        
        # 获取配置
        workflows_config = self.config.get("workflows", {})
        pipeline_config = self.config.get("pipeline", {})
        
        # 获取各阶段目录配置，从workflows配置中读取而不是output配置
        shengtu_config = workflows_config.get("shengtu", {})
        koutu_config = workflows_config.get("koutu", {})
        taotu_config = workflows_config.get("taotu", {})
        
        # 从workflows配置中获取输入输出目录
        shengtu_output_dir = shengtu_config.get("output_dir", "gzh生图")
        koutu_input_dir = koutu_config.get("input_dir", f"D:\\TEMU\\ComfyUI-CustomVip\\output\\{shengtu_output_dir}")
        koutu_output_dir = koutu_config.get("output_dir", "D:\\TEMU\\ComfyUI-CustomVip\\output\\gzh抠图")
        taotu_input_dir = taotu_config.get("input_dir", koutu_output_dir)
        taotu_output_dir = taotu_config.get("output_dir", "D:\\TEMU\\ComfyUI-CustomVip\\output\\gzh套图")
        
        # 获取管道执行配置
        shengtu_enabled = pipeline_config.get("shengtu", {}).get("enabled", True)
        koutu_enabled = pipeline_config.get("koutu", {}).get("enabled", True)
        taotu_enabled = pipeline_config.get("taotu", {}).get("enabled", True)
        
        shengtu_id = None
        koutu_id = None
        taotu_id = None
        
        # 1. 生图
        if shengtu_enabled:
            logger.info("步骤 1/3: 执行生图...")
            shengtu_id = self.execute_shengtu(custom_prompt, prompt_file, prompt_count)
            if shengtu_id:
                results.append(f"生图完成: {shengtu_id}")
                
                # 等待一段时间确保文件写入完成
                time.sleep(5)
            else:
                results.append("生图失败")
        else:
            logger.info("步骤 1/3: 生图阶段已禁用，跳过执行")
            results.append("生图阶段已禁用")
        
        # 2. 抠图
        if shengtu_id and koutu_enabled:
            logger.info("步骤 2/3: 执行抠图...")
            # 传递koutu的输入目录（即生图的输出目录）
            koutu_result = self.execute_koutu(input_directory=koutu_input_dir)
            if koutu_result and koutu_result != "skip":
                koutu_id = koutu_result
                results.append(f"抠图完成: {koutu_id}")
                
                # 等待一段时间确保文件写入完成
                time.sleep(5)
            elif koutu_result == "skip":
                results.append("抠图跳过: 输入目录无图片")
            else:
                results.append("抠图失败")
        elif koutu_enabled:
            logger.info("步骤 2/3: 由于生图失败，跳过抠图执行")
            results.append("由于生图失败，跳过抠图")
        else:
            logger.info("步骤 2/3: 抠图阶段已禁用，跳过执行")
            results.append("抠图阶段已禁用")
        
        # 3. 套图
        if (koutu_id or koutu_result == "skip") and taotu_enabled:
            logger.info("步骤 3/3: 执行套图...")
            # 传递taotu的输入目录（即抠图的输出目录）
            taotu_result = self.execute_taotu(input_directory=taotu_input_dir)
            if taotu_result and taotu_result != "skip":
                taotu_id = taotu_result
                results.append(f"套图完成: {taotu_id}")
            elif taotu_result == "skip":
                results.append("套图跳过: 输入目录无图片")
            else:
                results.append("套图失败")
        elif taotu_enabled:
            logger.info("步骤 3/3: 由于抠图失败，跳过套图执行")
            results.append("由于抠图失败，跳过套图")
        else:
            logger.info("步骤 3/3: 套图阶段已禁用，跳过执行")
            results.append("套图阶段已禁用")
        
        logger.info("完整工作流管道执行完毕")
        return results


def main():
    """主函数，支持命令行参数运行不同流程"""
    import argparse
    
    parser = argparse.ArgumentParser(description='ComfyUI工作流自动化脚本')
    parser.add_argument('--mode', choices=['full', 'shengtu', 'koutu', 'taotu'], 
                       default='full', help='运行模式: full(完整流程), shengtu(仅生图), koutu(仅抠图), taotu(仅套图)')
    parser.add_argument('--prompt-file', help='生图提示词文件路径')
    parser.add_argument('--prompt-count', type=int, help='生图数量')
    parser.add_argument('--input-dir', help='输入目录路径')
    parser.add_argument('--process-count', type=int, help='处理数量')
    parser.add_argument('--start-index', type=int, help='起始索引')
    
    args = parser.parse_args()
    
    # 初始化自动化管理器
    automation = ComfyUIAutomation()
    
    if args.mode == 'full':
        # 运行完整流程
        results = automation.execute_full_pipeline(
            prompt_file=args.prompt_file,
            prompt_count=args.prompt_count
        )
        print("完整流程执行结果:", results)
    elif args.mode == 'shengtu':
        # 运行生图流程
        prompt_id = automation.execute_shengtu(
            prompt_file=args.prompt_file,
            prompt_count=args.prompt_count
        )
        print(f"生图流程执行结果: {prompt_id}")
    elif args.mode == 'koutu':
        # 运行抠图流程
        prompt_id = automation.execute_koutu(
            input_directory=args.input_dir,
            process_count=args.process_count,
            start_index=args.start_index
        )
        print(f"抠图流程执行结果: {prompt_id}")
    elif args.mode == 'taotu':
        # 运行套图流程
        prompt_id = automation.execute_taotu(
            input_directory=args.input_dir,
            process_count=args.process_count,
            start_index=args.start_index
        )
        print(f"套图流程执行结果: {prompt_id}")


if __name__ == "__main__":
    main()