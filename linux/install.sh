#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
theme_name=NaiwaCursors
system=0
rebuild=0
build_args=(--verify)

usage() {
    cat <<'EOF'
用法：linux/install.sh [--system] [--theme-name <名称>] [--sizes <尺寸列表>] [--rebuild]
默认安装到 ${XDG_DATA_HOME:-$HOME/.local/share}/icons。
  --system             安装到 /usr/share/icons
  --theme-name <名称>   使用指定主题名（默认 NaiwaCursors）
  --sizes <尺寸列表>    按逗号分隔的尺寸重新构建（如 24,32,48）
  --rebuild            强制重新构建
  -h, --help           显示帮助
EOF
}

while (($#)); do
    case "$1" in
        --system) system=1; shift ;;
        --theme-name|--sizes)
            if [[ -z "${2:-}" || "$2" == -* ]]; then
                printf '%s 需要一个参数。\n' "$1" >&2
                exit 2
            fi
            if [[ "$1" == --theme-name ]]; then
                theme_name=$2
            else
                build_args=(--verify --sizes "$2")
                rebuild=1
            fi
            shift 2 ;;
        --rebuild) rebuild=1; shift ;;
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

theme_dir=$SCRIPT_DIR/dist/$theme_name
target=$icons_dir/$theme_name
if [[ ! -L "$target" && "$target" -ef "$theme_dir" ]]; then
    echo '安装目录与构建目录相同。请检查 XDG_DATA_HOME。' >&2
    exit 1
fi

if ((rebuild)) || [[ ! -f "$theme_dir/index.theme" || ! -f "$theme_dir/cursors/default" ]]; then
    if python3 -c "import PIL" >/dev/null 2>&1; then
        builder=(python3)
    elif command -v uv >/dev/null 2>&1; then
        builder=(uv run)
    else
        cat >&2 <<'EOF'
构建需要 Python 3.9+ 和 Pillow（9.1+），也可以安装 uv 自动准备依赖。
Fedora          sudo dnf install python3-pillow
Debian / Ubuntu sudo apt install python3-pil
Arch Linux      sudo pacman -S python-pillow
uv              https://docs.astral.sh/uv/getting-started/installation/
EOF
        exit 1
    fi
    "${builder[@]}" "$SCRIPT_DIR/build.py" --theme-name "$theme_name" "${build_args[@]}"
fi

mkdir -p -- "$icons_dir"
rm -rf -- "$target"
cp -a -- "$theme_dir" "$target"
printf '主题已安装到 %s\n' "$target"

desktop=${XDG_CURRENT_DESKTOP:-}
case "${desktop,,}" in
    *gnome*)
        printf '在当前用户的会话中运行\n\n  gsettings set org.gnome.desktop.interface cursor-theme %s\n' "$theme_name" ;;
    *kde*|*plasma*)
        printf '打开「系统设置 → 光标」，选择 %s 并应用。\n' "$theme_name" ;;
    *niri*)
        printf '将以下设置加入 Niri 的 config.kdl（已有 cursor 块时，在块内设置 xcursor-theme）。\n\ncursor {\n    xcursor-theme "%s"\n}\n' "$theme_name" ;;
    *hyprland*)
        printf '将以下设置加入 hyprland.conf，然后重新登录会话。\n\nenv = XCURSOR_THEME,%s\n' "$theme_name" ;;
    *sway*)
        printf '将以下设置加入 Sway 配置，然后运行 swaymsg reload。\n\nseat * xcursor_theme %s 24\n' "$theme_name" ;;
    *)
        printf '在桌面环境的光标设置中选择 %s。X11 也可在 ~/.Xresources 中加入下列设置，然后运行 xrdb -merge ~/.Xresources。\n\nXcursor.theme: %s\n' "$theme_name" "$theme_name" ;;
esac
printf '其他桌面环境的启用方式见 %s/README.md。\n' "$SCRIPT_DIR"
