"""
TEMU自动上架系统 - 自动化工作模块
该模块负责处理TEMU平台商品的批量自动上架流程
"""

import os
import time
import pandas as pd
from datetime import datetime
from PyQt5.QtCore import QThread, pyqtSignal
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, ElementNotInteractableException
from selenium.webdriver.common.action_chains import ActionChains
import pyautogui
from web_elements import WebElements

# 元素定位策略类
class ElementLocator:
    """
    元素定位器类
    提供更稳定和健壮的页面元素定位方法
    """
    
    @staticmethod
    def find_element(driver, by, value, timeout=10):
        """更健壮的元素查找方法
        
        Args:
            driver: WebDriver实例
            by: 定位方式
            value: 定位值
            timeout: 超时时间（秒）
            
        Returns:
            找到的页面元素
            
        Raises:
            NoSuchElementException: 元素未找到时抛出异常
        """
        try:
            element = WebDriverWait(driver, timeout).until(
                EC.presence_of_element_located((by, value))
            )
            return element
        except TimeoutException:
            raise NoSuchElementException(f"元素未找到: {by}={value}")
    
    @staticmethod
    def find_clickable_element(driver, by, value, timeout=10):
        """查找可点击元素
        
        Args:
            driver: WebDriver实例
            by: 定位方式
            value: 定位值
            timeout: 超时时间（秒）
            
        Returns:
            可点击的页面元素
            
        Raises:
            NoSuchElementException: 元素未找到时抛出异常
        """
        try:
            element = WebDriverWait(driver, timeout).until(
                EC.element_to_be_clickable((by, value))
            )
            return element
        except TimeoutException:
            raise NoSuchElementException(f"可点击元素未找到: {by}={value}")

# 自动化工作线程
class AutomationWorker(QThread):
    """
    自动化工作线程类
    负责执行商品批量上架的完整自动化流程
    """
    
    # 定义信号
    log_signal = pyqtSignal(str, str)  # 日志内容，日志级别
    progress_signal = pyqtSignal(int)  # 进度百分比
    status_signal = pyqtSignal(str)    # 状态更新
    
    def __init__(self, config_manager, driver, fixed_urls=None):
        """初始化自动化工作线程
        
        Args:
            config_manager: 配置管理器实例
            driver: WebDriver实例
            fixed_urls: 固定URL列表
        """
        super().__init__()
        self.config_manager = config_manager
        self.driver = driver
        self.fixed_urls = fixed_urls
        self.is_running = True
        self.is_paused = False
        self.published_count = 0
        self.start_time = datetime.now()
        self.locator = ElementLocator()
        
    def run(self):
        """线程主函数，执行批量上架流程"""
        try:
            self.log("开始批量上架流程", "info")
            self.process_products()
            self.log("所有商品处理完成", "info")
            # 计算总耗时
            total_time = datetime.now() - self.start_time
            self.log(f"总耗时: {total_time}", "info")
        except Exception as e:
            self.log(f"发生严重错误: {str(e)}", "error")
            import traceback
            self.log(f"错误详情: {traceback.format_exc()}", "error")
        finally:
            pass
    
    def process_products(self):
        """处理所有商品上架流程"""
        # 读取Excel文件
        try:
            df = pd.read_excel(self.config_manager.get('excel_path'))
            total_products = len(df)
            self.log(f"成功读取Excel文件，共发现 {total_products} 个商品", "info")
        except Exception as e:
            self.log(f"读取Excel文件失败: {str(e)}", "error")
            return
        
        start_index = 0
        start_sku = self.config_manager.get('start_sku')
        if start_sku:
            # 查找起始货号位置
            for idx, row in df.iterrows():
                if str(row['图片名']) == start_sku:
                    start_index = idx
                    break
            self.log(f"从货号 {start_sku} 开始处理", "info")
        
        # 确保DataFrame有状态列用于记录发布状态
        if '状态' not in df.columns:
            df['状态'] = ''
        
        for idx in range(start_index, total_products):
            if not self.is_running:
                self.log("用户已停止任务", "info")
                break
                
            # 检查暂停状态
            while self.is_paused:
                if not self.is_running:  # 在暂停期间也检查是否停止
                    self.log("用户已停止任务", "info")
                    break
                time.sleep(0.5)
            
            if not self.is_running:  # 双重检查确保任务停止
                self.log("用户已停止任务", "info")
                break
                
            row = df.iloc[idx]
            
            # 检查商品是否已发布
            if isinstance(row['状态'], str) and '商品已经发布' in row['状态']:
                self.log(f"跳过已发布的商品 {idx+1}/{total_products}: {row['图片名']}", "info")
                self.status_signal.emit(f"跳过已发布的商品 {idx+1}/{total_products}: {row['图片名']}")
                # 更新进度
                progress = int((idx + 1) / total_products * 100)
                self.progress_signal.emit(progress)
                continue
            
            self.log(f"开始处理商品 {idx+1}/{total_products}: {row['图片名']}", "info")
            self.status_signal.emit(f"处理商品 {idx+1}/{total_products}: {row['图片名']}")
            
            success = self.process_single_product(row, idx+1)
            
            # 如果发布成功，更新Excel中的状态
            if success:
                self.published_count += 1
                self.log(f"商品发布成功，已发布商品数: {self.published_count}", "info")
                # 在状态列添加发布状态和时间
                current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                df.at[idx, '状态'] = f"商品已经发布，发布时间{current_time}"
                # 保存更新到Excel文件
                try:
                    df.to_excel(self.config_manager.get('excel_path'), index=False)
                except Exception as e:
                    self.log(f"更新Excel文件失败: {str(e)}", "error")
            
            # 更新进度
            progress = int((idx + 1) / total_products * 100)
            self.progress_signal.emit(progress)
            
            # 清理图片空间（每N个商品后）
            clean_after = self.config_manager.get('clean_after', 30)
            self.log(f"调试信息: success={success}, published_count={self.published_count}, clean_after={clean_after}", "debug")
            if success and self.published_count > 0 and self.published_count % clean_after == 0:
                self.log(f"已达到清理条件: 已发布 {self.published_count} 个商品", "info")
                if not self.clean_image_space():
                    self.log("图片空间清理失败，继续处理下一个商品", "warning")
                # 等待清理完成后的延迟
                wait_minutes = self.config_manager.get('wait_minutes', 1)
                self.log(f"等待 {wait_minutes} 分钟...", "info")
                # 使用倒计时方式等待，允许用户中断
                for i in range(wait_minutes * 60, 0, -1):
                    if not self.is_running:
                        self.log("用户已停止任务", "info")
                        break
                    # 检查暂停状态
                    while self.is_paused:
                        if not self.is_running:  # 在暂停期间也检查是否停止
                            self.log("用户已停止任务", "info")
                            break
                        time.sleep(0.5)
                    if not self.is_running:  # 双重检查确保任务停止
                        self.log("用户已停止任务", "info")
                        break
                    time.sleep(1)
                    if i % 30 == 0:  # 每30秒更新一次状态
                        self.status_signal.emit(f"等待中...剩余 {i//60}分{i%60}秒")
            
            # 延迟
            delay_time = self.config_manager.get('delay', 2)
            for i in range(delay_time, 0, -1):
                if not self.is_running:
                    self.log("用户已停止任务", "info")
                    break
                # 检查暂停状态
                while self.is_paused:
                    if not self.is_running:  # 在暂停期间也检查是否停止
                        self.log("用户已停止任务", "info")
                        break
                    time.sleep(0.5)
                if not self.is_running:  # 双重检查确保任务停止
                    self.log("用户已停止任务", "info")
                    break
                time.sleep(1)
    
    def retry_find_element(self, by, value, timeout=10, max_retries=5):
        """
        重试机制函数，用于在元素定位失败时重复执行

        Args:
            by: 定位方式
            value: 定位值
            timeout: 超时时间
            max_retries: 最大重试次数

        Returns:
            找到的元素

        Raises:
            Exception: 用户已停止任务
            NoSuchElementException: 超过最大重试次数仍未找到元素
        """
        for attempt in range(max_retries):
            # 检查暂停状态
            while self.is_paused:
                if not self.is_running:  # 在暂停期间也检查是否停止
                    raise Exception("用户已停止任务")
                time.sleep(0.5)

            if not self.is_running:  # 检查是否停止
                raise Exception("用户已停止任务")

            try:
                element = WebDriverWait(self.driver, timeout).until(
                    EC.presence_of_element_located((by, value))
                )
                if attempt > 0:
                    self.log(f"元素定位成功: {by}={value} (尝试 {attempt + 1} 次)", "info")
                return element
            except TimeoutException:
                if attempt == max_retries - 1:  # 最后一次尝试
                    raise NoSuchElementException(f"元素未找到: {by}={value} (尝试了{max_retries}次)")
                time.sleep(1)  # 等待1秒后重试
    
    def retry_find_clickable_element(self, by, value, timeout=10, max_retries=5):
        """
        重试机制函数，用于在可点击元素定位失败时重复执行

        Args:
            by: 定位方式
            value: 定位值
            timeout: 超时时间
            max_retries: 最大重试次数

        Returns:
            找到的可点击元素

        Raises:
            Exception: 用户已停止任务
            NoSuchElementException: 超过最大重试次数仍未找到元素
        """
        for attempt in range(max_retries):
            # 检查暂停状态
            while self.is_paused:
                if not self.is_running:  # 在暂停期间也检查是否停止
                    raise Exception("用户已停止任务")
                time.sleep(0.5)

            if not self.is_running:  # 检查是否停止
                raise Exception("用户已停止任务")

            try:
                element = WebDriverWait(self.driver, timeout).until(
                    EC.element_to_be_clickable((by, value))
                )
                if attempt > 0:
                    self.log(f"可点击元素定位成功: {by}={value} (尝试 {attempt + 1} 次)", "info")
                return element
            except TimeoutException:
                if attempt == max_retries - 1:  # 最后一次尝试
                    raise NoSuchElementException(f"可点击元素未找到: {by}={value} (尝试了{max_retries}次)")
                time.sleep(1)  # 等待1秒后重试

    def retry_click_element(self, element, max_retries=5):
        """
        重试机制函数，用于点击元素直到成功

        Args:
            element: 要点击的元素
            max_retries: 最大重试次数

        Returns:
            True if click successful, False otherwise

        Raises:
            Exception: 用户已停止任务
        """
        for attempt in range(max_retries):
            # 检查暂停状态
            while self.is_paused:
                if not self.is_running:  # 在暂停期间也检查是否停止
                    raise Exception("用户已停止任务")
                time.sleep(0.5)

            if not self.is_running:  # 检查是否停止
                raise Exception("用户已停止任务")

            try:
                element.click()
                # 获取元素的文本或属性，用于日志记录
                element_text = ""
                try:
                    element_text = element.text or element.get_attribute("value") or element.get_attribute("name") or element.get_attribute("aria-label")
                    if element_text:
                        element_text = f" ({element_text.strip()})"
                except:
                    pass
                    
                self.log(f"元素点击操作成功{element_text}", "info")
                return True
            except ElementNotInteractableException:
                if attempt == max_retries - 1:  # 最后一次尝试
                    self.log(f"元素不可交互，已重试 {max_retries} 次仍失败", "error")
                    return False
                time.sleep(1)  # 等待1秒后重试
            except Exception as e:
                if attempt == max_retries - 1:  # 最后一次尝试
                    self.log(f"点击元素失败，已重试 {max_retries} 次: {str(e)}", "error")
                    return False
                time.sleep(1)

    def retry_send_keys(self, element, keys, max_retries=5):
        """
        重试机制函数，用于向元素发送文本直到成功

        Args:
            element: 要输入文本的元素
            keys: 要输入的文本
            max_retries: 最大重试次数

        Returns:
            True if send keys successful, False otherwise

        Raises:
            Exception: 用户已停止任务
        """
        for attempt in range(max_retries):
            # 检查暂停状态
            while self.is_paused:
                if not self.is_running:  # 在暂停期间也检查是否停止
                    raise Exception("用户已停止任务")
                time.sleep(0.5)

            if not self.is_running:  # 检查是否停止
                raise Exception("用户已停止任务")

            try:
                element.clear()
                element.send_keys(keys)
                # 获取元素的文本或属性，用于日志记录
                element_text = ""
                try:
                    element_text = element.text or element.get_attribute("value") or element.get_attribute("name") or element.get_attribute("aria-label")
                    if element_text:
                        element_text = f" ({element_text.strip()})"
                except:
                    pass
                    
                self.log(f"文本输入操作成功{element_text}: {keys}", "info")
                return True
            except ElementNotInteractableException:
                if attempt == max_retries - 1:  # 最后一次尝试
                    self.log(f"元素不可交互，已重试 {max_retries} 次仍失败", "error")
                    return False
                time.sleep(1)  # 等待1秒后重试
            except Exception as e:
                if attempt == max_retries - 1:  # 最后一次尝试
                    self.log(f"输入文本失败，已重试 {max_retries} 次: {str(e)}", "error")
                    return False
                time.sleep(1)

    def process_single_product(self, product, index):
        """处理单个商品上架"""
        try:
            # 检查暂停状态
            while self.is_paused:
                if not self.is_running:  # 在暂停期间也检查是否停止
                    self.log("用户已停止任务", "info")
                    return False
                time.sleep(0.5)
                
            if not self.is_running:  # 检查是否停止
                self.log("用户已停止任务", "info")
                return False
                
            # 不再刷新页面，直接在当前页面操作
            # 检查页面是否已加载完成
            try:
                WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located(WebElements.PRODUCT_PAGE_LOADED)
                )
            except TimeoutException:
                # 如果页面未加载完成，则加载页面
                self.driver.get("https://www.dianxiaomi.com/web/popTemu/add")
                WebDriverWait(self.driver, 20).until(
                    EC.presence_of_element_located(WebElements.PRODUCT_PAGE_LOADED)
                )
            
            # 检查是否已选择产品分类
            while True:
                try:
                    # 查找分类选择框中的占位符元素
                    category_placeholder = self.driver.find_element(*WebElements.CATEGORY_PLACEHOLDER)
                    # 如果找到了占位符元素，说明未选择分类
                    self.log("未选择产品分类模板，请先选择分类后再进行上架操作，等待您选择分类...", "warning")
                    # 等待用户选择分类
                    time.sleep(5)
                    
                    # 检查是否需要停止或暂停
                    if not self.is_running:
                        self.log("用户已停止任务", "info")
                        return False
                        
                    while self.is_paused:
                        time.sleep(0.5)
                        if not self.is_running:
                            self.log("用户已停止任务", "info")
                            return False
                except NoSuchElementException:
                    # 如果没找到占位符元素，说明已经选择了分类
                    self.log("检测到已选择产品分类", "info")
                    break
            
            # 用户将手动引用商品模板，跳过自动引用商品步骤
            # 等待用户手动操作完成
            time.sleep(5)
            
            # 设置产品标题
            img_name = str(product[1])
            title_text = str(product[1])
            
            # 产品标题输入框
            try:
                title_input = self.retry_find_element(*WebElements.PRODUCT_TITLE_INPUT)
                success = self.retry_send_keys(title_input, img_name)
                if not success:
                    self.log(f"设置产品标题失败: 无法向输入框发送文本，尝试重新操作", "warning")
                    # 再次尝试
                    title_input = self.retry_find_element(*WebElements.PRODUCT_TITLE_INPUT)
                    success = self.retry_send_keys(title_input, img_name)
                    if not success:
                        self.log(f"再次尝试设置产品标题失败", "error")
                        return False
                time.sleep(1)
            except Exception as e:
                self.log(f"设置产品标题失败: {str(e)}，尝试重新操作", "warning")
                try:
                    title_input = self.retry_find_element(*WebElements.PRODUCT_TITLE_INPUT)
                    success = self.retry_send_keys(title_input, img_name)
                    if not success:
                        self.log(f"再次尝试设置产品标题失败", "error")
                        return False
                except Exception as e2:
                    self.log(f"再次尝试设置产品标题也失败: {str(e2)}", "error")
                    return False
                time.sleep(1)
            
            # 英文标题输入框
            try:
                en_title_input = self.retry_find_element(*WebElements.ENGLISH_TITLE_INPUT)
                success = self.retry_send_keys(en_title_input, title_text)
                if not success:
                    self.log(f"设置英文标题失败: 无法向输入框发送文本，尝试重新操作", "warning")
                    # 再次尝试
                    en_title_input = self.retry_find_element(*WebElements.ENGLISH_TITLE_INPUT)
                    success = self.retry_send_keys(en_title_input, title_text)
                    if not success:
                        self.log(f"再次尝试设置英文标题失败", "error")
                        return False
                time.sleep(1)
            except Exception as e:
                self.log(f"设置英文标题失败: {str(e)}，尝试重新操作", "warning")
                try:
                    en_title_input = self.retry_find_element(*WebElements.ENGLISH_TITLE_INPUT)
                    success = self.retry_send_keys(en_title_input, title_text)
                    if not success:
                        self.log(f"再次尝试设置英文标题也失败", "error")
                        return False
                except Exception as e2:
                    self.log(f"再次尝试设置英文标题也失败: {str(e2)}", "error")
                    return False
                time.sleep(1)
            
            # 清空变种信息图片
            if not self.clear_variant_images():
                self.log("清空变种信息图片失败，尝试再次执行", "warning")
                if not self.clear_variant_images():  # 再次尝试
                    self.log("再次尝试清空变种信息图片失败", "error")
                    return False
            
            # 上传主图
            try:
                # 获取图片目录 - 确保直接从配置获取，不要额外处理
                image_dir = self.config_manager.get('image_dir')
                
                # 调试输出原始路径
                self.log(f"原始图片目录: {image_dir}", "debug")
                
                # 获取图片名并确保是字符串
                image_name = str(product['图片名']).strip()
                
                # 如果需要，可以添加文件扩展名
                if not image_name.lower().endswith(('.jpg', '.jpeg', '.png', '.gif')):
                    image_name += '.jpg'
                
                # 直接使用原始路径组合（因为已经在select_image_dir中统一了分隔符）
                img_path = os.path.join(image_dir, image_name)
                
                # 标准化路径
                img_path = os.path.normpath(img_path)
                
                # 调试输出完整路径
                self.log(f"完整图片路径: {img_path}", "debug")
                
                # 检查路径中的盘符是否可用
                if os.path.isabs(img_path):
                    drive = os.path.splitdrive(img_path)[0]
                    if drive and not os.path.exists(drive):
                        self.log(f"错误: 图片路径所在的盘符 {drive} 不存在或不可访问", "error")
                        return False
                
                # 检查文件是否存在
                if os.path.exists(img_path):
                    success = self.upload_image(img_path)
                    if not success:
                        self.log(f"图片上传失败: {os.path.basename(img_path)}，尝试重新上传", "warning")
                        success = self.upload_image(img_path)  # 再次尝试
                        if not success:
                            self.log(f"再次尝试上传图片失败: {os.path.basename(img_path)}", "error")
                            return False
                else:
                    self.log(f"图片文件不存在: {img_path}，尝试检查文件", "warning")
                    # 再次检查文件
                    if os.path.exists(img_path):
                        success = self.upload_image(img_path)
                        if not success:
                            self.log(f"图片上传失败: {os.path.basename(img_path)}", "error")
                            return False
                    else:
                        # 尝试不带扩展名的原始文件名
                        original_name = str(product['图片名']).strip()
                        original_path = os.path.normpath(os.path.join(image_dir, original_name))
                        if os.path.exists(original_path):
                            success = self.upload_image(original_path)
                            if not success:
                                self.log(f"使用原始文件名上传也失败: {original_name}", "error")
                                return False
                        else:
                            self.log(f"图片文件确实不存在: {img_path}", "error")
                            self.log(f"也不存在原始文件名: {original_path}", "debug")
                            return False
            except Exception as e:
                 self.log(f"处理图片路径时出错: {str(e)}，尝试重新处理", "warning")
                 try:
                     # 再次尝试
                     image_dir = self.config_manager.get('image_dir')
                     image_name = str(product['图片名']).strip()
                     if not image_name.lower().endswith(('.jpg', '.jpeg', '.png', '.gif')):
                         image_name += '.jpg'
                     img_path = os.path.normpath(os.path.join(image_dir, image_name))
                     
                     # 检查路径中的盘符是否可用
                     if os.path.isabs(img_path):
                         drive = os.path.splitdrive(img_path)[0]
                         if drive and not os.path.exists(drive):
                             self.log(f"错误: 图片路径所在的盘符 {drive} 不存在或不可访问", "error")
                             return False
                     
                     if os.path.exists(img_path):
                         success = self.upload_image(img_path)
                         if not success:
                             self.log(f"再次尝试上传图片失败: {os.path.basename(img_path)}", "error")
                             return False
                     else:
                         self.log(f"图片文件不存在: {img_path}", "error")
                         return False
                 except Exception as e2:
                     self.log(f"再次尝试处理图片也失败: {str(e2)}", "error")
                     return False
         

            # 上传细节图
            if not self.upload_detail_images():
                self.log("上传细节图失败，尝试再次上传", "warning")
                if not self.upload_detail_images():  # 再次尝试
                    self.log("再次尝试上传细节图失败", "error")
                    return False
            
            # 设置SKU
            if not self.set_sku(str(product['图片名'])):
                self.log("设置SKU失败，尝试重新设置", "warning")
                if not self.set_sku(str(product['图片名'])):  # 再次尝试
                    self.log("再次尝试设置SKU失败", "error")
                    return False
            
            # 刷新素材图
            if not self.refresh_material_images():
                self.log("刷新素材图失败，尝试再次刷新", "warning")
                if not self.refresh_material_images():  # 再次尝试
                    self.log("再次尝试刷新素材图失败", "error")
                    return False
            
            # 发布商品
            if not self.publish_product():
                self.log("发布商品失败，尝试再次发布", "warning")
                if not self.publish_product():  # 再次尝试
                    self.log("再次尝试发布商品失败", "error")
                    return False
                    
            return True
        except Exception as e:
            self.log(f"处理单个商品时发生异常: {str(e)}", "error")
            import traceback
            self.log(f"详细错误信息: {traceback.format_exc()}", "error")
            return False

    def clear_variant_images(self):
        """清空变种信息图片"""
        try:
            # 查找下拉按钮
            dropdown_btn = self.retry_find_clickable_element(*WebElements.VARIANT_IMAGE_DROPDOWN)
            
            success = self.retry_click_element(dropdown_btn)
            if not success:
                self.log("点击变种信息图片下拉按钮失败", "error")
                # 再次尝试
                dropdown_btn = self.retry_find_clickable_element(*WebElements.VARIANT_IMAGE_DROPDOWN)
                success = self.retry_click_element(dropdown_btn)
                if not success:
                    self.log("再次尝试点击变种信息图片下拉按钮失败", "error")
                    return False
            
            time.sleep(1)
            
            # 查找并点击"清空图片"选项
            clear_option = self.retry_find_clickable_element(*WebElements.CLEAR_IMAGES_OPTION)
            
            success = self.retry_click_element(clear_option)
            if not success:
                self.log("点击清空图片选项失败", "error")
                # 再次尝试
                clear_option = self.retry_find_clickable_element(*WebElements.CLEAR_IMAGES_OPTION)
                success = self.retry_click_element(clear_option)
                if not success:
                    self.log("再次尝试点击清空图片选项失败", "error")
                    return False
            
            # 点击确认按钮
            confirm_btn = self.retry_find_clickable_element(*WebElements.CONFIRM_BUTTON)
            
            success = self.retry_click_element(confirm_btn)
            if not success:
                self.log("点击确认按钮失败", "error")
                # 再次尝试
                confirm_btn = self.retry_find_clickable_element(*WebElements.CONFIRM_BUTTON)
                success = self.retry_click_element(confirm_btn)
                if not success:
                    self.log("再次尝试点击确认按钮失败", "error")
                    return False
            
            time.sleep(2)
            
            self.log("已清空变种信息图片", "info")
            return True
        except Exception as e:
            self.log(f"清空变种信息图片失败: {str(e)}", "warning")
            # 再次尝试整个过程
            try:
                self.log("再次尝试清空变种信息图片", "info")
                dropdown_btn = self.retry_find_clickable_element(*WebElements.VARIANT_IMAGE_DROPDOWN)
                success = self.retry_click_element(dropdown_btn)
                if not success:
                    self.log("再次尝试点击变种信息图片下拉按钮失败", "error")
                    return False
                
                time.sleep(1)
                
                clear_option = self.retry_find_clickable_element(*WebElements.CLEAR_IMAGES_OPTION)
                success = self.retry_click_element(clear_option)
                if not success:
                    self.log("再次尝试点击清空图片选项失败", "error")
                    return False
                
                # 点击确认按钮
                confirm_btn = self.retry_find_clickable_element(*WebElements.CONFIRM_BUTTON)
                success = self.retry_click_element(confirm_btn)
                if not success:
                    self.log("再次尝试点击确认按钮失败", "error")
                    return False
                
                time.sleep(2)
                
                self.log("再次尝试清空变种信息图片成功", "info")
                return True
            except Exception as e2:
                self.log(f"再次尝试清空变种信息图片也失败: {str(e2)}", "error")
                return False

    def upload_detail_images(self):
        """上传细节图"""
        try:
            # 点击选择图片按钮
            select_image_btn = self.retry_find_clickable_element(*WebElements.SELECT_IMAGE_BUTTON)
            
            success = self.retry_click_element(select_image_btn)
            if not success:
                self.log("点击选择图片按钮失败", "error")
                # 再次尝试
                select_image_btn = self.retry_find_clickable_element(*WebElements.SELECT_IMAGE_BUTTON)
                success = self.retry_click_element(select_image_btn)
                if not success:
                    self.log("再次尝试点击选择图片按钮失败", "error")
                    return False
            
            time.sleep(2)
            
            # 使用传入的URL列表
            fixed_urls = self.fixed_urls
            if not fixed_urls:
                self.log("未配置细节图URL", "warning")
                return True  # 没有URL不视为错误
            
            # 点击网络图片选项
            web_image_option = self.retry_find_clickable_element(*WebElements.WEB_IMAGE_OPTION)
            
            success = self.retry_click_element(web_image_option)
            if not success:
                self.log("点击网络图片选项失败", "error")
                # 再次尝试
                web_image_option = self.retry_find_clickable_element(*WebElements.WEB_IMAGE_OPTION)
                success = self.retry_click_element(web_image_option)
                if not success:
                    self.log("再次尝试点击网络图片选项失败", "error")
                    return False
            
            time.sleep(2)
            
            # 输入URL列表
            url_textarea = self.retry_find_element(*WebElements.IMAGE_URL_TEXTAREA)
            
            urls_text = "\n".join(fixed_urls)
            success = self.retry_send_keys(url_textarea, urls_text)
            if not success:
                self.log("输入细节图URL失败", "error")
                # 再次尝试
                url_textarea = self.retry_find_element(*WebElements.IMAGE_URL_TEXTAREA)
                success = self.retry_send_keys(url_textarea, urls_text)
                if not success:
                    self.log("再次尝试输入细节图URL失败", "error")
                    return False
            
            time.sleep(1)
            
            # 查找并点击确认按钮
            confirm_btn = self.retry_find_clickable_element(*WebElements.IMAGE_CONFIRM_BUTTON)
            
            success = self.retry_click_element(confirm_btn)
            if not success:
                self.log("点击确认按钮失败", "error")
                # 再次尝试
                confirm_btn = self.retry_find_clickable_element(*WebElements.IMAGE_CONFIRM_BUTTON)
                success = self.retry_click_element(confirm_btn)
                if not success:
                    self.log("再次尝试点击确认按钮失败", "error")
                    return False
            
            time.sleep(3)
            
            self.log(f"已上传 {len(fixed_urls)} 张细节图", "info")
            return True
        except Exception as e:
            self.log(f"上传细节图失败: {str(e)}", "warning")
            # 再次尝试整个过程
            try:
                self.log("再次尝试上传细节图", "info")
                # 点击选择图片按钮
                select_image_btn = self.retry_find_clickable_element(*WebElements.SELECT_IMAGE_BUTTON)
                success = self.retry_click_element(select_image_btn)
                if not success:
                    self.log("再次尝试点击选择图片按钮失败", "error")
                    return False
                
                time.sleep(2)
                
                # 使用传入的URL列表
                fixed_urls = self.fixed_urls
                if not fixed_urls:
                    self.log("未配置细节图URL", "warning")
                    return True  # 没有URL不视为错误
                
                # 点击网络图片选项
                web_image_option = self.retry_find_clickable_element(*WebElements.WEB_IMAGE_OPTION)
                success = self.retry_click_element(web_image_option)
                if not success:
                    self.log("再次尝试点击网络图片选项失败", "error")
                    return False
                
                time.sleep(2)
                
                # 输入URL列表
                url_textarea = self.retry_find_element(*WebElements.IMAGE_URL_TEXTAREA)
                urls_text = "\n".join(fixed_urls)
                success = self.retry_send_keys(url_textarea, urls_text)
                if not success:
                    self.log("再次尝试输入细节图URL失败", "error")
                    return False
                
                time.sleep(1)
                
                # 查找并点击确认按钮
                confirm_btn = self.retry_find_clickable_element(*WebElements.IMAGE_CONFIRM_BUTTON)
                success = self.retry_click_element(confirm_btn)
                if not success:
                    self.log("再次尝试点击确认按钮失败", "error")
                    return False
                
                time.sleep(3)
                
                self.log(f"再次尝试上传 {len(fixed_urls)} 张细节图成功", "info")
                return True
            except Exception as e2:
                self.log(f"再次尝试上传细节图失败: {str(e2)}", "error")
                return False

    def upload_image(self, img_path):
        """上传主图 - 通过点击下拉菜单选项"""
        # 检查文件是否存在
        if not os.path.exists(img_path):
            self.log(f"图片文件不存在: {img_path}", "error")
            return False
            
        # 检查路径中是否包含中文字符
        try:
            img_path.encode('ascii')
        except UnicodeEncodeError:
            self.log(f"检测到路径中包含非ASCII字符: {img_path}", "debug")
        
        try:
            # 选择图片按钮
            upload_btn = self.retry_find_clickable_element(*WebElements.SELECT_IMAGE_BUTTON)
            
            success = self.retry_click_element(upload_btn)
            if not success:
                self.log("点击选择图片按钮失败", "error")
                # 再次尝试
                upload_btn = self.retry_find_clickable_element(*WebElements.SELECT_IMAGE_BUTTON)
                success = self.retry_click_element(upload_btn)
                if not success:
                    self.log("再次尝试点击选择图片按钮失败", "error")
                    return False
            
            time.sleep(2)
            
            # 本地图片选项
            local_upload_option = self.retry_find_clickable_element(*WebElements.LOCAL_IMAGE_OPTION)
            
            success = self.retry_click_element(local_upload_option)
            if not success:
                self.log("点击本地图片选项失败", "error")
                # 再次尝试
                local_upload_option = self.retry_find_clickable_element(*WebElements.LOCAL_IMAGE_OPTION)
                success = self.retry_click_element(local_upload_option)
                if not success:
                    self.log("再次尝试点击本地图片选项失败", "error")
                    return False
            
            time.sleep(2)

            # 操作文件对话框 - 修复路径分隔符问题
            # 将路径转换为Windows标准格式（使用反斜杠）
            windows_path = os.path.normpath(img_path)
            
            self.log(f"准备上传图片，路径: {windows_path}", "debug")

            # 确保文件对话框获得焦点
            time.sleep(2)  # 增加等待时间，确保对话框完全打开
            
            # 使用更可靠的方法处理包含中文的路径
            # 方法1: 使用pyperclip将路径复制到剪贴板，然后使用Ctrl+V粘贴
            try:
                import pyperclip
                pyperclip.copy(windows_path)
                time.sleep(0.5)
                pyautogui.hotkey('ctrl', 'v')
                self.log("使用剪贴板方式输入路径", "debug")
            except Exception as clipboard_error:
                self.log(f"剪贴板方式失败，使用传统方式: {str(clipboard_error)}", "debug")
                # 回退到传统方式
                import locale
                system_encoding = locale.getpreferredencoding()
                
                self.log(f"系统编码: {system_encoding}", "debug")
                
                # 确保路径字符串在传输过程中不会出现编码问题
                if isinstance(windows_path, str):
                    # 直接输入路径字符串
                    pyautogui.write(windows_path)
                else:
                    # 如果路径是字节类型，则先解码
                    path_str = windows_path.decode(system_encoding) if isinstance(windows_path, bytes) else str(windows_path)
                    pyautogui.write(path_str)
                
            time.sleep(1)  # 增加等待时间

            # 尝试多次按回车
            pyautogui.press('enter')
            time.sleep(1)
            pyautogui.press('enter')  # 第二次按回车确保生效
            time.sleep(3)
            
            self.log(f"已上传主图: {os.path.basename(img_path)}", "info")
            return True
            
        except Exception as e:
            self.log(f"上传主图失败: {str(e)}", "warning")
            import traceback
            self.log(f"详细错误信息: {traceback.format_exc()}", "debug")
            # 再次尝试整个过程
            try:
                self.log("再次尝试上传主图", "info")
                # 选择图片按钮
                upload_btn = self.retry_find_clickable_element(*WebElements.SELECT_IMAGE_BUTTON)
                success = self.retry_click_element(upload_btn)
                if not success:
                    self.log("再次尝试点击选择图片按钮失败", "error")
                    return False
                
                time.sleep(2)
                
                # 本地图片选项
                local_upload_option = self.retry_find_clickable_element(*WebElements.LOCAL_IMAGE_OPTION)
                success = self.retry_click_element(local_upload_option)
                if not success:
                    self.log("再次尝试点击本地图片选项失败", "error")
                    return False
                
                time.sleep(2)
                
                # 操作文件对话框
                windows_path = os.path.normpath(img_path)
                self.log(f"再次尝试上传，路径: {windows_path}", "debug")
                time.sleep(2)
                
                # 使用更可靠的方法处理包含中文的路径
                # 方法1: 使用pyperclip将路径复制到剪贴板，然后使用Ctrl+V粘贴
                try:
                    import pyperclip
                    pyperclip.copy(windows_path)
                    time.sleep(0.5)
                    pyautogui.hotkey('ctrl', 'v')
                    self.log("使用剪贴板方式输入路径", "debug")
                except Exception as clipboard_error:
                    self.log(f"剪贴板方式失败，使用传统方式: {str(clipboard_error)}", "debug")
                    # 回退到传统方式
                    import locale
                    system_encoding = locale.getpreferredencoding()
                    
                    self.log(f"系统编码: {system_encoding}", "debug")
                    
                    # 确保路径字符串在传输过程中不会出现编码问题
                    if isinstance(windows_path, str):
                        # 直接输入路径字符串
                        pyautogui.write(windows_path)
                    else:
                        # 如果路径是字节类型，则先解码
                        path_str = windows_path.decode(system_encoding) if isinstance(windows_path, bytes) else str(windows_path)
                        pyautogui.write(path_str)
                    
                time.sleep(1)
                pyautogui.press('enter')
                time.sleep(1)
                pyautogui.press('enter')
                time.sleep(3)
                self.log(f"再次尝试上传主图成功: {os.path.basename(img_path)}", "info")
                return True
            except Exception as e2:
                self.log(f"再次尝试上传主图也失败: {str(e2)}", "error")
                return False
    
    def set_sku(self, sku_code):
        """设置SKU"""
        try:
            # SKU一键生成按钮
            generate_btn = self.retry_find_clickable_element(*WebElements.SKU_GENERATE_BUTTON)
            
            success = self.retry_click_element(generate_btn)
            if not success:
                self.log("点击SKU一键生成按钮失败", "error")
                # 再次尝试
                generate_btn = self.retry_find_clickable_element(*WebElements.SKU_GENERATE_BUTTON)
                success = self.retry_click_element(generate_btn)
                if not success:
                    self.log("再次尝试点击SKU一键生成按钮失败", "error")
                    return False
            
            time.sleep(1)
            
            # SKU前缀输入框
            popup_input = self.retry_find_element(*WebElements.SKU_PREFIX_INPUT)
            
            # 在弹出的输入框中输入SKU值
            success = self.retry_send_keys(popup_input, sku_code)
            if not success:
                self.log("输入SKU前缀失败", "error")
                # 再次尝试
                popup_input = self.retry_find_element(*WebElements.SKU_PREFIX_INPUT)
                success = self.retry_send_keys(popup_input, sku_code)
                if not success:
                    self.log("再次尝试输入SKU前缀失败", "error")
                    return False
            
            print(sku_code)
            time.sleep(1)
            
            # SKU设置按钮
            set_btn = self.retry_find_clickable_element(*WebElements.SKU_SET_BUTTON)
            
            success = self.retry_click_element(set_btn)
            if not success:
                self.log("点击SKU设置按钮失败", "error")
                # 再次尝试
                set_btn = self.retry_find_clickable_element(*WebElements.SKU_SET_BUTTON)
                success = self.retry_click_element(set_btn)
                if not success:
                    self.log("再次尝试点击SKU设置按钮失败", "error")
                    return False
            
            time.sleep(1)
            
            self.log(f"已设置SKU并完成一键生成操作: {sku_code}", "info")
            return True
        except Exception as e:
            self.log(f"设置SKU失败: {str(e)}", "warning")
            # 再次尝试整个过程
            try:
                self.log("再次尝试设置SKU", "info")
                # SKU一键生成按钮
                generate_btn = self.retry_find_clickable_element(*WebElements.SKU_GENERATE_BUTTON)
                success = self.retry_click_element(generate_btn)
                if not success:
                    self.log("再次尝试点击SKU一键生成按钮失败", "error")
                    return False
                
                time.sleep(1)
                
                # SKU前缀输入框
                popup_input = self.retry_find_element(*WebElements.SKU_PREFIX_INPUT)
                
                # 在弹出的输入框中输入SKU值
                success = self.retry_send_keys(popup_input, sku_code)
                if not success:
                    self.log("再次尝试输入SKU前缀失败", "error")
                    return False
                
                time.sleep(1)
                
                # SKU设置按钮
                set_btn = self.retry_find_clickable_element(*WebElements.SKU_SET_BUTTON)
                success = self.retry_click_element(set_btn)
                if not success:
                    self.log("再次尝试点击SKU设置按钮失败", "error")
                    return False
                
                time.sleep(1)
                
                self.log(f"再次尝试设置SKU成功: {sku_code}", "info")
                return True
            except Exception as e2:
                self.log(f"再次尝试设置SKU也失败: {str(e2)}", "error")
                return False
    
    def refresh_material_images(self):
        """刷新素材图"""
        try:
            # 点击刷新按钮
            refresh_btn = self.retry_find_clickable_element(*WebElements.REFRESH_MATERIAL_IMAGES_BUTTON)
            
            success = self.retry_click_element(refresh_btn)
            if not success:
                self.log("点击刷新素材图按钮失败", "error")
                # 再次尝试
                refresh_btn = self.retry_find_clickable_element(*WebElements.REFRESH_MATERIAL_IMAGES_BUTTON)
                success = self.retry_click_element(refresh_btn)
                if not success:
                    self.log("再次尝试点击刷新素材图按钮失败", "error")
                    return False
            
            time.sleep(5)  # 等待刷新完成
            
            self.log("已刷新素材图", "info")
            return True
        except Exception as e:
            self.log(f"刷新素材图失败: {str(e)}", "warning")
            # 再次尝试
            try:
                self.log("再次尝试刷新素材图", "info")
                refresh_btn = self.retry_find_clickable_element(*WebElements.REFRESH_MATERIAL_IMAGES_BUTTON)
                success = self.retry_click_element(refresh_btn)
                if not success:
                    self.log("再次尝试点击刷新素材图按钮失败", "error")
                    return False
                
                time.sleep(5)  # 等待刷新完成
                
                self.log("再次尝试刷新素材图成功", "info")
                return True
            except Exception as e2:
                self.log(f"再次尝试刷新素材图也失败: {str(e2)}", "error")
                return False
    
    def publish_product(self):
        """发布商品"""
        try:
            # 点击发布按钮
            publish_btn = self.retry_find_clickable_element(*WebElements.PUBLISH_BUTTON)
            
            success = self.retry_click_element(publish_btn)
            if not success:
                self.log("点击发布按钮失败", "error")
                # 再次尝试
                publish_btn = self.retry_find_clickable_element(*WebElements.PUBLISH_BUTTON)
                success = self.retry_click_element(publish_btn)
                if not success:
                    self.log("再次尝试点击发布按钮失败", "error")
                    return False
            
            time.sleep(3)
            
            # 点击"立即发布"选项
            publish_immediately_option = self.retry_find_clickable_element(*WebElements.PUBLISH_IMMEDIATELY_OPTION)
            
            success = self.retry_click_element(publish_immediately_option)
            if not success:
                self.log("点击立即发布选项失败", "error")
                # 再次尝试
                publish_immediately_option = self.retry_find_clickable_element(*WebElements.PUBLISH_IMMEDIATELY_OPTION)
                success = self.retry_click_element(publish_immediately_option)
                if not success:
                    self.log("再次尝试点击立即发布选项失败", "error")
                    return False
            
            time.sleep(3)
            
            # 等待并点击"继续刊登"按钮
            continue_btn = self.retry_find_clickable_element(*WebElements.CONTINUE_PUBLISH_BUTTON, timeout=20)
            
            success = self.retry_click_element(continue_btn)
            if not success:
                self.log("点击继续刊登按钮失败", "error")
                # 再次尝试
                continue_btn = self.retry_find_clickable_element(*WebElements.CONTINUE_PUBLISH_BUTTON, timeout=20)
                success = self.retry_click_element(continue_btn)
                if not success:
                    self.log("再次尝试点击继续刊登按钮失败", "error")
                    return False
            
            time.sleep(2)
            
            # 点击"创建新产品(保留已填内容)"选项
            create_new_option = self.retry_find_clickable_element(*WebElements.CREATE_NEW_PRODUCT_OPTION)
            
            success = self.retry_click_element(create_new_option)
            if not success:
                self.log("点击创建新产品(保留已填内容)选项失败", "error")
                # 再次尝试
                create_new_option = self.retry_find_clickable_element(*WebElements.CREATE_NEW_PRODUCT_OPTION)
                success = self.retry_click_element(create_new_option)
                if not success:
                    self.log("再次尝试点击创建新产品(保留已填内容)选项失败", "error")
                    return False
            
            time.sleep(1)
            
            return True
   
        except Exception as e:
            self.log(f"发布商品失败: {str(e)}", "warning")
            # 再次尝试整个过程
            try:
                self.log("再次尝试发布商品", "info")
                # 点击发布按钮
                publish_btn = self.retry_find_clickable_element(*WebElements.PUBLISH_BUTTON)
                success = self.retry_click_element(publish_btn)
                if not success:
                    self.log("再次尝试点击发布按钮失败", "error")
                    return False
                
                time.sleep(3)
                
                # 点击"立即发布"选项
                publish_immediately_option = self.retry_find_clickable_element(*WebElements.PUBLISH_IMMEDIATELY_OPTION)
                success = self.retry_click_element(publish_immediately_option)
                if not success:
                    self.log("再次尝试点击立即发布选项失败", "error")
                    return False
                
                time.sleep(3)
                
                # 等待并点击"继续刊登"按钮
                continue_btn = self.retry_find_clickable_element(*WebElements.CONTINUE_PUBLISH_BUTTON, timeout=20)
                success = self.retry_click_element(continue_btn)
                if not success:
                    self.log("再次尝试点击继续刊登按钮失败", "error")
                    return False
                
                time.sleep(2)
                
                # 点击"创建新产品(保留已填内容)"选项
                create_new_option = self.retry_find_clickable_element(*WebElements.CREATE_NEW_PRODUCT_OPTION)
                success = self.retry_click_element(create_new_option)
                if not success:
                    self.log("再次尝试点击创建新产品(保留已填内容)选项失败", "error")
                    return False
                
                time.sleep(1)
                
                self.log("再次尝试发布商品成功", "info")
                return True
            except Exception as e2:
                self.log(f"再次尝试发布商品也失败: {str(e2)}", "error")
                return False
    
    def clean_image_space(self):
        """清理图片空间"""
        clean_count = self.config_manager.get('clean_count', 200)
        category = self.config_manager.get('category', '所有分类')
        
        self.log(f"清理图片空间: 删除 {clean_count} 张图片", "info")
        try:
            # 保存当前窗口句柄
            original_window = self.driver.current_window_handle
            
            # 在新标签页中打开图片空间页面
            self.driver.execute_script("window.open('https://www.dianxiaomi.com/album/index.htm','_blank');")
            
            # 等待新窗口出现并切换到新窗口
            WebDriverWait(self.driver, 10).until(lambda d: len(d.window_handles) > 1)
            self.driver.switch_to.window(self.driver.window_handles[-1])
            
            # 等待页面加载
            WebDriverWait(self.driver, 20).until(
                EC.presence_of_element_located(WebElements.ALBUM_PAGE_LOADED)
            )

            # 选择指定分类（带重试机制）
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    xpath = WebElements.ALBUM_CATEGORY_OPTION[1].format(category)
                    category_option = self.retry_find_clickable_element(By.XPATH, xpath)
                    success = self.retry_click_element(category_option)
                    if success:
                        self.log(f"成功选择分类: {category}", "info")
                        break
                    else:
                        if attempt < max_retries - 1:
                            self.log(f"点击分类选项失败，第 {attempt + 1} 次重试...", "warning")
                            time.sleep(2)
                        else:
                            self.log("多次尝试点击分类选项均失败", "error")
                            self.driver.close()
                            self.driver.switch_to.window(original_window)
                            return False
                except Exception as e:
                    if attempt < max_retries - 1:
                        self.log(f"选择分类时发生异常: {str(e)}，第 {attempt + 1} 次重试", "warning")
                        time.sleep(2)
                    else:
                        self.log(f"多次尝试选择分类均失败: {str(e)}", "error")
                        self.driver.close()
                        self.driver.switch_to.window(original_window)
                        return False
                    
            time.sleep(2)
            
            # 计算需要执行的循环次数（每页默认20张图片）
            pages_to_clean = min((clean_count + 19) // 20, 10)  # 向上取整，最多10页
            
            # 循环删除多页图片
            deleted_count = 0
            for page in range(pages_to_clean):
                # 检查暂停状态
                while self.is_paused:
                    if not self.is_running:  # 在暂停期间也检查是否停止
                        self.log("用户已停止任务", "info")
                        # 关闭新窗口并返回原窗口
                        self.driver.close()
                        self.driver.switch_to.window(original_window)
                        return True
                    time.sleep(0.5)
                    
                if not self.is_running:  # 检查是否停止
                    self.log("用户已停止任务", "info")
                    # 关闭新窗口并返回原窗口
                    self.driver.close()
                    self.driver.switch_to.window(original_window)
                    return True
                    
                # 全选当前页图片（默认每页20张）
                try:
                    select_all = self.retry_find_clickable_element(*WebElements.ALBUM_SELECT_ALL)
                    success = self.retry_click_element(select_all)
                    if not success:
                        self.log("全选图片失败，尝试再次全选", "warning")
                        # 再次尝试
                        select_all = self.retry_find_clickable_element(*WebElements.ALBUM_SELECT_ALL)
                        success = self.retry_click_element(select_all)
                        if not success:
                            self.log("再次尝试全选图片失败", "error")
                            break
                except Exception as e:
                    self.log(f"全选图片失败: {str(e)}，尝试再次全选", "warning")
                    try:
                        # 再次尝试
                        select_all = self.retry_find_clickable_element(*WebElements.ALBUM_SELECT_ALL)
                        success = self.retry_click_element(select_all)
                        if not success:
                            self.log("再次尝试全选图片失败", "error")
                            break
                    except Exception as e2:
                        self.log(f"再次尝试全选图片也失败: {str(e2)}", "error")
                        break
                
                time.sleep(1)
                
                # 点击删除按钮
                try:
                    delete_btn = self.retry_find_clickable_element(*WebElements.ALBUM_DELETE_BUTTON)
                    success = self.retry_click_element(delete_btn)
                    if not success:
                        self.log("点击删除按钮失败，尝试再次点击", "warning")
                        # 再次尝试
                        delete_btn = self.retry_find_clickable_element(*WebElements.ALBUM_DELETE_BUTTON)
                        success = self.retry_click_element(delete_btn)
                        if not success:
                            self.log("再次尝试点击删除按钮失败", "error")
                            break
                except Exception as e:
                    self.log(f"点击删除按钮失败: {str(e)}，尝试再次点击", "warning")
                    try:
                        # 再次尝试
                        delete_btn = self.retry_find_clickable_element(*WebElements.ALBUM_DELETE_BUTTON)
                        success = self.retry_click_element(delete_btn)
                        if not success:
                            self.log("再次尝试点击删除按钮失败", "error")
                            break
                    except Exception as e2:
                        self.log(f"再次尝试点击删除按钮也失败: {str(e2)}", "error")
                        break
                
                time.sleep(1)
                
                # 确认删除
                try:
                    confirm_btn = self.retry_find_clickable_element(*WebElements.ALBUM_DELETE_CONFIRM)
                    success = self.retry_click_element(confirm_btn)
                    if not success:
                        self.log("确认删除失败，尝试再次确认", "warning")
                        # 再次尝试
                        confirm_btn = self.retry_find_clickable_element(*WebElements.ALBUM_DELETE_CONFIRM)
                        success = self.retry_click_element(confirm_btn)
                        if not success:
                            self.log("再次尝试确认删除失败", "error")
                            break
                except Exception as e:
                    self.log(f"确认删除失败: {str(e)}，尝试再次确认", "warning")
                    try:
                        # 再次尝试
                        confirm_btn = self.retry_find_clickable_element(*WebElements.ALBUM_DELETE_CONFIRM)
                        success = self.retry_click_element(confirm_btn)
                        if not success:
                            self.log("再次尝试确认删除失败", "error")
                            break
                    except Exception as e2:
                        self.log(f"再次尝试确认删除也失败: {str(e2)}", "error")
                        break
                
                time.sleep(3)
                
                # 更新已删除图片数量
                deleted_on_this_page = min(20, clean_count - deleted_count)
                deleted_count += deleted_on_this_page
                self.log(f"已删除 {deleted_count} 张图片", "info")
                
                # 如果已达到清理数量目标，则退出循环
                if deleted_count >= clean_count:
                    break
                
                # 尝试点击下一页
                try:
                    next_page_btn = self.retry_find_clickable_element(*WebElements.ALBUM_NEXT_PAGE)
                    success = self.retry_click_element(next_page_btn)
                    if not success:
                        self.log("点击下一页失败，尝试再次点击", "warning")
                        # 再次尝试
                        next_page_btn = self.retry_find_clickable_element(*WebElements.ALBUM_NEXT_PAGE)
                        success = self.retry_click_element(next_page_btn)
                        if not success:
                            self.log("再次尝试点击下一页失败", "error")
                            break
                    time.sleep(3)
                except (TimeoutException, NoSuchElementException):
                    self.log("没有更多页面可删除", "info")
                    break
                except Exception as e:
                    self.log(f"点击下一页失败: {str(e)}，尝试再次点击", "warning")
                    try:
                        # 再次尝试
                        next_page_btn = self.retry_find_clickable_element(*WebElements.ALBUM_NEXT_PAGE)
                        success = self.retry_click_element(next_page_btn)
                        if not success:
                            self.log("再次尝试点击下一页失败", "error")
                            break
                        time.sleep(3)
                    except Exception as e2:
                        self.log(f"再次尝试点击下一页也失败: {str(e2)}", "error")
                        break
            
            self.log(f"图片空间清理完成，共删除 {deleted_count} 张图片", "info")
            
            # 关闭新窗口并返回原窗口
            self.driver.close()
            self.driver.switch_to.window(original_window)
            
            self.log("已返回产品编辑页面，保留已填写信息", "info")
            return True
        except Exception as e:
            self.log(f"清理图片空间失败: {str(e)}", "error")
            # 确保即使出错也能返回原窗口
            try:
                if len(self.driver.window_handles) > 1:
                    self.driver.close()
                    self.driver.switch_to.window(self.driver.window_handles[0])
            except:
                pass
            return False
    
    def log(self, message, level="info"):
        """记录日志
        
        Args:
            message: 日志消息
            level: 日志级别 ("info", "warning", "error", "debug")
        """
        self.log_signal.emit(message, level)
    
    def pause(self):
        """暂停任务"""
        self.is_paused = True
        self.log("任务已暂停", "info")
    
    def resume(self):
        """继续任务"""
        self.is_paused = False
        self.log("任务已继续", "info")
    
    def stop(self):
        """停止工作线程"""
        self.is_running = False
        self.log_signal.emit("正在停止任务...", "info")
        
    def finish_task(self):
        """完成任务"""
        # 计算耗时
        elapsed_time = datetime.now() - self.start_time
        self.log_signal.emit(f"任务完成，共发布 {self.published_count} 个商品，耗时 {elapsed_time}", "info")
        self.status_signal.emit("任务已完成")