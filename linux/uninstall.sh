#!/usr/bin/env bash
set -euo pipefail

theme_name=NaiwaCursors
system=0

usage() {
    cat <<'EOF'
用法：linux/uninstall.sh [--system] [--theme-name <名称>]
默认从 ${XDG_DATA_HOME:-$HOME/.local/share}/icons 卸载。
  --system             从 /usr/share/icons 卸载
  --theme-name <名称>   卸载指定主题（默认 NaiwaCursors）
  -h, --help           显示帮助
EOF
}

while (($#)); do
    case "$1" in
        --system) system=1; shift ;;
        --theme-name)
            if [[ -z "${2:-}" || "$2" == -* ]]; then
                echo '--theme-name 需要一个参数。' >&2
                exit 2
            fi
            theme_name=$2
            shift 2 ;;
        -h|--help) usage; exit 0 ;;
        *) printf '未知参数：%s\n' "$1" >&2; usage >&2; exit 2 ;;
    esac
done

theme_pattern='^[a-zA-Z0-9][a-zA-Z0-9._-]*$'
if ! [[ "$theme_name" =~ $theme_pattern ]]; then
    echo '主题名称须以英文字母或数字开头，只允许英文字母、数字、点、下划线和连字符。' >&2
    exit 2
fi
if ((system)); then
    icons_dir=/usr/share/icons
else
    data_home=${XDG_DATA_HOME:-${HOME:?请设置 HOME}/.local/share}
    if [[ "$data_home" != /* ]]; then
        echo 'XDG_DATA_HOME 必须是绝对路径。' >&2
        exit 2
    fi
    icons_dir=${data_home%/}/icons
fi

target=$icons_dir/$theme_name
if [[ -e "$target" || -L "$target" ]]; then
    rm -rf -- "$target"
    printf '主题已卸载：%s\n' "$target"
else
    printf '未找到已安装的主题：%s\n' "$target"
fi
