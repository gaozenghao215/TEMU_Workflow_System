import os
import sys
import csv
import time
import queue
import threading
import pickle
from datetime import datetime

import tkinter as tk
from tkinter import ttk, filedialog, messagebox

# Selenium 相关（可选加载，如果本机未装 Selenium 也能先打开界面）
try:
    from selenium import webdriver
    from selenium.webdriver.chrome.service import Service as ChromeService
    from selenium.webdriver.chrome.options import Options as ChromeOptions
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.common.exceptions import TimeoutException
    SELENIUM_AVAILABLE = True
except Exception:
    SELENIUM_AVAILABLE = False


def now_str() -> str:
    """
    获取当前时间的字符串表示
    
    Returns:
        str: 格式化的时间字符串，格式为"[小时时分钟分秒秒]"
    """
    return datetime.now().strftime("[%H时%M分%S秒]")


class SafeLogger:
    """
    线程安全的日志记录器，将日志输出到Tkinter Text控件
    
    该类使用队列机制确保在多线程环境中安全地更新GUI界面
    """

    def __init__(self, text_widget: tk.Text):
        """
        初始化日志记录器
        
        Args:
            text_widget (tk.Text): 用于显示日志的Tkinter Text控件
        """
        self.text_widget = text_widget
        self.log_queue: queue.Queue[str] = queue.Queue()
        self._poll()

    def _poll(self):
        """
        轮询日志队列并更新GUI界面
        
        该方法会定期检查日志队列，如果有新日志则添加到Text控件中
        """
        try:
            while True:
                line = self.log_queue.get_nowait()
                self.text_widget.insert(tk.END, f"{line}\n")
                self.text_widget.see(tk.END)
        except queue.Empty:
            pass
        self.text_widget.after(80, self._poll)

    def write(self, msg: str):
        """
        将消息写入日志队列
        
        Args:
            msg (str): 要记录的日志消息
        """
        self.log_queue.put(f"{now_str()} {msg}")


class PricingWorker:
    """
    核价后台工作线程类
    
    负责执行TEMU平台的批量核价自动化操作，包括页面操作、商品处理等
    """

    def __init__(self, app: "PricingApp"):
        """
        初始化核价工作线程
        
        Args:
            app (PricingApp): 主应用程序实例
        """
        self.app = app
        self.thread: threading.Thread | None = None
        self.stop_event = threading.Event()
        self.pause_event = threading.Event()
        self.pause_event.clear()  # clear 表示不处于暂停状态

    def start(self):
        """
        启动核价工作线程
        
        如果线程已经在运行则直接返回，否则创建并启动新线程
        """
        if self.thread and self.thread.is_alive():
            return
        self.stop_event.clear()
        self.pause_event.clear()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def pause(self):
        """
        暂停核价工作线程
        """
        self.pause_event.set()

    def resume(self):
        """
        恢复核价工作线程
        """
        self.pause_event.clear()

    def stop(self):
        """
        停止核价工作线程
        """
        self.stop_event.set()

    # ==================== GUI部分 ====================
    def _setup_gui(self):
        """
        GUI初始化和设置占位方法
        
        注意：GUI相关功能在PricingApp类中实现
        """
        pass

    # ==================== 浏览器操作部分 ====================
    def _setup_browser(self, driver, target_price: float):
        """
        浏览器设置和页面检查
        
        Args:
            driver: Selenium WebDriver实例
            target_price (float): 目标价格
            
        Returns:
            dict: 包含状态信息的字典
        """
        logger = self.app.logger
        logger.write("开始浏览器设置...")
        
        # 检查是否在正确的页面
        logger.write("检查当前页面...")
        if driver.current_url != "https://agentseller.temu.com/newon/product-select":
            logger.write("请确保在正确的页面: https://agentseller.temu.com/newon/product-select")
            return {"status": "wrong_page", "processed": 0, "approved": 0}

        # 检查是否已登录（通过检查页面是否存在特定元素）
        logger.write("检查登录状态...")
        try:
            # 尝试查找用户信息相关的元素来判断是否已登录
            login_indicator = driver.find_element(
                By.XPATH, 
                '//div[contains(@class, "header") and contains(@class, "user")] | //span[contains(text(), "登录")]'
            )
            # 如果找到包含"登录"文本的元素，说明未登录
            if "登录" in login_indicator.text:
                logger.write("请先登录TEMU商家后台")
                return {"status": "not_logged_in", "processed": 0, "approved": 0}
        except:
            # 如果找不到特定元素，假设已登录
            logger.write("检测完成，用户已登录")
            pass

        return {"status": "success"}

    def _setup_filters(self, driver, wait):
        """
        设置商品筛选条件
        
        Args:
            driver: Selenium WebDriver实例
            wait: WebDriverWait实例
        """
        logger = self.app.logger
        
        # 点击价格申报中标签
        try:
            price_status_checkbox = wait.until(
                EC.element_to_be_clickable((
                    By.XPATH, 
                    '//label[contains(@class, "CBX_checkbox") and .//div[contains(text(), "价格申报中")] and contains(@data-checked, "true")]'
                ))
            )
            driver.execute_script("arguments[0].click();", price_status_checkbox)
            logger.write("点击价格申报中标签")
            time.sleep(1)
        except TimeoutException:
            logger.write("价格申报中标签已选中或未找到")
        
        # 确保待买家确认选项被选中
        try:
            buyer_confirm_checkbox = wait.until(
                EC.element_to_be_clickable((
                    By.XPATH, 
                    '//label[contains(@class, "CBX_checkbox") and .//div[contains(text(), "待卖家确认")] and not(contains(@data-checked, "true"))]'
                ))
            )
            driver.execute_script("arguments[0].click();", buyer_confirm_checkbox)
            logger.write("选中待卖家确认选项")
            time.sleep(1)
        except TimeoutException:
            logger.write("待卖家确认选项已选中或未找到")
            
        # 取消已生效选项的选择（如果已选中）
        try:
            effective_checkbox = wait.until(
                EC.element_to_be_clickable((
                    By.XPATH, 
                    '//label[contains(@class, "CBX_checkbox") and .//div[contains(text(), "已生效")] and contains(@data-checked, "true")]'
                ))
            )
            driver.execute_script("arguments[0].click();", effective_checkbox)
            logger.write("取消已生效选项的选择")
            time.sleep(1)
        except TimeoutException:
            logger.write("已生效选项未选中或未找到")
            
        # 取消已作废选项的选择（如果已选中）
        try:
            obsolete_checkbox = wait.until(
                EC.element_to_be_clickable((
                    By.XPATH, 
                    '//label[contains(@class, "CBX_checkbox") and .//div[contains(text(), "已作废")] and contains(@data-checked, "true")]'
                ))
            )
            driver.execute_script("arguments[0].click();", obsolete_checkbox)
            logger.write("取消已作废选项的选择")
            time.sleep(1)
        except TimeoutException:
            logger.write("已作废选项未选中或未找到")

    # ==================== 核价循环部分 ====================
    def _perform_pricing(self, driver, target_price: float, check_submit: bool) -> dict:
        """
        执行TEMU批量核价自动化操作
        
        主要流程：
        1. 检查是否在正确的页面
        2. 检查是否已登录
        3. 设置筛选条件
        4. 获取商品列表
        5. 遍历每个商品，查找"查看并确认申报价格"链接
        6. 点击链接，获取参考申报价格
        7. 若价格 >= 目标价格则提交，否则选择放弃调整并提交
        8. 处理完当前页所有商品后，自动翻页继续处理
        
        Args:
            driver: Selenium WebDriver实例
            target_price (float): 目标价格
            check_submit (bool): 是否自动提交
            
        Returns:
            dict: 包含处理结果的字典
        """
        logger = self.app.logger
        wait = WebDriverWait(driver, 20)
        
        logger.write("开始执行核价流程...")
        logger.write(f"目标价格设置为: {target_price}元")
        logger.write(f"自动提交设置为: {'开启' if check_submit else '关闭'}")
        
        # 浏览器设置和页面检查
        setup_result = self._setup_browser(driver, target_price)
        if setup_result["status"] != "success":
            return setup_result
            
        # 设置筛选条件
        self._setup_filters(driver, wait)
        
        # 初始化处理计数器和状态跟踪变量
        processed = 0           # 已处理商品总数
        approved = 0            # 已提交商品数
        processed_skcs = set()  # 记录已处理的SKC，避免重复处理
        page_number = 1         # 当前页码
        
        logger.write("开始逐页处理商品...")
        
        # 主处理循环 - 外层循环控制页面处理
        while True:
            logger.write(f"处理第{page_number}页商品...")
            
            # 检查暂停和停止事件
            if self.stop_event.is_set():
                logger.write("收到停止指令，中断处理。")
                break
                
            while self.pause_event.is_set() and not self.stop_event.is_set():
                time.sleep(0.2)
            
            # 获取当前页面商品列表
            try:
                # 等待表格容器出现并稳定
                tbody_xpath = '//tbody[@data-testid="beast-core-table-middle-tbody"]'
                tbody_element = wait.until(EC.presence_of_element_located((By.XPATH, tbody_xpath)))
                
                # 添加额外等待时间确保数据加载完成
                time.sleep(1)
                
                # 获取所有tr元素
                all_rows = tbody_element.find_elements(
                    By.XPATH, 
                    './tr[@data-testid="beast-core-table-body-tr"]'
                )
                
                # 每5个tr为一组，只取每组的第一个tr作为商品代表
                products = []
                for i in range(0, len(all_rows), 5):
                    if i < len(all_rows):
                        products.append(all_rows[i])
                
                logger.write(f"第{page_number}页找到{len(products)}个商品组（每5个tr为一组）")
                
                # 如果没有找到商品，可能是页面未完全加载，尝试刷新
                if len(products) == 0:
                    logger.write("未找到商品组，尝试刷新页面...")
                    driver.refresh()
                    time.sleep(3)
                    # 重新设置筛选条件
                    self._setup_filters(driver, wait)
                    continue
                    
            except TimeoutException:
                logger.write("未找到商品列表容器，尝试刷新页面...")
                try:
                    driver.refresh()
                    time.sleep(3)
                    # 重新设置筛选条件
                    self._setup_filters(driver, wait)
                    continue
                except Exception as refresh_error:
                    logger.write(f"刷新页面也失败: {refresh_error}")
                    break
            except Exception as e:
                logger.write(f"获取商品列表时发生异常: {e}")
                try:
                    # 尝试通过JS滚动来触发数据加载
                    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                    time.sleep(2)
                    driver.execute_script("window.scrollTo(0, 0);")
                    time.sleep(1)
                    continue
                except:
                    break

            if len(products) == 0:
                logger.write("未找到商品列表，请检查页面结构")
                break
                
            # 查找当前页面上所有未处理的商品 - 内层循环遍历当前页面上的所有商品
            product_found = False
            for index, product_row in enumerate(products):
                try:
                    # 检查暂停和停止事件
                    if self.stop_event.is_set():
                        logger.write("收到停止指令，中断处理。")
                        break
                        
                    while self.pause_event.is_set() and not self.stop_event.is_set():
                        time.sleep(0.2)
                        
                    # 查找"查看并确认申报价格"链接，使用更准确的XPath定位
                    logger.write(f"检查第{index + 1}个商品...")
                    # 只使用一个最有效的XPath表达式来定位链接
                    price_link = None
                    try:
                        # 首先尝试新的定位方式：第一个tr的最后一个td中的链接
                        price_link = product_row.find_element(
                            By.XPATH,
                            './/td[last()]//a[@data-testid="beast-core-button-link"]/span[contains(text(), "查看并确认申报价格")]'
                        )
                        logger.write("使用新XPath找到价格链接(第一个tr的最后一个td)")
                    except:
                        # 如果新方式失败，尝试原有方式
                        try:
                            price_link = product_row.find_element(
                                By.XPATH, 
                                './/a[@data-testid="beast-core-button-link"]/span[contains(text(), "查看并确认申报价格")]'
                            )
                            logger.write("使用原有XPath找到价格链接")
                        except:
                            pass
                    
                    if not price_link:
                        logger.write(f"第{index + 1}个商品未找到'查看并确认申报价格'链接，跳过该商品...")
                        continue
                    
                    # 获取SKC以检查是否已处理
                    skc = '未知SKC'
                    try:
                        skc_element = product_row.find_element(
                            By.XPATH, 
                            './/div[@data-testid="beast-core-box" and contains(text(), "SKC：")]'
                        )
                        skc_text = skc_element.text if skc_element else '未知SKC'
                        skc = skc_text.replace('SKC：', '').strip() if skc_text else '未知SKC'
                        if not skc or skc == '未知SKC':
                            skc_element = product_row.find_element(
                                By.XPATH, 
                                './/div[contains(text(), "SKC：")]'
                            )
                            skc_text = skc_element.text if skc_element else '未知SKC'
                            skc = skc_text.replace('SKC：', '').strip() if skc_text else '未知SKC'
                    except:
                        pass
                    
                    # 如果商品已处理过，则跳过
                    # 这里检查当前轮次中是否已经处理过该商品，避免重复处理
                    if skc in processed_skcs:
                        logger.write(f"商品{skc}已在之前轮次中处理过，跳过")
                        continue
                    
                    # 标记找到未处理商品
                    product_found = True
                    processed += 1
                    logger.write(f"找到第{processed}个需要核价的商品，SKC: {skc}")
                    processed_skcs.add(skc)
                    
                    # 点击"查看并确认申报价格"
                    logger.write(f"点击商品{skc}的'查看并确认申报价格'链接...")
                    price_link.click()
                    logger.write(f"已点击商品{skc}的'查看并确认申报价格'链接...")
                    
                    # 等待界面滑入完成（TEMU的核价界面是从右侧滑入的）
                    logger.write(f"等待核价界面滑入完成...")
                    time.sleep(2)  # 等待2秒确保界面滑入完成
                    
                    # 查找核价界面容器（右侧滑入的抽屉式界面）
                    try:
                        dialog = wait.until(
                            EC.presence_of_element_located((By.XPATH, '//div[@data-testid="beast-core-drawer"]'))
                        )
                        logger.write(f"核价界面已就绪")
                    except TimeoutException:
                        logger.write(f"未找到核价界面，尝试使用默认页面元素")
                        dialog = driver  # 使用整个页面作为查找范围
                    
                    # 获取SKC属性（在核价界面出现后获取）
                    try:
                        # 使用更准确的XPath表达式定位SKC信息
                        skc_element = dialog.find_element(
                            By.XPATH, 
                            './/div[@data-testid="beast-core-box" and contains(text(), "SKC：")]'
                        )
                        skc_text = skc_element.text if skc_element else '未知SKC'
                        skc = skc_text.replace('SKC：', '').strip() if skc_text else '未知SKC'
                        if not skc or skc == '未知SKC':
                            # 尝试另一种方式获取SKC
                            skc_element = dialog.find_element(
                                By.XPATH, 
                                './/div[contains(text(), "SKC：")]'
                            )
                            skc_text = skc_element.text if skc_element else '未知SKC'
                            skc = skc_text.replace('SKC：', '').strip() if skc_text else '未知SKC'
                    except:
                        skc = '未知SKC'
                    logger.write(f"商品SKC: {skc}")
                    
                    # 获取参考申报价格
                    try:
                        # 通过表头文本定位"参考申报价格(CNY)"列，然后获取对应的td中的价格
                        # 先定位包含"参考申报价格(CNY)"文本的表头
                        reference_header = dialog.find_element(
                            By.XPATH, 
                            './/th[.//span[contains(text(), "参考申报价格(CNY)")]]'
                        )
                        # 获取该表头在同级元素中的位置（索引从1开始）
                        header_index = len(reference_header.find_elements(By.XPATH, "./preceding-sibling::th")) + 1
                        # 在tbody中定位相同位置的td元素
                        price_element = wait.until(
                            EC.presence_of_element_located((
                                By.XPATH, 
                                f'.//tbody[@data-testid="beast-core-table-middle-tbody"]//tr[@data-testid="beast-core-table-body-tr"][1]/td[{header_index}]/span/span/span[2]'
                            ))
                        )
                        price_text = price_element.text.strip()
                        price = float(price_text.replace('¥', '').replace('￥', '').replace(',', '').replace('元', ''))
                        
                        logger.write(f"商品{skc}的参考申报价格: {price}元")
                        logger.write(f"商品{skc}的理想价格: {target_price}元")
                        
                        # 价格比较和处理
                        if price >= target_price:
                            # 价格符合条件（参考价 >= 理想价）
                            logger.write(f"商品{skc}价格符合条件 (参考价 >= 理想价)")
                            # 点击"全部提交"按钮
                            if check_submit:
                                logger.write(f"提交商品{skc}的核价...")
                                # 使用更准确的XPath定位提交按钮
                                try:
                                    submit_button = dialog.find_element(
                                        By.XPATH, 
                                        './/button[@data-testid="beast-core-button"]//span[contains(text(), "全部提交")]'
                                    )
                                    if submit_button:
                                        submit_button.click()
                                        logger.write(f"商品{skc}已点击全部提交")
                                        
                                        # 等待确认界面出现并点击确认按钮
                                        try:
                                            confirm_button = wait.until(
                                                EC.element_to_be_clickable((
                                                    By.XPATH, 
                                                    './/button[@data-testid="beast-core-button"]//span[text()="确认"]'
                                                ))
                                            )
                                            confirm_button.click()
                                            logger.write(f"商品{skc}已点击确认按钮")
                                        except TimeoutException:
                                            logger.write(f"商品{skc}未找到确认按钮或超时")
                                except Exception as e:
                                    logger.write(f"提交按钮未找到，等待用户操作: {e}")
                                    # 等待用户操作
                                    while not self.stop_event.is_set():
                                        time.sleep(1)
                                approved += 1
                                logger.write(f"商品{skc}价格符合条件，已提交")
                            else:
                                approved += 1
                                logger.write(f"商品{skc}价格符合条件，仅统计")
                        else:
                            # 价格不符合条件（参考价 < 理想价）
                            logger.write(f"商品{skc}价格不符合条件")
                            # 价格小于理想价格时，选择"放弃调整报价"并提交
                            try:
                                # 定位改价意愿下拉框并点击
                                # 根据HTML结构调整定位方式，查找包含特定FormItem的下拉框
                                price_willingness_dropdown = dialog.find_element(
                                    By.XPATH, 
                                    './/div[@data-testid="beast-core-form-item" and .//input[@placeholder="请选择"]]//div[@data-testid="beast-core-select"]'
                                )
                                price_willingness_dropdown.click()
                                logger.write(f"已点击商品{skc}的改价意愿下拉框")
                                
                                # 等待下拉选项出现
                                time.sleep(1)
                                
                                # 选择"放弃调整报价"选项
                                abandon_option = wait.until(
                                    EC.element_to_be_clickable((
                                        By.XPATH, 
                                        '//li[@role="option" and contains(text(), "放弃调整报价")]'
                                    ))
                                )
                                abandon_option.click()
                                logger.write(f"商品{skc}已选择'放弃调整报价'")
                                
                                # 点击"全部提交"按钮
                                if check_submit:
                                    logger.write(f"提交商品{skc}的核价...")
                                    try:
                                        submit_button = dialog.find_element(
                                            By.XPATH, 
                                            './/button[@data-testid="beast-core-button"]//span[contains(text(), "全部提交")]'
                                        )
                                        if submit_button:
                                            submit_button.click()
                                            logger.write(f"商品{skc}已点击全部提交")
                                            
                                            # 等待确认界面出现并点击确认按钮
                                            try:
                                                confirm_button = wait.until(
                                                    EC.element_to_be_clickable((
                                                        By.XPATH, 
                                                        './/button[@data-testid="beast-core-button"]//span[text()="确认"]'
                                                    ))
                                                )
                                                confirm_button.click()
                                                logger.write(f"商品{skc}已点击确认按钮")
                                            except TimeoutException:
                                                logger.write(f"商品{skc}未找到确认按钮或超时")
                                    except Exception as e:
                                        logger.write(f"提交按钮未找到，等待用户操作: {e}")
                                        # 等待用户操作
                                        while not self.stop_event.is_set():
                                            time.sleep(1)
                                    approved += 1
                                    logger.write(f"商品{skc}价格不符合条件，已选择放弃调整并提交")
                                else:
                                    approved += 1
                                    logger.write(f"商品{skc}价格不符合条件，已选择放弃调整，仅统计")
                            except Exception as e:
                                logger.write(f"处理价格不符合条件的商品{skc}时出错: {e}")
                                # 回退到原来的取消操作
                                try:
                                    cancel_button = dialog.find_element(
                                        By.XPATH, 
                                        './/*[contains(@class, "BTN_gray")]'
                                    )
                                    if cancel_button:
                                        logger.write(f"取消商品{skc}的核价...")
                                        cancel_button.click()
                                        logger.write(f"商品{skc}价格不符合条件，已取消")
                                except Exception as cancel_error:
                                    logger.write(f"取消按钮未找到，等待用户操作: {cancel_error}")
                                    # 等待用户操作
                                    while not self.stop_event.is_set():
                                        time.sleep(1)
                    except TimeoutException:
                        logger.write(f"未能获取商品{skc}的参考申报价格，等待用户操作...")
                        # 等待用户操作
                        while not self.stop_event.is_set():
                            time.sleep(1)
                        # 关闭界面（如果有取消按钮）
                        try:
                            cancel_button = dialog.find_element(
                                By.XPATH, 
                                './/*[contains(@class, "BTN_gray")]'
                            )
                            if cancel_button:
                                cancel_button.click()
                        except:
                            pass
                    
                    # 等待界面关闭
                    logger.write("等待界面关闭...")
                    time.sleep(1)
                    
                    # 等待核价界面完全关闭
                    try:
                        WebDriverWait(driver, 10).until_not(
                            EC.presence_of_element_located((By.XPATH, '//div[@data-testid="beast-core-drawer"]'))
                        )
                        logger.write("核价界面已关闭")
                    except TimeoutException:
                        logger.write("等待核价界面关闭超时，继续处理下一个商品")
                    
                    # 等待一段时间确保DOM更新完成
                    time.sleep(2)
                    
                    # 处理完一个商品后继续处理下一个，而不是跳出循环

                except Exception as e:
                    logger.write(f"处理第{index + 1}个商品时出错: {e}")
                    continue
            
            # 如果没有找到未处理的商品，则结束循环
            # 这通常意味着当前页面上所有商品都已处理完毕
            if not product_found:
                logger.write("未找到更多需要处理的商品")
                break
                
            # 每处理一个商品后重新点击"待买家确认"复选框以刷新列表
            # 这样可以确保获取到最新的商品列表，避免处理已处理过的商品
            logger.write("已处理1个商品，重新点击'待买家确认'复选框以刷新列表...")
            retry_count = 0
            max_retries = 3
            refresh_success = False
            while retry_count < max_retries:
                try:
                    # 先尝试直接刷新页面
                    if retry_count > 0:
                        logger.write(f"重新设置筛选条件失败，第{retry_count}次重试...")
                        driver.refresh()
                        time.sleep(3)
                    
                    # 等待页面加载完成
                    wait.until(EC.presence_of_element_located((By.XPATH, '//tbody[@data-testid="beast-core-table-middle-tbody"]')))
                    
                    # 先取消选中"待买家确认"
                    # 使用更准确的XPath表达式定位已选中的"待买家确认"复选框
                    buyer_confirm_checkbox = wait.until(
                        EC.element_to_be_clickable((
                            By.XPATH, 
                            '//label[@data-testid="beast-core-checkbox" and .//div[contains(text(), "待卖家确认")] and @data-checked="true"]'
                        ))
                    )
                    driver.execute_script("arguments[0].click();", buyer_confirm_checkbox)
                    logger.write("取消选中'待卖家确认'选项")
                    time.sleep(1)
                    
                    # 再重新选中"待买家确认"
                    # 使用更准确的XPath表达式定位未选中的"待卖家确认"复选框
                    buyer_confirm_checkbox = wait.until(
                        EC.element_to_be_clickable((
                            By.XPATH, 
                            '//label[@data-testid="beast-core-checkbox" and .//div[contains(text(), "待卖家确认")] and @data-checked="false"]'
                        ))
                    )
                    driver.execute_script("arguments[0].click();", buyer_confirm_checkbox)
                    logger.write("重新选中'待卖家确认'选项")
                    time.sleep(2)  # 等待列表刷新
                    
                    refresh_success = True
                    processed_skcs.clear()  # 清空已处理记录
                    break  # 成功则跳出重试循环
                except TimeoutException as e:
                    retry_count += 1
                    logger.write(f"重新设置筛选条件失败: {e}")
                    if retry_count >= max_retries:
                        logger.write("已达到最大重试次数，尝试继续处理...")
                        break
                except Exception as e:
                    retry_count += 1
                    logger.write(f"重新设置筛选条件时出现异常: {e}")
                    if retry_count >= max_retries:
                        logger.write("已达到最大重试次数，尝试继续处理...")
                        break
                        
            # 如果刷新失败，继续下一轮循环
            if not refresh_success:
                logger.write("筛选条件刷新失败，继续处理下一个商品...")
                
            # 继续下一轮循环处理
            continue
                        
        logger.write(f"核价任务完成: 共处理 {processed} 个商品, 提交 {approved} 个商品")
        return {"status": "success", "processed": processed, "approved": approved}

    def _run(self):
        """
        后台线程实际运行的方法
        
        这是工作线程的入口点，负责协调整个核价流程
        """
        # 获取应用配置
        url = self.app.url_var.get()
        target_price = self.app.price_var.get()
        check_submit = self.app.submit_var.get()
        
        # 使用已经启动的浏览器实例
        driver = self.app.driver
        if not driver:
            self.app.logger.write("浏览器未启动，请先启动浏览器")
            self.app.on_worker_finished()
            return
        
        try:
            # 检查是否在正确的页面
            if driver.current_url != url:
                self.app.logger.write(f"导航到: {url}")
                driver.get(url)
                driver.maximize_window()
            
            # 执行核价操作
            result = self._perform_pricing(driver, target_price, check_submit)
            
            # 输出结果
            self.app.logger.write(
                f"核价完成: 处理{result['processed']}个商品, 提交{result['approved']}个商品"
            )
            
        except Exception as e:
            self.app.logger.write(f"执行出错: {str(e)}")
                
        self.app.on_worker_finished()


class PricingApp:
    """
    核价工具主应用类
    
    负责创建和管理GUI界面，处理用户交互，启动浏览器等
    """

    def __init__(self, root: tk.Tk):
        """
        初始化主应用
        
        Args:
            root (tk.Tk): Tkinter根窗口
        """
        self.root = root
        self.root.title("TEMU批量核价工具")
        self.root.geometry("800x600")
        
        # 初始化变量
        self.url_var = tk.StringVar(value="https://agentseller.temu.com/newon/product-select")
        self.price_var = tk.DoubleVar(value=69.0)  # 默认目标价格
        self.submit_var = tk.BooleanVar(value=True)
        
        # 浏览器驱动实例
        self.driver = None
        
        # 创建界面
        self.create_widgets()
        
        # 初始化日志
        self.logger = SafeLogger(self.log_text)
        self.worker = PricingWorker(self)
        self.worker_running = False
        
    def create_widgets(self):
        """
        创建GUI界面组件
        """
        # URL输入区域
        url_frame = ttk.Frame(self.root)
        url_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Label(url_frame, text="TEMU网址:").pack(side=tk.LEFT)
        ttk.Entry(url_frame, textvariable=self.url_var, width=50).pack(side=tk.LEFT, padx=(5, 0))
        
        # 核价设置区域
        pricing_frame = ttk.LabelFrame(self.root, text="核价设置")
        pricing_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # 理想价格设置
        ttk.Label(pricing_frame, text="理想价格:").grid(row=0, column=0, padx=5, pady=5, sticky=tk.W)
        
        price_entry = ttk.Entry(pricing_frame, textvariable=self.price_var, width=10)
        price_entry.grid(row=0, column=1, padx=5, pady=5, sticky=tk.W)
        
        ttk.Label(pricing_frame, text="元").grid(row=0, column=2, padx=5, pady=5, sticky=tk.W)
        
        # 检查后提交选项
        submit_check = ttk.Checkbutton(pricing_frame, text="检查后提交", variable=self.submit_var)
        submit_check.grid(row=0, column=3, padx=5, pady=5, sticky=tk.W)
        
        # 控制按钮区域
        button_frame = ttk.Frame(self.root)
        button_frame.pack(fill=tk.X, padx=10, pady=5)
        
        self.start_browser_button = ttk.Button(button_frame, text="启动浏览器", command=self.start_browser)
        self.start_browser_button.pack(side=tk.LEFT)
        
        self.start_pricing_button = ttk.Button(
            button_frame, 
            text="开始核价", 
            command=self.start_pricing, 
            state=tk.DISABLED
        )
        self.start_pricing_button.pack(side=tk.LEFT, padx=(5, 0))
        
        self.pause_button = ttk.Button(
            button_frame, 
            text="暂停", 
            command=self.pause_pricing, 
            state=tk.DISABLED
        )
        self.pause_button.pack(side=tk.LEFT, padx=(5, 0))
        
        self.resume_button = ttk.Button(
            button_frame, 
            text="恢复", 
            command=self.resume_pricing, 
            state=tk.DISABLED
        )
        self.resume_button.pack(side=tk.LEFT, padx=(5, 0))
        
        self.stop_button = ttk.Button(
            button_frame, 
            text="停止", 
            command=self.stop_pricing, 
            state=tk.DISABLED
        )
        self.stop_button.pack(side=tk.LEFT, padx=(5, 0))
        
        # 日志区域
        log_frame = ttk.LabelFrame(self.root, text="运行日志")
        log_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        self.log_text = tk.Text(log_frame, wrap=tk.WORD)
        log_scrollbar = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=log_scrollbar.set)
        
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        log_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
    def start_browser(self):
        """
        启动浏览器并导航到指定网址
        """
        self.logger.write("开始启动浏览器...")
        
        if self.driver:
            self.logger.write("浏览器已经启动")
            return
            
        url = self.url_var.get()
        self.logger.write(f"准备导航到网址: {url}")
        
        try:
            chrome_options = ChromeOptions()
            chrome_options.add_argument('--disable-blink-features=AutomationControlled')
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            # 设置用户数据目录以保存cookies
            user_data_dir = os.path.join(os.getcwd(), "chrome_user_data")
            chrome_options.add_argument(f"--user-data-dir={user_data_dir}")
            self.logger.write(f"用户数据目录: {user_data_dir}")
            
            # 检查chromedriver路径
            driver_path = "chromedriver-win64/chromedriver.exe"
            self.logger.write("检查ChromeDriver路径...")
            
            if os.path.exists(driver_path):
                self.logger.write(f"找到ChromeDriver: {driver_path}")
                service = ChromeService(executable_path=driver_path)
                self.driver = webdriver.Chrome(service=service, options=chrome_options)
            else:
                # 尝试在PATH中查找
                self.logger.write("在系统PATH中查找ChromeDriver...")
                self.driver = webdriver.Chrome(options=chrome_options)
            
            self.logger.write("Chrome浏览器启动成功")
            
            # 访问指定URL
            self.logger.write(f"正在导航到: {url}")
            self.driver.get(url)
            self.driver.maximize_window()
            self.logger.write(f"浏览器已启动并导航到: {url}")
            
            # 等待页面加载完成
            self.logger.write("等待页面加载完成...")
            wait = WebDriverWait(self.driver, 20)
            try:
                wait.until(EC.presence_of_element_located((By.XPATH, '//div[contains(@class, "header")]')))
                self.logger.write("页面加载完成")
            except TimeoutException:
                self.logger.write("警告: 页面加载超时，但继续执行")
            
            # 自动点击价格申报中标签
            self.logger.write("自动点击'价格申报中'标签...")
            try:
                # 使用更准确的XPath定位"价格申报中"标签
                tab_xpath = '//div[contains(@class, "tab-badge-module__tab-badge-label") and contains(text(), "价格申报中")]'
                tab_element = wait.until(EC.element_to_be_clickable((By.XPATH, tab_xpath)))
                # 使用JavaScript点击避免元素被遮挡的问题
                self.driver.execute_script("arguments[0].click();", tab_element)
                self.logger.write("'价格申报中'标签点击完成")
            except TimeoutException:
                self.logger.write("警告: 未找到'价格申报中'标签")
            self.logger.write("请在浏览器中登录TEMU账户（如需要），登录后可以关闭浏览器以保存cookies")
            self.start_pricing_button.config(state=tk.NORMAL)
            
        except Exception as e:
            self.logger.write(f"启动浏览器失败: {str(e)}")
            # 即使启动浏览器失败，也不终止程序，允许用户手动处理
            self.logger.write("浏览器启动失败，但程序将继续运行。请检查浏览器是否已手动启动并导航到正确页面。")
            self.start_pricing_button.config(state=tk.NORMAL)
            
    def start_pricing(self):
        """
        开始执行核价操作
        """
        self.logger.write("开始执行核价操作...")
        
        if not SELENIUM_AVAILABLE:
            messagebox.showerror("错误", "未安装Selenium库，请先安装Selenium")
            self.logger.write("错误: 未安装Selenium库")
            return
            
        # 检查是否在正确的页面
        self.logger.write("检查当前页面是否正确...")
        if self.driver.current_url != self.url_var.get():
            self.logger.write(f"错误: 当前页面不正确，当前页面为: {self.driver.current_url}")
            messagebox.showerror("错误", "请确保浏览器在正确的页面: " + self.url_var.get())
            return
            
        self.worker_running = True
        self.start_browser_button.config(state=tk.DISABLED)
        self.start_pricing_button.config(state=tk.DISABLED)
        self.pause_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.NORMAL)
        
        self.logger.write("开始执行核价任务...")
        self.worker.start()
        
    def pause_pricing(self):
        """
        暂停核价任务
        """
        self.logger.write("暂停核价任务...")
        self.worker.pause()
        self.pause_button.config(state=tk.DISABLED)
        self.resume_button.config(state=tk.NORMAL)
        self.logger.write("任务已暂停")
        
    def resume_pricing(self):
        """
        恢复核价任务
        """
        self.logger.write("恢复核价任务...")
        self.worker.resume()
        self.pause_button.config(state=tk.NORMAL)
        self.resume_button.config(state=tk.DISABLED)
        self.logger.write("任务已恢复")
        
    def stop_pricing(self):
        """
        停止核价任务
        """
        self.logger.write("停止核价任务...")
        self.worker.stop()
        self.stop_button.config(state=tk.DISABLED)
        self.logger.write("正在停止任务...")
        
    def on_worker_finished(self):
        """
        核价工作线程完成时的回调方法
        """
        self.worker_running = False
        self.start_browser_button.config(state=tk.NORMAL)
        self.start_pricing_button.config(state=tk.NORMAL)
        self.pause_button.config(state=tk.DISABLED)
        self.resume_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.DISABLED)
        self.logger.write("核价任务已完成")


def main():
    """
    程序主入口函数
    """
    root = tk.Tk()
    app = PricingApp(root)
    
    # 处理窗口关闭事件
    def on_closing():
        """
        处理窗口关闭事件
        """
        if app.worker_running:
            if messagebox.askokcancel("确认", "核价任务正在运行，确定要退出吗？"):
                app.worker.stop()
                if app.driver:
                    # 保存cookies
                    app.logger.write("正在保存浏览器cookies...")
                    try:
                        cookies = app.driver.get_cookies()
                        with open('cookies.pkl', 'wb') as f:
                            pickle.dump(cookies, f)
                        app.logger.write("cookies已保存")
                    except Exception as e:
                        app.logger.write(f"保存cookies失败: {e}")
                    app.driver.quit()
                root.destroy()
        else:
            if app.driver:
                # 保存cookies
                app.logger.write("正在保存浏览器cookies...")
                try:
                    cookies = app.driver.get_cookies()
                    with open('cookies.pkl', 'wb') as f:
                        pickle.dump(cookies, f)
                    app.logger.write("cookies已保存")
                except Exception as e:
                    app.logger.write(f"保存cookies失败: {e}")
                app.driver.quit()
            root.destroy()
            
    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()


if __name__ == "__main__":
    main()