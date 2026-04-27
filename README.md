# CPU Profiler Blackbox 🔥

一个 7x24 持续运行的 CPU Profiling 工具，像"黑匣子"一样常驻后台，出问题时只需指定时间点就能调出当时的 CPU 采样数据并生成火焰图。

## 特性

- ⏰ **持续采集**：7x24 小时不间断采集 CPU 性能数据
- 📦 **自动轮转**：自动清理过期数据，节省磁盘空间
- 🔥 **火焰图生成**：一键生成指定时间范围的 CPU 火焰图
- 🌐 **Web API**：提供 RESTful API 远程查询和生成火焰图
- 🖥️ **CLI 工具**：友好的命令行界面
- 🔧 **Systemd 集成**：支持系统服务方式运行

## 设计说明

### 架构设计


### 工作流程

1. **Collector** 持续运行，每 60 秒采集一次系统 CPU 数据
2. 采集的 `perf.data` 文件按时间戳命名存储
3. 超过保留期限（默认 24 小时）的数据自动清理
4. 需要分析时，通过 CLI 或 API 指定时间范围
5. **Analyzer** 合并该时间段的数据，生成火焰图

## 快速开始

### 安装

```bash
# 克隆项目
git clone <repository-url>
cd cpu-profiler-blackbox

# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate

# 安装依赖
pip install click psutil flask gunicorn pytest

# 下载 FlameGraph 工具
git clone [github.com](https://github.com/brendangregg/FlameGraph.git) tools/FlameGraph
