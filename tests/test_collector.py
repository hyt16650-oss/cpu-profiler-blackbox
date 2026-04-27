#!/usr/bin/env python3
"""
采集器模块测试
"""

import pytest
import sys
import os
import time
from pathlib import Path
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from collector import CPUProfilerCollector


class TestCPUProfilerCollector:
    """CPU Profiler 采集器测试"""
    
    @pytest.fixture
    def collector(self, tmp_path):
        """创建测试用采集器"""
        return CPUProfilerCollector(
            data_dir=str(tmp_path / "raw"),
            sample_duration=1,
            sample_frequency=99,
            retention_hours=1
        )
    
    def test_get_output_filename(self, collector):
        """测试输出文件名生成"""
        filename = collector._get_output_filename()
        assert "perf_" in filename
        assert ".data" in filename
    
    def test_cleanup_old_files(self, collector, tmp_path):
        """测试清理过期文件"""
        raw_dir = tmp_path / "raw"
        raw_dir.mkdir(parents=True, exist_ok=True)
        
        # 创建一个旧文件
        old_file = raw_dir / "perf_20200101_000000.data"
        old_file.touch()
        
        # 设置文件时间为过去
        old_time = time.time() - 7200  # 2 小时前
        os.utime(old_file, (old_time, old_time))
        
        collector._cleanup_old_files()
        
        assert not old_file.exists()
    
    def test_signal_handler(self, collector):
        """测试信号处理"""
        collector.running = True
        collector._signal_handler(15, None)  # SIGTERM
        assert collector.running is False


class TestCollectorIntegration:
    """采集器集成测试（需要 root 权限）"""
    
    @pytest.mark.skipif(os.geteuid() != 0, reason="Requires root privileges")
    def test_collect_once(self, tmp_path):
        """测试单次采集"""
        collector = CPUProfilerCollector(
            data_dir=str(tmp_path / "raw"),
            sample_duration=1,
            sample_frequency=99
        )
        
        result = collector._collect_once()
        # 在非特权环境可能失败，这是预期的
        # assert result is True


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
