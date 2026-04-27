#!/usr/bin/env python3
"""
火焰图分析器
根据时间范围查询采样数据并生成火焰图
"""

import os
import subprocess
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Tuple

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FlameGraphAnalyzer:
    """火焰图分析器"""
    
    def __init__(
        self,
        raw_dir: str = "data/raw",
        folded_dir: str = "data/folded",
        svg_dir: str = "data/svg",
        flamegraph_dir: str = "tools/FlameGraph"
    ):
        self.raw_dir = Path(raw_dir)
        self.folded_dir = Path(folded_dir)
        self.svg_dir = Path(svg_dir)
        self.flamegraph_dir = Path(flamegraph_dir)
        
        # 确保目录存在
        self.folded_dir.mkdir(parents=True, exist_ok=True)
        self.svg_dir.mkdir(parents=True, exist_ok=True)
    
    def _parse_filename_time(self, filename: str) -> Optional[datetime]:
        """从文件名解析时间戳"""
        try:
            # 格式：perf_YYYYMMDD_HHMMSS.data
            parts = filename.replace("perf_", "").replace(".data", "")
            return datetime.strptime(parts, "%Y%m%d_%H%M%S")
        except ValueError:
            return None
    
    def find_files_in_range(
        self,
        start_time: datetime,
        end_time: datetime
    ) -> List[Path]:
        """查找指定时间范围内的采样文件"""
        matched_files = []
        
        for file_path in sorted(self.raw_dir.glob("perf_*.data")):
            file_time = self._parse_filename_time(file_path.name)
            if file_time and start_time <= file_time <= end_time:
                matched_files.append(file_path)
        
        logger.info(f"Found {len(matched_files)} files in range "
                   f"{start_time} to {end_time}")
        return matched_files
    
    def _run_perf_script(self, perf_file: Path) -> str:
        """执行 perf script 导出堆栈数据"""
        cmd = ["perf", "script", "-i", str(perf_file)]
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode != 0:
            logger.error(f"perf script failed: {result.stderr}")
            return ""
        
        return result.stdout
    
    def _collapse_stacks(self, script_output: str) -> str:
        """折叠堆栈数据"""
        collapse_script = self.flamegraph_dir / "stackcollapse-perf.pl"
        
        result = subprocess.run(
            ["perl", str(collapse_script)],
            input=script_output,
            capture_output=True,
            text=True
        )
        
        if result.returncode != 0:
            logger.error(f"stackcollapse failed: {result.stderr}")
            return ""
        
        return result.stdout
    
    def _generate_svg(
        self,
        folded_data: str,
        title: str = "CPU Flame Graph"
    ) -> str:
        """生成 SVG 火焰图"""
        flamegraph_script = self.flamegraph_dir / "flamegraph.pl"
        
        result = subprocess.run(
            ["perl", str(flamegraph_script), "--title", title],
            input=folded_data,
            capture_output=True,
            text=True
        )
        
        if result.returncode != 0:
            logger.error(f"flamegraph.pl failed: {result.stderr}")
            return ""
        
        return result.stdout
    
    def generate_flamegraph(
        self,
        start_time: datetime,
        end_time: datetime,
        output_name: Optional[str] = None
    ) -> Tuple[bool, str]:
        """
        生成指定时间范围的火焰图
        
        Args:
            start_time: 开始时间
            end_time: 结束时间
            output_name: 输出文件名（不含扩展名）
        
        Returns:
            (success, output_path or error_message)
        """
        # 查找文件
        files = self.find_files_in_range(start_time, end_time)
        if not files:
            return False, "No perf data found in the specified time range"
        
        # 合并所有文件的堆栈数据
        all_folded = []
        for perf_file in files:
            logger.info(f"Processing: {perf_file}")
            
            script_output = self._run_perf_script(perf_file)
            if not script_output:
                continue
            
            folded = self._collapse_stacks(script_output)
            if folded:
                all_folded.append(folded)
        
        if not all_folded:
            return False, "Failed to process perf data"
        
        # 合并折叠数据
        merged_folded = "\n".join(all_folded)
        
        # 保存折叠数据
        if not output_name:
            output_name = f"flame_{start_time.strftime('%Y%m%d_%H%M%S')}_to_{end_time.strftime('%Y%m%d_%H%M%S')}"
        
        folded_path = self.folded_dir / f"{output_name}.folded"
        with open(folded_path, "w") as f:
            f.write(merged_folded)
        
        # 生成 SVG
        title = f"CPU Flame Graph ({start_time.strftime('%Y-%m-%d %H:%M')} - {end_time.strftime('%H:%M')})"
        svg_content = self._generate_svg(merged_folded, title)
        
        if not svg_content:
            return False, "Failed to generate flame graph"
        
        svg_path = self.svg_dir / f"{output_name}.svg"
        with open(svg_path, "w") as f:
            f.write(svg_content)
        
        logger.info(f"Flame graph saved to: {svg_path}")
        return True, str(svg_path)
    
    def list_available_data(self) -> List[dict]:
        """列出所有可用的采样数据"""
        files_info = []
        
        for file_path in sorted(self.raw_dir.glob("perf_*.data")):
            file_time = self._parse_filename_time(file_path.name)
            if file_time:
                files_info.append({
                    "filename": file_path.name,
                    "timestamp": file_time.isoformat(),
                    "size_bytes": file_path.stat().st_size
                })
        
        return files_info


def main():
    """命令行入口"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Flame Graph Analyzer')
    parser.add_argument('--start', type=str, required=True,
                       help='Start time (format: YYYY-MM-DD HH:MM:SS)')
    parser.add_argument('--end', type=str, required=True,
                       help='End time (format: YYYY-MM-DD HH:MM:SS)')
    parser.add_argument('--output', type=str, default=None,
                       help='Output filename (without extension)')
    
    args = parser.parse_args()
    
    start_time = datetime.strptime(args.start, "%Y-%m-%d %H:%M:%S")
    end_time = datetime.strptime(args.end, "%Y-%m-%d %H:%M:%S")
    
    analyzer = FlameGraphAnalyzer()
    success, result = analyzer.generate_flamegraph(start_time, end_time, args.output)
    
    if success:
        print(f"✅ Flame graph generated: {result}")
    else:
        print(f"❌ Error: {result}")
        exit(1)


if __name__ == "__main__":
    main()
