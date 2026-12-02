#!/usr/bin/env bash
# IAM 生产 PostgreSQL 备份脚本（Ubuntu / Linux Docker 主机上运行，行为对齐 backup-postgres.ps1）。
#
# 用法：
#   sudo bash deploy/backup-postgres.sh -OutputDirectory /opt/iam/shared/backups
#   sudo bash deploy/backup-postgres.sh -ValidateOnly
#
# 参数：
#   -OutputDirectory <绝对路径>  仓库之外的受保护主机目录；必须显式传入，权限须为 700
#   -ValidateOnly               只做 Compose 配置与 pg_dump / pg_restore 版本检查，不落盘
#   -Force                      输出目录权限不是 700 时仅告警，不报错
#   -ComposeFile <路径>         默认：<脚本上级目录>/compose.production.yaml
#   -EnvironmentFile <路径>     默认：/opt/iam/shared/.env.production.local
#   -PostgresService <名称>     默认：postgres
#
# 约定：
#   - 产出 custom-format dump：iam-postgres-<UTC时间戳>Z-<随机8位>.dump 与 .sha256 sidecar
#   - 写完后在 postgres 容器内用 pg_restore --list 校验可读；预检 / 归档可读 ≠ 可恢复，须另做恢复演练
#   - 连接走 postgres 容器内本地 socket，密码不进入命令参数、日志或本脚本
#   - dump 不含 .env、数据库 roles / 全局对象、OIDC 私钥，须分别保管；脚本不加密、不异地、不调度
set -Eeuo pipefail

umask 077

script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
compose_file=$script_dir/../compose.production.yaml
environment_file=/opt/iam/shared/.env.production.local
postgres_service=postgres
output_directory=''
validate_only=false
force=false

# 复用文件头部的用法注释，避免两处维护。
usage() {
  sed -n '2,/^set -Eeuo pipefail/{/^set -Eeuo pipefail/d;p;}' "${BASH_SOURCE[0]}" | sed -e 's/^#//' -e 's/^ //'
}

die() {
  echo "错误：$*" >&2
  exit 1
}

warn() {
  echo "警告：$*" >&2
}

require_value() {
  [[ $# -ge 2 && -n ${2:-} ]] || { usage >&2; die "$1 需要一个非空参数"; }
}

while [[ $# -gt 0 ]]; do
  case $1 in
    -OutputDirectory) require_value "$@"; output_directory=$2; shift 2 ;;
    -ComposeFile) require_value "$@"; compose_file=$2; shift 2 ;;
    -EnvironmentFile) require_value "$@"; environment_file=$2; shift 2 ;;
    -PostgresService) require_value "$@"; postgres_service=$2; shift 2 ;;
    -ValidateOnly) validate_only=true; shift ;;
    -Force) force=true; shift ;;
    -h|--help) usage; exit 0 ;;
    *) usage >&2; die "未知参数：$1" ;;
  esac
done

# 相对路径按当前工作目录解析为绝对路径，后续 docker compose 调用不依赖 cwd。
resolve_file() {
  [[ -f $1 ]] || die "文件不存在：$1"
  realpath -- "$1"
}

compose_file=$(resolve_file "$compose_file")
host_nginx_compose_file=$(resolve_file "$(dirname -- "$compose_file")/compose.production.host-nginx.yaml")
environment_file=$(resolve_file "$environment_file")

docker compose version --short >/dev/null || die '需要可用的 Docker Compose V2 CLI。'
compose=(docker compose -f "$compose_file" -f "$host_nginx_compose_file" --env-file "$environment_file")

# 自目标目录逐级向上查找 .git，命中即视为仓库目录。
inside_repository() {
  local dir=$1
  while :; do
    [[ -e "$dir/.git" ]] && return 0
    [[ "$dir" == / ]] && return 1
    dir=$(dirname -- "$dir")
  done
}

prepare_output_directory() {
  local stripped=${output_directory%/} mode
  [[ $output_directory == /* && -n $stripped ]] || die '-OutputDirectory 必须是绝对路径。'
  output_directory=$(realpath -m -- "$stripped")
  if inside_repository "$output_directory"; then
    die '输出目录位于仓库内，拒绝写入备份；请指定仓库之外的受保护目录。'
  fi
  if [[ ! -d "$output_directory" ]]; then
    [[ -e "$output_directory" ]] && die "输出路径已存在且不是目录：$output_directory"
    # umask 077 保证新建目录为 700；父目录不存在时直接失败，不递归创建。
    mkdir -- "$output_directory" || die "无法创建输出目录（父目录须已存在）：$output_directory"
  fi
  mode=$(stat -c '%a' -- "$output_directory")
  if [[ $mode != 700 ]]; then
    if [[ $force == true ]]; then
      warn "输出目录权限为 $mode（非 700），已按 -Force 继续。"
    else
      die "输出目录权限为 $mode，必须为 700；修正权限或使用 -Force。"
    fi
  fi
}

# 只检查配置解析，不打印包含环境值的 Compose 展开结果。
"${compose[@]}" config --quiet || die 'Compose 配置解析失败，请检查环境文件与必填变量。'

if [[ $validate_only == true ]]; then
  "${compose[@]}" exec -T "$postgres_service" sh -ec 'pg_dump --version && pg_restore --version' >/dev/null \
    || die 'pg_dump / pg_restore 版本检查失败，请确认 postgres 服务在运行。'
  echo '备份预检通过。未创建归档、未修改数据库。'
  exit 0
fi

[[ -n $output_directory ]] || die '正式备份必须使用 -OutputDirectory 显式指定仓库外的受保护目录。'
prepare_output_directory

stamp=$(date -u +%Y%m%dT%H%M%SZ)
random_suffix=$(od -An -N4 -tx1 /dev/urandom | tr -d ' \n')
archive_name="iam-postgres-${stamp}-${random_suffix}.dump"
archive_path=$output_directory/$archive_name
partial_path=$archive_path.partial
[[ ! -e $archive_path && ! -e $partial_path ]] || die "备份目标已存在，拒绝覆盖：$archive_path"
# 任何一步失败都清掉半成品，避免留下会被误认为有效备份的文件。
trap 'rm -f -- "$partial_path"' EXIT

# custom-format dump 经 stdout 直接写到宿主机文件（umask 077 → 600）；postgres 镜像本地 socket 默认 trust，无需密码。
if ! "${compose[@]}" exec -T "$postgres_service" pg_dump -U iam -Fc iam > "$partial_path"; then
  die 'pg_dump 导出失败。'
fi
[[ -s "$partial_path" ]] || die "备份归档为空：$archive_path"
if ! "${compose[@]}" exec -T "$postgres_service" pg_restore --list < "$partial_path" >/dev/null; then
  die 'pg_restore --list 校验失败，归档不可读。'
fi
mv -- "$partial_path" "$archive_path"

# sidecar 只记录文件名（与 .ps1 版格式一致），可在备份目录内用 sha256sum -c 校验。
(cd -- "$output_directory" && sha256sum -b -- "$archive_name") > "$archive_path.sha256"

echo "备份已创建：$archive_path"
echo "SHA-256：$(cut -d' ' -f1 "$archive_path.sha256")"
echo '归档已在 PostgreSQL 容器内通过 pg_restore --list 检查；这不等于完成恢复演练。'
