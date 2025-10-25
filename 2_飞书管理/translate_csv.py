#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
CSV翻译工具
将CSV文件中的中文内容翻译成英文
"""

import os
import csv
import json
import logging
import requests
import time
from typing import Optional, List, Dict
from tkinter import Tk, filedialog


# 配置日志
script_dir = os.path.dirname(os.path.abspath(__file__))
log_file_path = os.path.join(script_dir, 'translate.log')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file_path, encoding='utf-8'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


class CSVTranslator:
    def __init__(self, config_file: str = "config.json"):
        """
        初始化翻译器
        
        Args:
            config_file: 配置文件路径
        """
        self.config = self.load_config(config_file)
        self.model_type = self.config.get("model_type", 1)  # 1表示本地Ollama模型，2表示SiliconFlow API
        self.api_key = self.config.get("siliconflow_api_key", "")
        self.model = self.config.get("translation_model", "qwen3:8b")  # 默认使用qwen2:7b模型
        self.prompt_field = self.config.get("prompt_field", "英文提示词")
        self.title_field = self.config.get("title_field", "取标题")
        self.output_path = self.config.get("output_path", "./2_飞书管理/outputs")
        
        # Ollama相关配置
        self.ollama_base_url = self.config.get("ollama_base_url", "http://localhost:11434")
        self.ollama_model = self.config.get("ollama_model", "qwen3:8b")
    
    def load_config(self, config_file: str) -> dict:
        """加载配置文件"""
        config_path = os.path.join(script_dir, config_file)
        
        try:
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                logger.info(f"配置文件加载成功: {config_path}")
                return config
            else:
                logger.warning(f"配置文件不存在: {config_path}")
                return {}
        except Exception as e:
            logger.error(f"加载配置文件时出错: {e}")
            return {}
    
    def translate_text_with_ollama(self, text: str) -> Optional[str]:
        """
        使用本地Ollama模型翻译文本
        
        Args:
            text: 待翻译的文本
            
        Returns:
            翻译后的文本，失败时返回None
        """
        if not text or not text.strip():
            return text
            
        # 检查是否包含中文
        if not self.contains_chinese(text):
            logger.info(f"文本不包含中文，无需翻译: {text}")
            return text
            
        url = f"{self.ollama_base_url}/api/generate"
        
        payload = {
            "model": self.ollama_model,
            "prompt": f"你是一个专业的翻译员，请将以下中文翻译成英文。只输出翻译结果，不要添加任何解释或其他内容：{text}",
            "stream": False
        }
        
        max_retries = 3
        retry_count = 0
        
        while retry_count < max_retries:
            try:
                response = requests.post(url, json=payload, timeout=60)  # 增加超时时间到60秒
                response.raise_for_status()
                
                result = response.json()
                translated_text = result["response"].strip()
                
                logger.info(f"翻译成功: {text} -> {translated_text}")
                return translated_text
                
            except Exception as e:
                retry_count += 1
                if retry_count < max_retries:
                    logger.warning(f"翻译失败，正在重试 ({retry_count}/{max_retries}): {e}")
                    time.sleep(2 ** retry_count)  # 指数退避
                else:
                    logger.error(f"翻译失败，已重试 {max_retries} 次仍失败: {e}")
                    return None
    
    def translate_text_with_siliconflow(self, text: str) -> Optional[str]:
        """
        使用SiliconFlow API翻译文本
        
        Args:
            text: 待翻译的文本
            
        Returns:
            翻译后的文本，失败时返回None
        """
        if not text or not text.strip():
            return text
            
        if not self.api_key:
            logger.error("API密钥未配置，无法进行翻译")
            return None
            
        # 检查是否包含中文
        if not self.contains_chinese(text):
            logger.info(f"文本不包含中文，无需翻译: {text}")
            return text
            
        url = "https://api.siliconflow.cn/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "你是一个专业的翻译员，请将用户提供的中文内容翻译成英文。只输出翻译结果，不要添加任何解释或其他内容。"
                },
                {
                    "role": "user",
                    "content": f"请将以下中文翻译成英文：{text}"
                }
            ],
            "stream": False
        }
        
        max_retries = 3
        retry_count = 0
        
        while retry_count < max_retries:
            try:
                response = requests.post(url, headers=headers, json=payload, timeout=30)
                response.raise_for_status()
                
                result = response.json()
                translated_text = result["choices"][0]["message"]["content"].strip()
                
                logger.info(f"翻译成功: {text} -> {translated_text}")
                return translated_text
                
            except Exception as e:
                retry_count += 1
                if retry_count < max_retries:
                    logger.warning(f"翻译失败，正在重试 ({retry_count}/{max_retries}): {e}")
                    time.sleep(2 ** retry_count)  # 指数退避
                else:
                    logger.error(f"翻译失败，已重试 {max_retries} 次仍失败: {e}")
                    return None
    
    def translate_text(self, text: str) -> Optional[str]:
        """
        根据配置选择翻译方式翻译文本
        
        Args:
            text: 待翻译的文本
            
        Returns:
            翻译后的文本，失败时返回None
        """
        if self.model_type == 1:
            return self.translate_text_with_ollama(text)
        elif self.model_type == 2:
            return self.translate_text_with_siliconflow(text)
        else:
            logger.error(f"未知的模型类型: {self.model_type}")
            return None
    
    def contains_chinese(self, text: str) -> bool:
        """
        检查文本是否包含中文字符
        
        Args:
            text: 待检查的文本
            
        Returns:
            是否包含中文字符
        """
        if not text:
            return False
            
        for char in text:
            if '\u4e00' <= char <= '\u9fff':
                return True
        return False
    
    def process_csv_file(self, input_file_path: str, output_file_path: str) -> bool:
        """
        处理CSV文件，翻译其中的中文内容
        
        Args:
            input_file_path: 输入CSV文件路径
            output_file_path: 输出CSV文件路径
            
        Returns:
            处理是否成功
        """
        try:
            # 确保输出目录存在
            os.makedirs(os.path.dirname(output_file_path), exist_ok=True)
            
            # 读取CSV文件
            with open(input_file_path, 'r', encoding='utf-8-sig') as infile:
                reader = csv.reader(infile)
                rows = list(reader)
            
            if not rows:
                logger.warning("CSV文件为空")
                return False
            
            # 获取表头
            headers = rows[0]
            prompt_col_index = None
            title_col_index = None
            
            # 查找提示词和标题列的索引
            for i, header in enumerate(headers):
                if header == self.prompt_field:
                    prompt_col_index = i
                elif header == self.title_field:
                    title_col_index = i
            
            if prompt_col_index is None and title_col_index is None:
                logger.warning(f"未找到指定的列: {self.prompt_field} 或 {self.title_field}")
                return False
            
            # 处理数据行
            translated_count = 0
            failed_count = 0
            
            for i, row in enumerate(rows[1:], start=2):  # 跳过表头
                try:
                    # 翻译提示词列
                    if prompt_col_index is not None and prompt_col_index < len(row):
                        original_text = row[prompt_col_index]
                        if original_text and self.contains_chinese(original_text):
                            translated_text = self.translate_text(original_text)
                            if translated_text:
                                row[prompt_col_index] = translated_text
                                translated_count += 1
                            else:
                                failed_count += 1
                                logger.warning(f"第{i}行提示词翻译失败: {original_text}")
                    
                    # 翻译标题列
                    if title_col_index is not None and title_col_index < len(row):
                        original_text = row[title_col_index]
                        if original_text and self.contains_chinese(original_text):
                            translated_text = self.translate_text(original_text)
                            if translated_text:
                                row[title_col_index] = translated_text
                                translated_count += 1
                            else:
                                failed_count += 1
                                logger.warning(f"第{i}行标题翻译失败: {original_text}")
                                
                except Exception as e:
                    failed_count += 1
                    logger.error(f"处理第{i}行时出错: {e}")
            
            # 写入处理后的数据
            with open(output_file_path, 'w', encoding='utf-8-sig', newline='') as outfile:
                writer = csv.writer(outfile)
                writer.writerows(rows)
            
            logger.info(f"CSV文件处理完成:")
            logger.info(f"  输入文件: {input_file_path}")
            logger.info(f"  输出文件: {output_file_path}")
            logger.info(f"  翻译条目数: {translated_count}")
            logger.info(f"  失败条目数: {failed_count}")
            
            return True
            
        except Exception as e:
            logger.error(f"处理CSV文件时出错: {e}")
            return False
    
    def select_and_process_file(self) -> bool:
        """
        选择CSV文件并进行处理
        
        Returns:
            处理是否成功
        """
        try:
            # 创建Tkinter根窗口并隐藏
            root = Tk()
            root.withdraw()
            
            # 让用户选择CSV文件
            input_file_path = filedialog.askopenfilename(
                title="请选择要翻译的CSV文件",
                filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
            )
            
            # 销毁根窗口
            root.destroy()
            
            if not input_file_path:
                logger.info("未选择文件")
                return False
            
            # 生成输出文件路径
            input_dir = os.path.dirname(input_file_path)
            input_filename = os.path.basename(input_file_path)
            filename_without_ext = os.path.splitext(input_filename)[0]
            output_filename = f"{filename_without_ext}_translated.csv"
            output_file_path = os.path.join(self.output_path, output_filename)
            
            logger.info(f"开始处理文件: {input_file_path}")
            
            # 处理文件
            success = self.process_csv_file(input_file_path, output_file_path)
            
            if success:
                logger.info("文件处理成功")
                return True
            else:
                logger.error("文件处理失败")
                return False
                
        except Exception as e:
            logger.error(f"选择和处理文件时出错: {e}")
            return False


def main():
    """主函数"""
    logger.info("CSV翻译工具启动")
    
    # 创建翻译器实例
    translator = CSVTranslator()
    
    # 处理文件
    success = translator.select_and_process_file()
    
    if success:
        logger.info("翻译任务完成")
    else:
        logger.error("翻译任务失败")


if __name__ == "__main__":
    main()