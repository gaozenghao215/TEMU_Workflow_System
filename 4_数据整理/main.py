# 导入requests库，用于发送HTTP请求
import requests
# 导入os库，用于处理文件路径和目录操作
import os
# 导入json库，用于处理JSON数据
import json
# 从typing模块导入List和Optional类型，用于类型注解
from typing import List, Optional
# 导入tkinter用于文件夹选择对话框
import tkinter as tk
from tkinter import filedialog
# 导入glob用于文件匹配
import glob
# 导入lark_oapi库用于飞书多维表格操作
import lark_oapi as lark
from lark_oapi.api.bitable.v1 import *

class FeishuAutoExporter:
    # 类的初始化方法，用于创建类实例时设置初始参数
    def __init__(self, app_id: str, app_secret: str, app_token: str, table_id: str):
        # 存储飞书应用的ID
        self.app_id = app_id
        # 存储飞书应用的密钥
        self.app_secret = app_secret
        # 存储飞书多维表格的应用令牌
        self.app_token = app_token
        # 存储多维表格中具体数据表的ID
        self.table_id = table_id
        # 初始化访问令牌为None，稍后会通过API获取
        self.access_token = None
        # 初始化lark客户端
        self.client = lark.Client.builder() \
            .app_id(app_id) \
            .app_secret(app_secret) \
            .log_level(lark.LogLevel.INFO) \
            .build()
    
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
            # 发送POST请求获取访问令牌
            response = requests.post(url, json=data, timeout=10)
            # 将响应内容解析为JSON格式
            result = response.json()
            
            # 检查返回码是否为0（表示成功）
            if result.get("code") == 0:
                # 从返回结果中提取访问令牌并保存到实例变量
                self.access_token = result.get("tenant_access_token")
                # 打印成功信息
                print("✅ 访问令牌获取成功")
                # 返回True表示获取成功
                return True
            else:
                # 打印失败信息和错误原因
                print(f"❌ 获取访问令牌失败: {result.get('msg')}")
                # 返回False表示获取失败
                return False
        # 捕获所有异常
        except Exception as e:
            # 打印异常信息
            print(f"❌ 获取访问令牌时出错: {e}")
            # 返回False表示获取失败
            return False
    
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
                
                # 发送GET请求获取数据
                response = requests.get(url, headers=headers, params=params, timeout=30)
                # 将响应内容解析为JSON格式
                data = response.json()
                
                # 检查返回码是否为0（表示成功）
                if data["code"] != 0:
                    # 打印失败信息和错误原因
                    print(f"❌ 获取数据失败: {data['msg']}")
                    # 返回None表示获取失败
                    return None
                
                # 从返回数据中提取记录项
                records = data["data"].get("items", [])
                # 将记录添加到总记录列表中
                all_records.extend(records)
                # 页码计数器加1
                page_count += 1
                
                # 打印当前页码和记录数量
                print(f"📄 已获取第 {page_count} 页，共 {len(records)} 条记录")
                
                # 检查是否还有更多数据需要获取
                if data["data"].get("has_more"):
                    # 如果有更多数据，则更新分页令牌
                    page_token = data["data"].get("page_token")
                else:
                    # 如果没有更多数据，则跳出循环
                    break
            
            # 打印总记录数量
            print(f"✅ 数据获取完成，总共 {len(all_records)} 条记录")
            # 返回所有记录
            return all_records
            
        # 捕获所有异常
        except Exception as e:
            # 打印异常信息
            print(f"❌ 请求数据时出错: {e}")
            # 返回None表示获取失败
            return None
    
    # 自动检测字段名的方法，接收记录列表，返回字段名列表
    def detect_field_names(self, records: List[dict]) -> List[str]:
        """自动检测字段名"""
        # 检查记录列表是否为空
        if not records:
            # 如果为空则返回空列表
            return []
        
        # 从第一条记录中提取字段名列表
        field_names = list(records[0].get("fields", {}).keys())
        # 打印检测到的字段名提示信息
        print("🔍 检测到的字段名:")
        # 遍历字段名并打印序号和字段名
        for i, field_name in enumerate(field_names, 1):
            print(f"  {i}. {field_name}")
        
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
        print(f"📊 从字段 '{field_name}' 提取到 {len(values)} 条数据")
        # 返回提取的值列表
        return values
    
    # 导出英文提示词到txt文件的方法
    def export_english_prompts(self, records: List[dict], field_name: str = "英文提示词"):
        """导出英文提示词到txt文件"""
        # 根据字段名提取数据
        prompts = self.extract_data_by_field(records, field_name)
        
        # 检查提取到的数据是否为空
        if not prompts:
            # 如果为空则打印错误信息并返回False
            print(f"❌ 在字段 '{field_name}' 中未找到数据")
            return False
        
        # 创建output目录，如果已存在则不会重复创建
        os.makedirs("output", exist_ok=True)
        # 设置文件路径
        filepath = "output/english_prompts.txt"
        
        # 使用try-except处理可能的异常
        try:
            # 以写入模式打开文件，使用UTF-8编码
            with open(filepath, "w", encoding="utf-8") as f:
                # 遍历所有提示词
                for prompt in prompts:
                    # 将每个提示词写入文件并换行
                    f.write(f"{prompt}\n")
            
            # 打印导出成功信息
            print(f"✅ 英文提示词已导出到: {filepath}")
            # 返回True表示导出成功
            return True
        # 捕获所有异常
        except Exception as e:
            # 打印导出失败信息和异常原因
            print(f"❌ 导出英文提示词失败: {e}")
            # 返回False表示导出失败
            return False
    
    # 导出商品标题到CSV文件的方法
    def export_product_titles(self, records: List[dict], field_name: str = "取标题"):
        """导出商品标题到CSV文件（B列）"""
        # 根据字段名提取数据
        titles = self.extract_data_by_field(records, field_name)
        
        # 检查提取到的数据是否为空
        if not titles:
            # 如果为空则打印错误信息并返回False
            print(f"❌ 在字段 '{field_name}' 中未找到数据")
            return False
        
        # 创建output目录，如果已存在则不会重复创建
        os.makedirs("output", exist_ok=True)
        # 设置文件路径
        filepath = "output/product_titles.csv"
        
        # 使用try-except处理可能的异常
        try:
            # 以写入模式打开文件，使用UTF-8-SIG编码避免Excel打开时乱码
            with open(filepath, "w", encoding="utf-8-sig", newline="") as f:
                # 写入CSV表头
                f.write("A列,B列\n")  # CSV表头
                # 遍历所有标题
                for title in titles:
                    # 转义CSV中的双引号字符（将一个双引号替换为两个双引号）
                    escaped_title = title.replace('"', '""')
                    # 写入CSV行数据，A列为空，B列为标题，用双引号包围字符串
                    f.write(f',"{escaped_title}"\n')  # A列空，B列为标题
            
            # 打印导出成功信息
            print(f"✅ 商品标题已导出到: {filepath}")
            # 返回True表示导出成功
            return True
        # 捕获所有异常
        except Exception as e:
            # 打印导出失败信息和异常原因
            print(f"❌ 导出商品标题失败: {e}")
            # 返回False表示导出失败
            return False
    
    # 自动导出数据的主函数方法
    def auto_export(self, prompt_field: str = "英文提示词", title_field: str = "取标题"):
        """自动导出数据的主函数"""
        # 打印开始导出信息
        print("🚀 开始自动导出飞书多维表格数据...")
        # 打印分隔线
        print("=" * 50)
        
        # 获取所有记录数据
        records = self.get_all_records()
        # 检查是否成功获取到数据
        if not records:
            # 如果获取失败则打印错误信息并返回False
            print("❌ 无法获取数据，导出终止")
            return False
        
        # 打印分隔线
        print("=" * 50)
        
        # 显示字段名供参考
        self.detect_field_names(records)
        
        # 打印分隔线
        print("=" * 50)
        
        # 导出英文提示词
        success1 = self.export_english_prompts(records, prompt_field)
        
        # 导出商品标题
        success2 = self.export_product_titles(records, title_field)
        
        # 打印分隔线
        print("=" * 50)
        # 检查两个导出操作是否都成功
        if success1 and success2:
            # 如果都成功则打印完成信息并返回True
            print("🎉 所有数据导出完成！")
            return True
        else:
            # 如果有任一操作失败则打印警告信息并返回False
            print("⚠️ 部分数据导出失败，请检查字段名是否正确")
            return False
    
    # 检查记录是否已存在的方法（使用lark_oapi SDK）
    def is_record_exists(self, character_name: str) -> bool:
        """检查指定的人物/神兽是否已存在于表格中"""
        try:
            # 确保已有访问令牌
            if not self.access_token and not self.get_access_token():
                print("❌ 无法获取访问令牌，查询记录失败")
                return False
                
            # 构造请求体
            request_body = SearchAppTableRecordRequestBody()
            request_body.filter = {
                "conjunction": "and",
                "conditions": [
                    {
                        "field_name": "请输入人物/神兽",  # 字段名需与表格完全一致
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

            # 发起请求
            response: SearchAppTableRecordResponse = self.client.bitable.v1.app_table_record.search(request)

            # 处理失败返回
            if not response.success():
                print(f"❌ 查询记录失败, code: {response.code}, msg: {response.msg}")
                return False

            # 处理业务结果
            items = response.data.items if response.data and response.data.items else []
            return len(items) > 0
            
        except Exception as e:
            print(f"❌ 查询记录时发生异常: {e}")
            return False
    
    # 创建新记录的方法（使用lark_oapi SDK）
    def create_record(self, book_name: str, character_name: str) -> bool:
        """创建新的记录"""
        try:
            # 构造请求体
            request_body = AppTableRecord()
            request_body.fields = {
                "书名": book_name,
                "请输入人物/神兽": character_name
            }
            
            # 构造请求对象
            request: CreateAppTableRecordRequest = CreateAppTableRecordRequest.builder() \
                .app_token(self.app_token) \
                .table_id(self.table_id) \
                .request_body(request_body) \
                .build()

            # 发起请求
            response: CreateAppTableRecordResponse = self.client.bitable.v1.app_table_record.create(request)

            # 处理失败返回
            if not response.success():
                print(f"❌ 创建记录失败, code: {response.code}, msg: {response.msg}")
                return False

            # 处理业务结果
            print(f"✅ 成功创建记录: 书名={book_name}, 人物/神兽={character_name}")
            return True
            
        except Exception as e:
            print(f"❌ 创建记录时发生异常: {e}")
            return False
    
    # 读取JSON文件并提取关键元素的方法
    def load_json_elements(self, json_file_path: str) -> Optional[dict]:
        """读取JSON文件并提取关键元素信息"""
        try:
            with open(json_file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # 检查必要的字段是否存在
            if "书名" not in data or "关键元素" not in data:
                print(f"❌ JSON文件 {json_file_path} 格式不正确，缺少必要字段")
                return None
            
            print(f"📖 从文件 {json_file_path} 中加载到书名: {data['书名']}")
            print(f"🔢 关键元素总数: {len(data['关键元素'])}")
            return data
        except Exception as e:
            print(f"❌ 读取JSON文件 {json_file_path} 时出错: {e}")
            return None
    
    # 处理单个JSON文件的方法
    def process_json_file(self, json_file_path: str, max_elements: int = 2) -> int:
        """处理单个JSON文件，将关键元素写入飞书表格"""
        print(f"📂 开始处理文件: {json_file_path}")
        
        # 读取JSON文件
        data = self.load_json_elements(json_file_path)
        if not data:
            return 0
        
        book_name = data["书名"]
        elements = data["关键元素"]
        
        # 成功处理的记录数
        success_count = 0
        
        # 处理关键元素（限制数量）
        for i, element in enumerate(elements):
            if i >= max_elements:
                print(f"📋 已达到最大处理数量限制 ({max_elements})，跳过剩余元素")
                break
            
            character_name = element.get("名称", "")
            if not character_name:
                print(f"⚠️ 第{i+1}个元素缺少名称，跳过")
                continue
            
            # 检查是否已存在
            if self.is_record_exists(character_name):
                print(f"⚠️ 记录已存在，跳过: {character_name}")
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
            print(f"💾 已更新文件状态: {json_file_path}")
        except Exception as e:
            print(f"❌ 更新文件状态失败: {e}")
        
        print(f"✅ 文件 {json_file_path} 处理完成，成功创建 {success_count} 条记录")
        return success_count
    
    # 批量处理JSON文件的方法
    def batch_process_json_files(self, folder_path: str, max_elements: int = 2):
        """批量处理指定文件夹中的JSON文件"""
        print(f"🚀 开始批量处理文件夹: {folder_path}")
        print(f"📋 每个文件最多处理 {max_elements} 个元素")
        print("=" * 50)
        
        # 查找所有JSON文件
        json_files = glob.glob(os.path.join(folder_path, "*.json"))
        if not json_files:
            print("❌ 未找到任何JSON文件")
            return
        
        print(f"🔍 找到 {len(json_files)} 个JSON文件")
        
        # 总成功处理的记录数
        total_success_count = 0
        
        # 处理每个JSON文件
        for json_file in json_files:
            try:
                success_count = self.process_json_file(json_file, max_elements)
                total_success_count += success_count
                print("-" * 50)
            except Exception as e:
                print(f"❌ 处理文件 {json_file} 时发生异常: {e}")
                print("-" * 50)
        
        print("=" * 50)
        print(f"🎉 批量处理完成，总共成功创建 {total_success_count} 条记录")

# 配置信息 - 使用你提供的凭证
CONFIG = {
    # 飞书应用的ID
    "APP_ID": "cli_a868be8bfb77900b",
    # 飞书应用的密钥
    "APP_SECRET": "HeBxKhxY2RWbkqaMDVKwZ1uDOrhPEbnJ",
    # 飞书多维表格的应用令牌
    "APP_TOKEN": "QkYqb7rn7aai19siRiOcG4ADnTe",
    # 多维表格中具体数据表的ID
    "TABLE_ID": "tblFM6q4q7mrQzcZ"
}

# 主函数，程序入口
def main():
    print("请选择操作模式:")
    print("1. 导出飞书表格数据到txt/csv文件")
    print("2. 从JSON文件导入数据到飞书表格")
    
    choice = input("请输入选项 (1 或 2): ").strip()
    
    # 创建导出器实例，传入配置信息
    exporter = FeishuAutoExporter(
        app_id=CONFIG["APP_ID"],
        app_secret=CONFIG["APP_SECRET"],
        app_token=CONFIG["APP_TOKEN"],
        table_id=CONFIG["TABLE_ID"]
    )
    
    if choice == "1":
        # 自动导出数据
        # 注意：请根据你表格中实际的字段名修改下面的参数
        success = exporter.auto_export(
            prompt_field="英文提示词",  # 请替换为实际的英文提示词字段名
            title_field="取标题"      # 请替换为实际的商品标题字段名
        )
        
        # 检查导出是否成功
        if success:
            # 如果成功则打印导出文件位置信息
            print("\n📁 导出的文件位于 'output' 文件夹中:")
            print("   - english_prompts.txt (英文提示词)")
            print("   - product_titles.csv (商品标题，B列)")
        else:
            # 如果失败则打印错误信息
            print("\n❌ 导出过程中出现问题，请检查配置和字段名")
    elif choice == "2":
        # 创建Tkinter根窗口并隐藏
        root = tk.Tk()
        root.withdraw()
        
        # 让用户选择文件夹
        folder_path = filedialog.askdirectory(title="请选择包含JSON文件的文件夹")
        
        # 销毁根窗口
        root.destroy()
        
        if not folder_path:
            print("❌ 未选择文件夹，程序退出")
            return
        
        # 批量处理JSON文件（测试阶段每个文件只处理2个元素）
        exporter.batch_process_json_files(folder_path, max_elements=2)
    else:
        print("❌ 无效选项，程序退出")

# 程序入口判断，当脚本被直接运行时执行main函数
if __name__ == "__main__":
    # 调用主函数
    main()