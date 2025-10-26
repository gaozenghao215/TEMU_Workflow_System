"""
TEMU自动上架系统 - 浏览器管理模块
该模块负责浏览器实例的初始化、配置和管理，包括驱动设置、登录状态检查和Cookie管理等功能
"""

import os
import time
import json
import logging
import subprocess
import shutil
import sys
from datetime import datetime

# PyQt5相关导入
from PyQt5.QtCore import QThread, pyqtSignal

# Selenium相关导入
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.webdriver.chrome.options import Options

# WebDriver Manager相关导入
from webdriver_manager.chrome import ChromeDriverManager
from webdriver_manager.core.os_manager import ChromeType
from webdriver_manager.core.download_manager import WDMDownloadManager
from webdriver_manager.core.http import HttpClient

# 添加国内镜像支持的自定义下载管理器
class ChinaMirrorHttpClient(HttpClient):
    """国内镜像下载客户端，用于从国内镜像源下载ChromeDriver"""
    
    def __init__(self):
        super().__init__()
        # 国内镜像源列表，按优先级排序
        self.mirrors = [
            "https://registry.npmmirror.com/-/binary/chromedriver",  # npmmirror镜像源
            "https://npm.taobao.org/mirrors/chromedriver",           # 淘宝镜像源
            "https://cdn.npmmirror.com/binaries/chromedriver"        # 阿里镜像源
        ]
        self.base_url = "https://chromedriver.storage.googleapis.com"
    
    def get(self, url, **kwargs):
        """重写get方法，优先使用国内镜像"""
        # 如果已经是镜像地址，则直接使用
        if any(mirror in url for mirror in self.mirrors):
            logging.info(f"直接使用镜像地址: {url}")
            return super().get(url, **kwargs)
        
        # 如果是ChromeDriver的官方地址，则尝试替换为国内镜像
        if self.base_url in url:
            # 尝试使用国内镜像源
            for mirror in self.mirrors:
                # 正确构建镜像URL
                if "registry.npmmirror.com" in mirror:
                    # npmmirror的特殊处理: 保持原始路径结构
                    mirror_url = url.replace(self.base_url, mirror)
                elif "cdn.npmmirror.com" in mirror:
                    # cdn.npmmirror.com的处理
                    mirror_url = url.replace(self.base_url, mirror)
                else:
                    # 其他镜像源的处理 (如淘宝镜像)
                    path = url.replace(self.base_url, "")
                    mirror_url = mirror + path
                
                try:
                    logging.info(f"尝试从镜像源下载: {mirror_url}")
                    response = super().get(mirror_url, **kwargs)
                    if response.ok:
                        logging.info(f"成功从镜像源下载: {mirror_url}")
                        return response
                    else:
                        logging.warning(f"从镜像源 {mirror_url} 下载失败，状态码: {response.status_code}")
                except Exception as e:
                    logging.warning(f"从镜像源 {mirror_url} 下载失败: {str(e)}")
                    continue
            
            # 如果所有镜像都失败，回退到原始地址
            logging.warning("所有镜像源都不可用，回退到原始地址")
        
        return super().get(url, **kwargs)


class BrowserManager(QThread):
    """
    浏览器管理器类
    继承自QThread，负责在单独线程中管理浏览器实例的生命周期
    包括浏览器启动、登录状态管理、Cookie持久化等功能
    """
    
    # 定义信号
    log_signal = pyqtSignal(str, str)     # 日志信号：内容，级别
    status_signal = pyqtSignal(str)       # 状态更新信号
    finished = pyqtSignal()               # 完成信号
    
    # 全局浏览器实例（用于实现单例模式）
    _instance = None
    _driver = None
    
    def __init__(self, config_manager):
        """初始化浏览器管理器
        
        Args:
            config_manager: 配置管理器实例，用于读取和保存配置信息
        """
        super().__init__()
        self.config_manager = config_manager
        self.driver = None
        self._is_running = False  # 添加运行状态标志
        
    @classmethod
    def get_instance(cls, config_manager):
        """获取BrowserManager单例实例"""
        if cls._instance is None:
            cls._instance = cls(config_manager)
        return cls._instance
        
    @classmethod
    def get_driver(cls):
        """获取全局浏览器驱动实例"""
        return cls._driver
        
    @classmethod
    def has_active_driver(cls):
        """检查是否存在活跃的浏览器驱动实例"""
        return cls._driver is not None
        
    @classmethod
    def quit_driver(cls):
        """关闭全局浏览器驱动实例"""
        if cls._driver:
            try:
                cls._driver.quit()
            except:
                pass
            cls._driver = None
            
    def isRunning(self):
        """检查浏览器是否正在运行"""
        return self._is_running
    
    def run(self):
        """线程主函数
        执行浏览器初始化、页面加载和登录状态检查等操作
        """
        try:
            self.log("正在启动浏览器...", "info")
            self.status_signal.emit("启动浏览器")
            
            if self.setup_driver():
                self.log("浏览器启动成功", "info")
                self.status_signal.emit("浏览器已启动")
                
                # 记录浏览器启动后的窗口句柄信息
                self.log(f"浏览器启动后窗口句柄数量: {len(self.driver.window_handles) if self.driver else 'N/A'}", "debug")
                if self.driver and self.driver.window_handles:
                    self.log(f"当前窗口句柄列表: {self.driver.window_handles}", "debug")
                
                # 获取目标URL
                target_url = "https://www.dianxiaomi.com/web/popTemu/add"
                
                # 检查是否有打开的窗口/标签页
                if self.driver.window_handles:
                    # 切换到第一个标签页
                    self.driver.switch_to.window(self.driver.window_handles[0])
                    current_url = self.driver.current_url
                    
                    self.log(f"当前活动窗口URL: {current_url}", "debug")
                    self.log(f"当前窗口句柄: {self.driver.current_window_handle}", "debug")
                    
                    # 只有当当前页面不是目标页面时才导航到目标页面
                    if target_url not in current_url:
                        self.log("正在打开新增产品页面...", "info")
                        self.driver.get(target_url)
                        self.log("已打开新增产品页面", "info")
                        self.log(f"打开页面后窗口句柄数量: {len(self.driver.window_handles)}", "debug")
                        self.log(f"打开页面后窗口句柄列表: {self.driver.window_handles}", "debug")
                    else:
                        self.log("目标页面已打开", "info")
                else:
                    # 如果没有打开的窗口，则导航到目标页面
                    self.log("正在打开新增产品页面...", "info")
                    self.driver.get(target_url)
                    self.log("已打开新增产品页面", "info")
                    self.log(f"打开页面后窗口句柄数量: {len(self.driver.window_handles)}", "debug")
                    self.log(f"打开页面后窗口句柄列表: {self.driver.window_handles}", "debug")
                
                self.status_signal.emit("已打开页面")
                
                # 检查登录状态
                self.log("正在检查登录状态...", "info")
                if self.check_login_status():
                    self.log("用户已登录", "info")
                    self.status_signal.emit("用户已登录")
                else:
                    self.log("等待用户登录...", "info")
                    self.status_signal.emit("等待用户登录")
                    self.wait_for_login()
                    
                # 保存cookies
                self.save_cookies()
                
            else:
                self.log("浏览器启动失败", "error")
                self.status_signal.emit("浏览器启动失败")
                
        except Exception as e:
            self.log(f"浏览器管理出错: {str(e)}", "error")
            self.status_signal.emit(f"出错: {str(e)}")
        finally:
            # 不再在finally块中关闭浏览器，而是保持浏览器实例活跃
            self._is_running = False
            self.finished.emit()
    
    # ==================== Chrome版本检测方法 ====================
    
    def get_chrome_version(self):
        """获取Chrome浏览器版本
        
        Returns:
            str: Chrome版本号，如果获取失败返回None
        """
        try:
            self.log("正在检测Chrome浏览器版本...", "info")
            
            # Windows系统下的Chrome默认安装路径
            windows_paths = [
                #"C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",           # 64位系统默认安装路径
                #"C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe",     # 32位程序在64位系统上的安装路径
                # os.path.expandvars("%LOCALAPPDATA%\\Google\\Chrome\\Application\\chrome.exe"),  # 用户本地应用数据路径
                #os.path.expandvars("%ProgramFiles%\\Google\\Chrome\\Application\\chrome.exe"),  # 程序文件路径（环境变量展开）
                # os.path.expandvars("%ProgramFiles(x86)%\\Google\\Chrome\\Application\\chrome.exe") # 32位程序文件路径（环境变量展开）
            ]
            
            # 尝试不同的方式获取Chrome版本
            chrome_paths = []
            
            # 添加Windows特定路径
            if sys.platform == "win32":
                chrome_paths.extend(windows_paths)
            
            # 添加常见的Chrome命令
            chrome_paths.extend(["google-chrome", "chrome", "google-chrome-stable"])
            
            for chrome_path in chrome_paths:
                try:
                    self.log(f"尝试通过路径获取Chrome版本: {chrome_path}", "debug")
                    # 检查路径是否存在（对于文件路径）
                    if os.path.exists(chrome_path):
                        result = subprocess.run([chrome_path, "--version"], 
                                              capture_output=True, text=True, timeout=10)
                    else:
                        # 尝试在PATH中查找命令
                        result = subprocess.run([chrome_path, "--version"], 
                                              capture_output=True, text=True, timeout=10)
                    
                    if result.returncode == 0:
                        version_line = result.stdout.strip()
                        self.log(f"Chrome版本信息输出: {version_line}", "debug")
                        # 提取版本号 (例如: Google Chrome 141.0.7390.108)
                        import re
                        # 使用正则表达式匹配版本号格式 x.x.x.x
                        version_match = re.search(r'(\d+\.\d+\.\d+\.\d+)', version_line)
                        if version_match:
                            version = version_match.group(1)
                            self.log(f"成功检测到Chrome版本: {version}", "info")
                            return version
                        else:
                            # 尝试其他可能的版本格式
                            version_parts = version_line.split()
                            for part in version_parts:
                                if '.' in part and part.replace('.', '').isdigit():
                                    self.log(f"成功检测到Chrome版本: {part}", "info")
                                    return part
                except FileNotFoundError:
                    self.log(f"路径不存在: {chrome_path}", "debug")
                    continue
                except subprocess.TimeoutExpired:
                    self.log(f"获取Chrome版本超时: {chrome_path}", "warning")
                    continue
                except Exception as e:
                    self.log(f"通过 {chrome_path} 获取Chrome版本时出错: {str(e)}", "debug")
                    continue
            
            # 如果上述方法都失败，尝试使用注册表方式（仅限Windows）
            if sys.platform == "win32":
                try:
                    self.log("尝试通过Windows注册表获取Chrome版本...", "info")
                    import winreg
                    try:
                        # 打开Chrome的注册表项
                        reg_key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, 
                                                r"Software\Google\Chrome\BLBeacon")
                        version, _ = winreg.QueryValueEx(reg_key, "version")
                        winreg.CloseKey(reg_key)
                        self.log(f"通过注册表成功检测到Chrome版本: {version}", "info")
                        return version
                    except FileNotFoundError:
                        # 尝试另一个可能的注册表位置
                        try:
                            reg_key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, 
                                                    r"SOFTWARE\Google\Chrome\Application")
                            version, _ = winreg.QueryValueEx(reg_key, "version")
                            winreg.CloseKey(reg_key)
                            self.log(f"通过注册表成功检测到Chrome版本: {version}", "info")
                            return version
                        except FileNotFoundError:
                            self.log("在注册表中未找到Chrome版本信息", "warning")
                except Exception as e:
                    self.log(f"通过注册表获取Chrome版本时出错: {str(e)}", "warning")
            
            self.log("无法获取Chrome版本信息，将使用最新版本的ChromeDriver", "warning")
            return None
        except Exception as e:
            self.log(f"获取Chrome版本时出错: {str(e)}", "warning")
            return None

    # ==================== ChromeDriver版本检测方法 ====================
    
    def get_chromedriver_version(self, driver_path):
        """获取ChromeDriver版本
        
        Args:
            driver_path (str): ChromeDriver可执行文件路径
            
        Returns:
            str or None: ChromeDriver版本号，获取失败返回None
        """
        self.log(f"正在检测ChromeDriver版本: {driver_path}", "info")
        
        try:
            result = subprocess.run([driver_path, '--version'], capture_output=True, text=True)
            if result.stdout:
                # 输出格式如 "ChromeDriver 120.0.6099.71 (c8955cf149b05c8f867dc3a7b19ab4295be21a2d)"
                version_str = result.stdout.strip()
                # 提取版本号部分
                version = version_str.split()[1]  # 第二个词是版本号
                self.log(f"检测到ChromeDriver版本: {version}", "info")
                return version
            else:
                self.log("无法获取ChromeDriver版本信息", "warning")
                return None
        except Exception as e:
            self.log(f"获取ChromeDriver版本失败: {str(e)}", "warning")
            return None

    def check_version_compatibility(self, chrome_version, driver_version):
        """检查Chrome和ChromeDriver版本兼容性
        
        Args:
            chrome_version (str): Chrome版本号
            driver_version (str): ChromeDriver版本号
            
        Returns:
            bool: 版本兼容返回True，否则返回False
        """
        if not chrome_version or not driver_version:
            self.log("无法获取完整版本信息，跳过版本检查", "warning")
            return True  # 无法检查时默认认为兼容
            
        try:
            # 只比较主版本号（第一个数字）
            chrome_major = chrome_version.split('.')[0]
            driver_major = driver_version.split('.')[0]
            
            if chrome_major == driver_major:
                self.log(f"版本兼容: Chrome {chrome_version} 与 ChromeDriver {driver_version}", "info")
                return True
            else:
                self.log(f"版本不兼容: Chrome {chrome_version} 与 ChromeDriver {driver_version}", "error")
                return False
        except Exception as e:
            self.log(f"版本兼容性检查出错: {str(e)}", "warning")
            return True  # 检查出错时默认认为兼容

    # ==================== ChromeDriver查找和下载方法 ====================
    
    def find_local_chromedriver(self):
        """查找本地ChromeDriver
        
        Returns:
            str or None: 找到的ChromeDriver路径，未找到返回None
        """
        self.log("开始检查本地ChromeDriver...", "info")
        
        # 检查系统PATH中的chromedriver
        self.log("正在检查系统PATH中的ChromeDriver...", "info")
        chromedriver_path = shutil.which("chromedriver")
        if chromedriver_path:
            self.log(f"在系统PATH中找到ChromeDriver: {chromedriver_path}", "info")
            return chromedriver_path
        else:
            self.log("在系统PATH中未找到ChromeDriver", "info")
        
        # 检查项目目录中的chromedriver
        self.log("正在检查项目目录中的ChromeDriver...", "info")
        project_chromedriver = os.path.join(os.path.dirname(__file__), "chromedriver.exe" if sys.platform == "win32" else "chromedriver")
        if os.path.exists(project_chromedriver):
            self.log(f"在项目目录中找到ChromeDriver: {project_chromedriver}", "info")
            return project_chromedriver
        else:
            self.log(f"在项目目录中未找到ChromeDriver: {project_chromedriver}", "info")
            
        # 检查常见的缓存目录
        self.log("正在检查常见的缓存目录...", "info")
        home_dir = os.path.expanduser("~")
        # webdriver-manager和其他工具的默认缓存路径
        cache_paths = [
            os.path.join(home_dir, ".wdm", "drivers", "chromedriver"),      # webdriver-manager默认缓存路径
            os.path.join(home_dir, ".cache", "selenium"),                   # selenium默认缓存路径
            os.path.join(os.getcwd(), ".wdm", "drivers", "chromedriver")    # 当前工作目录下的webdriver-manager缓存路径
        ]
        
        found_drivers = []
        for cache_path in cache_paths:
            self.log(f"正在检查缓存目录: {cache_path}", "info")
            if os.path.exists(cache_path):
                # 在缓存目录中查找所有chromedriver
                for root, dirs, files in os.walk(cache_path):
                    for file in files:
                        if file.lower().startswith("chromedriver") and not file.endswith(".zip"):
                            chromedriver_path = os.path.join(root, file)
                            self.log(f"在缓存目录中找到ChromeDriver: {chromedriver_path}", "info")
                            found_drivers.append(chromedriver_path)
                if not found_drivers:
                    self.log(f"在缓存目录 {cache_path} 中未找到ChromeDriver可执行文件", "info")
            else:
                self.log(f"缓存目录不存在: {cache_path}", "info")
        
        # 如果找到多个版本，尝试找到最合适的版本
        if found_drivers:
            self.log(f"总共找到 {len(found_drivers)} 个ChromeDriver版本", "info")
            # 获取Chrome版本
            chrome_version = self.get_chrome_version()
            if chrome_version:
                # 尝试找到匹配的ChromeDriver版本
                major_version = chrome_version.split('.')[0]
                self.log(f"正在寻找匹配Chrome主版本 {major_version} 的ChromeDriver", "info")
                
                # 优先选择主版本号匹配的
                matching_drivers = []
                for driver_path in found_drivers:
                    # 检查路径中是否包含主版本号
                    if f"{os.sep}{major_version}" in driver_path or f"chromedriver{os.sep}win64{os.sep}{major_version}" in driver_path:
                        matching_drivers.append(driver_path)
                        self.log(f"找到主版本匹配的ChromeDriver: {driver_path}", "info")
                
                if matching_drivers:
                    # 返回第一个匹配的版本（通常是最新的匹配版本）
                    selected_driver = matching_drivers[0]
                    self.log(f"选择主版本匹配的ChromeDriver: {selected_driver}", "info")
                    return selected_driver
                else:
                    self.log(f"未找到主版本 {major_version} 匹配的ChromeDriver", "warning")
            
            # 如果没有找到精确匹配的，返回最新的（最后一个）
            selected_driver = found_drivers[-1]
            self.log(f"未找到精确匹配版本，选择最新版本: {selected_driver}", "info")
            return selected_driver
        
        self.log("在所有检查位置均未找到合适的ChromeDriver", "info")
        return None
    
    def setup_driver(self):
        """初始化并配置浏览器驱动
        
        Returns:
            bool: 驱动初始化成功返回True，否则返回False
        """
        try:
            # 检查是否已经存在活跃的浏览器实例
            if BrowserManager.has_active_driver():
                self.log("使用已存在的浏览器实例", "info")
                self.driver = BrowserManager.get_driver()
                return True
                
            # 配置Chrome选项
            self.log("正在配置Chrome浏览器选项...", "info")
            chrome_options = Options()
            chrome_options.add_argument("--start-maximized")                 # 最大化窗口
            chrome_options.add_argument("--disable-infobars")                # 禁用信息栏
            chrome_options.add_argument("--disable-extensions")              # 禁用扩展
            chrome_options.add_argument("--no-proxy-server")                 # 不使用代理服务器
            chrome_options.add_argument("--proxy-server=''")                 # 设置空代理服务器
            chrome_options.add_argument("--proxy-bypass-list=*")             # 绕过所有代理设置
            chrome_options.add_argument("--disable-web-security")            # 禁用网络安全限制
            chrome_options.add_argument("--disable-features=VizDisplayCompositor")  # 禁用影响渲染的功能
            chrome_options.add_argument("--disable-features=IsolateOrigins,site-per-process")  # 禁用站点隔离特性
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])  # 禁用自动化提示
            chrome_options.add_experimental_option('prefs', {
                'download.default_directory': os.path.abspath('downloads'),  # 设置下载目录为项目目录下的downloads文件夹
                'download.prompt_for_download': False,                       # 禁用下载提示
                'download.directory_upgrade': True,                          # 自动创建下载目录
                'safebrowsing.enabled': True                                 # 启用安全浏览
            })
            
            # 禁用SSL验证以解决证书问题
            os.environ['WDM_SSL_VERIFY'] = '0'
            
            driver_path = None
            # 获取Chrome版本信息
            chrome_version = self.get_chrome_version()
            if chrome_version:
                self.log(f"当前Chrome浏览器版本: {chrome_version}", "info")
                major_version = chrome_version.split('.')[0]
                self.log(f"需要匹配的ChromeDriver主版本: {major_version}", "info")
            else:
                self.log("无法获取Chrome浏览器版本，将尝试使用最新版本的ChromeDriver", "warning")
            
            # 尝试使用本地找到的ChromeDriver
            self.log("正在检查本地ChromeDriver...", "info")
            local_driver_path = self.find_local_chromedriver()
            
            if local_driver_path:
                self.log(f"使用本地ChromeDriver: {local_driver_path}", "info")
                driver_path = local_driver_path
            else:
                # 本地未找到，尝试从Google官方源下载
                self.log("正在尝试从Google官方源下载ChromeDriver...", "info")
                self.log("Google官方源地址: https://chromedriver.storage.googleapis.com/", "info")
                try:
                    driver_path = ChromeDriverManager().install()
                    self.log(f"从Google官方源成功下载ChromeDriver: {driver_path}", "info")
                except Exception as e:
                    self.log(f"从Google官方源下载ChromeDriver失败: {str(e)}", "warning")
                    # Google官方源失败，则尝试国内镜像源
                    self.log("正在尝试从国内镜像源下载ChromeDriver...", "info")
                    self.log("国内镜像源地址列表:", "info")
                    self.log("1. npmmirror: https://registry.npmmirror.com/-/binary/chromedriver", "info")
                    self.log("2. 淘宝镜像: https://npm.taobao.org/mirrors/chromedriver", "info")
                    self.log("3. 阿里镜像: https://cdn.npmmirror.com/binaries/chromedriver", "info")
                    try:
                        http_client = ChinaMirrorHttpClient()
                        download_manager = WDMDownloadManager(http_client)
                        driver_path = ChromeDriverManager(
                            download_manager=download_manager
                        ).install()
                        self.log(f"从国内镜像源成功下载ChromeDriver: {driver_path}", "info")
                    except Exception as e:
                        # 如果所有自动下载都失败，则提示手动下载
                        self.log(f"从国内镜像源下载ChromeDriver失败: {str(e)}", "error")
                        error_msg = (
                            "无法自动下载ChromeDriver，请手动下载并放置到指定位置。\n"
                            "1. 访问ChromeDriver下载页面: https://chromedriver.chromium.org/\n"
                            "2. 根据您的Chrome浏览器版本下载对应的ChromeDriver\n"
                            f"3. 您的Chrome浏览器版本是: {chrome_version if chrome_version else '未知'}\n"
                            "4. 将下载的文件放置到项目目录下或系统PATH路径中\n"
                            "5. 重启程序"
                        )
                        self.log(error_msg, "error")
                        raise Exception("ChromeDriver下载失败，请手动下载")
            
            # 创建浏览器服务
            self.log("正在创建浏览器服务...", "info")
            service = Service(driver_path)
            
            # 启动浏览器 - 使用标准的webdriver.Chrome而不是undetected_chromedriver
            self.log("正在启动Chrome浏览器...", "info")
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            BrowserManager._driver = self.driver  # 保存为全局实例
            self.log("Chrome浏览器启动成功", "info")
            self.log(f"浏览器实例创建完成，当前窗口句柄数量: {len(self.driver.window_handles) if self.driver else 'N/A'}", "debug")
            
            # 尝试加载cookies
            self.log("正在加载保存的登录信息...", "info")
            self.load_cookies()
            
            return True
        except Exception as e:
            error_msg = str(e)
            # 检查是否是版本不匹配错误
            if "This version of ChromeDriver only supports Chrome version" in error_msg:
                self.log("检测到Chrome和ChromeDriver版本不匹配，正在尝试自动解决...", "warning")
                # 提取需要的ChromeDriver版本
                import re
                match = re.search(r"only supports Chrome version (\d+)", error_msg)
                required_version = match.group(1) if match else "未知"
                
                self.log(f"当前Chrome浏览器需要ChromeDriver主版本: {required_version}", "info")
                self.log("请访问以下地址下载匹配的ChromeDriver:", "info")
                self.log(f"https://chromedriver.storage.googleapis.com/index.html?path={required_version}.0/", "info")
                self.log("备用国内镜像地址:", "info")
                self.log("https://registry.npmmirror.com/binary.html?path=chromedriver/", "info")
                
                # 清除可能存在的缓存版本，强制重新下载
                try:
                    # 尝试从Google官方源下载匹配的版本
                    self.log("正在尝试下载与当前Chrome浏览器匹配的ChromeDriver...", "info")
                    driver_path = ChromeDriverManager().install()
                    self.log(f"成功下载匹配的ChromeDriver: {driver_path}", "info")
                    
                    # 重新启动浏览器
                    service = Service(driver_path)
                    self.driver = webdriver.Chrome(service=service, options=chrome_options)
                    BrowserManager._driver = self.driver  # 保存为全局实例
                    self.log("Chrome浏览器启动成功", "info")
                    self.log(f"浏览器实例重新创建完成，当前窗口句柄数量: {len(self.driver.window_handles) if self.driver else 'N/A'}", "debug")
                    
                    # 尝试加载cookies
                    self.log("正在加载保存的登录信息...", "info")
                    self.load_cookies()
                    
                    return True
                except Exception as e2:
                    self.log(f"尝试解决版本不匹配问题失败: {str(e2)}", "error")
                    # 如果还是失败，则尝试使用国内镜像源
                    try:
                        self.log("正在尝试通过国内镜像源下载匹配的ChromeDriver...", "info")
                        http_client = ChinaMirrorHttpClient()
                        download_manager = WDMDownloadManager(http_client)
                        driver_path = ChromeDriverManager(
                            download_manager=download_manager
                        ).install()
                        self.log(f"成功通过国内镜像源下载匹配的ChromeDriver: {driver_path}", "info")
                        
                        # 重新启动浏览器
                        service = Service(driver_path)
                        self.driver = webdriver.Chrome(service=service, options=chrome_options)
                        BrowserManager._driver = self.driver  # 保存为全局实例
                        self.log("Chrome浏览器启动成功", "info")
                        self.log(f"浏览器实例重新创建完成，当前窗口句柄数量: {len(self.driver.window_handles) if self.driver else 'N/A'}", "debug")
                        
                        # 尝试加载cookies
                        self.log("正在加载保存的登录信息...", "info")
                        self.load_cookies()
                        
                        return True
                    except Exception as e3:
                        self.log(f"通过国内镜像源解决版本不匹配问题也失败了: {str(e3)}", "error")
                        self.log("请手动下载匹配的ChromeDriver:", "error")
                        self.log(f"需要的ChromeDriver版本: {required_version}", "error")
                        self.log(f"下载地址: https://chromedriver.storage.googleapis.com/index.html?path={required_version}.0/", "error")
                        self.log("备用国内镜像地址: https://registry.npmmirror.com/binary.html?path=chromedriver/", "error")
                        self.log("或尝试卸载并重新安装Chrome浏览器以使用较新的稳定版本", "error")
            
            self.log(f"浏览器启动失败: {str(e)}", "error")
            return False
    
    # ==================== 登录状态管理方法 ====================
    
    def check_login_status(self):
        """检查用户登录状态
        
        Returns:
            bool: 已登录返回True，未登录返回False
        """
        try:
            # 检查页面关键元素是否存在（已登录状态）
            self.log("正在检测登录状态...", "info")
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.ID, "productProductInfo"))
            )
            self.log("检测到已登录状态", "info")
            return True
        except TimeoutException:
            # 检查是否有登录表单（未登录状态）
            try:
                login_form = self.driver.find_elements(By.ID, "loginForm")
                if login_form:
                    self.log("检测到登录表单，需要手动登录", "info")
                    return False
            except:
                pass
            
            # 检查URL是否包含登录相关路径
            current_url = self.driver.current_url
            if "login" in current_url or "signin" in current_url:
                self.log("检测到登录页面，需要手动登录", "info")
                return False
            
            # 默认认为已登录
            self.log("默认认为已登录", "info")
            return True
    
    def wait_for_login(self):
        """等待用户手动登录
        
        Returns:
            bool: 登录成功返回True，超时返回False
        """
        try:
            self.log("等待用户手动登录，最长等待5分钟...", "info")
            # 等待页面元素出现，最长等待5分钟
            WebDriverWait(self.driver, 300).until(
                EC.presence_of_element_located((By.ID, "productProductInfo"))
            )
            self.log("检测到用户已登录系统", "info")
            return True
        except TimeoutException:
            self.log("等待登录超时", "error")
            return False
    
    # ==================== Cookie管理方法 ====================
    
    def save_cookies(self):
        """保存当前浏览器cookies到配置文件
        
        Returns:
            bool: 保存成功返回True，失败返回False
        """
        try:
            cookies = self.driver.get_cookies()
            self.config_manager.set('cookies', cookies)
            self.config_manager.set('last_login', datetime.now().isoformat())
            self.log("已保存登录信息", "info")
            return True
        except Exception as e:
            self.log(f"保存cookies失败: {str(e)}", "error")
            return False
    
    def load_cookies(self):
        """从配置文件加载cookies到浏览器
        
        Returns:
            bool: 加载成功返回True，失败返回False
        """
        try:
            cookies = self.config_manager.get('cookies')
            last_login = self.config_manager.get('last_login')
            
            if cookies and last_login:
                # 检查登录是否过期（假设7天内有效）
                last_login_date = datetime.fromisoformat(last_login)
                if (datetime.now() - last_login_date).days < 7:
                    self.log("正在加载保存的登录信息...", "info")
                    # 先访问网站域名，为添加cookies做准备
                    self.driver.get("https://www.dianxiaomi.com/")
                    
                    # 添加cookies
                    for cookie in cookies:
                        # 确保domain正确
                        if 'domain' in cookie and cookie['domain']:
                            self.driver.add_cookie(cookie)
                    
                    self.log("已加载保存的登录信息", "info")
                    return True
                else:
                    self.log("登录信息已过期", "info")
            else:
                self.log("未找到保存的登录信息", "info")
        except Exception as e:
            self.log(f"加载cookies失败: {str(e)}", "error")
        
        return False
    
    # ==================== 工具方法 ====================
    
    def log(self, message, level="info"):
        """发送日志信号
        
        Args:
            message (str): 日志消息内容
            level (str): 日志级别，可选值: "info", "warning", "error", "debug"，默认为"info"
        """
        # 如果是debug级别但没有启用debug，则不发送信号
        if level == "debug":
            # 这里可以添加一个配置项来控制是否显示debug日志
            # 暂时我们先发送debug日志，便于排查问题
            pass
            
        self.log_signal.emit(message, level)
