FROM python:3.13-slim

# 1. 安装 uv（从官方镜像复制二进制，用于管理虚拟环境）
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# 安装 Node.js 和 PM2
# 1. 安装 curl
# 2. 设置 NodeSource 仓库 (Node.js 20.x)
# 3. 安装 nodejs
# 4. 安装 pm2
RUN sed -i 's|deb.debian.org|mirrors.tuna.tsinghua.edu.cn|g' /etc/apt/sources.list.d/debian.sources 2>/dev/null || true \
    && sed -i 's|deb.debian.org|mirrors.tuna.tsinghua.edu.cn|g' /etc/apt/sources.list 2>/dev/null || true \
    && apt-get update \
    && apt-get install -y --no-install-recommends nodejs npm \
    && npm install -g pm2 --registry=https://registry.npmmirror.com \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# 3. 让 src 可被导入（脚本从 scripts/ 运行时 sys.path 不含项目根），并关闭 Python 输出缓冲
ENV PYTHONPATH=/app \
    PYTHONUNBUFFERED=1 \
    TZ=Asia/Shanghai

# 4. 先复制依赖清单，利用 Docker 层缓存；依赖装到系统环境（不建 venv，避免挂载 .:/app 时被覆盖）
COPY pyproject.toml uv.lock ./
RUN uv export --format requirements-txt --no-hashes -o /tmp/requirements.txt \
    && uv pip install --system -r /tmp/requirements.txt

# 5. 复制源码
COPY . .

# 6. 确保日志目录存在（对应宿主机 volume 挂载）
RUN mkdir -p /app/log

# 7. 启动入口：ENV=PRO 时先跑数据库迁移，再启动 pm2
COPY entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh
ENTRYPOINT ["/app/entrypoint.sh"]

# 8. pm2 前台运行（pm2-runtime 专为容器设计，正确处理 SIGTERM/SIGINT）
CMD ["pm2-runtime", "start", "ecosystem.config.cjs"]
