# 奶蛙鼠标光标套装（Linux）

从 17 张设计母版生成标准 XCursor 主题，可在各 Linux 发行版的 Wayland 和 X11 桌面使用。默认内嵌 24 / 32 / 48 / 64 / 96 五档图像，热点按 `manifest.json` 等比缩放。

## 安装

构建需要 Python 3.9+ 和 Pillow 9.1+，也可以使用 `uv` 自动准备依赖。安装脚本优先使用已有的 Python 和 Pillow。

| 发行版 | 安装 Pillow |
| --- | --- |
| Fedora | `sudo dnf install python3-pillow` |
| Debian / Ubuntu | `sudo apt install python3-pil` |
| Arch Linux | `sudo pacman -S python-pillow` |

其他发行版可参阅 [uv 安装说明](https://docs.astral.sh/uv/getting-started/installation/)。

在仓库根目录执行下列命令，将主题安装到 `${XDG_DATA_HOME:-$HOME/.local/share}/icons`。

```bash
./linux/install.sh
```

若要安装到 `/usr/share/icons` 供所有用户使用，可先用当前用户构建，再执行系统级安装。

```bash
uv run linux/build.py --verify
sudo ./linux/install.sh --system
```

已安装 Pillow 时，可以用 `python3 linux/build.py --verify` 构建。系统级安装完成后，在自己的桌面会话中启用主题。

## 启用

以下示例使用默认主题名 `NaiwaCursors`。安装时指定 `--theme-name` 的话，在设置中使用同一个名称。

### GNOME

```bash
gsettings set org.gnome.desktop.interface cursor-theme NaiwaCursors
```

### KDE Plasma

打开「系统设置 → 光标」，选择 `NaiwaCursors` 并应用。Plasma 6 也可以运行 `plasma-apply-cursortheme NaiwaCursors`。

### Niri

在 Niri 的 `config.kdl` 中添加此块。已有 `cursor` 块时，在块内设置 `xcursor-theme`。

```kdl
cursor {
    xcursor-theme "NaiwaCursors"
}
```

### Hyprland

在 `hyprland.conf` 中设置环境变量，然后重新登录会话。

```ini
env = XCURSOR_THEME,NaiwaCursors
```

### Sway

在 Sway 配置中加入以下内容，然后运行 `swaymsg reload`。

```ini
seat * xcursor_theme NaiwaCursors 24
```

### X11

在 `~/.Xresources` 中加入以下内容，然后运行 `xrdb -merge ~/.Xresources`。已打开的应用可能需要重启。

```text
Xcursor.theme: NaiwaCursors
```

对于奶蛙主题未绘制的状态（如缩放和复制），在系统已安装 Adwaita 光标主题时，XCursor 会按主题声明回退到 Adwaita。

## 自定义尺寸

```bash
uv run linux/build.py --sizes 24,32,48,64 --verify
./linux/install.sh --sizes 24,32,48,64 --theme-name NaiwaCompact
```

构建产物默认位于 `linux/dist/<主题名>`。`--output <目录>` 可指定主题目录，仓库内的输出仍须放在 `linux/dist/` 下。修改母版或热点后，可运行 `./linux/install.sh --rebuild` 重新构建并安装。

## 卸载

先在桌面设置中改回其他主题，再运行对应的卸载命令。

```bash
./linux/uninstall.sh
sudo ./linux/uninstall.sh --system
```

卸载自定义主题时加上 `--theme-name <名称>`。
