
# -*- coding: utf-8 -*-
"""
ComfyUI自动启动与监控脚本
功能：自动启动秋叶整合包中的绘世启动器，点击"一键启动"按钮启动ComfyUI服务，并持续监控服务状态
"""

# 导入所需的标准库模块
import os                 # 用于操作系统相关功能，如路径操作、文件检查等
import time               # 用于时间相关操作，如延时、时间戳等
import subprocess         # 用于创建子进程，执行外部程序
import requests           # 用于发送HTTP请求，检查服务状态
import psutil            # 用于系统和进程监控
import signal            # 用于处理系统信号，如Ctrl+C中断
import sys               # 用于系统相关操作，如退出程序
import threading         # 用于多线程操作
from typing import Optional, List, Tuple  # 用于类型提示
from datetime import datetime             # 用于日期时间操作

# 导入pywinauto库相关模块，用于GUI自动化操作
from pywinauto.application import Application  # 用于应用程序控制
from pywinauto import timings, mouse           # 用于时间控制和鼠标操作
from pywinauto.findwindows import ElementNotFoundError  # 用于处理找不到元素的异常
from pywinauto.keyboard import send_keys       # 用于键盘输入操作

# ==================== 配置参数 ====================
# LAUNCHER_EXE: 启动器可执行文件的完整路径
# 用于指定绘世启动器的安装位置
LAUNCHER_EXE = r"D:\TEMU\ComfyUI-CustomVip\A绘世启动器.exe"

# MAIN_TITLE_KEYWORD: 主窗口标题关键词
# 用于在系统中定位绘世启动器窗口的关键词
MAIN_TITLE_KEYWORD = "绘世"

# START_BUTTON_TEXT: 启动按钮文本
# 用于在启动器界面中查找"一键启动"按钮的文本内容
START_BUTTON_TEXT = "一键启动"

# COMFYUI_URLS: ComfyUI服务地址列表
# 用于检查ComfyUI服务是否成功启动的URL地址列表
COMFYUI_URLS: List[str] = ["http://127.0.0.1:8188"]

# CONTROL_DUMP_FILE: 控件树导出文件名
# 用于调试时保存窗口控件信息的文件名
CONTROL_DUMP_FILE = "launcher_controls.txt"

# ==================== 全局状态类 ====================
# AppState: 应用状态类
# 用于存储和管理应用程序的全局状态信息
class AppState:
    # launcher_pid: 启动器进程ID
    # 存储绘世启动器的进程ID
    launcher_pid = None
    
    # app_instance: pywinauto应用程序实例
    # 存储与启动器窗口连接的应用程序实例
    app_instance = None
    
    # window_instance: 窗口实例
    # 存储启动器窗口的对象实例
    window_instance = None
    
    # is_running: 运行状态标志
    # 标识监控线程是否应该继续运行
    is_running = True
    
    # service_available: 服务可用性标志
    # 标识ComfyUI服务当前是否可用
    service_available = False
    
    # last_check: 最后检查时间
    # 记录最后一次检查服务状态的时间
    last_check = None

# 创建应用状态实例
app_state = AppState()

def log_message(message: str):
    """
    统一的日志记录函数
    功能：格式化并输出日志信息，便于调试和监控
    
    参数:
        message (str): 需要记录的日志消息
        
    返回值:
        无返回值
        
    示例:
        log_message("正在启动程序")
    """
    # 获取当前时间并格式化为字符串
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    # 输出带时间戳的日志信息
    print(f"[{timestamp}] {message}")

def find_process_pid_by_name(process_name: str) -> Optional[int]:
    """
    通过进程名查找对应的进程ID(PID)
    功能：在系统中查找指定名称的进程并返回其PID
    
    参数:
        process_name (str): 要查找的进程名称
        
    返回值:
        Optional[int]: 找到的进程ID，如果未找到则返回None
        
    示例:
        pid = find_process_pid_by_name("notepad.exe")
    """
    # 遍历所有正在运行的进程
    for proc in psutil.process_iter(['pid', 'name']):
        try:
            # 检查进程名称是否匹配（不区分大小写）
            # 使用in操作符而不是==，可以匹配部分名称
            if process_name.lower() in proc.info['name'].lower():
                # 返回找到的进程PID
                return proc.info['pid']
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            # 处理可能的异常情况（进程不存在、访问被拒绝、僵尸进程）
            # 这些异常不需要特殊处理，继续检查下一个进程
            pass
    # 如果未找到匹配的进程，返回None
    return None

def wait_any_http_ok(urls: List[str], timeout: int = 5) -> Optional[str]:
    """
    检查给定URL列表中的任何一个是否可以正常访问（HTTP 200状态）
    功能：通过HTTP请求检查服务是否可用
    
    参数:
        urls (List[str]): 需要检查的URL列表
        timeout (int): 请求超时时间（秒），默认为5秒
        
    返回值:
        Optional[str]: 第一个可访问的URL，如果没有可访问的URL则返回None
        
    示例:
        url = wait_any_http_ok(["http://127.0.0.1:8188"])
    """
    # 遍历所有URL进行检查
    for url in urls:
        try:
            # 发送GET请求检查服务是否可用
            # timeout参数设置请求超时时间
            r = requests.get(url, timeout=2)
            # 如果HTTP状态码为200，表示服务可用
            if r.status_code == 200:
                return url
        except Exception:
            # 忽略网络异常，继续检查下一个URL
            pass
    # 如果所有URL都不可访问，返回None
    return None

def dump_control_tree(window, dump_file: str) -> None:
    """
    导出窗口控件树到文件，用于调试目的
    功能：将窗口中所有控件的信息保存到文件中，便于分析界面结构
    
    参数:
        window: pywinauto窗口对象
        dump_file (str): 输出文件路径
        
    返回值:
        无返回值
        
    示例:
        dump_control_tree(window, "controls.txt")
    """
    try:
        # 打开文件准备写入控件信息
        # 使用utf-8编码确保中文字符正确保存
        with open(dump_file, "w", encoding="utf-8") as f:
            # 写入文件头标识
            f.write("=== 控件树 ===\n")
            # 遍历窗口的所有子控件
            for ctrl in window.descendants():
                try:
                    # 获取控件信息并写入文件
                    info = ctrl.element_info
                    f.write(f"{info.control_type} | name='{info.name}' | auto_id='{getattr(info, 'automation_id', '')}'\n")
                except Exception:
                    # 忽略单个控件获取信息时的异常
                    continue
        log_message(f"控件树已导出: {dump_file}")
    except Exception as e:
        log_message(f"导出控件树失败: {e}")

def _bring_to_front(win) -> None:
    """
    将指定窗口置于前台
    功能：将目标窗口恢复并设置为焦点窗口
    
    参数:
        win: pywinauto窗口对象
        
    返回值:
        无返回值
    """
    try:
        # 如果窗口有restore方法（即最小化状态），则恢复窗口
        if hasattr(win, "restore"):
            win.restore()
        # 设置窗口焦点
        win.set_focus()
    except Exception:
        # 忽略窗口操作异常
        pass

def _click_robust_with_retry(ctrl) -> bool:
    """
    使用click_input方法点击控件两次，提高点击成功率
    功能：通过双击机制提高GUI控件点击的可靠性
    
    参数:
        ctrl: pywinauto控件对象
        
    返回值:
        bool: 点击是否成功
    """
    try:
        log_message("使用click_input方法点击按钮")
        start_time = time.time()
        
        # 优化点击策略：先确保控件可见并准备好
        try:
            # 确保控件可见
            if hasattr(ctrl, 'set_focus'):
                ctrl.set_focus()
        except Exception as e:
            log_message(f"设置控件焦点失败: {e}")
        
        # 执行点击操作
        ctrl.click_input()
        
        # 短暂延迟后第二次点击，确保操作生效
        time.sleep(0.3)  # 减少延迟时间以提高速度
        ctrl.click_input()
        
        end_time = time.time()
        log_message(f"按钮点击完成，耗时: {end_time - start_time:.2f}秒")
        return True
    except Exception as e:
        log_message(f"click_input方法失败: {e}")
        # 备用方案：尝试使用invoke_pattern
        try:
            log_message("尝试使用invoke_pattern方法")
            if hasattr(ctrl, 'invoke'):
                ctrl.invoke()
                time.sleep(0.3)
                ctrl.invoke()
                log_message("invoke_pattern方法执行成功")
                return True
        except Exception as invoke_e:
            log_message(f"invoke_pattern方法也失败: {invoke_e}")
        return False

def _find_start_button(win, button_text: str):
    """
    在窗口中查找启动按钮控件
    功能：根据文本内容在窗口中查找指定的按钮控件
    
    参数:
        win: pywinauto窗口对象
        button_text (str): 按钮文本内容
        
    返回值:
        控件对象或None
    """
    # 创建列表存储找到的按钮
    start_buttons = []
    try:
        log_message(f"开始查找按钮: {button_text}")
        start_time = time.time()
        
        # 优化查找策略：先尝试直接通过标题查找按钮
        try:
            # 尝试直接查找按钮控件（更快的方法）
            buttons = win.descendants(control_type="Button")
            for ctrl in buttons:
                try:
                    name = ctrl.element_info.name or ""
                    if button_text in name:
                        start_buttons.append(ctrl)
                        log_message(f"通过Button类型找到匹配按钮: '{name}'")
                except Exception:
                    continue
        except Exception as e:
            log_message(f"Button类型查找失败: {e}")
        
        # 如果通过Button类型没有找到，再尝试Text类型
        if not start_buttons:
            log_message("未通过Button类型找到，尝试Text类型查找")
            # 查找所有文本类型的控件
            for ctrl in win.descendants(control_type="Text"):
                try:
                    # 获取控件名称
                    name = ctrl.element_info.name or ""
                    # 如果控件文本与目标文本匹配，则添加到列表中
                    if button_text in name:  # 使用包含匹配而不是完全匹配，提高容错性
                        start_buttons.append(ctrl)
                        log_message(f"通过Text类型找到匹配按钮: '{name}'")
                except Exception:
                    continue
        
        end_time = time.time()
        log_message(f"按钮查找完成，耗时: {end_time - start_time:.2f}秒，共找到 {len(start_buttons)} 个匹配按钮")
        
    except Exception as e:
        log_message(f"查找文本控件时出错: {e}")
    
    # 根据找到的按钮数量选择合适的按钮
    if len(start_buttons) >= 2:
        log_message(f"找到 {len(start_buttons)} 个 '{button_text}' 控件，使用第二个")
        return start_buttons[1]
    elif len(start_buttons) == 1:
        log_message(f"只找到 1 个 '{button_text}' 控件，使用第一个")
        return start_buttons[0]
    else:
        log_message(f"未找到 '{button_text}' 控件")
        # 最后的备选方案：尝试通过所有控件遍历查找
        try:
            log_message("尝试备选查找方案...")
            all_controls = win.descendants()
            for ctrl in all_controls:
                try:
                    name = getattr(ctrl.element_info, 'name', '') or ""
                    if button_text in name:
                        log_message(f"通过备选方案找到匹配按钮: '{name}'")
                        return ctrl
                except Exception:
                    continue
        except Exception as e:
            log_message(f"备选查找方案失败: {e}")
        
        return None

def start_launcher() -> Optional[int]:
    """
    启动启动器程序
    功能：启动绘世启动器程序并返回其进程ID
    
    返回值:
        Optional[int]: 启动器进程ID，启动失败则返回None
    """
    # 检查启动器可执行文件是否存在
    if not os.path.exists(LAUNCHER_EXE):
        log_message(f"错误：找不到启动器文件 {LAUNCHER_EXE}")
        return None
    
    try:
        # 获取启动器所在目录作为工作目录
        cwd = os.path.dirname(LAUNCHER_EXE) or None
        
        # 启动启动器程序
        log_message(f"正在启动程序: {LAUNCHER_EXE}")
        process = subprocess.Popen([LAUNCHER_EXE], cwd=cwd)
        pid = process.pid
        log_message(f"已启动进程 PID: {pid}")
        
        # 减少初始等待时间，使用主动检查方式
        log_message("等待程序启动...")
        time.sleep(5)  # 减少初始等待时间到5秒
        
        # 使用主动检查方式确认进程启动
        max_attempts = 20  # 最多尝试20次
        for attempt in range(max_attempts):
            correct_pid = find_process_pid_by_name("StableDiffusionWebUILauncher")
            if correct_pid:
                log_message(f"通过进程名找到正确的PID: {correct_pid}")
                return correct_pid
            log_message(f"等待进程启动... (尝试 {attempt+1}/{max_attempts})")
            time.sleep(2)  # 每2秒检查一次
            
        log_message("无法通过进程名找到PID，使用启动时返回的PID")
        return pid
        
    except Exception as e:
        log_message(f"启动启动器失败: {e}")
        return None

def connect_to_launcher_window(pid: int, timeout: int = 60) -> Tuple[Optional[Application], Optional[object]]:
    """
    连接到启动器窗口
    功能：连接到指定PID的启动器窗口并返回应用程序和窗口对象
    
    参数:
        pid (int): 启动器进程ID
        timeout (int): 连接超时时间（秒）
        
    返回值:
        Tuple[Optional[Application], Optional[object]]: (应用程序实例, 窗口对象)
    """
    # 减少整体超时时间，使用主动检查方式
    log_message("开始连接到启动器窗口...")
    
    # 尝试不同的后端连接窗口
    for backend in ("uia", "win32"):
        try:
            log_message(f"尝试使用 {backend} 后端连接...")
            # 创建应用程序实例
            app = Application(backend=backend)
            
            # 尝试连接到指定PID的进程
            try:
                app.connect(process=pid, timeout=10)  # 减少连接超时时间
                connected = True
            except Exception:
                connected = False
            
            if connected:
                # 设置窗口查找超时时间
                timings.Timings.window_find_timeout = 20  # 减少窗口查找超时时间
                log_message(f"正在查找标题包含 '{MAIN_TITLE_KEYWORD}' 的窗口...")
                # 根据标题关键词查找窗口
                win = app.window(title_re=f".*{MAIN_TITLE_KEYWORD}.*")
                
                # 使用主动检查方式确认窗口存在
                max_attempts = 15  # 最多尝试15次
                for attempt in range(max_attempts):
                    if win.exists():
                        # 将窗口置于前台
                        _bring_to_front(win)
                        # 导出控件树用于调试
                        dump_control_tree(win, CONTROL_DUMP_FILE)
                        return app, win
                    log_message(f"等待窗口加载... (尝试 {attempt+1}/{max_attempts})")
                    time.sleep(2)  # 每2秒检查一次
                    
        except Exception as e:
            log_message(f"{backend} 后端连接失败: {e}")
            continue
    
    return None, None

def click_start_button_and_wait(win) -> bool:
    """
    点击启动按钮并等待服务启动
    功能：在启动器窗口中找到并点击"一键启动"按钮，然后等待ComfyUI服务启动完成
    
    参数:
        win: 启动器窗口对象
        
    返回值:
        bool: 启动是否成功
    """
    # 确保窗口处于前台并稳定
    log_message("确保窗口稳定...")
    _bring_to_front(win)
    time.sleep(1)  # 短暂等待窗口稳定
    
    # 查找启动按钮
    start_button = _find_start_button(win, START_BUTTON_TEXT)
    if not start_button:
        log_message("未找到启动按钮")
        return False
    
    log_message("成功找到启动按钮")
    
    # 在点击前增加短暂延迟，确保UI布局稳定
    log_message("等待UI布局稳定...")
    time.sleep(1)
    
    # 点击启动按钮
    if not _click_robust_with_retry(start_button):
        log_message("无法触发启动按钮")
        return False
    
    log_message("成功点击启动按钮")

    # 优化等待策略：使用渐进式等待而不是固定长时间等待
    log_message("等待ComfyUI初始化...")
    
    # 初始等待5秒让ComfyUI开始启动（减少初始等待时间）
    time.sleep(5)
    
    # 使用渐进式等待检查服务状态
    # 先快速检查几次，然后逐渐增加间隔
    check_intervals = [3, 3, 5, 5, 10, 10, 15, 15, 20]  # 总计约1分钟
    total_waited = 5  # 初始等待5秒
    
    for i, interval in enumerate(check_intervals):
        log_message(f"第{i+1}次检查服务状态，已等待 {total_waited} 秒...")
        ok_url = wait_any_http_ok(COMFYUI_URLS, timeout=3)  # 减少检查超时时间
        if ok_url:
            log_message(f"ComfyUI 已启动并可访问: {ok_url}")
            app_state.service_available = True
            return True
        
        time.sleep(interval)
        total_waited += interval
    
    # 如果渐进式检查未成功，再等待一段时间（最多3分钟）
    log_message("使用更长超时时间再次检查...")
    ok_url = wait_any_http_ok(COMFYUI_URLS, timeout=180)  # 等待3分钟
    if ok_url:
        log_message(f"ComfyUI 已启动并可访问: {ok_url}")
        app_state.service_available = True
        return True
    
    log_message("等待超时：未能确认 ComfyUI 就绪")
    return False

def monitor_service():
    """
    监控服务状态
    功能：持续检查ComfyUI服务是否正常运行，并更新状态信息
    """
    # 检查计数器
    check_count = 0
    
    # 循环检查服务状态，直到应用停止运行
    while app_state.is_running:
        try:
            # 检查服务状态
            ok_url = wait_any_http_ok(COMFYUI_URLS, timeout=5)
            # 更新服务可用性状态
            app_state.service_available = (ok_url is not None)
            # 更新最后检查时间
            app_state.last_check = datetime.now()
            
            # 根据检查结果输出日志
            if ok_url:
                # 每10次检查打印一次正常日志，避免日志过多
                if check_count % 10 == 0:
                    log_message(f"服务状态正常 - 检查次数: {check_count}")
            else:
                log_message(f"服务不可用 - 检查次数: {check_count}")
            
            # 检查启动器进程是否仍在运行
            if app_state.launcher_pid:
                try:
                    # 如果启动器进程不存在，输出警告信息
                    if not psutil.pid_exists(app_state.launcher_pid):
                        log_message("启动器进程已退出，服务可能即将停止")
                except Exception:
                    pass
            
            # 增加检查计数
            check_count += 1
            # 每10秒检查一次
            time.sleep(10)
            
        except Exception as e:
            log_message(f"监控检查出错: {e}")
            # 出错时等待更长时间（30秒）
            time.sleep(30)

def print_status_periodically():
    """
    定期打印状态信息
    功能：每隔一段时间输出应用的详细状态信息
    """
    # 状态计数器
    status_count = 0
    
    # 循环打印状态信息，直到应用停止运行
    while app_state.is_running:
        try:
            # 增加状态计数
            status_count += 1
            
            # 每60秒打印一次详细状态（status_count % 6 == 0）
            if status_count % 6 == 0:
                log_message("=" * 50)
                log_message("系统状态报告:")
                log_message(f"- 启动器PID: {app_state.launcher_pid}")
                log_message(f"- 服务可用: {app_state.service_available}")
                log_message(f"- 最后检查: {app_state.last_check}")
                # 计算并显示运行时间
                log_message(f"- 运行时间: {time.strftime('%H:%M:%S', time.gmtime(status_count * 10))}")
                log_message("=" * 50)
            
            # 每10秒检查一次
            time.sleep(10)
            
        except Exception as e:
            log_message(f"状态打印出错: {e}")
            # 出错时等待更长时间（30秒）
            time.sleep(30)

def signal_handler(sig, frame):
    """
    信号处理函数
    功能：处理系统信号（如Ctrl+C），安全地关闭应用
    
    参数:
        sig: 信号编号
        frame: 帧对象
    """
    log_message("\n接收到退出信号，正在关闭...")
    # 设置运行状态为False，通知其他线程停止运行
    app_state.is_running = False
    
    # 等待一段时间让线程正常结束
    time.sleep(2)
    # 退出程序
    sys.exit(0)

def main():
    """
    主函数
    功能：控制整个启动和监控流程
    """
    # 注册信号处理器，用于处理Ctrl+C等退出信号
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    log_message("=" * 60)
    log_message("ComfyUI启动与监控脚本")
    log_message("=" * 60)
    log_message("说明:")
    log_message("- 本脚本将启动秋枼启动器并点击'一键启动'")
    log_message("- 启动器窗口必须保持打开状态以维持服务")
    log_message("- 脚本将持续监控服务状态")
    log_message("- 按 Ctrl+C 停止监控（不会停止服务）")
    log_message("=" * 60)
    
    try:
        # 1. 启动启动器
        app_state.launcher_pid = start_launcher()
        if not app_state.launcher_pid:
            log_message("启动器启动失败")
            return False
        
        # 2. 连接到启动器窗口
        app, win = connect_to_launcher_window(app_state.launcher_pid, timeout=50)
        if not app or not win:
            log_message("无法连接到启动器窗口")
            return False
        
        # 保存应用程序和窗口实例
        app_state.app_instance = app
        app_state.window_instance = win
        
        log_message("成功连接到启动器窗口")
        
        # 3. 点击启动按钮并等待服务启动
        if not click_start_button_and_wait(win):
            log_message("启动ComfyUI服务失败")
            return False
        
        log_message("ComfyUI服务启动成功!")
        log_message("启动器窗口将保持打开状态以维持服务运行")
        log_message("开始监控服务状态...")
        
        # 4. 启动监控线程
        # 创建并启动服务监控线程（守护线程）
        monitor_thread = threading.Thread(target=monitor_service, daemon=True)
        # 创建并启动状态打印线程（守护线程）
        status_thread = threading.Thread(target=print_status_periodically, daemon=True)
        
        # 启动线程
        monitor_thread.start()
        status_thread.start()
        
        # 5. 主线程保持运行
        try:
            # 主线程循环等待，直到应用停止运行
            while app_state.is_running:
                time.sleep(1)
        except KeyboardInterrupt:
            # 处理用户按Ctrl+C的情况
            log_message("用户请求中断")
            app_state.is_running = False
        
        log_message("监控脚本已停止")
        return True
        
    except Exception as e:
        log_message(f"执行过程中发生未预期错误: {e}")
        return False
    finally:
        # 确保应用状态设置为停止运行
        app_state.is_running = False
        log_message("脚本结束")

# 标准Python程序入口点
# 确保脚本直接运行时才执行main函数
if __name__ == "__main__":
    # 调用主函数并获取执行结果
    success = main()
    # 根据执行结果返回相应的退出码（0表示成功，1表示失败）
    exit(0 if success else 1)
