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

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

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
    
    def __init__(self, server_address: str = "127.0.0.1:8188"):
        self.client = ComfyUIClient(server_address)
        self.workflows = {}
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
        
        # 提交工作流
        prompt_id = self.client.queue_prompt(workflow)
        logger.info(f"生图工作流已提交，ID: {prompt_id}")
        
        # 等待完成
        if self.client.wait_for_completion(prompt_id):
            images = self.client.get_images(prompt_id)
            logger.info(f"生图完成，生成 {len(images)} 张图片")
            return prompt_id
        else:
            logger.error("生图工作流执行失败")
            return None
    
    def execute_koutu(self, input_directory: str = "D:\\TEMU\\ComfyUI-CustomVip\\output\\gzh生图", 
                     process_count: int = 100, start_index: int = 210) -> str:
        """执行抠图工作流"""
        logger.info("开始执行抠图工作流...")
        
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
            return prompt_id
        else:
            logger.error("抠图工作流执行失败")
            return None
    
    def execute_taotu(self, input_directory: str = "D:\\TEMU\\ComfyUI-CustomVip\\output\\gzh抠图", 
                     process_count: int = 3, start_index: int = 610) -> str:
        """执行套图工作流"""
        logger.info("开始执行套图工作流...")
        
        workflow = self.workflows['taotu'].copy()
        
        # 修改输入目录
        for node_id, node_data in workflow.items():
            if node_data.get('class_type') == 'StringConstant':
                # 找到输入目录节点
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
            return prompt_id
        else:
            logger.error("套图工作流执行失败")
            return None
    
    def execute_full_pipeline(self, custom_prompt: Optional[str] = None, prompt_file: Optional[str] = None,
                            prompt_count: Optional[int] = None,
                            shengtu_dir: str = "D:\\TEMU\\ComfyUI-CustomVip\\output\\gzh生图",
                            koutu_dir: str = "D:\\TEMU\\ComfyUI-CustomVip\\output\\gzh抠图",
                            koutu_process_count: int = 100, koutu_start_index: int = 210,
                            taotu_process_count: int = 3, taotu_start_index: int = 610) -> List[str]:
        """执行完整的工作流管道：生图 -> 抠图 -> 套图"""
        logger.info("开始执行完整工作流管道...")
        
        results = []
        
        # 1. 生图
        logger.info("步骤 1/3: 执行生图...")
        shengtu_id = self.execute_shengtu(custom_prompt, prompt_file, prompt_count)
        if shengtu_id:
            results.append(f"生图完成: {shengtu_id}")
            
            # 2. 抠图
            logger.info("步骤 2/3: 执行抠图...")
            logger.info(f"传递给抠图的参数 - 目录: {shengtu_dir}, 处理数量: {koutu_process_count}, 起始位置: {koutu_start_index}")
            koutu_id = self.execute_koutu(shengtu_dir, koutu_process_count, koutu_start_index)
            if koutu_id:
                results.append(f"抠图完成: {koutu_id}")
                
                # 3. 套图
                logger.info("步骤 3/3: 执行套图...")
                logger.info(f"传递给套图的参数 - 目录: {koutu_dir}, 处理数量: {taotu_process_count}, 起始位置: {taotu_start_index}")
                taotu_id = self.execute_taotu(koutu_dir, taotu_process_count, taotu_start_index)
                if taotu_id:
                    results.append(f"套图完成: {taotu_id}")
                else:
                    results.append("套图失败")
            else:
                results.append("抠图失败")
        else:
            results.append("生图失败")
        
        logger.info("完整工作流管道执行完毕")
        return results

def main():
    """主函数"""
    print("ComfyUI工作流自动化工具")
    print("=" * 50)
    
    # 创建自动化管理器
    automation = ComfyUIAutomation()
    
    while True:
        print("\n请选择操作:")
        print("1. 执行生图工作流")
        print("2. 执行抠图工作流")
        print("3. 执行套图工作流")
        print("4. 执行完整管道 (生图->抠图->套图)")
        print("5. 退出")
        
        choice = input("\n请输入选择 (1-5): ").strip()
        
        if choice == '1':
            print("\n请选择输入方式:")
            print("1. 输入自定义提示词")
            print("2. 从txt文件读取提示词")
            
            input_choice = input("请选择 (1-2): ").strip()
            
            if input_choice == '1':
                custom_prompt = input("请输入自定义提示词 (留空使用默认): ").strip()
                if not custom_prompt:
                    custom_prompt = None
                result = automation.execute_shengtu(custom_prompt)
            elif input_choice == '2':
                prompt_file = automation.select_file("选择提示词文件", [("文本文件", "*.txt"), ("所有文件", "*.*")])
                if not prompt_file:
                    print("未选择文件")
                    continue
                print(f"已选择文件: {prompt_file}")
                
                # 询问是否自定义生图数量
                count_choice = input("是否自定义生图数量？(y/N): ").strip().lower()
                if count_choice == 'y':
                    try:
                        prompt_count = int(input("请输入生图数量: ").strip())
                        result = automation.execute_shengtu(prompt_file=prompt_file, prompt_count=prompt_count)
                    except ValueError:
                        print("输入无效，使用默认数量")
                        result = automation.execute_shengtu(prompt_file=prompt_file)
                else:
                    result = automation.execute_shengtu(prompt_file=prompt_file)
            else:
                print("无效选择")
                continue
                
            if result:
                print(f"生图完成，工作流ID: {result}")
            else:
                print("生图失败")
                
        elif choice == '2':
            print("\n请选择输入目录:")
            print("1. 使用默认目录")
            print("2. 手动输入目录")
            print("3. 选择目录")
            
            dir_choice = input("请选择 (1-3): ").strip()
            
            if dir_choice == '1':
                input_dir = "D:\\TEMU\\ComfyUI-CustomVip\\output\\gzh生图"
            elif dir_choice == '2':
                input_dir = input("请输入输入目录: ").strip()
                if not input_dir:
                    print("目录不能为空")
                    continue
            elif dir_choice == '3':
                input_dir = automation.select_file("选择输入目录", [("所有文件", "*.*")])
                if not input_dir:
                    print("未选择目录")
                    continue
                # 如果选择的是文件，获取其目录
                if os.path.isfile(input_dir):
                    input_dir = os.path.dirname(input_dir)
                print(f"已选择目录: {input_dir}")
            else:
                print("无效选择")
                continue
            
            # 获取处理数量和起始位置
            try:
                process_count_input = input("请输入处理数量 (留空使用默认100): ").strip()
                process_count = int(process_count_input) if process_count_input else 100
                
                start_index_input = input("请输入起始位置 (留空使用默认210): ").strip()
                start_index = int(start_index_input) if start_index_input else 210
            except ValueError:
                print("输入无效，使用默认值")
                process_count = 100
                start_index = 210
            
            result = automation.execute_koutu(input_dir, process_count, start_index)
            if result:
                print(f"抠图完成，工作流ID: {result}")
            else:
                print("抠图失败")
                
        elif choice == '3':
            print("\n请选择输入目录:")
            print("1. 使用默认目录")
            print("2. 手动输入目录")
            print("3. 选择目录")
            
            dir_choice = input("请选择 (1-3): ").strip()
            
            if dir_choice == '1':
                input_dir = "D:\\TEMU\\ComfyUI-CustomVip\\output\\gzh抠图"
            elif dir_choice == '2':
                input_dir = input("请输入输入目录: ").strip()
                if not input_dir:
                    print("目录不能为空")
                    continue
            elif dir_choice == '3':
                input_dir = automation.select_file("选择输入目录", [("所有文件", "*.*")])
                if not input_dir:
                    print("未选择目录")
                    continue
                # 如果选择的是文件，获取其目录
                if os.path.isfile(input_dir):
                    input_dir = os.path.dirname(input_dir)
                print(f"已选择目录: {input_dir}")
            else:
                print("无效选择")
                continue
            
            # 获取处理数量和起始位置
            try:
                process_count_input = input("请输入处理数量 (留空使用默认3): ").strip()
                process_count = int(process_count_input) if process_count_input else 3
                
                start_index_input = input("请输入起始位置 (留空使用默认610): ").strip()
                start_index = int(start_index_input) if start_index_input else 610
            except ValueError:
                print("输入无效，使用默认值")
                process_count = 3
                start_index = 610
            
            result = automation.execute_taotu(input_dir, process_count, start_index)
            if result:
                print(f"套图完成，工作流ID: {result}")
            else:
                print("套图失败")
                
        elif choice == '4':
            print("\n请选择生图输入方式:")
            print("1. 输入自定义提示词")
            print("2. 从txt文件读取提示词")
            
            input_choice = input("请选择 (1-2): ").strip()
            
            custom_prompt = None
            prompt_file = None
            prompt_count = None
            
            if input_choice == '1':
                custom_prompt = input("请输入自定义提示词 (留空使用默认): ").strip()
                if not custom_prompt:
                    custom_prompt = None
            elif input_choice == '2':
                prompt_file = automation.select_file("选择提示词文件", [("文本文件", "*.txt"), ("所有文件", "*.*")])
                if not prompt_file:
                    print("未选择文件")
                    continue
                print(f"已选择文件: {prompt_file}")
                
                # 询问是否自定义生图数量
                count_choice = input("是否自定义生图数量？(y/N): ").strip().lower()
                if count_choice == 'y':
                    try:
                        prompt_count = int(input("请输入生图数量: ").strip())
                    except ValueError:
                        print("输入无效，使用默认数量")
                        prompt_count = None
            else:
                print("无效选择")
                continue
            
            # 获取抠图参数
            try:
                koutu_process_count_input = input("请输入抠图处理数量 (留空使用默认100): ").strip()
                koutu_process_count = int(koutu_process_count_input) if koutu_process_count_input else 100
                
                koutu_start_index_input = input("请输入抠图起始位置 (留空使用默认210): ").strip()
                koutu_start_index = int(koutu_start_index_input) if koutu_start_index_input else 210
            except ValueError:
                print("抠图参数输入无效，使用默认值")
                koutu_process_count = 100
                koutu_start_index = 210
            
            # 获取套图参数
            try:
                taotu_process_count_input = input("请输入套图处理数量 (留空使用默认3): ").strip()
                taotu_process_count = int(taotu_process_count_input) if taotu_process_count_input else 3
                
                taotu_start_index_input = input("请输入套图起始位置 (留空使用默认610): ").strip()
                taotu_start_index = int(taotu_start_index_input) if taotu_start_index_input else 610
            except ValueError:
                print("套图参数输入无效，使用默认值")
                taotu_process_count = 3
                taotu_start_index = 610
            
            results = automation.execute_full_pipeline(custom_prompt, prompt_file, prompt_count,
                                                     koutu_process_count=koutu_process_count, 
                                                     koutu_start_index=koutu_start_index,
                                                     taotu_process_count=taotu_process_count,
                                                     taotu_start_index=taotu_start_index)
            print("\n完整管道执行结果:")
            for result in results:
                print(f"- {result}")
                
        elif choice == '5':
            print("退出程序")
            break
            
        else:
            print("无效选择，请重新输入")

if __name__ == "__main__":
    main()
