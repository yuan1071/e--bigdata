#!/usr/bin/env python3
"""
全链路系统集成启动脚本

功能：
1. 环境自检：检查数据库文件、前端页面、端口占用
2. 异步进程管理：启动 FastAPI 服务
3. 自动浏览器唤起：后端就绪后自动打开前端页面
4. 优雅终止：捕获 Ctrl+C，清理子进程

使用方式：
    python run_app.py                    # 仅启动后端 API
    python run_app.py --open-browser     # 启动后端并自动打开浏览器
    python run_app.py --with-producer    # 同时启动数据模拟器
    python run_app.py --with-consumer    # 同时启动数据消费者
    python run_app.py --all              # 启动所有组件
"""

import argparse
import os
import signal
import socket
import subprocess
import sys
import time
import webbrowser
from datetime import datetime
from pathlib import Path
from typing import List, Optional

# ============================================================
# 配置常量
# ============================================================

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.resolve()

# 关键文件路径
SERVER_SCRIPT = PROJECT_ROOT / "dashboard" / "server.py"
FRONTEND_INDEX = PROJECT_ROOT / "dashboard" / "frontend" / "index.html"
PRODUCER_SCRIPT = PROJECT_ROOT / "streaming_producer.py"
CONSUMER_SCRIPT = PROJECT_ROOT / "streaming_consumer.py"
ENHANCED_CONSUMER = PROJECT_ROOT / "enhanced_consumer.py"

# 数据库/数据文件
DATA_FILES = [
    PROJECT_ROOT / "batch_1000_features.csv",
    PROJECT_ROOT / "data" / "online_shopping_10_cats.csv",
    PROJECT_ROOT / "clean_data.parquet",
]

# 网络配置
API_HOST = "127.0.0.1"
API_PORT = 8000
FRONTEND_URL = f"http://{API_HOST}:{API_PORT}"

# 虚拟环境 Python 路径（优先使用）
VENV_PYTHON = PROJECT_ROOT / ".venv" / "Scripts" / "python.exe"

# ============================================================
# 工具函数
# ============================================================


def log_info(message: str):
    """打印信息日志"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"[{timestamp}] {message}")


def log_success(message: str):
    """打印成功日志"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"[{timestamp}] [OK] {message}")


def log_warning(message: str):
    """打印警告日志"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"[{timestamp}] [WARN] {message}")


def log_error(message: str):
    """打印错误日志"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"[{timestamp}] [ERROR] {message}")


def get_python_executable() -> str:
    """获取 Python 可执行文件路径"""
    if VENV_PYTHON.exists():
        return str(VENV_PYTHON)
    return sys.executable


def check_port_available(host: str, port: int) -> bool:
    """检查端口是否可用"""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind((host, port))
            return True
    except OSError:
        return False


def wait_for_server(host: str, port: int, timeout: int = 30) -> bool:
    """轮询等待服务器启动"""
    log_info(f"等待服务器启动 ({host}:{port})...")
    start_time = time.time()
    
    while time.time() - start_time < timeout:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.settimeout(1)
                result = sock.connect_ex((host, port))
                if result == 0:
                    return True
        except Exception:
            pass
        time.sleep(0.5)
    
    return False


# ============================================================
# 环境自检
# ============================================================


class EnvironmentChecker:
    """环境自检器"""

    def __init__(self):
        self.errors: List[str] = []
        self.warnings: List[str] = []

    def check_server_script(self) -> bool:
        """检查后端脚本"""
        if SERVER_SCRIPT.exists():
            log_success(f"后端脚本存在：{SERVER_SCRIPT.relative_to(PROJECT_ROOT)}")
            return True
        else:
            log_error(f"后端脚本不存在：{SERVER_SCRIPT}")
            self.errors.append("后端脚本 server.py 不存在")
            return False

    def check_frontend(self) -> bool:
        """检查前端页面"""
        if FRONTEND_INDEX.exists():
            log_success(f"前端页面存在：{FRONTEND_INDEX.relative_to(PROJECT_ROOT)}")
            return True
        else:
            log_error(f"前端页面不存在：{FRONTEND_INDEX}")
            self.errors.append("前端页面 index.html 不存在")
            return False

    def check_data_files(self) -> bool:
        """检查数据文件"""
        found_file = False
        for data_file in DATA_FILES:
            if data_file.exists():
                log_success(f"数据文件存在：{data_file.relative_to(PROJECT_ROOT)}")
                found_file = True
                break
        
        if not found_file:
            log_warning("未找到任何数据文件，API 可能无法加载数据")
            self.warnings.append("未找到数据文件")
            return False
        
        return True

    def check_port(self) -> bool:
        """检查端口占用"""
        if check_port_available(API_HOST, API_PORT):
            log_success(f"端口 {API_PORT} 可用")
            return True
        else:
            log_error(f"端口 {API_PORT} 已被占用，请关闭占用该端口的进程")
            self.errors.append(f"端口 {API_PORT} 被占用")
            return False

    def check_producer_script(self) -> bool:
        """检查模拟器脚本"""
        if PRODUCER_SCRIPT.exists():
            log_success(f"模拟器脚本存在：{PRODUCER_SCRIPT.relative_to(PROJECT_ROOT)}")
            return True
        else:
            log_warning(f"模拟器脚本不存在：{PRODUCER_SCRIPT}")
            self.warnings.append("模拟器脚本不存在")
            return False

    def check_consumer_script(self) -> bool:
        """检查消费者脚本"""
        if CONSUMER_SCRIPT.exists():
            log_success(f"消费者脚本存在：{CONSUMER_SCRIPT.relative_to(PROJECT_ROOT)}")
            return True
        elif ENHANCED_CONSUMER.exists():
            log_success(f"增强版消费者脚本存在：{ENHANCED_CONSUMER.relative_to(PROJECT_ROOT)}")
            return True
        else:
            log_warning("消费者脚本不存在")
            self.warnings.append("消费者脚本不存在")
            return False

    def run_all_checks(self, include_optional: bool = False) -> bool:
        """运行所有检查"""
        log_info("=" * 60)
        log_info("开始环境自检")
        log_info("=" * 60)

        # 必需检查
        checks = [
            self.check_server_script,
            self.check_frontend,
            self.check_data_files,
            self.check_port,
        ]

        # 可选检查
        optional_checks = [
            self.check_producer_script,
            self.check_consumer_script,
        ]

        all_passed = True
        for check in checks:
            if not check():
                all_passed = False

        if include_optional:
            for check in optional_checks:
                check()  # 可选检查不影响结果

        log_info("=" * 60)
        if self.errors:
            log_error(f"环境检查失败：{len(self.errors)} 个错误")
            for err in self.errors:
                log_error(f"  - {err}")
            return False
        else:
            log_success("环境检查通过")
            if self.warnings:
                for warn in self.warnings:
                    log_warning(f"  - {warn}")
            return True


# ============================================================
# 进程管理器
# ============================================================


class ProcessManager:
    """进程管理器 - 负责启动和监控子进程"""

    def __init__(self):
        self.processes: List[subprocess.Popen] = []
        self.running = True

    def start_process(
        self,
        cmd: List[str],
        name: str,
        cwd: Optional[Path] = None,
        log_output: bool = True,
    ) -> Optional[subprocess.Popen]:
        """启动子进程"""
        try:
            if log_output:
                log_info(f"启动 {name}: {' '.join(cmd)}")

            proc = subprocess.Popen(
                cmd,
                cwd=str(cwd) if cwd else None,
                stdout=sys.stdout if log_output else subprocess.DEVNULL,
                stderr=sys.stderr if log_output else subprocess.DEVNULL,
            )
            self.processes.append(proc)
            log_success(f"{name} 已启动 (PID: {proc.pid})")
            return proc
        except Exception as e:
            log_error(f"启动 {name} 失败：{e}")
            return None

    def start_api_server(self) -> Optional[subprocess.Popen]:
        """启动 FastAPI 服务器"""
        python_exe = get_python_executable()
        cmd = [python_exe, "-m", "uvicorn", "dashboard.server:app", "--host", API_HOST, "--port", str(API_PORT)]
        return self.start_process(cmd, "FastAPI 服务器", cwd=PROJECT_ROOT)

    def start_producer(self) -> Optional[subprocess.Popen]:
        """启动数据模拟器"""
        python_exe = get_python_executable()
        cmd = [python_exe, str(PRODUCER_SCRIPT)]
        return self.start_process(cmd, "数据模拟器", cwd=PROJECT_ROOT, log_output=True)

    def start_consumer(self, enhanced: bool = True) -> Optional[subprocess.Popen]:
        """启动数据消费者"""
        python_exe = get_python_executable()
        if enhanced and ENHANCED_CONSUMER.exists():
            cmd = [python_exe, str(ENHANCED_CONSUMER), "--verbose"]
        else:
            cmd = [python_exe, str(CONSUMER_SCRIPT)]
        return self.start_process(cmd, "数据消费者", cwd=PROJECT_ROOT, log_output=True)

    def stop_all(self):
        """停止所有进程"""
        log_info("\n正在停止所有进程...")

        for i, proc in enumerate(reversed(self.processes)):
            if proc.poll() is None:  # 进程仍在运行
                try:
                    proc_name = f"进程 #{i+1}"
                    log_info(f"终止 {proc_name} (PID: {proc.pid})...")
                    proc.terminate()
                    
                    # 等待 3 秒，如果还没退出则强制杀死
                    try:
                        proc.wait(timeout=3)
                        log_success(f"{proc_name} 已优雅退出")
                    except subprocess.TimeoutExpired:
                        log_warning(f"{proc_name} 未响应，强制终止...")
                        proc.kill()
                        proc.wait(timeout=2)
                        log_success(f"{proc_name} 已强制终止")
                except Exception as e:
                    log_error(f"终止进程失败：{e}")

        self.processes.clear()
        log_success("所有进程已停止")


# ============================================================
# 主程序
# ============================================================


def main():
    """主入口"""
    parser = argparse.ArgumentParser(
        description="全链路系统集成启动脚本",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 仅启动后端 API
  python run_app.py

  # 启动后端并自动打开浏览器
  python run_app.py --open-browser

  # 启动数据模拟器 + 消费者 + 后端
  python run_app.py --with-producer --with-consumer

  # 启动所有组件
  python run_app.py --all
        """
    )

    parser.add_argument(
        "--open-browser", "-b",
        action="store_true",
        help="后端启动成功后自动打开浏览器"
    )
    parser.add_argument(
        "--with-producer",
        action="store_true",
        help="同时启动数据模拟器"
    )
    parser.add_argument(
        "--with-consumer",
        action="store_true",
        help="同时启动数据消费者"
    )
    parser.add_argument(
        "--all", "-a",
        action="store_true",
        help="启动所有组件（模拟器 + 消费者 + 后端 + 浏览器）"
    )
    parser.add_argument(
        "--no-check",
        action="store_true",
        help="跳过环境自检（不推荐）"
    )

    args = parser.parse_args()

    # 处理 --all 参数
    if args.all:
        args.with_producer = True
        args.with_consumer = True
        args.open_browser = True

    # 环境自检
    if not args.no_check:
        checker = EnvironmentChecker()
        include_optional = args.with_producer or args.with_consumer
        if not checker.run_all_checks(include_optional=include_optional):
            log_error("\n环境自检失败，请修复问题后重试")
            log_info("提示：可以使用 --no-check 跳过自检（不推荐）")
            sys.exit(1)

    # 初始化进程管理器
    manager = ProcessManager()

    # 设置信号处理
    def signal_handler(signum, frame):
        """捕获 Ctrl+C 信号"""
        log_info("\n接收到终止信号，准备退出...")
        manager.running = False
        manager.stop_all()
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # 启动组件
    log_info("=" * 60)
    log_info("开始启动系统组件")
    log_info("=" * 60)

    # 1. 启动数据模拟器（如果需要）
    if args.with_producer:
        manager.start_producer()
        time.sleep(1)  # 等待模拟器生成一些数据

    # 2. 启动数据消费者（如果需要）
    if args.with_consumer:
        manager.start_consumer()
        time.sleep(1)

    # 3. 启动 FastAPI 服务器
    api_proc = manager.start_api_server()
    if not api_proc:
        log_error("无法启动 API 服务器")
        sys.exit(1)

    # 4. 等待服务器就绪
    if not wait_for_server(API_HOST, API_PORT, timeout=30):
        log_error("服务器启动超时")
        manager.stop_all()
        sys.exit(1)

    log_success(f"API 服务器已就绪：{FRONTEND_URL}")

    # 5. 自动打开浏览器（如果需要）
    if args.open_browser:
        log_info("正在打开浏览器...")
        webbrowser.open(FRONTEND_URL)
        log_success(f"浏览器已打开：{FRONTEND_URL}")

    # 6. 主循环 - 等待用户中断
    log_info("=" * 60)
    log_info("系统已就绪，按 Ctrl+C 停止所有服务")
    log_info("=" * 60)

    try:
        while manager.running:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        manager.stop_all()


if __name__ == "__main__":
    main()
