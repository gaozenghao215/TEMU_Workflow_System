"""
TEMU自动上架系统 - 主程序模块
该模块是整个系统的入口，负责用户界面、配置管理、任务调度和系统控制等功能
"""

import os
import sys
import time
import logging
import pandas as pd
from datetime import datetime
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QLabel, QLineEdit, QPushButton, QTextEdit, QFileDialog, 
                             QCheckBox, QGroupBox, QGridLayout, QComboBox, QProgressBar,
                             QMessageBox, QSystemTrayIcon, QMenu, QAction, QStyle)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt5.QtGui import QTextCursor, QIcon, QColor
import json

# 设置日志格式
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(message)s',
    handlers=[
        logging.FileHandler("bulk_upload.log", encoding='utf-8'),
        logging.StreamHandler()
    ]
)

# 日志记录器类 - 将日志输出到界面
class GUILogger(logging.Handler):
    """
    GUI日志处理器类
    负责将日志信息显示在GUI界面的日志区域中，并根据日志级别设置不同颜色
    """
    
    def __init__(self, text_widget):
        """初始化GUI日志处理器
        
        Args:
            text_widget: QTextEdit控件，用于显示日志信息
        """
        super().__init__()
        self.text_widget = text_widget
        self.setFormatter(logging.Formatter('[%(asctime)s] %(message)s'))
        
    def emit(self, record):
        """处理日志记录并显示在GUI中
        
        Args:
            record: 日志记录对象
        """
        msg = self.format(record)
        
        # 根据日志级别设置颜色
        if record.levelno == logging.ERROR:
            color = "#FF0000"  # 红色
        elif record.levelno == logging.WARNING:
            color = "#FFA500"  # 橙色
        else:
            color = "#000000"  # 黑色
            
        # 保持滚动条在底部
        self.text_widget.append(f'<span style="color:{color}">{msg}</span>')
        self.text_widget.moveCursor(QTextCursor.End)

# 配置管理类
class ConfigManager:
    """
    配置管理类
    负责管理系统配置的加载、保存和访问
    """
    
    def __init__(self, config_file="config.json"):
        """初始化配置管理器
        
        Args:
            config_file (str): 配置文件路径，默认为"config.json"
        """
        self.config_file = config_file
        self.default_config = {
            'excel_path': '',
            'image_dir': '',
            'delay': 2,
            'start_sku': '',
            'clean_after': 30,
            'clean_count': 200,
            'category': '所有分类',
            'pin_to_top': False,
            'wait_minutes': 1,
            'white_detail_urls': [
                "https://img.kwcdn.com/product/fancy/687a2c01-459a-4e05-a148-5d63cbe10d94.jpg",
                "https://img.kwcdn.com/product/fancy/77c66fff-8887-4dd2-9271-28b851bc27be.jpg",
                "https://img.kwcdn.com/product/fancy/e8f17a7f-0b6b-442a-8027-b37b35302344.jpg",
                "https://img.kwcdn.com/product/fancy/939a63a8-9ca3-4b66-8ace-74c58af52bdb.jpg"
            ],
            'black_detail_urls': [
                "https://img.kwcdn.com/product/fancy/d54d6059-ac36-47f6-9df6-7ae1a9a56234.jpg",
                "https://img.kwcdn.com/product/fancy/7dee3dd3-372b-487d-8fcb-58d153a38fc1.jpg",
                "https://img.kwcdn.com/product/fancy/cbf8ad64-1aaf-49d1-819c-bce86d8a070e.jpg",
                "https://img.kwcdn.com/product/fancy/8b316d89-6dd0-461f-847a-df57214b3135.jpg"
            ],
            'detail_image_choice': 'white',
            'cookies': None,
            'last_login': None
        }
        self.config = self.load_config()
    
    def load_config(self):
        """加载配置文件
        
        Returns:
            dict: 配置字典，如果加载失败则返回默认配置
        """
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    return {**self.default_config, **json.load(f)}
            except Exception as e:
                logging.error(f"加载配置文件失败: {e}")
                return self.default_config.copy()
        return self.default_config.copy()
    
    def save_config(self):
        """保存配置文件
        
        Returns:
            bool: 保存成功返回True，失败返回False
        """
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            logging.error(f"保存配置文件失败: {e}")
            return False
    
    def get(self, key, default=None):
        """获取配置值
        
        Args:
            key (str): 配置键名
            default: 默认值，当键不存在时返回
            
        Returns:
            配置值或默认值
        """
        return self.config.get(key, default)
    
    def set(self, key, value):
        """设置配置值
        
        Args:
            key (str): 配置键名
            value: 配置值
            
        Returns:
            bool: 保存成功返回True，失败返回False
        """
        self.config[key] = value
        return self.save_config()
    
    def update(self, new_config):
        """更新多个配置值
        
        Args:
            new_config (dict): 新的配置字典
            
        Returns:
            bool: 保存成功返回True，失败返回False
        """
        self.config.update(new_config)
        return self.save_config()

# 主界面类
class BulkUploadSystem(QMainWindow):
    """
    主界面类
    继承自QMainWindow，负责整个系统的用户界面和交互逻辑
    """
    
    def __init__(self):
        """初始化主界面"""
        super().__init__()
        self.setWindowTitle("店小密批量上架系统")
        self.setGeometry(100, 100, 1000, 800)
        
        # 配置管理器
        self.config_manager = ConfigManager()
        
        # 浏览器驱动
        self.driver = None
        
        # 工作线程
        self.worker_thread = None
        
        # 初始化UI
        self.init_ui()
        
        # 初始化日志
        self.init_logging()
        
        # 状态检查定时器
        self.status_timer = QTimer(self)
        self.status_timer.timeout.connect(self.check_browser_status)
        self.status_timer.start(5000)  # 每5秒检查一次
        
        # 创建系统托盘图标
        self.create_system_tray()
        
        # 加载配置到UI
        self.load_config_to_ui()
    
    def create_system_tray(self):
        """创建系统托盘图标"""
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray_icon = QSystemTrayIcon(self)
            self.tray_icon.setIcon(QIcon("icon.ico") if os.path.exists("icon.ico") else self.style().standardIcon(QStyle.SP_ComputerIcon))
            
            # 创建托盘菜单
            tray_menu = QMenu()
            restore_action = QAction("显示", self)
            quit_action = QAction("退出", self)
            
            restore_action.triggered.connect(self.show)
            quit_action.triggered.connect(self.quit_application)
            
            tray_menu.addAction(restore_action)
            tray_menu.addAction(quit_action)
            
            self.tray_icon.setContextMenu(tray_menu)
            self.tray_icon.activated.connect(self.tray_icon_activated)
            self.tray_icon.show()
    
    def tray_icon_activated(self, reason):
        """托盘图标激活事件
        
        Args:
            reason: 激活原因
        """
        if reason == QSystemTrayIcon.DoubleClick:
            self.show()
            self.activateWindow()
    
    def quit_application(self):
        """退出应用程序"""
        self.close()
    
    def closeEvent(self, event):
        """窗口关闭事件
        
        Args:
            event: 关闭事件
        """
        if self.isVisible():
            self.hide()
            event.ignore()
        else:
            # 确认是否关闭
            reply = QMessageBox.question(self, "确认", "确定要退出程序吗？",
                                         QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            
            if reply == QMessageBox.Yes:
                # 停止工作线程
                if self.worker_thread and self.worker_thread.isRunning():
                    self.worker_thread.stop()
                    self.worker_thread.quit()
                    self.worker_thread.wait()
                
                # 关闭浏览器
                if self.driver:
                    try:
                        self.driver.quit()
                    except:
                        pass
                
                # 保存配置
                self.save_ui_to_config()
                
                # 退出应用程序
                QApplication.quit()
                event.accept()
            else:
                event.ignore()
    
    def init_ui(self):
        """初始化用户界面"""
        main_widget = QWidget()
        main_layout = QVBoxLayout()
        
        # 1. 浏览器控制区
        browser_group = QGroupBox("浏览器控制")
        browser_layout = QGridLayout()
        
        # 控制按钮
        self.init_btn = QPushButton("初始化")
        self.pin_btn = QPushButton("软件置顶")
        self.start_browser_btn = QPushButton("启动浏览器")
        self.start_btn = QPushButton("开始")
        self.pause_btn = QPushButton("暂停")
        self.stop_btn = QPushButton("停止")
        
        # 设置按钮状态
        self.start_btn.setEnabled(False)
        self.pause_btn.setEnabled(False)
        self.stop_btn.setEnabled(False)
        
        browser_layout.addWidget(self.init_btn, 0, 0)
        browser_layout.addWidget(self.pin_btn, 0, 1)
        browser_layout.addWidget(self.start_browser_btn, 0, 2)
        browser_layout.addWidget(self.start_btn, 0, 3)
        browser_layout.addWidget(self.pause_btn, 0, 4)
        browser_layout.addWidget(self.stop_btn, 0, 5)
        
        browser_group.setLayout(browser_layout)
        
        # 2. 类目托管区
        category_group = QGroupBox("类目托管")
        category_layout = QHBoxLayout()
        self.category_check = QCheckBox("半托管服装类目")
        self.category_check.setChecked(True)
        category_layout.addWidget(self.category_check)
        category_group.setLayout(category_layout)
        
        # 3. 功能设置区
        settings_group = QGroupBox("功能设置")
        settings_layout = QGridLayout()
        
        settings_layout.addWidget(QLabel("起始货号(不填则默认从第一个开始):"), 0, 0, 1, 2)
        self.start_sku_edit = QLineEdit()
        settings_layout.addWidget(self.start_sku_edit, 0, 2, 1, 2)
        
        settings_layout.addWidget(QLabel("间隔发布延迟(秒):"), 1, 0)
        self.delay_edit = QLineEdit()
        self.delay_edit.setMaximumWidth(50)
        settings_layout.addWidget(self.delay_edit, 1, 1)
        
        # 清理设置
        settings_layout.addWidget(QLabel("发布"), 2, 0)
        self.clean_after_edit = QLineEdit()
        self.clean_after_edit.setMaximumWidth(50)
        settings_layout.addWidget(self.clean_after_edit, 2, 1)
        settings_layout.addWidget(QLabel("个商品后等待"), 2, 2)
        
        self.wait_minutes_edit = QLineEdit()
        self.wait_minutes_edit.setMaximumWidth(50)
        settings_layout.addWidget(self.wait_minutes_edit, 2, 3)
        settings_layout.addWidget(QLabel("分钟后至少清理"), 2, 4)
        
        self.clean_count_edit = QLineEdit()
        self.clean_count_edit.setMaximumWidth(50)
        settings_layout.addWidget(self.clean_count_edit, 2, 5)
        settings_layout.addWidget(QLabel("张图片分类"), 2, 6)
        
        # 细节图选择
        settings_layout.addWidget(QLabel("细节图选择:"), 3, 0)
        self.detail_image_choice_combo = QComboBox()
        self.detail_image_choice_combo.addItems(["白色细节图", "黑色细节图"])
        self.detail_image_choice_combo.setCurrentIndex(0 if self.config_manager.get('detail_image_choice', 'white') == 'white' else 1)
        self.detail_image_choice_combo.setMaximumWidth(150)
        settings_layout.addWidget(self.detail_image_choice_combo, 3, 1)
        
        # 分类选择
        settings_layout.addWidget(QLabel("分类:"), 4, 0)
        self.category_combo = QComboBox()
        self.category_combo.addItems(["所有分类", "服装", "电子", "家居", "美妆"])
        self.category_combo.setMaximumWidth(150)
        settings_layout.addWidget(self.category_combo, 4, 1)
        settings_layout.addWidget(QLabel("下的图片"), 4, 2)
        
        settings_group.setLayout(settings_layout)
        
        # 4. 文件设置区
        file_group = QGroupBox("设置")
        file_layout = QGridLayout()
        
        # 表格设置
        file_layout.addWidget(QLabel("设置表格:"), 0, 0)
        self.excel_path_edit = QLineEdit()
        excel_select_btn = QPushButton("选择")
        excel_select_btn.clicked.connect(self.select_excel_file)
        file_layout.addWidget(self.excel_path_edit, 0, 1)
        file_layout.addWidget(excel_select_btn, 0, 2)
        
        # 图片路径设置
        file_layout.addWidget(QLabel("设置图片路径:"), 1, 0)
        self.image_dir_edit = QLineEdit()
        image_select_btn = QPushButton("选择")
        image_select_btn.clicked.connect(self.select_image_dir)
        file_layout.addWidget(self.image_dir_edit, 1, 1)
        file_layout.addWidget(image_select_btn, 1, 2)
        
        file_group.setLayout(file_layout)
        
        # 状态显示
        self.status_label = QLabel("就绪")
        self.status_label.setStyleSheet("QLabel { background-color: #e0e0e0; padding: 5px; }")
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setStyleSheet("QProgressBar { height: 20px; }")
        
        # 5. 日志显示区
        log_group = QGroupBox("日志")
        log_layout = QVBoxLayout()
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setHtml("<b>店小密批量上架系统 v1.0</b><br>1. 选择Excel和图片目录<br>2. 启动浏览器<br>3. 手动登录<br>4. 点击开始")
        log_layout.addWidget(self.log_text)
        log_group.setLayout(log_layout)
        
        # 添加到主布局
        main_layout.addWidget(browser_group)
        main_layout.addWidget(category_group)
        main_layout.addWidget(settings_group)
        main_layout.addWidget(file_group)
        main_layout.addWidget(self.status_label)
        main_layout.addWidget(self.progress_bar)
        main_layout.addWidget(log_group)
        
        # 设置按钮连接
        self.init_btn.clicked.connect(self.initialize_system)
        self.pin_btn.clicked.connect(self.toggle_pin)
        self.start_browser_btn.clicked.connect(self.start_browser)
        self.start_btn.clicked.connect(self.start_execution)
        self.pause_btn.clicked.connect(self.pause_execution)
        self.stop_btn.clicked.connect(self.stop_execution)
        
        main_widget.setLayout(main_layout)
        self.setCentralWidget(main_widget)
    
    def load_config_to_ui(self):
        """加载配置到UI"""
        self.excel_path_edit.setText(self.config_manager.get('excel_path', ''))
        self.image_dir_edit.setText(self.config_manager.get('image_dir', ''))
        self.delay_edit.setText(str(self.config_manager.get('delay', 2)))
        self.start_sku_edit.setText(self.config_manager.get('start_sku', ''))
        self.clean_after_edit.setText(str(self.config_manager.get('clean_after', 30)))
        self.clean_count_edit.setText(str(self.config_manager.get('clean_count', 200)))
        self.wait_minutes_edit.setText(str(self.config_manager.get('wait_minutes', 1)))
        
        # 细节图选择
        detail_choice = self.config_manager.get('detail_image_choice', 'white')
        self.detail_image_choice_combo.setCurrentIndex(0 if detail_choice == 'white' else 1)
        
        category = self.config_manager.get('category', '所有分类')
        index = self.category_combo.findText(category)
        if index >= 0:
            self.category_combo.setCurrentIndex(index)
        
        if self.config_manager.get('pin_to_top', False):
            self.setWindowFlag(Qt.WindowStaysOnTopHint)
            self.show()
            self.pin_btn.setText("取消置顶")
    
    def save_ui_to_config(self):
        """保存UI设置到配置"""
        config = {
            'excel_path': self.excel_path_edit.text(),
            'image_dir': self.image_dir_edit.text(),
            'delay': int(self.delay_edit.text()) if self.delay_edit.text() else 2,
            'start_sku': self.start_sku_edit.text(),
            'clean_after': int(self.clean_after_edit.text()) if self.clean_after_edit.text() else 30,
            'clean_count': int(self.clean_count_edit.text()) if self.clean_count_edit.text() else 200,
            'wait_minutes': int(self.wait_minutes_edit.text()) if self.wait_minutes_edit.text() else 1,
            'category': self.category_combo.currentText(),
            'pin_to_top': self.pin_btn.text() == "取消置顶",
            'detail_image_choice': 'white' if self.detail_image_choice_combo.currentIndex() == 0 else 'black'
        }
        self.config_manager.update(config)
    
    def init_logging(self):
        """初始化日志系统"""
        self.logger = logging.getLogger("BulkUpload")
        self.logger.setLevel(logging.INFO)
        
        # 添加GUI日志处理器
        gui_handler = GUILogger(self.log_text)
        self.logger.addHandler(gui_handler)
        
        self.logger.info("系统初始化完成")
    
    def log(self, message, level="info"):
        """记录日志
        
        Args:
            message (str): 日志消息
            level (str): 日志级别，可选值: "info", "warning", "error"，默认为"info"
        """
        if level == "error":
            self.logger.error(message)
        elif level == "warning":
            self.logger.warning(message)
        elif level == "debug":
            # 为调试信息添加特殊标记，便于识别
            self.logger.info(f"[DEBUG] {message}")
        else:
            self.logger.info(message)
    
    def select_excel_file(self):
        """选择Excel文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择Excel文件", "", "Excel文件 (*.xlsx *.xls)"
        )
        if file_path:
            self.excel_path_edit.setText(file_path)
            self.config_manager.set('excel_path', file_path)
            self.log(f"已选择Excel文件: {file_path}")
    
    def select_image_dir(self):
        """选择图片目录"""
        dir_path = QFileDialog.getExistingDirectory(self, "选择图片目录")
        if dir_path:
            # 使用os.path.normpath标准化路径分隔符
            normalized_dir = os.path.normpath(dir_path)
            
            # 检查是否为网络挂载路径并进行特殊处理
            if ":" in normalized_dir and len(normalized_dir) > 2:
                # 检查盘符是否存在
                drive_letter = normalized_dir[0:2]  # 提取盘符，如 "E:"
                if not os.path.exists(drive_letter):
                    self.log(f"警告: 检测到可能的网络挂载路径 {normalized_dir}，但盘符 {drive_letter} 似乎不可访问", "warning")
            
            self.image_dir_edit.setText(normalized_dir)
            self.config_manager.set('image_dir', normalized_dir)
            self.log(f"已选择图片目录: {normalized_dir}")
    
    def toggle_pin(self):
        """切换置顶状态"""
        if self.windowFlags() & Qt.WindowStaysOnTopHint:
            self.setWindowFlag(Qt.WindowStaysOnTopHint, False)
            self.pin_btn.setText("软件置顶")
            self.config_manager.set('pin_to_top', False)
            self.log("取消窗口置顶")
        else:
            self.setWindowFlag(Qt.WindowStaysOnTopHint)
            self.show()  # 需要重新显示窗口使设置生效
            self.pin_btn.setText("取消置顶")
            self.config_manager.set('pin_to_top', True)
            self.log("窗口已置顶")
    
    def initialize_system(self):
        """初始化系统"""
        self.log("系统初始化中...")
        # 这里可以添加实际的初始化代码
        self.log("系统初始化完成")
    
    def start_browser(self):
        """启动浏览器并打开指定页面"""
        self.log("正在启动浏览器...")
        
        # 保存当前UI配置
        self.save_ui_to_config()
        
        # 检查是否已经存在正在运行的浏览器管理器
        if hasattr(self, 'browser_manager') and self.browser_manager is not None:
            # 检查线程是否还在运行
            if self.browser_manager.isRunning():
                self.log("浏览器已经在运行中", "warning")
                QMessageBox.information(self, "提示", "浏览器已经在运行中")
                return
        
        # 检查是否已经存在活跃的浏览器实例
        from browser_manager import BrowserManager
        if BrowserManager.has_active_driver():
            self.log("使用已存在的浏览器实例", "info")
            self.driver = BrowserManager.get_driver()
            self.start_btn.setEnabled(True)
            self.stop_btn.setEnabled(True)
            return
                
        # 创建浏览器驱动
        try:
            self.browser_manager = BrowserManager.get_instance(self.config_manager)
            self.browser_manager.log_signal.connect(self.handle_log)
            self.browser_manager.status_signal.connect(self.update_status)
            self.browser_manager.finished.connect(self.browser_started)
            self.browser_manager.start()
        except Exception as e:
            self.log(f"启动浏览器失败: {str(e)}", "error")
            QMessageBox.critical(self, "错误", f"启动浏览器失败: {str(e)}")
    
    def browser_started(self):
        """浏览器启动完成"""
        from browser_manager import BrowserManager
        if BrowserManager.get_driver():
            self.driver = BrowserManager.get_driver()
            self.log("浏览器已启动", "info")
            
            # 启用开始按钮
            self.start_btn.setEnabled(True)
            self.stop_btn.setEnabled(True)
        else:
            self.log("浏览器启动失败", "error")
    
    def check_browser_status(self):
        """检查浏览器状态"""
        if self.driver:
            try:
                # 使用更高效的方法检查浏览器状态
                # 通过执行简单的JavaScript来检查浏览器是否仍然响应
                self.driver.execute_script("return 1;")
            except:
                self.log("浏览器已关闭", "warning")
                self.driver = None
                self.start_btn.setEnabled(False)
                self.pause_btn.setEnabled(False)
                self.stop_btn.setEnabled(False)
    
    def start_execution(self):
        """开始执行批量上架任务"""
        # 保存当前配置
        self.save_ui_to_config()
        
        # 获取配置
        config = self.config_manager.config
        detail_choice = config.get('detail_image_choice', 'white')
        
        # 根据选择使用相应的细节图URL
        if detail_choice == 'white':
            detail_urls = config.get('white_detail_urls', [])
        else:
            detail_urls = config.get('black_detail_urls', [])
        
        # 检查配置
        excel_path = self.excel_path_edit.text()
        image_dir = self.image_dir_edit.text()
        
        if not excel_path or not os.path.exists(excel_path):
            self.log("请设置正确的Excel文件路径", "error")
            QMessageBox.warning(self, "警告", "请先选择Excel文件")
            return
        
        if not image_dir or not os.path.exists(image_dir):
            self.log("请设置正确的图片目录路径", "error")
            QMessageBox.warning(self, "警告", "请先选择图片目录")
            return
        
        if not self.driver:
            self.log("请先启动浏览器", "error")
            QMessageBox.warning(self, "警告", "请先启动浏览器")
            return
        
        # 检查Excel文件格式
        try:
            df = pd.read_excel(excel_path)
            required_columns = ['图片名', '标题','状态']
            missing_columns = [col for col in required_columns if col not in df.columns]
            if missing_columns:
                self.log(f"Excel文件缺少必要列: {missing_columns}", "error")
                QMessageBox.warning(self, "警告", f"Excel文件缺少必要列: {missing_columns}")
                return
        except Exception as e:
            self.log(f"读取Excel文件失败: {e}", "error")
            QMessageBox.critical(self, "错误", f"读取Excel文件失败: {e}")
            return
        
        # 创建并启动工作线程
        if self.worker_thread and self.worker_thread.isRunning():
            self.log("任务已在运行中", "warning")
            QMessageBox.warning(self, "警告", "任务已在运行中")
            return
            
        from automation_worker import AutomationWorker
        self.worker_thread = AutomationWorker(
            config_manager=self.config_manager,
            driver=self.driver,
            fixed_urls=detail_urls  # 只使用细节图URL
        )
        self.worker_thread.log_signal.connect(self.handle_log)
        self.worker_thread.progress_signal.connect(self.update_progress)
        self.worker_thread.status_signal.connect(self.update_status)
        self.worker_thread.finished.connect(self.task_finished)
        self.worker_thread.start()
        
        # 更新按钮状态
        self.start_btn.setEnabled(False)
        self.pause_btn.setEnabled(True)
        self.stop_btn.setEnabled(True)
        
        self.log("批量上架任务已开始执行", "info")
    
    def pause_execution(self):
        """暂停任务"""
        if self.worker_thread:
            if self.worker_thread.is_paused:
                self.worker_thread.resume()
                self.pause_btn.setText("暂停")
                self.log("任务已继续")
            else:
                self.worker_thread.pause()
                self.pause_btn.setText("继续")
                self.log("任务已暂停")
    
    def stop_execution(self):
        """停止任务"""
        if self.worker_thread and self.worker_thread.isRunning():
            self.worker_thread.stop()
            self.pause_btn.setText("暂停")
            self.log("正在停止任务...", "info")
    
    def task_finished(self):
        """任务完成处理"""
        self.start_btn.setEnabled(True)
        self.pause_btn.setEnabled(False)
        self.stop_btn.setEnabled(False)
        self.pause_btn.setText("暂停")
        self.log("批量上架任务已完成", "info")
    
    def handle_log(self, message, level):
        """处理日志信号
        
        Args:
            message (str): 日志消息
            level (str): 日志级别
        """
        if level == "error":
            self.logger.error(message)
        elif level == "warning":
            self.logger.warning(message)
        elif level == "debug":
            # 为调试信息添加特殊标记，便于识别
            self.logger.info(f"[DEBUG] {message}")
        else:
            self.logger.info(message)
    
    def update_progress(self, value):
        """更新进度条
        
        Args:
            value (int): 进度值（0-100）
        """
        self.progress_bar.setValue(value)
    
    def update_status(self, status):
        """更新状态标签
        
        Args:
            status (str): 状态文本
        """
        self.status_label.setText(status)

# 主程序入口
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = BulkUploadSystem()
    window.show()
    sys.exit(app.exec_())