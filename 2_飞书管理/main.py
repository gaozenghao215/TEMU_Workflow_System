# 导入requests库，用于发送HTTP请求
import requests
# 导入os库，用于处理文件路径和目录操作
import os
# 导入json库，用于处理JSON数据
import json
import logging
# 从typing模块导入List和Optional类型，用于类型注解
from typing import List, Optional
# 导入tkinter用于文件夹选择对话框
import tkinter as tk
from tkinter import filedialog
# 导入glob用于文件匹配
import glob
# 导入time用于重试延迟
import time
# 导入lark_oapi库用于飞书多维表格操作
import lark_oapi as lark
# 导入re用于正则表达式操作
import re
from lark_oapi.api.bitable.v1 import AppTableRecord, \
    CreateAppTableRecordRequest, CreateAppTableRecordResponse, \
    SearchAppTableRecordRequest, SearchAppTableRecordResponse, \
    SearchAppTableRecordRequestBody, UpdateAppTableRecordRequest, \
    UpdateAppTableRecordResponse


# 定义配置文件名
config_file = "config.json"

# 配置日志
script_dir = os.path.dirname(os.path.abspath(__file__))
# 日志文件路径与配置文件在同一目录下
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


def load_config(config_file: str = "config.json") -> dict:
    """加载配置文件"""
    # 构建配置文件的绝对路径
    config_path = os.path.join(script_dir, config_file)
    
    try:
        if os.path.exists(config_path):
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            print(f"配置文件加载成功: {config_path}")
            logger.info(f"配置文件加载成功: {config_path}")
            return config
        else:
            print(f"配置文件不存在: {config_path}")
            logger.warning(f"配置文件不存在: {config_path}")
            return {}
    except Exception as e:
        print(f"加载配置文件时出错: {e}")
        logger.error(f"加载配置文件时出错: {e}")
        return {}


# 类的初始化方法，用于创建类实例时设置初始参数
class FeishuAutoExporter:
    def __init__(self, config: dict):
        # 存储操作模式 (1: 导出数据到文件, 2: 从JSON文件导入数据)
        self.operation_mode = config.get("operation_mode", 1)
        # 存储飞书应用的ID
        self.app_id = config.get("APP_ID", "")
        # 存储飞书应用的密钥
        self.app_secret = config.get("APP_SECRET", "")
        # 存储飞书多维表格的应用令牌
        self.app_token = config.get("APP_TOKEN", "")
        # 存储多维表格中具体数据表的ID
        self.table_id = config.get("TABLE_ID", "")
        # 存储英文提示词字段名
        self.prompt_field = config.get("prompt_field", "英文提示词")
        # 存储商品标题字段名
        self.title_field = config.get("title_field", "取标题")
        # 存储最大元素数量
        self.max_elements = config.get("max_elements")
        # 存储人物/神兽字段名
        self.character_field = config.get("character_field", "请输入人物/神兽")
        # 存储判断是否有中文字段名
        self.chinese_check_field = config.get("chinese_check_field", "判断是否有中文")
        # 存储判断标题是否有中文字段名
        self.title_chinese_check_field = config.get("title_chinese_check_field", "判断标题是否有中文")
        # 存储导出状态字段名
        self.export_status_field = config.get("export_status_field", "导出状态")
        # 存储输出路径
        self.output_path = config.get("output_path", "./2_飞书管理/outputs")
        # 存储英文提示词文件名
        self.english_prompts_filename = config.get("english_prompts_filename", "english_prompts.txt")
        # 存储商品标题文件名
        self.product_titles_filename = config.get("product_titles_filename", "product_titles.csv")
        # 存储统一CSV文件名
        self.unified_csv_filename = config.get("unified_csv_filename", "product_data.csv")
        # 存储JSON文件夹路径
        self.json_folder_path = config.get("json_folder_path", "")
        # 存储配置文件路径
        self.config_file_path = os.path.join(script_dir, "config.json")
        # 初始化访问令牌为None，稍后会通过API获取
        self.access_token = None
        # 初始化lark客户端
        self.client = lark.Client.builder() \
            .app_id(self.app_id) \
            .app_secret(self.app_secret) \
            .log_level(lark.LogLevel.INFO) \
            .build()
    
    def contains_chinese(self, text: str) -> bool:
        """检查文本是否包含中文字符"""
        if not text:
            return False
        # 使用正则表达式检查是否包含中文字符（Unicode范围\u4e00-\u9fa5）
        return bool(re.search(r'[\u4e00-\u9fa5]', text))
    
    def should_skip_prompt(self, prompt_text: str) -> bool:
        """
        根据飞书公式判断是否应该跳过该英文提示词
        公式: IF(OR(ISBLANK([英文提示词]),CONTAINTEXT([英文提示词],"Note"),REGEXMATCH([英文提示词],"[\u4e00-\u9fa5]")),"存在","0")
        """
        # 检查是否为空
        if not prompt_text or not prompt_text.strip():
            return True
        
        # 检查是否包含"Note"字符串（不区分大小写）
        if "note" in prompt_text.lower():
            return True
        
        # 检查是否包含中文字符
        if self.contains_chinese(prompt_text):
            return True
            
        return False
    
    # 获取访问令牌的方法，返回布尔值表示是否成功
    def get_access_token(self) -> bool:
        """自动获取访问令牌"""
        # 设置获取访问令牌的API URL
        url = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"
        # 构造请求数据，包含应用ID和密钥
        data = {
            "app_id": self.app_id,
            "app_secret": self.app_secret
        }
        
        # 使用try-except处理可能的异常
        try:
            # 发送POST请求获取访问令牌，添加重试机制
            max_retries = 3
            retry_count = 0
            
            while retry_count < max_retries:
                try:
                    response = requests.post(url, json=data, timeout=10)
                    result = response.json()
                    
                    # 检查返回码是否为0（表示成功）
                    if result.get("code") == 0:
                        # 从返回结果中提取访问令牌并保存到实例变量
                        self.access_token = result.get("tenant_access_token")
                        # 打印成功信息
                        print("✅ 访问令牌获取成功")
                        logger.info("访问令牌获取成功")
                        # 返回True表示获取成功
                        return True
                    else:
                        # 打印失败信息和错误原因
                        error_msg = f"❌ 获取访问令牌失败: {result.get('msg')}"
                        print(error_msg)
                        logger.error(error_msg)
                        # 返回False表示获取失败
                        return False
                except requests.exceptions.RequestException as e:
                    retry_count += 1
                    if retry_count < max_retries:
                        warning_msg = f"⚠️ 网络请求失败，正在重试 ({retry_count}/{max_retries}): {e}"
                        print(warning_msg)
                        logger.warning(warning_msg)
                        time.sleep(2 ** retry_count)  # 指数退避
                    else:
                        error_msg = f"❌ 网络请求失败，已重试 {max_retries} 次仍无法连接: {e}"
                        print(error_msg)
                        logger.error(error_msg)
                        return False
                except Exception as e:
                    error_msg = f"❌ 获取访问令牌时出错: {e}"
                    print(error_msg)
                    logger.error(error_msg)
                    return False
                    
        # 捕获所有异常
        except Exception as e:
            # 打印异常信息
            error_msg = f"❌ 获取访问令牌时出错: {e}"
            print(error_msg)
            logger.error(error_msg)
            # 返回False表示获取失败
            return False
    
    def check_data_completeness(self, records: List[dict]) -> bool:
        """检查数据完整性，确保关键字段已生成完成"""
        if not records:
            warning_msg = "⚠️ 没有记录需要检查"
            print(warning_msg)
            logger.warning(warning_msg)
            return True

        incomplete_count = 0
        # 检查关键字段：英文提示词、商品标题、中文检查字段
        key_fields = [self.prompt_field, self.title_field, self.chinese_check_field, self.title_chinese_check_field]
        
        for i, record in enumerate(records):
            fields = record.get("fields", {})
            is_complete = True
            
            # 检查每个关键字段是否存在且不为空
            for field in key_fields:
                if field not in fields or not fields[field]:
                    is_complete = False
                    break
            
            if not is_complete:
                incomplete_count += 1
        
        if incomplete_count > 0:
            warning_msg = f"⚠️ 发现 {incomplete_count} 条记录关键字段未生成完成"
            print(warning_msg)
            logger.warning(warning_msg)
            return False
        else:
            info_msg = "✅ 所有记录关键字段均已生成完成"
            print(info_msg)
            logger.info(info_msg)
            return True

    def wait_for_data_completion(self, max_wait_time: int = 600, check_interval: int = 60) -> Optional[List[dict]]:
        """
        等待数据生成完成，最多等待指定时间
        
        Args:
            max_wait_time: 最大等待时间（秒），默认600秒（10分钟）
            check_interval: 检查间隔（秒），默认60秒（1分钟）
        
        Returns:
            完整的记录列表，如果超时则返回None
        """
        info_msg = f"⏳ 开始等待数据生成完成，最多等待 {max_wait_time} 秒..."
        print(info_msg)
        logger.info(info_msg)
        start_time = time.time()
        attempt = 1
        
        while time.time() - start_time < max_wait_time:
            info_msg = f"🔍 第 {attempt} 次检查数据完整性..."
            print(info_msg)
            logger.info(info_msg)
            
            # 重新获取所有记录
            records = self.get_all_records()
            if records is None:
                warning_msg = "❌ 无法获取数据，等待60秒后重试..."
                print(warning_msg)
                logger.warning(warning_msg)
                time.sleep(check_interval)
                attempt += 1
                continue
            
            # 检查数据完整性
            if self.check_data_completeness(records):
                info_msg = "✅ 数据已全部生成完成"
                print(info_msg)
                logger.info(info_msg)
                return records
            else:
                elapsed = int(time.time() - start_time)
                remaining = max_wait_time - elapsed
                warning_msg = f"⚠️ 数据仍未完整，已等待 {elapsed} 秒，剩余等待时间 {remaining} 秒"
                print(warning_msg)
                logger.warning(warning_msg)
                if remaining > 0:
                    info_msg = f"⏳ 等待 {check_interval} 秒后继续检查..."
                    print(info_msg)
                    logger.info(info_msg)
                    time.sleep(min(check_interval, remaining))
                attempt += 1
        
        error_msg = "⏰ 等待超时，数据仍未完整生成"
        print(error_msg)
        logger.error(error_msg)
        return None

    def filter_records_without_chinese(self, records: List[dict]) -> List[dict]:
        """过滤掉包含中文的记录"""
        filtered_records = []
        skipped_count = 0
        chinese_detected_count = 0
        note_detected_count = 0
        blank_prompt_count = 0
        exported_count = 0
        
        for record in records:
            fields = record.get("fields", {})
            
            # 检查导出状态字段，如果已导出则跳过
            export_status = fields.get(self.export_status_field, 0)
            # 处理不同数据类型的导出状态值（数字1、字符串"1"等都表示已导出）
            if str(export_status) == "1":
                print(f"⏭️ 记录已导出，跳过: {fields.get(self.character_field, 'Unknown')}")
                logger.info(f"记录已导出，跳过: {fields.get(self.character_field, 'Unknown')}")
                exported_count += 1
                continue
            
            # 获取英文提示词和标题字段
            prompt_text = fields.get(self.prompt_field, "")
            title_text = fields.get(self.title_field, "")
            
            # 检查是否应该跳过该记录
            skip_reasons = []
            
            # 检查英文提示词
            if self.should_skip_prompt(prompt_text):
                if not prompt_text or not prompt_text.strip():
                    skip_reasons.append("英文提示词为空")
                    blank_prompt_count += 1
                elif "note" in prompt_text.lower():
                    skip_reasons.append(f"英文提示词包含'Note': '{prompt_text[:50]}{'...' if len(prompt_text) > 50 else ''}'")
                    note_detected_count += 1
                elif self.contains_chinese(prompt_text):
                    skip_reasons.append(f"英文提示词包含中文: '{prompt_text[:50]}{'...' if len(prompt_text) > 50 else ''}'")
                    chinese_detected_count += 1
            
            # 检查标题是否包含中文字符
            if self.contains_chinese(title_text):
                skip_reasons.append(f"标题包含中文: '{title_text[:50]}{'...' if len(title_text) > 50 else ''}'")
                chinese_detected_count += 1
            
            # 如果有任何跳过原因，则跳过该记录
            if skip_reasons:
                skipped_count += 1
                character_name = fields.get(self.character_field, 'Unknown')
                warning_msg = f"⚠️ 跳过记录: {character_name} ({'; '.join(skip_reasons)})"
                print(warning_msg)
                logger.warning(warning_msg)
                continue
            
            filtered_records.append(record)
        
        info_msg = f"📊 过滤完成，共跳过 {skipped_count} 条记录"
        print(info_msg)
        logger.info(info_msg)
        
        if exported_count > 0:
            info_msg = f"📤 {exported_count} 条记录因已导出被跳过"
            print(info_msg)
            logger.info(info_msg)
            
        if blank_prompt_count > 0:
            info_msg = f"EmptyEntries: {blank_prompt_count} 条记录因英文提示词为空被跳过"
            print(info_msg)
            logger.info(info_msg)
            
        if note_detected_count > 0:
            info_msg = f"🔤 {note_detected_count} 条记录因英文提示词包含'Note'被跳过"
            print(info_msg)
            logger.info(info_msg)
            
        if chinese_detected_count > 0:
            info_msg = f"🇨🇳 {chinese_detected_count} 条记录因包含中文字符被跳过"
            print(info_msg)
            logger.info(info_msg)
            
        info_msg = f"✅ 剩余 {len(filtered_records)} 条记录将参与导出"
        print(info_msg)
        logger.info(info_msg)
        return filtered_records

    # 获取所有记录的方法，返回记录列表或None
    def get_all_records(self) -> Optional[List[dict]]:
        """获取所有记录（自动处理分页）"""
        # 检查访问令牌是否存在，如果不存在则尝试获取
        if not self.access_token and not self.get_access_token():
            # 如果获取失败则返回None
            return None
        
        # 构造获取记录的API URL
        url = f"https://open.feishu.cn/open-apis/bitable/v1/apps/{self.app_token}/tables/{self.table_id}/records"
        # 设置请求头，包含认证信息和内容类型
        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json"
        }
        
        # 初始化存储所有记录的列表
        all_records = []
        # 初始化分页令牌为None
        page_token = None
        # 初始化页码计数器
        page_count = 0
        
        # 使用try-except处理可能的异常
        try:
            # 循环获取所有分页的数据
            while True:
                # 设置请求参数，每页获取100条记录
                params = {"page_size": 100}  # 每次获取100条记录
                # 如果存在分页令牌，则添加到参数中
                if page_token:
                    params["page_token"] = page_token
                
                # 发送GET请求获取数据，添加重试机制
                max_retries = 3
                retry_count = 0
                response = None
                
                while retry_count < max_retries:
                    try:
                        response = requests.get(url, headers=headers, params=params, timeout=30)
                        break  # 成功获取响应则跳出重试循环
                    except requests.exceptions.RequestException as e:
                        retry_count += 1
                        if retry_count < max_retries:
                            warning_msg = f"⚠️ 获取数据失败，正在重试 ({retry_count}/{max_retries}): {e}"
                            print(warning_msg)
                            logger.warning(warning_msg)
                            time.sleep(2 ** retry_count)  # 指数退避
                        else:
                            error_msg = f"❌ 获取数据失败，已重试 {max_retries} 次仍无法连接: {e}"
                            print(error_msg)
                            logger.error(error_msg)
                            return None
                
                if response is None:
                    return None
                    
                # 将响应内容解析为JSON格式
                data = response.json()
                
                # 检查返回码是否为0（表示成功）
                if data["code"] != 0:
                    # 打印失败信息和错误原因
                    error_msg = f"❌ 获取数据失败: {data['msg']}"
                    print(error_msg)
                    logger.error(error_msg)
                    # 返回None表示获取失败
                    return None
                
                # 从返回数据中提取记录项
                records = data["data"].get("items", [])
                # 将记录添加到总记录列表中
                all_records.extend(records)
                # 页码计数器加1
                page_count += 1
                
                # 打印当前页码和记录数量
                info_msg = f"📄 已获取第 {page_count} 页，共 {len(records)} 条记录"
                print(info_msg)
                logger.info(info_msg)
                
                # 检查是否还有更多数据需要获取
                if data["data"].get("has_more"):
                    # 如果有更多数据，则更新分页令牌
                    page_token = data["data"].get("page_token")
                else:
                    # 如果没有更多数据，则跳出循环
                    break
            
            # 打印总记录数量
            info_msg = f"✅ 数据获取完成，总共 {len(all_records)} 条记录"
            print(info_msg)
            logger.info(info_msg)
            # 返回所有记录
            return all_records
            
        # 捕获所有异常
        except Exception as e:
            # 打印异常信息
            error_msg = f"❌ 请求数据时出错: {e}"
            print(error_msg)
            logger.error(error_msg)
            # 返回None表示获取失败
            return None
    
    # 自动检测字段名的方法，接收记录列表，返回字段名列表
    def detect_field_names(self, records: List[dict]) -> List[str]:
        """自动检测字段名"""
        # 检查记录列表是否为空
        if not records:
            # 如果为空则返回空列表
            return []
        
        # 从所有记录中提取字段名列表，确保不遗漏任何字段
        field_names = set()
        for record in records:
            fields = record.get("fields", {})
            field_names.update(fields.keys())
        
        # 转换为排序后的列表
        field_names = sorted(list(field_names))
        
        # 打印检测到的字段名提示信息
        print("🔍 检测到的字段名:")
        logger.info("检测到的字段名:")
        # 遍历字段名并打印序号和字段名
        for i, field_name in enumerate(field_names, 1):
            field_msg = f"  {i}. {field_name}"
            print(field_msg)
            logger.info(field_msg)
        
        # 特别检查导出状态字段是否存在
        if self.export_status_field not in field_names:
            warning_msg = f"⚠️ 未检测到导出状态字段 '{self.export_status_field}'，请确认该字段是否已在飞书表格中创建"
            print(warning_msg)
            logger.warning(warning_msg)
        
        # 返回字段名列表
        return field_names
    
    # 根据字段名提取数据的方法，接收记录列表和字段名，返回提取的数据列表
    def extract_data_by_field(self, records: List[dict], field_name: str) -> List[str]:
        """根据字段名提取数据"""
        # 初始化存储提取值的列表
        values = []
        # 遍历所有记录
        for record in records:
            # 从记录中提取字段数据
            fields = record.get("fields", {})
            # 检查字段名是否存在于当前记录中且字段值不为空
            if field_name in fields and fields[field_name]:
                # 获取字段值
                value = fields[field_name]
                # 处理不同类型的字段值
                if isinstance(value, str):
                    # 如果是字符串类型且去除空格后不为空，则添加到值列表中
                    if value.strip():
                        values.append(value.strip())
                elif isinstance(value, (int, float)):
                    # 如果是数字类型，则转换为字符串后添加到值列表中
                    values.append(str(value))
                elif isinstance(value, list):
                    # 如果是列表类型（如多选字段），则将所有元素用逗号连接后添加到值列表中
                    # 处理多选字段
                    values.append(", ".join(str(v) for v in value))
                else:
                    # 其他类型则转换为字符串后添加到值列表中
                    values.append(str(value))
        
        # 打印提取到的数据数量
        info_msg = f"📊 从字段 '{field_name}' 提取到 {len(values)} 条数据"
        print(info_msg)
        logger.info(info_msg)
        # 返回提取的值列表
        return values
    
    
    def export_unified_csv(self, records: List[dict]) -> bool:
        """导出统一格式的CSV文件"""
        # 提取标题和英文提示词数据
        titles = self.extract_data_by_field(records, self.title_field)
        prompts = self.extract_data_by_field(records, self.prompt_field)
        
        # 检查提取到的数据是否为空
        if not titles or not prompts:
            error_msg = "❌ 标题或英文提示词数据为空，无法生成统一CSV文件"
            print(error_msg)
            logger.error(error_msg)
            return False
        
        # 确保两条数据数量一致
        if len(titles) != len(prompts):
            warning_msg = f"⚠️ 标题数量({len(titles)})与提示词数量({len(prompts)})不一致，可能存在数据问题"
            print(warning_msg)
            logger.warning(warning_msg)
        
        # 确保输出目录存在
        os.makedirs(self.output_path, exist_ok=True)
        # 设置文件路径
        filepath = os.path.join(self.output_path, self.unified_csv_filename)
        
        # 使用try-except处理可能的异常
        try:
            # 以写入模式打开文件，使用UTF-8-SIG编码避免Excel打开时乱码
            with open(filepath, "w", encoding="utf-8-sig", newline="") as f:
                # 写入CSV表头
                f.write("图片名,标题,状态,英文提示词\n")
                
                # 获取较小的数量，避免索引越界
                min_count = min(len(titles), len(prompts))
                
                # 遍历数据并写入CSV
                for i in range(min_count):
                    title = titles[i] if i < len(titles) else ""
                    prompt = prompts[i] if i < len(prompts) else ""
                    
                    # 转义CSV中的双引号字符
                    escaped_title = title.replace('"', '""') if title else ""
                    escaped_prompt = prompt.replace('"', '""') if prompt else ""
                    
                    # 写入CSV行数据
                    f.write(',"{}","{}","{}"\n'.format(
                        escaped_title,  # 标题在B列
                        "",  # 状态在C列，初始为空
                        escaped_prompt  # 英文提示词在D列
                    ))
            
            # 打印导出成功信息
            info_msg = f"✅ 统一CSV文件已导出到: {filepath}"
            print(info_msg)
            logger.info(info_msg)
            return True
        except Exception as e:
            error_msg = f"❌ 导出统一CSV文件失败: {e}"
            print(error_msg)
            logger.error(error_msg)
            return False
    
    def extract_txt_from_csv(self) -> bool:
        """从统一CSV文件中提取英文提示词生成TXT文件"""
        # 构建CSV文件路径
        csv_filepath = os.path.join(self.output_path, self.unified_csv_filename)
        
        # 检查CSV文件是否存在
        if not os.path.exists(csv_filepath):
            error_msg = f"❌ CSV文件不存在: {csv_filepath}"
            print(error_msg)
            logger.error(error_msg)
            return False
        
        try:
            # 读取CSV文件
            import csv
            prompts = []
            with open(csv_filepath, "r", encoding="utf-8-sig") as f:
                reader = csv.reader(f)
                next(reader)  # 跳过表头
                
                # 读取D列（英文提示词）数据
                for row in reader:
                    if len(row) >= 4:  # 确保行数据完整
                        prompt = row[3]  # D列是索引3
                        if prompt.strip():  # 只添加非空提示词
                            prompts.append(prompt.strip())
            
            # 检查是否有数据
            if not prompts:
                error_msg = "❌ 从CSV文件中未提取到英文提示词数据"
                print(error_msg)
                logger.error(error_msg)
                return False
            
            # 写入TXT文件
            txt_filepath = os.path.join(self.output_path, self.english_prompts_filename)
            with open(txt_filepath, "w", encoding="utf-8") as f:
                for prompt in prompts:
                    f.write(f"{prompt}\n")
            
            info_msg = f"✅ 成功从CSV文件提取 {len(prompts)} 条英文提示词到: {txt_filepath}"
            print(info_msg)
            logger.info(info_msg)
            return True
            
        except Exception as e:
            error_msg = f"❌ 从CSV文件提取TXT失败: {e}"
            print(error_msg)
            logger.error(error_msg)
            return False
    
    # 自动导出数据的主函数方法
    def auto_export(self):
        """自动导出数据的主函数"""
        # 打印开始导出信息
        print("🚀 开始自动导出飞书多维表格数据...")
        logger.info("开始自动导出飞书多维表格数据...")
        # 打印分隔线
        print("=" * 50)
        logger.info("=" * 50)
        
        # 获取所有记录数据
        records = self.get_all_records()
        # 检查是否成功获取到数据
        if not records:
            # 如果获取失败则打印错误信息并返回False
            error_msg = "❌ 无法获取数据，导出终止"
            print(error_msg)
            logger.error(error_msg)
            return False
        
        # 检查数据完整性
        print("🔍 检查数据完整性...")
        logger.info("检查数据完整性...")
        if not self.check_data_completeness(records):
            # 如果数据不完整，等待生成完成
            records = self.wait_for_data_completion()
            if records is None:
                error_msg = "❌ 数据等待超时，导出终止"
                print(error_msg)
                logger.error(error_msg)
                return False
        
        # 打印分隔线
        print("=" * 50)
        logger.info("=" * 50)
        
        # 显示字段名供参考
        self.detect_field_names(records)
        
        # 过滤包含中文的记录
        print("=" * 50)
        logger.info("=" * 50)
        print("🔍 过滤包含中文的记录...")
        logger.info("过滤包含中文的记录...")
        filtered_records = self.filter_records_without_chinese(records)
        
        # 如果所有记录都被过滤掉，提示用户
        if not filtered_records:
            error_msg = "❌ 所有记录都包含中文，没有可导出的记录"
            print(error_msg)
            logger.error(error_msg)
            return False
        
        # 打印分隔线
        print("=" * 50)
        logger.info("=" * 50)
        
        # 导出统一CSV文件
        csv_success = self.export_unified_csv(filtered_records)
        
        # 从CSV文件中提取生成TXT文件
        txt_success = False
        if csv_success:
            txt_success = self.extract_txt_from_csv()
        
        # 更新导出状态
        if csv_success and txt_success:
            print("🔄 开始更新导出状态...")
            logger.info("开始更新导出状态...")
            for record in filtered_records:
                record_id = record.get("record_id")
                if record_id:
                    self.update_record_export_status(record_id, 1)  # 将导出状态设置为1（已导出）
            print("✅ 导出状态更新完成")
            logger.info("导出状态更新完成")
        
        # 打印分隔线
        print("=" * 50)
        logger.info("=" * 50)
        # 检查导出操作是否都成功
        if csv_success and txt_success:
            # 如果都成功则打印完成信息并返回True
            info_msg = "🎉 所有数据导出完成！"
            print(info_msg)
            logger.info(info_msg)
            return True
        else:
            # 如果有任一操作失败则打印警告信息并返回False
            warning_msg = "⚠️ 部分数据导出失败"
            print(warning_msg)
            logger.warning(warning_msg)
            return False
    
    def mode3_execute(self) -> bool:
        """模式3：导入并导出一体化流程"""
        print("🔄 开始执行模式3：导入并导出一体化流程")
        logger.info("开始执行模式3：导入并导出一体化流程")
        
        # 1. 执行模式2的逻辑（导入JSON数据到飞书）
        print("📥 开始执行数据导入（模式2）...")
        logger.info("开始执行数据导入（模式2）...")
        import_success = self.import_json_files()
        
        if not import_success:
            error_msg = "❌ 数据导入失败，终止模式3流程"
            print(error_msg)
            logger.error(error_msg)
            return False
        
        print("✅ 数据导入完成")
        logger.info("数据导入完成")
        
        # 2. 等待并监控数据完整性
        print("⏳ 开始监控飞书数据生成情况...")
        logger.info("开始监控飞书数据生成情况...")
        
        # 获取所有记录
        records = self.get_all_records()
        if not records:
            error_msg = "❌ 无法获取飞书数据，终止模式3流程"
            print(error_msg)
            logger.error(error_msg)
            return False
        
        # 检查数据完整性，如果未完成则等待
        print("🔍 检查数据完整性...")
        logger.info("检查数据完整性...")
        if not self.check_data_completeness(records):
            print("⏳ 数据未完整生成，开始等待...")
            logger.info("数据未完整生成，开始等待...")
            records = self.wait_for_data_completion()
            if records is None:
                error_msg = "❌ 数据等待超时，终止模式3流程"
                print(error_msg)
                logger.error(error_msg)
                return False
        
        print("✅ 数据生成完成，开始执行导出流程")
        logger.info("数据生成完成，开始执行导出流程")
        
        # 3. 执行模式1的逻辑（导出数据）
        return self.auto_export()  # 复用现有的导出逻辑
    
    def import_json_files(self) -> bool:
        """从配置的文件夹导入JSON文件到飞书表格"""
        # 检查配置文件中是否已保存文件夹路径
        folder_path = self.json_folder_path
        
        # 如果配置文件中没有保存路径，则让用户选择文件夹
        if not folder_path:
            # 创建Tkinter根窗口并隐藏
            root = tk.Tk()
            root.withdraw()
            
            # 让用户选择文件夹
            folder_path = filedialog.askdirectory(title="请选择包含JSON文件的文件夹")
            
            # 销毁根窗口
            root.destroy()
            
            if not folder_path:
                error_msg = "❌ 未选择文件夹，程序退出"
                print(error_msg)
                logger.error(error_msg)
                return False
            
            # 保存选择的文件夹路径到配置文件
            self.save_json_folder_path(folder_path)
        else:
            info_msg = f"📁 使用配置文件中保存的文件夹路径: {folder_path}"
            print(info_msg)
            logger.info(info_msg)
        
        # 批量处理JSON文件并获取处理结果
        try:
            # batch_process_json_files方法内部已有完整的错误处理和日志记录
            self.batch_process_json_files(folder_path)
            # 如果执行完成且没有抛出异常，则认为操作成功
            return True
        except Exception as e:
            error_msg = f"❌ 导入JSON文件时发生异常: {e}"
            print(error_msg)
            logger.error(error_msg)
            return False

    # 检查记录是否已存在的方法（使用lark_oapi SDK）
    def is_record_exists(self, character_name: str) -> bool:
        """检查指定的人物/神兽是否已存在于表格中"""
        try:
            # 确保已有访问令牌
            if not self.access_token and not self.get_access_token():
                error_msg = "❌ 无法获取访问令牌，查询记录失败"
                print(error_msg)
                logger.error(error_msg)
                return False
                
            # 构造请求体
            request_body = SearchAppTableRecordRequestBody()
            request_body.filter = {
                "conjunction": "and",
                "conditions": [
                    {
                        "field_name": self.character_field,  # 字段名需与表格完全一致
                        "operator": "is",
                        "value": [character_name]
                    }
                ]
            }
            
            # 构造请求对象
            request: SearchAppTableRecordRequest = SearchAppTableRecordRequest.builder() \
                .app_token(self.app_token) \
                .table_id(self.table_id) \
                .request_body(request_body) \
                .build()

            # 发起请求，添加重试机制
            max_retries = 3
            retry_count = 0
            
            while retry_count < max_retries:
                try:
                    response: SearchAppTableRecordResponse = self.client.bitable.v1.app_table_record.search(request)
                    
                    # 处理失败返回
                    if not response.success():
                        error_msg = f"❌ 查询记录失败, code: {response.code}, msg: {response.msg}"
                        print(error_msg)
                        logger.error(error_msg)
                        return False

                    # 处理业务结果
                    items = response.data.items if response.data and response.data.items else []
                    return len(items) > 0
                except Exception as e:
                    retry_count += 1
                    if retry_count < max_retries:
                        warning_msg = f"⚠️ 查询记录时发生异常，正在重试 ({retry_count}/{max_retries}): {e}"
                        print(warning_msg)
                        logger.warning(warning_msg)
                        time.sleep(2 ** retry_count)  # 指数退避
                    else:
                        error_msg = f"❌ 查询记录时发生异常，已重试 {max_retries} 次仍失败: {e}"
                        print(error_msg)
                        logger.error(error_msg)
                        return False
            
        except Exception as e:
            error_msg = f"❌ 查询记录时发生异常: {e}"
            print(error_msg)
            logger.error(error_msg)
            return False
    
    # 创建新记录的方法（使用lark_oapi SDK）
    def create_record(self, book_name: str, character_name: str) -> bool:
        """创建新的记录"""
        try:
            # 构造请求体
            request_body = AppTableRecord()
            request_body.fields = {
                "书名": book_name,
                self.character_field: character_name
            }
            
            # 构造请求对象
            request: CreateAppTableRecordRequest = CreateAppTableRecordRequest.builder() \
                .app_token(self.app_token) \
                .table_id(self.table_id) \
                .request_body(request_body) \
                .build()

            # 发起请求，添加重试机制
            max_retries = 3
            retry_count = 0
            
            while retry_count < max_retries:
                try:
                    response: CreateAppTableRecordResponse = self.client.bitable.v1.app_table_record.create(request)
                    
                    # 处理失败返回
                    if not response.success():
                        error_msg = f"❌ 创建记录失败, code: {response.code}, msg: {response.msg}"
                        print(error_msg)
                        logger.error(error_msg)
                        return False

                    # 处理业务结果
                    info_msg = f"✅ 成功创建记录: 书名={book_name}, 人物/神兽={character_name}"
                    print(info_msg)
                    logger.info(info_msg)
                    return True
                except Exception as e:
                    retry_count += 1
                    if retry_count < max_retries:
                        warning_msg = f"⚠️ 创建记录时发生异常，正在重试 ({retry_count}/{max_retries}): {e}"
                        print(warning_msg)
                        logger.warning(warning_msg)
                        time.sleep(2 ** retry_count)  # 指数退避
                    else:
                        error_msg = f"❌ 创建记录时发生异常，已重试 {max_retries} 次仍失败: {e}"
                        print(error_msg)
                        logger.error(error_msg)
                        return False
            
        except Exception as e:
            error_msg = f"❌ 创建记录时发生异常: {e}"
            print(error_msg)
            logger.error(error_msg)
            return False
    
    def update_record_export_status(self, record_id: str, status: int = 1) -> bool:
        """更新记录的导出状态"""
        try:
            # 构造请求体
            request_body = AppTableRecord()
            # 将状态值转换为字符串，因为飞书表格API要求文本类型字段的值必须是字符串
            # 如果直接传递整数，可能会出现TextFieldConvFail错误
            request_body.fields = {
                self.export_status_field: str(status)
            }
            
            # 构造请求对象
            request: UpdateAppTableRecordRequest = UpdateAppTableRecordRequest.builder() \
                .app_token(self.app_token) \
                .table_id(self.table_id) \
                .record_id(record_id) \
                .request_body(request_body) \
                .build()

            # 发起请求，添加重试机制
            max_retries = 3
            retry_count = 0
            
            while retry_count < max_retries:
                try:
                    response: UpdateAppTableRecordResponse = self.client.bitable.v1.app_table_record.update(request)
                    
                    # 处理失败返回
                    if not response.success():
                        error_msg = f"❌ 更新记录导出状态失败, code: {response.code}, msg: {response.msg}"
                        print(error_msg)
                        logger.error(error_msg)
                        return False

                    # 处理业务结果
                    info_msg = f"✅ 成功更新记录导出状态: record_id={record_id}, status={status}"
                    print(info_msg)
                    logger.info(info_msg)
                    return True
                except Exception as e:
                    retry_count += 1
                    if retry_count < max_retries:
                        warning_msg = f"⚠️ 更新记录导出状态时发生异常，正在重试 ({retry_count}/{max_retries}): {e}"
                        print(warning_msg)
                        logger.warning(warning_msg)
                        time.sleep(2 ** retry_count)  # 指数退避
                    else:
                        error_msg = f"❌ 更新记录导出状态时发生异常，已重试 {max_retries} 次仍失败: {e}"
                        print(error_msg)
                        logger.error(error_msg)
                        return False
            
        except Exception as e:
            error_msg = f"❌ 更新记录导出状态时发生异常: {e}"
            print(error_msg)
            logger.error(error_msg)
            return False

    # 读取JSON文件并提取关键元素的方法
    def load_json_elements(self, json_file_path: str) -> Optional[dict]:
        """读取JSON文件并提取关键元素信息"""
        try:
            with open(json_file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # 检查必要的字段是否存在
            if "书名" not in data or "关键元素" not in data:
                error_msg = f"❌ JSON文件 {json_file_path} 格式不正确，缺少必要字段"
                print(error_msg)
                logger.error(error_msg)
                return None
            
            info_msg = f"📖 从文件 {json_file_path} 中加载到书名: {data['书名']}"
            print(info_msg)
            logger.info(info_msg)
            info_msg = f"🔢 关键元素总数: {len(data['关键元素'])}"
            print(info_msg)
            logger.info(info_msg)
            return data
        except Exception as e:
            error_msg = f"❌ 读取JSON文件 {json_file_path} 时出错: {e}"
            print(error_msg)
            logger.error(error_msg)
            return None
    
    # 处理单个JSON文件的方法
    def process_json_file(self, json_file_path: str) -> int:
        """处理单个JSON文件，将关键元素写入飞书表格"""
        info_msg = f"📂 开始处理文件: {json_file_path}"
        print(info_msg)
        logger.info(info_msg)
        
        # 读取JSON文件
        data = self.load_json_elements(json_file_path)
        if not data:
            return 0
        
        book_name = data["书名"]
        elements = data["关键元素"]
        
        # 确定要处理的元素数量
        # 如果max_elements未设置或为None，则处理所有元素
        max_elements = self.max_elements if self.max_elements is not None else len(elements)
        info_msg = f"📋 配置的最大处理数量: {self.max_elements if self.max_elements is not None else '未设置(处理全部)'}"
        print(info_msg)
        logger.info(info_msg)
        info_msg = f"📊 实际元素总数: {len(elements)}"
        print(info_msg)
        logger.info(info_msg)
        info_msg = f"📈 将处理的元素数量: {min(max_elements, len(elements))}"
        print(info_msg)
        logger.info(info_msg)
        
        # 成功处理的记录数
        success_count = 0
        
        # 处理关键元素（限制数量）
        for i, element in enumerate(elements):
            if i >= max_elements:
                info_msg = f"📋 已达到最大处理数量限制 ({max_elements})，跳过剩余元素"
                print(info_msg)
                logger.info(info_msg)
                break
            
            character_name = element.get("名称", "")
            if not character_name:
                warning_msg = f"⚠️ 第{i+1}个元素缺少名称，跳过"
                print(warning_msg)
                logger.warning(warning_msg)
                continue
            
            # 检查是否已存在
            if self.is_record_exists(character_name):
                warning_msg = f"⚠️ 记录已存在，跳过: {character_name}"
                print(warning_msg)
                logger.warning(warning_msg)
                # 更新JSON文件中的状态
                if "状态" not in element:
                    element["状态"] = 1  # 标记为已处理
                continue
            
            # 创建新记录
            if self.create_record(book_name, character_name):
                success_count += 1
                # 更新JSON文件中的状态
                element["状态"] = 1  # 标记为已处理
            else:
                element["状态"] = 0  # 标记为处理失败
        
        # 将更新后的数据写回JSON文件
        try:
            with open(json_file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            info_msg = f"💾 已更新文件状态: {json_file_path}"
            print(info_msg)
            logger.info(info_msg)
        except Exception as e:
            error_msg = f"❌ 更新文件状态失败: {e}"
            print(error_msg)
            logger.error(error_msg)
        
        info_msg = f"✅ 文件 {json_file_path} 处理完成，成功创建 {success_count} 条记录"
        print(info_msg)
        logger.info(info_msg)
        return success_count
    
    # 批量处理JSON文件的方法
    def batch_process_json_files(self, folder_path: str):
        """批量处理指定文件夹中的JSON文件"""
        # 保存文件夹路径到配置文件
        self.save_json_folder_path(folder_path)
        
        info_msg = f"🚀 开始批量处理文件夹: {folder_path}"
        print(info_msg)
        logger.info(info_msg)
        info_msg = f"📋 每个文件最多处理元素数量: {self.max_elements if self.max_elements is not None else '未设置(处理全部)'}"
        print(info_msg)
        logger.info(info_msg)
        print("=" * 50)
        logger.info("=" * 50)
        
        # 查找所有JSON文件
        json_files = glob.glob(os.path.join(folder_path, "*.json"))
        if not json_files:
            error_msg = "❌ 未找到任何JSON文件"
            print(error_msg)
            logger.error(error_msg)
            return
        
        info_msg = f"🔍 找到 {len(json_files)} 个JSON文件"
        print(info_msg)
        logger.info(info_msg)
        
        # 总成功处理的记录数
        total_success_count = 0
        
        # 处理每个JSON文件
        for json_file in json_files:
            try:
                success_count = self.process_json_file(json_file)
                total_success_count += success_count
                print("-" * 50)
                logger.info("-" * 50)
            except Exception as e:
                error_msg = f"❌ 处理文件 {json_file} 时发生异常: {e}"
                print(error_msg)
                logger.error(error_msg)
                print("-" * 50)
                logger.error("-" * 50)
        
        print("=" * 50)
        logger.info("=" * 50)
        info_msg = f"🎉 批量处理完成，总共成功创建 {total_success_count} 条记录"
        print(info_msg)
        logger.info(info_msg)
    
    def save_json_folder_path(self, folder_path: str):
        """保存JSON文件夹路径到配置文件"""
        try:
            # 读取现有配置
            if os.path.exists(self.config_file_path):
                with open(self.config_file_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
            else:
                config = {}
            
            # 更新JSON文件夹路径
            config["json_folder_path"] = folder_path
            
            # 保存配置
            with open(self.config_file_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
            
            info_msg = f"✅ JSON文件夹路径已保存到配置文件: {folder_path}"
            print(info_msg)
            logger.info(info_msg)
        except Exception as e:
            error_msg = f"❌ 保存JSON文件夹路径到配置文件时出错: {e}"
            print(error_msg)
            logger.error(error_msg)

# 主函数，程序入口
def main():
    """主函数"""
    # 加载配置文件
    config = load_config()
    
    # 创建飞书自动导出器实例
    exporter = FeishuAutoExporter(config)
    
    # 根据操作模式执行相应操作
    operation_mode = config.get("operation_mode", 1)
    
    if operation_mode == 1:
        # 模式1：导出数据到文件
        print("📋 运行模式 1: 导出飞书多维表格数据到文件")
        logger.info("运行模式 1: 导出飞书多维表格数据到文件")
        success = exporter.auto_export()
        if success:
            print("🎉 模式 1 执行完成")
            logger.info("模式 1 执行完成")
        else:
            print("❌ 模式 1 执行失败")
            logger.error("模式 1 执行失败")
            
    elif operation_mode == 2:
        # 模式2：从JSON文件导入数据
        print("📂 运行模式 2: 从JSON文件导入数据到飞书多维表格")
        logger.info("运行模式 2: 从JSON文件导入数据到飞书多维表格")
        success = exporter.import_json_files()
        if success:
            print("🎉 模式 2 执行完成")
            logger.info("模式 2 执行完成")
        else:
            print("❌ 模式 2 执行失败")
            logger.error("模式 2 执行失败")
            
    elif operation_mode == 3:
        # 模式3：导入并导出一体化流程
        print("🔄 运行模式 3: 导入并导出一体化流程")
        logger.info("运行模式 3: 导入并导出一体化流程")
        success = exporter.mode3_execute()
        if success:
            print("🎉 模式 3 执行完成")
            logger.info("模式 3 执行完成")
        else:
            print("❌ 模式 3 执行失败")
            logger.error("模式 3 执行失败")
            
    else:
        # 未知操作模式
        error_msg = f"❌ 未知的操作模式: {operation_mode}"
        print(error_msg)
        logger.error(error_msg)


# 程序入口判断，当脚本被直接运行时执行main函数
if __name__ == "__main__":
    main()