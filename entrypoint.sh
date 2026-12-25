#!/bin/sh
set -e

# 生产环境（ENV=PRO）启动时先执行数据库迁移，再启动业务进程
if [ "$ENV" = "PRO" ]; then
    echo "[entrypoint] Running database migrations..."
    alembic upgrade head
else
    echo "[entrypoint] ENV=$ENV，跳过自动迁移（开发环境请手动 alembic upgrade head）"
fi

exec "$@"
