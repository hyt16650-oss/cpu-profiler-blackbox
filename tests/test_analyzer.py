#!/usr/bin/env python3
"""
分析器模块测试
"""

import pytest
import sys
import os
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch, MagicMock

# 添加 src 到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from analyzer import FlameGraphAnalyzer


class TestFlameGraphAnalyzer:
    """火焰图分析器测试"""
    
    @pytest.fixture
    def analyzer(self, tmp_path):
        """创建测试用分析器"""
        raw_dir = tmp_path / "raw"
        raw_dir.mkdir()
        
        return FlameGraphAnalyzer(
            raw_dir=str(raw_dir),
            folded_dir=str(tmp_path / "folded"),
            svg_dir=str(tmp_path / "svg"),
            flamegraph_dir="tools/FlameGraph"
        )
    
    def test_parse_filename_time(self, analyzer):
        """测试文件名时间解析"""
        result = analyzer._parse_filename_time("perf_20240101_120000.data")
        assert result == datetime(2024, 1, 1, 12, 0, 0)
    
    def test_parse_filename_time_invalid(self, analyzer):
        """测试无效文件名"""
        result = analyzer._parse_filename_time("invalid.data")
        assert result is None
    
    def test_find_files_in_range(self, analyzer, tmp_path):
        """测试时间范围文件查找"""
        raw_dir = Path(analyzer.raw_dir)
        
        # 创建测试文件
        (raw_dir / "perf_20240101_100000.data").touch()
        (raw_dir / "perf_20240101_110000.data").touch()
        (raw_dir / "perf_20240101_120000.data").touch()
        
        start = datetime(2024, 1, 1, 10, 0, 0)
        end = datetime(2024, 1, 1, 11, 30, 0)
        
        files = analyzer.find_files_in_range(start, end)
        assert len(files) == 2
    
    def test_list_available_data(self, analyzer, tmp_path):
        """测试列出可用数据"""
        raw_dir = Path(analyzer.raw_dir)
        
        # 创建测试文件
        test_file = raw_dir / "perf_20240101_100000.data"
        test_file.write_text("test data")
        
        data = analyzer.list_available_data()
        assert len(data) == 1
        assert data[0]['filename'] == "perf_20240101_100000.data"


class TestIntegration:
    """集成测试"""
    
    def test_generate_flamegraph_no_data(self, tmp_path):
        """测试无数据时生成火焰图"""
        analyzer = FlameGraphAnalyzer(
            raw_dir=str(tmp_path / "raw"),
            folded_dir=str(tmp_path / "folded"),
            svg_dir=str(tmp_path / "svg")
        )
        
        (tmp_path / "raw").mkdir()
        
        start = datetime.now() - timedelta(hours=1)
        end = datetime.now()
        
        success, result = analyzer.generate_flamegraph(start, end)
        assert success is False
        assert "No perf data" in result


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
