#!/bin/bash
set -e

INSTALL_DIR="/opt/cpu-profiler-blackbox"

echo "Installing CPU Profiler Blackbox..."

# 创建安装目录
sudo mkdir -p $INSTALL_DIR
sudo cp -r . $INSTALL_DIR/
cd $INSTALL_DIR

# 创建虚拟环境并安装依赖
sudo python3 -m venv venv
sudo $INSTALL_DIR/venv/bin/pip install click psutil flask gunicorn

# 创建日志目录
sudo mkdir -p $INSTALL_DIR/logs
sudo mkdir -p $INSTALL_DIR/data/{raw,folded,svg}

# 安装 systemd 服务
sudo cp scripts/cpu-profiler.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable cpu-profiler

echo "✅ Installation complete!"
echo ""
echo "Commands:"
echo "  sudo systemctl start cpu-profiler    # Start the service"
echo "  sudo systemctl status cpu-profiler   # Check status"
echo "  sudo systemctl stop cpu-profiler     # Stop the service"
