#!/usr/bin/env python3
"""
持续 CPU Profiling 采集器
像黑匣子一样 7x24 运行，循环采集 CPU 数据
"""

import os
import sys
import time
import signal
import subprocess
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional
import threading

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('logs/collector.log')
    ]
)
logger = logging.getLogger(__name__)


class CPUProfilerCollector:
    """持续 CPU Profiling 采集器"""
    
    def __init__(
        self,
        data_dir: str = "data/raw",
        sample_duration: int = 60,      # 每次采样持续时间（秒）
        sample_frequency: int = 99,      # 采样频率（Hz）
        retention_hours: int = 24,       # 数据保留时间（小时）
        system_wide: bool = True         # 是否采集全系统
    ):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        self.sample_duration = sample_duration
        self.sample_frequency = sample_frequency
        self.retention_hours = retention_hours
        self.system_wide = system_wide
        
        self.running = False
        self.current_process: Optional[subprocess.Popen] = None
        
        # 注册信号处理
        signal.signal(signal.SIGTERM, self._signal_handler)
        signal.signal(signal.SIGINT, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """处理终止信号"""
        logger.info(f"Received signal {signum}, stopping collector...")
        self.stop()
    
    def _get_output_filename(self) -> str:
        """生成输出文件名，格式：perf_YYYYMMDD_HHMMSS.data"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return str(self.data_dir / f"perf_{timestamp}.data")
    
    def _cleanup_old_files(self):
        """清理过期的采样数据"""
        cutoff_time = time.time() - (self.retention_hours * 3600)
        
        for file_path in self.data_dir.glob("perf_*.data"):
            try:
                if file_path.stat().st_mtime < cutoff_time:
                    file_path.unlink()
                    logger.info(f"Deleted expired file: {file_path}")
            except Exception as e:
                logger.error(f"Error deleting {file_path}: {e}")
    
    def _collect_once(self) -> bool:
        """执行一次采样"""
        output_file = self._get_output_filename()
        
        cmd = [
            "perf", "record",
            "-F", str(self.sample_frequency),
            "-g",                           # 记录调用栈
            "--call-graph", "dwarf,32768",  # 使用 DWARF 格式，更准确
            "-o", output_file,
            "--", "sleep", str(self.sample_duration)
        ]
        
        if self.system_wide:
            cmd.insert(2, "-a")  # 全系统采集
        
        logger.info(f"Starting perf record: {' '.join(cmd)}")
        
        try:
            self.current_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            
            stdout, stderr = self.current_process.communicate()
            
            if self.current_process.returncode == 0:
                file_size = Path(output_file).stat().st_size
                logger.info(f"Completed: {output_file} ({file_size} bytes)")
                return True
            else:
                logger.error(f"perf failed: {stderr.decode()}")
                return False
                
        except Exception as e:
            logger.error(f"Collection error: {e}")
            return False
        finally:
            self.current_process = None
    
    def start(self):
        """启动持续采集"""
        self.running = True
        logger.info("CPU Profiler Collector started")
        logger.info(f"Config: duration={self.sample_duration}s, "
                   f"freq={self.sample_frequency}Hz, "
                   f"retention={self.retention_hours}h")
        
        while self.running:
            # 清理旧文件
            self._cleanup_old_files()
            
            # 执行采样
            self._collect_once()
            
            # 短暂休息后继续下一轮
            if self.running:
                time.sleep(1)
        
        logger.info("Collector stopped")
    
    def stop(self):
        """停止采集"""
        self.running = False
        if self.current_process:
            self.current_process.terminate()
            try:
                self.current_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.current_process.kill()


def main():
    """主入口"""
    import argparse
    
    parser = argparse.ArgumentParser(description='CPU Profiler Collector')
    parser.add_argument('--duration', type=int, default=60,
                       help='Sample duration in seconds (default: 60)')
    parser.add_argument('--frequency', type=int, default=99,
                       help='Sample frequency in Hz (default: 99)')
    parser.add_argument('--retention', type=int, default=24,
                       help='Data retention in hours (default: 24)')
    parser.add_argument('--data-dir', type=str, default='data/raw',
                       help='Data directory (default: data/raw)')
    
    args = parser.parse_args()
    
    collector = CPUProfilerCollector(
        data_dir=args.data_dir,
        sample_duration=args.duration,
        sample_frequency=args.frequency,
        retention_hours=args.retention
    )
    
    collector.start()


if __name__ == "__main__":
    main()
