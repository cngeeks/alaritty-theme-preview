# Alacritty 主题预览

在浏览器里预览 [alacritty/alacritty-theme](https://github.com/alacritty/alacritty-theme) 的全部配色。页面是静态的，用每个主题 toml 里的 ANSI 颜色画出同一段终端样例，方便对比目录、diff 和报错。

打开 `index.html` 即可，不需要启动服务器。搜索框可以按名称过滤，也可以只看深色或浅色。点开一张主题后，用左右方向键切换，可以复制 Alacritty 的 import 片段，也可以下载该提交上的 toml。

## 仓库内容

- `index.html`：预览页
- `themes.js`：由 `build.py` 生成的主题数据。文件已提交，打开页面时不必重新生成
- `build.py`：读取 `alacritty-theme/themes/*.toml`，写出 `themes.js`
- `favicon.svg`：Alacritty 官方图标，取自上游 `extra/logo/compat/alacritty-term.svg`
- `alacritty-theme`：上游主题仓库的子模块，包含 toml 和仓库自带的色条图片

## 克隆

```sh
git clone --recurse-submodules https://github.com/cngeeks/alaritty-theme-preview.git
```

如果克隆时没有带子模块，在项目目录执行：

```sh
git submodule update --init
```

## 更新主题

上游主题有变化时，在项目目录执行：

```sh
git submodule update --remote alacritty-theme
python3 build.py
git add themes.js alacritty-theme
git commit -m "更新 Alacritty 主题"
git push
```

`build.py` 只用 Python 3 标准库。它会把当时的 `alacritty-theme` 提交号写进 `themes.js`。预览页上的 toml 下载链接指向这一次提交，下载到的文件和画面一致。

请把新的 `themes.js` 和子模块指针一起提交。只拉取子模块、不运行 `build.py` 时，页面仍显示旧配色。

## 用到 Alacritty

把下载的 toml 放到本机后，在 `~/.config/alacritty/alacritty.toml` 里导入，例如：

```toml
[general]
import = [
  "~/.config/alacritty/alacritty-theme/themes/dracula.toml",
]
```

路径改成 toml 的实际位置。主配置里不要再写 `[colors]`。同名字段以主文件为准，会盖住导入的主题。
