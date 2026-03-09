#!/bin/bash
# Manju 开发环境启动脚本
set -e

echo "=== Manju 开发环境启动 ==="

# 检查依赖
command -v python3 >/dev/null 2>&1 || { echo "需要 Python 3.11+"; exit 1; }
command -v node >/dev/null 2>&1 || { echo "需要 Node.js 20+"; exit 1; }

# 激活虚拟环境
if [ -d ".venv" ]; then
    source .venv/bin/activate
else
    echo "创建虚拟环境..."
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -e ".[dev]"
fi

# 检查 .env
if [ ! -f ".env" ]; then
    echo "复制 .env.example -> .env"
    cp .env.example .env
    echo "请编辑 .env 填入实际的 API 密钥"
fi

# 数据库迁移
echo "运行数据库迁移..."
alembic upgrade head

# 安装前端依赖
if [ ! -d "frontend/node_modules" ]; then
    echo "安装前端依赖..."
    cd frontend && npm install && cd ..
fi

echo ""
echo "=== 启动服务 ==="
echo "请在不同终端分别运行："
echo ""
echo "  1. API 服务:     uvicorn manju.main:app --reload"
echo "  2. Celery Worker: celery -A manju.tasks.celery_app worker -l info"
echo "  3. Celery Beat:   celery -A manju.tasks.celery_app beat -l info"
echo "  4. 前端:          cd frontend && npm run dev"
echo ""
echo "或使用 Docker Compose 一键启动: docker compose up"
echo ""
echo "访问地址:"
echo "  前端:  http://localhost:3000"
echo "  API:   http://localhost:8000"
echo "  文档:  http://localhost:8000/docs"
