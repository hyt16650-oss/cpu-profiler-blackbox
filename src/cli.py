#!/usr/bin/env python3
"""
CPU Profiler CLI 工具
"""

import click
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

from analyzer import FlameGraphAnalyzer
from collector import CPUProfilerCollector


@click.group()
def cli():
    """CPU Profiler 黑匣子 - 持续 CPU Profiling 工具"""
    pass


@cli.command()
@click.option('--duration', '-d', default=60, help='每次采样持续时间（秒）')
@click.option('--frequency', '-f', default=99, help='采样频率（Hz）')
@click.option('--retention', '-r', default=24, help='数据保留时间（小时）')
@click.option('--daemon', is_flag=True, help='以守护进程方式运行')
def start(duration, frequency, retention, daemon):
    """启动 CPU Profiling 采集器"""
    if daemon:
        # 以守护进程方式启动
        click.echo("Starting collector as daemon...")
        subprocess.Popen(
            [sys.executable, "-m", "collector",
             "--duration", str(duration),
             "--frequency", str(frequency),
             "--retention", str(retention)],
            stdout=open('logs/collector.log', 'a'),
            stderr=subprocess.STDOUT,
            start_new_session=True
        )
        click.echo("✅ Collector started in background")
    else:
        click.echo(f"Starting collector (duration={duration}s, freq={frequency}Hz, retention={retention}h)")
        collector = CPUProfilerCollector(
            sample_duration=duration,
            sample_frequency=frequency,
            retention_hours=retention
        )
        collector.start()


@cli.command()
def stop():
    """停止采集器"""
    import signal
    import psutil
    
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            cmdline = ' '.join(proc.info['cmdline'] or [])
            if 'collector' in cmdline and 'python' in cmdline:
                click.echo(f"Stopping process {proc.info['pid']}...")
                proc.send_signal(signal.SIGTERM)
                click.echo("✅ Collector stopped")
                return
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    
    click.echo("No running collector found")


@cli.command()
def status():
    """查看采集器状态"""
    import psutil
    
    running = False
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            cmdline = ' '.join(proc.info['cmdline'] or [])
            if 'collector' in cmdline and 'python' in cmdline:
                click.echo(f"✅ Collector running (PID: {proc.info['pid']})")
                running = True
                break
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    
    if not running:
        click.echo("❌ Collector not running")
    
    # 显示数据统计
    raw_dir = Path("data/raw")
    if raw_dir.exists():
        files = list(raw_dir.glob("perf_*.data"))
        total_size = sum(f.stat().st_size for f in files)
        click.echo(f"\n📊 Data statistics:")
        click.echo(f"   Files: {len(files)}")
        click.echo(f"   Total size: {total_size / 1024 / 1024:.2f} MB")


@cli.command()
def list():
    """列出可用的采样数据"""
    analyzer = FlameGraphAnalyzer()
    data = analyzer.list_available_data()
    
    if not data:
        click.echo("No data available")
        return
    
    click.echo(f"Found {len(data)} files:\n")
    click.echo(f"{'Filename':<30} {'Timestamp':<25} {'Size':>10}")
    click.echo("-" * 70)
    
    for item in data:
        size_kb = item['size_bytes'] / 1024
        click.echo(f"{item['filename']:<30} {item['timestamp']:<25} {size_kb:>8.1f} KB")


@cli.command()
@click.option('--start', '-s', required=True, help='开始时间 (YYYY-MM-DD HH:MM:SS)')
@click.option('--end', '-e', required=True, help='结束时间 (YYYY-MM-DD HH:MM:SS)')
@click.option('--output', '-o', default=None, help='输出文件名（不含扩展名）')
def flame(start, end, output):
    """生成指定时间范围的火焰图"""
    try:
        start_time = datetime.strptime(start, "%Y-%m-%d %H:%M:%S")
        end_time = datetime.strptime(end, "%Y-%m-%d %H:%M:%S")
    except ValueError as e:
        click.echo(f"❌ Invalid time format: {e}")
        return
    
    click.echo(f"Generating flame graph for {start} to {end}...")
    
    analyzer = FlameGraphAnalyzer()
    success, result = analyzer.generate_flamegraph(start_time, end_time, output)
    
    if success:
        click.echo(f"✅ Flame graph saved to: {result}")
        click.echo(f"\n   Open in browser: file://{Path(result).absolute()}")
    else:
        click.echo(f"❌ Error: {result}")


@cli.command()
@click.option('--minutes', '-m', default=5, help='最近多少分钟的数据')
def quick(minutes):
    """快速生成最近 N 分钟的火焰图"""
    end_time = datetime.now()
    start_time = end_time - timedelta(minutes=minutes)
    
    click.echo(f"Generating flame graph for last {minutes} minutes...")
    
    analyzer = FlameGraphAnalyzer()
    success, result = analyzer.generate_flamegraph(start_time, end_time)
    
    if success:
        click.echo(f"✅ Flame graph saved to: {result}")
    else:
        click.echo(f"❌ Error: {result}")


@cli.command()
@click.option('--port', '-p', default=8080, help='API 服务端口')
def api(port):
    """启动 Web API 服务"""
    click.echo(f"Starting API server on port {port}...")
    subprocess.run([
        sys.executable, "-m", "flask", "run",
        "--host", "0.0.0.0",
        "--port", str(port)
    ], env={**dict(__import__('os').environ), "FLASK_APP": "api.py"})


if __name__ == '__main__':
    cli()
