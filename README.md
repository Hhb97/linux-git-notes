# Linux & Git Notes · 命令行工具链笔记

在线阅读：https://hhb97.github.io/linux-git-notes/

6 个阶段、27 篇笔记：命令行入门、文本处理、Shell 脚本、系统管理、Git、速查与面试。每篇包含 SVG 图解、带真实输出的命令、逐步推演的例子、常见坑与自测题。纯静态，无构建步骤。

## 目录

| 路径 | 内容 |
| --- | --- |
| `docs/` | Markdown 正文，`docs/<分类>/<页面>.md` |
| `assets/nav.js` | 目录与阅读顺序 |
| `tools/` | 索引生成与校验脚本 |

## 本地预览

```bash
python -m http.server 8000      # 打开 http://localhost:8000
```

## 新增或修改笔记

1. 按 [WRITING_GUIDE.md](WRITING_GUIDE.md) 写 `docs/<路径>.md`，新页面在 `assets/nav.js` 登记；
2. 运行下面四条命令（CI 会运行后三条）；
3. 改了 `assets/` 下的文件，把 `index.html` 里的 `?v=` 加一。

```bash
python tools/build_index.py     # 重建搜索索引
python tools/check.py           # 页面结构、链接、索引是否最新
python tools/svgcheck.py docs   # 图解排版
python tools/check_code.py      # 逐页执行命令并核对输出；非 Linux 系统会跳过 Linux 专用部分
```

`check_code.py` 会真的执行正文里的命令（在临时目录中），建议在虚拟机或容器里运行。
