FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY requirements.lock ./requirements.lock
RUN pip install --no-cache-dir -r requirements.lock \
    && pip check
COPY app ./app
COPY migrations ./migrations
COPY alembic.ini manage.py ./
COPY docker-entrypoint.sh ./docker-entrypoint.sh
RUN chmod +x ./docker-entrypoint.sh
# 主题素材上传目录：生产以 10001 运行且根文件系统只读，命名卷按此处的属主初始化；
# 缺这一步时空卷归 root 所有，主题素材上传会直接 500。
RUN install -d -o 10001 -g 10001 -m 0750 /app/data/theme-uploads

EXPOSE 8000
ENTRYPOINT ["./docker-entrypoint.sh"]
