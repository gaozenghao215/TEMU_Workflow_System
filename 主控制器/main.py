#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
TEMU工作流系统 - 主控制器GUI
该模块提供统一的图形界面来控制系统中各个模块的功能
"""

import sys
import os
import subprocess
import threading
import json
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QPushButton, QTextEdit, QLabel, QGroupBox, QGridLayout,
    QMessageBox, QProgressBar, QTabWidget, QCheckBox, QLineEdit,
    QFileDialog, QListWidget, QListWidgetItem, QFrame, QScrollArea,
    QFormLayout, QComboBox, QSpinBox, QDoubleSpinBox
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt5.QtGui import QTextCursor, QIcon, QFont, QPalette, QColor

class TextGenerationModule:
    """文本生成模块"""
    def start(self):
        print("文本生成模块已启动")
        
    def stop(self):
        print("文本生成模块已停止")
        
    def start_workflow(self):
        print("文本生成工作流已启动")
        
    def config_parameters(self):
        print("文本生成参数已配置")

class FeishuManagementModule:
    """飞书管理模块"""
    def start(self):
        print("飞书管理模块已启动")
        
    def stop(self):
        print("飞书管理模块已停止")
        
    def start_workflow(self):
        print("飞书管理工作流已启动")
        
    def config_parameters(self):
        print("飞书管理参数已配置")

class ComfyUIControlModule:
    """ComfyUI控制模块"""
    def start(self):
        print("ComfyUI控制模块已启动")
        
    def stop(self):
        print("ComfyUI控制模块已停止")
        
    def start_workflow(self):
        print("ComfyUI控制工作流已启动")
        
    def config_parameters(self):
        print("ComfyUI控制参数已配置")

class ImageGenerationModule:
    """图像生成模块"""
    def start(self):
        print("图像生成模块已启动")
        
    def stop(self):
        print("图像生成模块已停止")
        
    def start_workflow(self):
        print("图像生成工作流已启动")
        
    def config_parameters(self):
        print("图像生成参数已配置")

class DataProcessingModule:
    """数据处理模块"""
    def start(self):
        print("数据处理模块已启动")
        
    def stop(self):
        print("数据处理模块已停止")
        
    def start_workflow(self):
        print("数据处理工作流已启动")
        
    def config_parameters(self):
        print("数据处理参数已配置")

class BulkListingModule:
    """批量上架模块"""
    def start(self):
        print("批量上架模块已启动")
        
    def stop(self):
        print("批量上架模块已停止")
        
    def start_workflow(self):
        print("批量上架工作流已启动")
        
    def config_parameters(self):
        print("批量上架参数已配置")

class PriceMonitoringModule:
    """价格监控模块"""
    def start(self):
        print("价格监控模块已启动")
        
    def stop(self):
        print("价格监控模块已停止")
        
    def start_workflow(self):
        print("价格监控工作流已启动")
        
    def config_parameters(self):
        print("价格监控参数已配置")

class MainControllerGUI(QMainWindow):
    """主控制器GUI类"""
    
    def __init__(self):
        super().__init__()
        # 注册QTextCursor元类型以避免连接错误
        try:
            from PyQt5.QtCore import QMetaType
            QMetaType.registerMetaType("QTextCursor")
        except:
            # 如果注册失败，则忽略错误
            pass
        
        self.init_ui()
        self.setup_modules()
        
    def init_ui(self):
        """初始化用户界面"""
        self.setWindowTitle("TEMU工作流系统 - 主控制器")
        self.setGeometry(100, 100, 1200, 800)
        
        # 设置应用程序样式
        try:
            with open('./主控制器/style.qss', 'r') as f:
                self.setStyleSheet(f.read())
        except FileNotFoundError:
            print("未找到样式文件style.qss，使用默认样式")
        
        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 创建主布局
        main_layout = QVBoxLayout(central_widget)
        
        # 创建标签页
        tab_widget = QTabWidget()
        main_layout.addWidget(tab_widget)
        
        # 创建各个模块的标签页
        self.create_dashboard_tab(tab_widget)
        self.create_text_generation_tab(tab_widget)
        self.create_feishu_management_tab(tab_widget)
        self.create_comfyui_control_tab(tab_widget)
        self.create_image_generation_tab(tab_widget)
        self.create_data_processing_tab(tab_widget)
        self.create_bulk_listing_tab(tab_widget)
        self.create_price_monitoring_tab(tab_widget)
        
        # 创建状态栏
        self.status_bar = self.statusBar()
        self.status_bar.showMessage("就绪")
        
        # 创建底部控制面板
        control_panel = self.create_control_panel()
        main_layout.addWidget(control_panel)
        
    def create_dashboard_tab(self, tab_widget):
        """创建仪表板标签页"""
        dashboard_tab = QWidget()
        layout = QVBoxLayout(dashboard_tab)
        layout.setSpacing(15)
        
        # 添加顶部紫色区域
        top_area = QWidget()
        top_area.setStyleSheet("background-color: #8e44ad; border-radius: 10px;")
        top_layout = QHBoxLayout(top_area)
        top_layout.setContentsMargins(20, 20, 20, 20)
        
        title_label = QLabel("一体化工作流管理系统")
        title_font = QFont()
        title_font.setPointSize(24)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setStyleSheet("color: white;")
        top_layout.addWidget(title_label)
        
        subtitle_label = QLabel("自动化生成 → 飞书管理 → 图像生成 → 数据整理 → 批量上架 → 核价监控")
        subtitle_font = QFont()
        subtitle_font.setPointSize(12)
        subtitle_label.setFont(subtitle_font)
        subtitle_label.setStyleSheet("color: white;")
        top_layout.addWidget(subtitle_label)
        
        layout.addWidget(top_area)
        
        # 添加统计信息卡片
        stats_area = QWidget()
        stats_layout = QHBoxLayout(stats_area)
        stats_layout.setSpacing(20)
        
        stats_cards = [
            ("今日已完成流程", "12"),
            ("运行中任务", "5"),
            ("系统成功率", "98%")
        ]
        
        for title, value in stats_cards:
            card = QFrame()
            card.setStyleSheet("""
                QFrame {
                    background-color: white;
                    border: 1px solid #d0d0d0;
                    border-radius: 8px;
                    padding: 20px;
                }
            """)
            card_layout = QVBoxLayout(card)
            
            count_label = QLabel(value)
            count_font = QFont()
            count_font.setPointSize(24)
            count_label.setFont(count_font)
            count_label.setAlignment(Qt.AlignCenter)
            card_layout.addWidget(count_label)
            
            desc_label = QLabel(title)
            desc_font = QFont()
            desc_font.setPointSize(12)
            desc_label.setFont(desc_font)
            desc_label.setAlignment(Qt.AlignCenter)
            card_layout.addWidget(desc_label)
            
            stats_layout.addWidget(card)
        
        layout.addWidget(stats_area)
        
        # 系统概览标题
        overview_title = QLabel("工作流控制")
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)
        overview_title.setFont(title_font)
        overview_title.setStyleSheet("color: #2c3e50; margin: 5px 0;")
        layout.addWidget(overview_title)
        
        # 工作流控制区域
        workflow_control = QWidget()
        workflow_layout = QFormLayout(workflow_control)
        workflow_layout.setSpacing(10)
        
        book_name_label = QLabel("选择书名")
        book_name_edit = QLineEdit("西游记")
        workflow_layout.addRow(book_name_label, book_name_edit)
        
        mode_label = QLabel("工作流模式")
        mode_combo = QComboBox()
        mode_combo.addItems(["仅生成内容"])
        workflow_layout.addRow(mode_label, mode_combo)
        
        start_flow_btn = QPushButton("启动完整工作流")
        # 修改为连接新的顺序执行功能
        start_flow_btn.clicked.connect(self.start_workflow)
        workflow_layout.addRow(start_flow_btn)
        
        config_params_btn = QPushButton("配置参数")
        config_params_btn.clicked.connect(self.config_parameters)
        workflow_layout.addRow(config_params_btn)
        
        layout.addWidget(workflow_control)
        
        # 执行流程区域
        execution_title = QLabel("执行流程")
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)
        execution_title.setFont(title_font)
        execution_title.setStyleSheet("color: #2c3e50; margin: 5px 0;")
        layout.addWidget(execution_title)
        
        execution_area = QWidget()
        execution_layout = QHBoxLayout(execution_area)
        
        steps = [
            ("生成书籍内容", "已完成"),
            ("飞书同步", "进行中"),
            ("图像生成", "待执行"),
            ("数据整理", "待执行"),
            ("批量上架", "待执行"),
            ("核价监控", "待执行")
        ]
        
        for step, status in steps:
            step_card = QFrame()
            step_card.setStyleSheet("""
                QFrame {
                    background-color: white;
                    border: 1px solid #d0d0d0;
                    border-radius: 8px;
                    padding: 10px;
                }
            """)
            step_layout = QVBoxLayout(step_card)
            
            step_label = QLabel(step)
            step_font = QFont()
            step_font.setPointSize(12)
            step_label.setFont(step_font)
            step_layout.addWidget(step_label)
            
            status_label = QLabel(status)
            status_font = QFont()
            status_font.setPointSize(10)
            status_label.setFont(status_font)
            status_label.setStyleSheet("color: green;" if status == "已完成" else "color: orange;" if status == "进行中" else "color: gray;")
            step_layout.addWidget(status_label)
            
            execution_layout.addWidget(step_card)
        
        layout.addWidget(execution_area)
        
        tab_widget.addTab(dashboard_tab, "仪表板")

    def create_text_generation_tab(self, tab_widget):
        """创建文本生成标签页"""
        text_tab = QWidget()
        layout = QVBoxLayout(text_tab)
        
        # 配置区域
        config_group = QGroupBox("文本生成配置")
        config_layout = QGridLayout(config_group)
        
        # 模型类型选择
        config_layout.addWidget(QLabel("模型类型:"), 0, 0)
        self.model_type_combo = QComboBox()
        self.model_type_combo.addItems(["1 - 本地Ollama模型", "2 - 硅基流动API"])
        config_layout.addWidget(self.model_type_combo, 0, 1)
        
        # 书籍名称输入
        config_layout.addWidget(QLabel("书籍名称(多个用逗号分隔):"), 1, 0)
        self.book_names_edit = QLineEdit()
        config_layout.addWidget(self.book_names_edit, 1, 1)
        
        # 目标数量输入
        config_layout.addWidget(QLabel("目标数量:"), 2, 0)
        self.target_count_spin = QSpinBox()
        self.target_count_spin.setRange(1, 10000)
        self.target_count_spin.setValue(1000)
        config_layout.addWidget(self.target_count_spin, 2, 1)
        
        # API密钥输入（仅在使用硅基流动API时显示）
        config_layout.addWidget(QLabel("API密钥:"), 3, 0)
        self.api_key_edit = QLineEdit()
        self.api_key_edit.setEchoMode(QLineEdit.Password)
        config_layout.addWidget(self.api_key_edit, 3, 1)
        
        # 输出路径
        config_layout.addWidget(QLabel("输出路径:"), 4, 0)
        self.output_path_edit = QLineEdit()
        config_layout.addWidget(self.output_path_edit, 4, 1)
        output_path_btn = QPushButton("浏览")
        output_path_btn.clicked.connect(self.browse_output_path)
        config_layout.addWidget(output_path_btn, 4, 2)
        
        # 输出文件名
        config_layout.addWidget(QLabel("输出文件名(留空则自动生成):"), 5, 0)
        self.output_filename_edit = QLineEdit()
        config_layout.addWidget(self.output_filename_edit, 5, 1)
        
        # 每批次生成数量
        config_layout.addWidget(QLabel("每批次生成数量:"), 6, 0)
        self.batch_size_spin = QSpinBox()
        self.batch_size_spin.setRange(1, 1000)
        self.batch_size_spin.setValue(50)
        config_layout.addWidget(self.batch_size_spin, 6, 1)
        
        layout.addWidget(config_group)
        
        # 控制按钮
        button_layout = QHBoxLayout()
        self.save_text_config_btn = QPushButton("保存配置")
        self.save_text_config_btn.clicked.connect(self.save_text_generation_config)
        button_layout.addWidget(self.save_text_config_btn)
        
        self.start_text_btn = QPushButton("开始生成")
        self.start_text_btn.clicked.connect(self.start_text_generation)
        button_layout.addWidget(self.start_text_btn)
        
        self.stop_text_btn = QPushButton("停止生成")
        self.stop_text_btn.clicked.connect(self.stop_text_generation)
        self.stop_text_btn.setEnabled(False)
        button_layout.addWidget(self.stop_text_btn)
        
        layout.addLayout(button_layout)
        
        # 日志区域
        log_group = QGroupBox("日志输出")
        log_layout = QVBoxLayout(log_group)
        
        self.text_log = QTextEdit()
        self.text_log.setReadOnly(True)
        log_layout.addWidget(self.text_log)
        
        clear_log_btn = QPushButton("清空日志")
        clear_log_btn.clicked.connect(lambda: self.text_log.clear())
        log_layout.addWidget(clear_log_btn)
        
        layout.addWidget(log_group)
        
        # 加载当前配置
        self.load_text_generation_config()
        tab_widget.addTab(text_tab, "文本生成")
        
    def load_text_generation_config(self):
        """加载文本生成配置"""
        try:
            # 获取脚本所在目录
            script_dir = os.path.dirname(os.path.abspath(__file__))
            # 构建配置文件的绝对路径
            config_path = os.path.join(script_dir, "1_文本生成", "config.json")
            
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                
                # 设置界面元素的值
                model_type = config.get("model_type", 1)
                if model_type == 1:
                    self.model_type_combo.setCurrentIndex(0)
                elif model_type == 2:
                    self.model_type_combo.setCurrentIndex(1)
                else:
                    self.model_type_combo.setCurrentIndex(0)
                    
                book_names = config.get("book_names", ["道德经"])
                self.book_names_edit.setText(", ".join(book_names) if isinstance(book_names, list) else book_names)
                self.target_count_spin.setValue(config.get("target_count", 30))
                self.api_key_edit.setText(config.get("siliconflow_api_key", ""))
                self.output_path_edit.setText(config.get("output_path", "./1_文本生成/outputs"))
                self.output_filename_edit.setText(config.get("output_filename", ""))
                self.batch_size_spin.setValue(config.get("batch_size", 50))
            else:
                # 设置默认值
                self.model_type_combo.setCurrentIndex(0)
                self.book_names_edit.setText("道德经, 傲慢与偏见")
                self.target_count_spin.setValue(30)
                self.output_path_edit.setText("./1_文本生成/outputs")
                self.batch_size_spin.setValue(50)
        except Exception as e:
            self.log_message(self.text_log, f"加载配置时出错: {str(e)}", "error")

    def save_text_generation_config(self):
        """保存文本生成配置"""
        try:
            # 获取脚本所在目录
            script_dir = os.path.dirname(os.path.abspath(__file__))
            # 构建配置文件的绝对路径 - 修正：应指向1_文本生成模块目录
            config_path = os.path.join(script_dir, "..", "1_文本生成", "config.json")
            
            # 获取界面元素的值
            model_type_index = self.model_type_combo.currentIndex()
            model_type = model_type_index + 1  # 1 for local, 2 for siliconflow
            book_names = [name.strip() for name in self.book_names_edit.text().split(",") if name.strip()]
            target_count = self.target_count_spin.value()
            api_key = self.api_key_edit.text()
            output_path = self.output_path_edit.text()
            output_filename = self.output_filename_edit.text()
            batch_size = self.batch_size_spin.value()
            
            # 创建配置字典
            config = {
                "model_type": model_type,
                "book_names": book_names,
                "siliconflow_api_key": api_key,
                "target_count": target_count,
                "output_path": output_path,
                "output_filename": output_filename,
                "batch_size": batch_size
            }
            
            # 保存到配置文件
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
            
            self.log_message(self.text_log, "配置已保存", "info")
        except Exception as e:
            self.log_message(self.text_log, f"保存配置时出错: {str(e)}", "error")

    def browse_output_path(self):
        """浏览输出路径"""
        directory = QFileDialog.getExistingDirectory(self, "选择输出目录")
        if directory:
            self.output_path_edit.setText(directory)
            
    def create_feishu_management_tab(self, tab_widget):
        """创建飞书管理标签页"""
        feishu_tab = QWidget()
        layout = QVBoxLayout(feishu_tab)
        
        # 功能选择
        function_group = QGroupBox("功能选择")
        function_layout = QVBoxLayout(function_group)
        
        self.export_radio = QCheckBox("导出飞书表格数据")
        self.import_radio = QCheckBox("从JSON文件导入数据到飞书表格")
        self.export_radio.setChecked(True)
        
        function_layout.addWidget(self.export_radio)
        function_layout.addWidget(self.import_radio)
        
        layout.addWidget(function_group)
        
        # 配置区域
        config_group = QGroupBox("配置参数")
        config_layout = QGridLayout(config_group)
        
        config_layout.addWidget(QLabel("APP ID:"), 0, 0)
        self.app_id_edit = QLineEdit()
        config_layout.addWidget(self.app_id_edit, 0, 1)
        
        config_layout.addWidget(QLabel("APP Secret:"), 1, 0)
        self.app_secret_edit = QLineEdit()
        self.app_secret_edit.setEchoMode(QLineEdit.Password)
        config_layout.addWidget(self.app_secret_edit, 1, 1)
        
        config_layout.addWidget(QLabel("应用令牌:"), 2, 0)
        self.app_token_edit = QLineEdit()
        config_layout.addWidget(self.app_token_edit, 2, 1)
        
        config_layout.addWidget(QLabel("数据表ID:"), 3, 0)
        self.table_id_edit = QLineEdit()
        config_layout.addWidget(self.table_id_edit, 3, 1)
        
        layout.addWidget(config_group)
        
        # 控制按钮
        button_layout = QHBoxLayout()
        self.start_feishu_btn = QPushButton("执行")
        self.start_feishu_btn.clicked.connect(self.start_feishu_operation)
        button_layout.addWidget(self.start_feishu_btn)
        
        browse_btn = QPushButton("选择JSON文件目录")
        browse_btn.clicked.connect(self.browse_json_directory)
        button_layout.addWidget(browse_btn)
        
        layout.addLayout(button_layout)
        
        # 日志区域
        log_group = QGroupBox("日志输出")
        log_layout = QVBoxLayout(log_group)
        
        self.feishu_log = QTextEdit()
        self.feishu_log.setReadOnly(True)
        log_layout.addWidget(self.feishu_log)
        
        clear_log_btn = QPushButton("清空日志")
        clear_log_btn.clicked.connect(lambda: self.feishu_log.clear())
        log_layout.addWidget(clear_log_btn)
        
        layout.addWidget(log_group)
        tab_widget.addTab(feishu_tab, "飞书管理")
        
    def create_comfyui_control_tab(self, tab_widget):
        """创建ComfyUI控制标签页"""
        comfyui_tab = QWidget()
        layout = QVBoxLayout(comfyui_tab)
        
        # 状态显示
        status_group = QGroupBox("ComfyUI状态")
        status_layout = QHBoxLayout(status_group)
        
        self.comfyui_status_label = QLabel("状态: 未运行")
        status_layout.addWidget(self.comfyui_status_label)
        
        refresh_btn = QPushButton("刷新状态")
        refresh_btn.clicked.connect(self.refresh_comfyui_status)
        status_layout.addWidget(refresh_btn)
        
        layout.addWidget(status_group)
        
        # 控制按钮
        button_layout = QHBoxLayout()
        self.start_comfyui_btn = QPushButton("启动ComfyUI")
        self.start_comfyui_btn.clicked.connect(self.start_comfyui)
        button_layout.addWidget(self.start_comfyui_btn)
        
        self.stop_comfyui_btn = QPushButton("停止ComfyUI")
        self.stop_comfyui_btn.clicked.connect(self.stop_comfyui)
        button_layout.addWidget(self.stop_comfyui_btn)
        
        layout.addLayout(button_layout)
        
        # 日志区域
        log_group = QGroupBox("日志输出")
        log_layout = QVBoxLayout(log_group)
        
        self.comfyui_log = QTextEdit()
        self.comfyui_log.setReadOnly(True)
        log_layout.addWidget(self.comfyui_log)
        
        clear_log_btn = QPushButton("清空日志")
        clear_log_btn.clicked.connect(lambda: self.comfyui_log.clear())
        log_layout.addWidget(clear_log_btn)
        
        layout.addWidget(log_group)
        tab_widget.addTab(comfyui_tab, "ComfyUI控制")
        
    def create_image_generation_tab(self, tab_widget):
        """创建图像生成标签页"""
        image_tab = QWidget()
        layout = QVBoxLayout(image_tab)
        
        # 工作流选择
        workflow_group = QGroupBox("工作流选择")
        workflow_layout = QVBoxLayout(workflow_group)
        
        self.shengtu_checkbox = QCheckBox("生图工作流")
        self.koutu_checkbox = QCheckBox("抠图工作流")
        self.taotu_checkbox = QCheckBox("套图工作流")
        self.shengtu_checkbox.setChecked(True)
        
        workflow_layout.addWidget(self.shengtu_checkbox)
        workflow_layout.addWidget(self.koutu_checkbox)
        workflow_layout.addWidget(self.taotu_checkbox)
        
        layout.addWidget(workflow_group)
        
        # 参数配置
        config_group = QGroupBox("参数配置")
        config_layout = QGridLayout(config_group)
        
        config_layout.addWidget(QLabel("提示词文件:"), 0, 0)
        self.prompt_file_edit = QLineEdit()
        config_layout.addWidget(self.prompt_file_edit, 0, 1)
        browse_prompt_btn = QPushButton("浏览")
        browse_prompt_btn.clicked.connect(self.browse_prompt_file)
        config_layout.addWidget(browse_prompt_btn, 0, 2)
        
        config_layout.addWidget(QLabel("处理数量:"), 1, 0)
        self.process_count_spin = QSpinBox()
        self.process_count_spin.setRange(1, 1000)
        self.process_count_spin.setValue(10)
        config_layout.addWidget(self.process_count_spin, 1, 1)
        
        config_layout.addWidget(QLabel("起始索引:"), 2, 0)
        self.start_index_spin = QSpinBox()
        self.start_index_spin.setRange(0, 10000)
        self.start_index_spin.setValue(0)
        config_layout.addWidget(self.start_index_spin, 2, 1)
        
        layout.addWidget(config_group)
        
        # 控制按钮
        button_layout = QHBoxLayout()
        self.start_image_btn = QPushButton("开始生成")
        self.start_image_btn.clicked.connect(self.start_image_generation)
        button_layout.addWidget(self.start_image_btn)
        
        layout.addLayout(button_layout)
        
        # 日志区域
        log_group = QGroupBox("日志输出")
        log_layout = QVBoxLayout(log_group)
        
        self.image_log = QTextEdit()
        self.image_log.setReadOnly(True)
        log_layout.addWidget(self.image_log)
        
        clear_log_btn = QPushButton("清空日志")
        clear_log_btn.clicked.connect(lambda: self.image_log.clear())
        log_layout.addWidget(clear_log_btn)
        
        layout.addWidget(log_group)
        tab_widget.addTab(image_tab, "图像生成")
        
    def create_data_processing_tab(self, tab_widget):
        """创建数据整理标签页"""
        data_tab = QWidget()
        layout = QVBoxLayout(data_tab)
        
        # 功能选择
        function_group = QGroupBox("功能选择")
        function_layout = QVBoxLayout(function_group)
        
        self.data_export_radio = QCheckBox("导出飞书表格数据")
        self.data_import_radio = QCheckBox("从JSON文件导入数据到飞书表格")
        self.data_export_radio.setChecked(True)
        
        function_layout.addWidget(self.data_export_radio)
        function_layout.addWidget(self.data_import_radio)
        
        layout.addWidget(function_group)
        
        # 控制按钮
        button_layout = QHBoxLayout()
        self.start_data_btn = QPushButton("执行")
        self.start_data_btn.clicked.connect(self.start_data_processing)
        button_layout.addWidget(self.start_data_btn)
        
        browse_btn = QPushButton("选择JSON文件目录")
        browse_btn.clicked.connect(self.browse_json_directory_data)
        button_layout.addWidget(browse_btn)
        
        layout.addLayout(button_layout)
        
        # 日志区域
        log_group = QGroupBox("日志输出")
        log_layout = QVBoxLayout(log_group)
        
        self.data_log = QTextEdit()
        self.data_log.setReadOnly(True)
        log_layout.addWidget(self.data_log)
        
        clear_log_btn = QPushButton("清空日志")
        clear_log_btn.clicked.connect(lambda: self.data_log.clear())
        log_layout.addWidget(clear_log_btn)
        
        layout.addWidget(log_group)
        tab_widget.addTab(data_tab, "数据整理")
        
    def create_bulk_listing_tab(self, tab_widget):
        """创建批量上架标签页"""
        bulk_tab = QWidget()
        layout = QVBoxLayout(bulk_tab)
        
        # 配置区域
        config_group = QGroupBox("配置参数")
        config_layout = QGridLayout(config_group)
        
        config_layout.addWidget(QLabel("Excel文件路径:"), 0, 0)
        self.excel_path_edit = QLineEdit()
        config_layout.addWidget(self.excel_path_edit, 0, 1)
        excel_browse_btn = QPushButton("浏览")
        excel_browse_btn.clicked.connect(self.browse_excel_file)
        config_layout.addWidget(excel_browse_btn, 0, 2)
        
        config_layout.addWidget(QLabel("图片目录:"), 1, 0)
        self.image_dir_edit = QLineEdit()
        config_layout.addWidget(self.image_dir_edit, 1, 1)
        image_dir_browse_btn = QPushButton("浏览")
        image_dir_browse_btn.clicked.connect(self.browse_image_directory)
        config_layout.addWidget(image_dir_browse_btn, 1, 2)
        
        config_layout.addWidget(QLabel("延迟(秒):"), 2, 0)
        self.delay_spin = QDoubleSpinBox()
        self.delay_spin.setRange(0.1, 60)
        self.delay_spin.setValue(2.0)
        self.delay_spin.setSingleStep(0.5)
        config_layout.addWidget(self.delay_spin, 2, 1)
        
        layout.addWidget(config_group)
        
        # 控制按钮
        button_layout = QHBoxLayout()
        self.start_bulk_btn = QPushButton("开始上架")
        self.start_bulk_btn.clicked.connect(self.start_bulk_listing)
        button_layout.addWidget(self.start_bulk_btn)
        
        self.stop_bulk_btn = QPushButton("停止上架")
        self.stop_bulk_btn.clicked.connect(self.stop_bulk_listing)
        self.stop_bulk_btn.setEnabled(False)
        button_layout.addWidget(self.stop_bulk_btn)
        
        layout.addLayout(button_layout)
        
        # 进度条
        self.bulk_progress = QProgressBar()
        self.bulk_progress.setValue(0)
        layout.addWidget(self.bulk_progress)
        
        # 日志区域
        log_group = QGroupBox("日志输出")
        log_layout = QVBoxLayout(log_group)
        
        self.bulk_log = QTextEdit()
        self.bulk_log.setReadOnly(True)
        log_layout.addWidget(self.bulk_log)
        
        clear_log_btn = QPushButton("清空日志")
        clear_log_btn.clicked.connect(lambda: self.bulk_log.clear())
        log_layout.addWidget(clear_log_btn)
        
        layout.addWidget(log_group)
        tab_widget.addTab(bulk_tab, "批量上架")
        
    def create_price_monitoring_tab(self, tab_widget):
        """创建核价监控标签页"""
        price_tab = QWidget()
        layout = QVBoxLayout(price_tab)
        
        # 配置区域
        config_group = QGroupBox("配置参数")
        config_layout = QGridLayout(config_group)
        
        config_layout.addWidget(QLabel("监控间隔(分钟):"), 0, 0)
        self.monitor_interval_spin = QSpinBox()
        self.monitor_interval_spin.setRange(1, 1440)
        self.monitor_interval_spin.setValue(10)
        config_layout.addWidget(self.monitor_interval_spin, 0, 1)
        
        layout.addWidget(config_group)
        
        # 控制按钮
        button_layout = QHBoxLayout()
        self.start_price_btn = QPushButton("开始监控")
        self.start_price_btn.clicked.connect(self.start_price_monitoring)
        button_layout.addWidget(self.start_price_btn)
        
        self.stop_price_btn = QPushButton("停止监控")
        self.stop_price_btn.clicked.connect(self.stop_price_monitoring)
        self.stop_price_btn.setEnabled(False)
        button_layout.addWidget(self.stop_price_btn)
        
        layout.addLayout(button_layout)
        
        # 日志区域
        log_group = QGroupBox("日志输出")
        log_layout = QVBoxLayout(log_group)
        
        self.price_log = QTextEdit()
        self.price_log.setReadOnly(True)
        log_layout.addWidget(self.price_log)
        
        clear_log_btn = QPushButton("清空日志")
        clear_log_btn.clicked.connect(lambda: self.price_log.clear())
        log_layout.addWidget(clear_log_btn)
        
        layout.addWidget(log_group)
        tab_widget.addTab(price_tab, "核价监控")

    def create_control_panel(self):
        """创建底部控制面板"""
        control_panel = QWidget()
        control_layout = QHBoxLayout(control_panel)
        control_layout.setSpacing(10)
        
        start_btn = QPushButton("启动")
        start_btn.clicked.connect(self.start_system)
        control_layout.addWidget(start_btn)
        
        stop_btn = QPushButton("停止")
        stop_btn.clicked.connect(self.stop_system)
        control_layout.addWidget(stop_btn)
        
        restart_btn = QPushButton("重启")
        restart_btn.clicked.connect(self.restart_system)
        control_layout.addWidget(restart_btn)
        
        return control_panel

    def setup_modules(self):
        """设置各个模块"""
        self.text_generation_module = TextGenerationModule()
        self.feishu_management_module = FeishuManagementModule()
        self.comfyui_control_module = ComfyUIControlModule()
        self.image_generation_module = ImageGenerationModule()
        self.data_processing_module = DataProcessingModule()
        self.bulk_listing_module = BulkListingModule()
        self.price_monitoring_module = PriceMonitoringModule()

    def start_system(self):
        """启动系统"""
        self.status_bar.showMessage("系统启动中...")
        self.text_generation_module.start()
        self.feishu_management_module.start()
        self.comfyui_control_module.start()
        self.image_generation_module.start()
        self.data_processing_module.start()
        self.bulk_listing_module.start()
        self.price_monitoring_module.start()
        self.status_bar.showMessage("系统已启动")

    def stop_system(self):
        """停止系统"""
        self.status_bar.showMessage("系统停止中...")
        self.text_generation_module.stop()
        self.feishu_management_module.stop()
        self.comfyui_control_module.stop()
        self.image_generation_module.stop()
        self.data_processing_module.stop()
        self.bulk_listing_module.stop()
        self.price_monitoring_module.stop()
        self.status_bar.showMessage("系统已停止")

    def restart_system(self):
        """重启系统"""
        self.stop_system()
        self.start_system()

    def start_workflow(self):
        """启动工作流"""
        self.status_bar.showMessage("工作流启动中...")
        self.log_message(self.text_log, "开始执行完整工作流...")
        
        # 在新线程中执行工作流
        thread = threading.Thread(target=self.run_workflow)
        thread.daemon = True
        thread.start()
        
    def run_workflow(self):
        """按顺序执行工作流"""
        try:
            # 1. 文本生成
            self.log_message(self.text_log, "步骤1: 执行文本生成...")
            self.run_text_generation_sync()
            
            # 2. 飞书管理
            self.log_message(self.feishu_log, "步骤2: 执行飞书管理...")
            self.run_feishu_operation_sync()
            
            # 3. 图像生成
            self.log_message(self.image_log, "步骤3: 执行图像生成...")
            self.run_image_generation_sync()
            
            # 4. 数据处理
            self.log_message(self.data_log, "步骤4: 执行数据处理...")
            self.run_data_processing_sync()
            
            # 5. 批量上架
            self.log_message(self.bulk_log, "步骤5: 执行批量上架...")
            self.run_bulk_listing_sync()
            
            # 6. 价格监控
            self.log_message(self.price_log, "步骤6: 执行价格监控...")
            self.run_price_monitoring_sync()
            
            self.status_bar.showMessage("工作流执行完成")
            self.log_message(self.text_log, "所有步骤执行完成！")
            
        except Exception as e:
            self.log_message(self.text_log, f"工作流执行出错: {str(e)}", "error")
            self.status_bar.showMessage("工作流出错")

    def run_text_generation_sync(self):
        """同步运行文本生成"""
        try:
            # 切换到文本生成目录并执行
            cwd = os.getcwd()
            os.chdir("1_文本生成")
            # 修复编码问题，明确指定encoding为utf-8
            result = subprocess.run([sys.executable, "main.py"], 
                                  capture_output=True, text=True, encoding='utf-8', timeout=300)
            self.log_message(self.text_log, result.stdout)
            if result.stderr:
                self.log_message(self.text_log, f"错误: {result.stderr}", "error")
            os.chdir(cwd)
        except Exception as e:
            self.log_message(self.text_log, f"执行出错: {str(e)}", "error")
            raise

    def run_feishu_operation_sync(self):
        """同步运行飞书操作"""
        try:
            # 切换到飞书管理目录并执行
            cwd = os.getcwd()
            os.chdir("2_飞书管理")
            # 修复编码问题，明确指定encoding为utf-8
            result = subprocess.run([sys.executable, "main.py"], 
                                  capture_output=True, text=True, encoding='utf-8', timeout=300)
            self.log_message(self.feishu_log, result.stdout)
            if result.stderr:
                self.log_message(self.feishu_log, f"错误: {result.stderr}", "error")
            os.chdir(cwd)
        except Exception as e:
            self.log_message(self.feishu_log, f"执行出错: {str(e)}", "error")
            raise

    def run_image_generation_sync(self):
        """同步运行图像生成"""
        try:
            # 切换到图像生成目录并执行
            cwd = os.getcwd()
            os.chdir("3_2图像生成")
            # 修复编码问题，明确指定encoding为utf-8
            result = subprocess.run([sys.executable, "main.py"], 
                                  capture_output=True, text=True, encoding='utf-8', timeout=300)
            self.log_message(self.image_log, result.stdout)
            if result.stderr:
                self.log_message(self.image_log, f"错误: {result.stderr}", "error")
            os.chdir(cwd)
        except Exception as e:
            self.log_message(self.image_log, f"执行出错: {str(e)}", "error")
            raise

    def run_data_processing_sync(self):
        """同步运行数据处理"""
        try:
            # 切换到数据整理目录并执行
            cwd = os.getcwd()
            os.chdir("4_数据整理")
            # 修复编码问题，明确指定encoding为utf-8
            result = subprocess.run([sys.executable, "main.py"], 
                                  capture_output=True, text=True, encoding='utf-8', timeout=300)
            self.log_message(self.data_log, result.stdout)
            if result.stderr:
                self.log_message(self.data_log, f"错误: {result.stderr}", "error")
            os.chdir(cwd)
        except Exception as e:
            self.log_message(self.data_log, f"执行出错: {str(e)}", "error")
            raise

    def run_bulk_listing_sync(self):
        """同步运行批量上架"""
        try:
            # 切换到批量上架目录并执行
            cwd = os.getcwd()
            os.chdir("5_批量上架")
            # 修复编码问题，明确指定encoding为utf-8
            result = subprocess.run([sys.executable, "main.py"], 
                                  capture_output=True, text=True, encoding='utf-8', timeout=300)
            self.log_message(self.bulk_log, result.stdout)
            if result.stderr:
                self.log_message(self.bulk_log, f"错误: {result.stderr}", "error")
            os.chdir(cwd)
        except Exception as e:
            self.log_message(self.bulk_log, f"执行出错: {str(e)}", "error")
            raise

    def run_price_monitoring_sync(self):
        """同步运行价格监控"""
        try:
            # 切换到核价监控目录并执行
            cwd = os.getcwd()
            os.chdir("6_核价监控")
            # 检查是否有main.py，否则尝试执行temuhejia.py
            if os.path.exists("main.py"):
                # 修复编码问题，明确指定encoding为utf-8
                result = subprocess.run([sys.executable, "main.py"], 
                                      capture_output=True, text=True, encoding='utf-8', timeout=300)
            else:
                # 修复编码问题，明确指定encoding为utf-8
                result = subprocess.run([sys.executable, "temuhejia.py"], 
                                      capture_output=True, text=True, encoding='utf-8', timeout=300)
                
            self.log_message(self.price_log, result.stdout)
            if result.stderr:
                self.log_message(self.price_log, f"错误: {result.stderr}", "error")
            os.chdir(cwd)
        except Exception as e:
            self.log_message(self.price_log, f"执行出错: {str(e)}", "error")
            raise

    def config_parameters(self):
        """配置参数"""
        self.status_bar.showMessage("配置参数中...")
        self.text_generation_module.config_parameters()
        self.feishu_management_module.config_parameters()
        self.comfyui_control_module.config_parameters()
        self.image_generation_module.config_parameters()
        self.data_processing_module.config_parameters()
        self.bulk_listing_module.config_parameters()
        self.price_monitoring_module.config_parameters()
        self.status_bar.showMessage("参数配置完成")
        
    def start_text_generation(self):
        """开始文本生成"""
        # 先保存配置
        self.save_text_generation_config()
        
        self.log_message(self.text_log, "开始文本生成...")
        self.start_text_btn.setEnabled(False)
        self.stop_text_btn.setEnabled(True)
        self.save_text_config_btn.setEnabled(False)
        
        # 在新线程中执行
        thread = threading.Thread(target=self.run_text_generation)
        thread.daemon = True
        thread.start()
        
    def run_text_generation(self):
        """运行文本生成"""
        try:
            # 切换到文本生成目录并执行
            cwd = os.getcwd()
            os.chdir("1_文本生成")
            # 修复编码问题，明确指定encoding为utf-8
            result = subprocess.run([sys.executable, "main.py"], 
                                  capture_output=True, text=True, encoding='utf-8', timeout=300)
            self.log_message(self.text_log, result.stdout)
            if result.stderr:
                self.log_message(self.text_log, f"错误: {result.stderr}", "error")
            os.chdir(cwd)
        except Exception as e:
            self.log_message(self.text_log, f"执行出错: {str(e)}", "error")
        finally:
            self.start_text_btn.setEnabled(True)
            self.stop_text_btn.setEnabled(False)
            self.save_text_config_btn.setEnabled(True)

    def stop_text_generation(self):
        """停止文本生成"""
        self.log_message(self.text_log, "停止文本生成")
        self.start_text_btn.setEnabled(True)
        self.stop_text_btn.setEnabled(False)
        
    def start_feishu_operation(self):
        """开始飞书操作"""
        self.log_message(self.feishu_log, "开始飞书管理操作...")
        # 在新线程中执行
        thread = threading.Thread(target=self.run_feishu_operation)
        thread.daemon = True
        thread.start()
        
    def run_feishu_operation(self):
        """运行飞书操作"""
        try:
            # 切换到飞书管理目录并执行
            cwd = os.getcwd()
            os.chdir("2_飞书管理")
            # 修复编码问题，明确指定encoding为utf-8
            result = subprocess.run([sys.executable, "main.py"], 
                                  capture_output=True, text=True, encoding='utf-8', timeout=300)
            self.log_message(self.feishu_log, result.stdout)
            if result.stderr:
                self.log_message(self.feishu_log, f"错误: {result.stderr}", "error")
            os.chdir(cwd)
        except Exception as e:
            self.log_message(self.feishu_log, f"执行出错: {str(e)}", "error")
            
    def start_comfyui(self):
        """启动ComfyUI"""
        self.log_message(self.comfyui_log, "启动ComfyUI...")
        self.comfyui_status_label.setText("状态: 启动中")
        self.comfyui_status_label.setStyleSheet("color: orange; font-weight: bold;")
        
        # 在新线程中执行
        thread = threading.Thread(target=self.run_comfyui_start)
        thread.daemon = True
        thread.start()
        
    def run_comfyui_start(self):
        """运行ComfyUI启动"""
        try:
            # 切换到ComfyUI启动目录并执行
            cwd = os.getcwd()
            os.chdir("3_1启动comfyui")
            # 修复编码问题，明确指定encoding为utf-8
            result = subprocess.run([sys.executable, "A0启动comfyuiv2.0.py"], 
                                  capture_output=True, text=True, encoding='utf-8', timeout=300)
            self.log_message(self.comfyui_log, result.stdout)
            if result.stderr:
                self.log_message(self.comfyui_log, f"错误: {result.stderr}", "error")
            self.comfyui_status_label.setText("状态: 运行中")
            self.comfyui_status_label.setStyleSheet("color: green; font-weight: bold;")
            os.chdir(cwd)
        except Exception as e:
            self.log_message(self.comfyui_log, f"执行出错: {str(e)}", "error")
            self.comfyui_status_label.setText("状态: 启动失败")
            self.comfyui_status_label.setStyleSheet("color: red; font-weight: bold;")
            
    def stop_comfyui(self):
        """停止ComfyUI"""
        self.log_message(self.comfyui_log, "停止ComfyUI")
        self.comfyui_status_label.setText("状态: 已停止")
        self.comfyui_status_label.setStyleSheet("color: red; font-weight: bold;")
        
    def refresh_comfyui_status(self):
        """刷新ComfyUI状态"""
        self.log_message(self.comfyui_log, "刷新ComfyUI状态...")
        # 这里应该实现实际的状态检查逻辑
        self.comfyui_status_label.setText("状态: 未知")
        self.comfyui_status_label.setStyleSheet("color: gray; font-weight: bold;")
        
    def start_image_generation(self):
        """开始图像生成"""
        self.log_message(self.image_log, "开始图像生成...")
        # 在新线程中执行
        thread = threading.Thread(target=self.run_image_generation)
        thread.daemon = True
        thread.start()
        
    def run_image_generation(self):
        """运行图像生成"""
        try:
            # 切换到图像生成目录并执行
            cwd = os.getcwd()
            os.chdir("3_2图像生成")
            # 修复编码问题，明确指定encoding为utf-8
            result = subprocess.run([sys.executable, "main.py"], 
                                  capture_output=True, text=True, encoding='utf-8', timeout=300)
            self.log_message(self.image_log, result.stdout)
            if result.stderr:
                self.log_message(self.image_log, f"错误: {result.stderr}", "error")
            os.chdir(cwd)
        except Exception as e:
            self.log_message(self.image_log, f"执行出错: {str(e)}", "error")
            
    def start_data_processing(self):
        """开始数据处理"""
        self.log_message(self.data_log, "开始数据处理...")
        # 在新线程中执行
        thread = threading.Thread(target=self.run_data_processing)
        thread.daemon = True
        thread.start()
        
    def run_data_processing(self):
        """运行数据处理"""
        try:
            # 切换到数据整理目录并执行
            cwd = os.getcwd()
            os.chdir("4_数据整理")
            # 修复编码问题，明确指定encoding为utf-8
            result = subprocess.run([sys.executable, "main.py"], 
                                  capture_output=True, text=True, encoding='utf-8', timeout=300)
            self.log_message(self.data_log, result.stdout)
            if result.stderr:
                self.log_message(self.data_log, f"错误: {result.stderr}", "error")
            os.chdir(cwd)
        except Exception as e:
            self.log_message(self.data_log, f"执行出错: {str(e)}", "error")
            
    def browse_excel_file(self):
        """浏览Excel文件"""
        file_path, _ = QFileDialog.getOpenFileName(self, "选择Excel文件", "", "Excel Files (*.xlsx *.xls)")
        if file_path:
            self.excel_path_edit.setText(file_path)
            
    def browse_image_directory(self):
        """浏览图片目录"""
        dir_path = QFileDialog.getExistingDirectory(self, "选择图片目录")
        if dir_path:
            self.image_dir_edit.setText(dir_path)
            
    def browse_prompt_file(self):
        """浏览提示词文件"""
        file_path, _ = QFileDialog.getOpenFileName(self, "选择提示词文件", "", "Text Files (*.txt);;All Files (*)")
        if file_path:
            self.prompt_file_edit.setText(file_path)
            
    def browse_json_directory(self):
        """浏览JSON文件目录"""
        dir_path = QFileDialog.getExistingDirectory(self, "选择JSON文件目录")
        if dir_path:
            # 这里应该将目录路径用于飞书管理功能
            self.log_message(self.feishu_log, f"已选择目录: {dir_path}")
            
    def browse_json_directory_data(self):
        """浏览数据整理的JSON文件目录"""
        dir_path = QFileDialog.getExistingDirectory(self, "选择JSON文件目录")
        if dir_path:
            # 这里应该将目录路径用于数据整理功能
            self.log_message(self.data_log, f"已选择目录: {dir_path}")
            
    def start_bulk_listing(self):
        """开始批量上架"""
        self.log_message(self.bulk_log, "开始批量上架...")
        self.start_bulk_btn.setEnabled(False)
        self.stop_bulk_btn.setEnabled(True)
        
        # 在新线程中执行
        thread = threading.Thread(target=self.run_bulk_listing)
        thread.daemon = True
        thread.start()
        
    def run_bulk_listing(self):
        """运行批量上架"""
        try:
            # 切换到批量上架目录并执行
            cwd = os.getcwd()
            os.chdir("5_批量上架")
            # 修复编码问题，明确指定encoding为utf-8
            result = subprocess.run([sys.executable, "main.py"], 
                                  capture_output=True, text=True, encoding='utf-8', timeout=300)
            self.log_message(self.bulk_log, result.stdout)
            if result.stderr:
                self.log_message(self.bulk_log, f"错误: {result.stderr}", "error")
            os.chdir(cwd)
        except Exception as e:
            self.log_message(self.bulk_log, f"执行出错: {str(e)}", "error")
        finally:
            self.start_bulk_btn.setEnabled(True)
            self.stop_bulk_btn.setEnabled(False)
            
    def stop_bulk_listing(self):
        """停止批量上架"""
        self.log_message(self.bulk_log, "停止批量上架")
        self.start_bulk_btn.setEnabled(True)
        self.stop_bulk_btn.setEnabled(False)
        
    def start_price_monitoring(self):
        """开始价格监控"""
        self.log_message(self.price_log, "开始价格监控...")
        self.start_price_btn.setEnabled(False)
        self.stop_price_btn.setEnabled(True)
        
        # 在新线程中执行
        thread = threading.Thread(target=self.run_price_monitoring)
        thread.daemon = True
        thread.start()
        
    def run_price_monitoring(self):
        """运行价格监控"""
        try:
            # 切换到核价监控目录并执行
            cwd = os.getcwd()
            os.chdir("6_核价监控")
            # 检查是否有main.py，否则尝试执行temuhejia.py
            if os.path.exists("main.py"):
                # 修复编码问题，明确指定encoding为utf-8
                result = subprocess.run([sys.executable, "main.py"], 
                                      capture_output=True, text=True, encoding='utf-8', timeout=300)
            else:
                # 修复编码问题，明确指定encoding为utf-8
                result = subprocess.run([sys.executable, "temuhejia.py"], 
                                      capture_output=True, text=True, encoding='utf-8', timeout=300)
                
            self.log_message(self.price_log, result.stdout)
            if result.stderr:
                self.log_message(self.price_log, f"错误: {result.stderr}", "error")
            os.chdir(cwd)
        except Exception as e:
            self.log_message(self.price_log, f"执行出错: {str(e)}", "error")
        finally:
            self.start_price_btn.setEnabled(True)
            self.stop_price_btn.setEnabled(False)
            
    def stop_price_monitoring(self):
        """停止价格监控"""
        self.log_message(self.price_log, "停止价格监控")
        self.start_price_btn.setEnabled(True)
        self.stop_price_btn.setEnabled(False)
        
    def log_message(self, log_widget, message, level="info"):
        """记录日志消息"""
        if level == "error":
            formatted_message = f"<span style='color:red; font-weight:bold'>[错误] {message}</span>"
        elif level == "warning":
            formatted_message = f"<span style='color:orange; font-weight:bold'>[警告] {message}</span>"
        else:
            formatted_message = f"<span style='color:black'>[信息] {message}</span>"
            
        log_widget.append(formatted_message)
        log_widget.moveCursor(QTextCursor.End)


def main():
    """主函数"""
    app = QApplication(sys.argv)
    app.setStyle('Fusion')  # 使用现代化的界面风格
    
    # 创建并显示主窗口
    window = MainControllerGUI()
    window.show()
    
    # 运行应用
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()