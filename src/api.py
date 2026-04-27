#!/usr/bin/env python3
"""
CPU Profiler Web API
提供 RESTful API 查询和生成火焰图
"""

import os
from datetime import datetime
from flask import Flask, jsonify, request, send_file, abort
from pathlib import Path

from analyzer import FlameGraphAnalyzer

app = Flask(__name__)
analyzer = FlameGraphAnalyzer()


@app.route('/api/health', methods=['GET'])
def health_check():
    """健康检查"""
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.now().isoformat()
    })


@app.route('/api/data', methods=['GET'])
def list_data():
    """列出所有可用的采样数据"""
    data = analyzer.list_available_data()
    return jsonify({
        "count": len(data),
        "files": data
    })


@app.route('/api/flamegraph', methods=['POST'])
def generate_flamegraph():
    """
    生成火焰图
    
    Request Body:
    {
        "start_time": "2024-01-01 10:00:00",
        "end_time": "2024-01-01 10:30:00",
        "output_name": "optional_name"
    }
    """
    data = request.get_json()
    
    if not data:
        return jsonify({"error": "Missing request body"}), 400
    
    start_str = data.get('start_time')
    end_str = data.get('end_time')
    output_name = data.get('output_name')
    
    if not start_str or not end_str:
        return jsonify({"error": "Missing start_time or end_time"}), 400
    
    try:
        start_time = datetime.strptime(start_str, "%Y-%m-%d %H:%M:%S")
        end_time = datetime.strptime(end_str, "%Y-%m-%d %H:%M:%S")
    except ValueError as e:
        return jsonify({"error": f"Invalid time format: {e}"}), 400
    
    success, result = analyzer.generate_flamegraph(start_time, end_time, output_name)
    
    if success:
        return jsonify({
            "success": True,
            "flamegraph_path": result,
            "download_url": f"/api/flamegraph/download/{Path(result).name}"
        })
    else:
        return jsonify({"success": False, "error": result}), 404


@app.route('/api/flamegraph/download/<filename>', methods=['GET'])
def download_flamegraph(filename):
    """下载火焰图 SVG 文件"""
    svg_dir = Path("data/svg")
    file_path = svg_dir / filename
    
    if not file_path.exists():
        abort(404)
    
    return send_file(
        file_path,
        mimetype='image/svg+xml',
        as_attachment=False
    )


@app.route('/api/flamegraph/list', methods=['GET'])
def list_flamegraphs():
    """列出已生成的火焰图"""
    svg_dir = Path("data/svg")
    files = []
    
    for svg_file in svg_dir.glob("*.svg"):
        files.append({
            "filename": svg_file.name,
            "size_bytes": svg_file.stat().st_size,
            "created": datetime.fromtimestamp(svg_file.stat().st_mtime).isoformat(),
            "download_url": f"/api/flamegraph/download/{svg_file.name}"
        })
    
    return jsonify({
        "count": len(files),
        "flamegraphs": sorted(files, key=lambda x: x['created'], reverse=True)
    })


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080, debug=True)
