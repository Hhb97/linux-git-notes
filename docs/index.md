<div class="hero">
<div class="eyebrow">Linux &amp; Git Notes · 命令行工具链</div>
<h1>每条命令，都看得到真实输出</h1>
<p>从 Shell 怎么理解你敲的那一行，到日志分析、可靠的脚本、服务器排障，再到 Git 的模型与协作。正文里的命令和输出，都在 Ubuntu 上逐页执行核对过；只讲写法的会标明「示意」。</p>
<div class="hero-actions">
<a class="btn btn-primary" href="#/start/roadmap">从学习路线开始</a>
<a class="btn btn-ghost" href="#/review/cheatsheet">直接看速查表</a>
</div>
</div>

<div id="reviewBox"></div>
<div id="home-stats"></div>

## 学习地图

<figure class="fig">
<svg viewBox="0 0 760 240" class="dg" role="img" aria-label="学习路线：命令行入门、文本处理、Shell 脚本、系统管理、Git、速查与面试">
<text class="ts" x="380" y="22" text-anchor="middle" dominant-baseline="middle">上排是通用能力，下排按需要深入</text>
<a href="#/start/roadmap">
<rect class="b1" x="50" y="40" width="200" height="60" rx="10"/>
<text class="tb" x="150" y="60" text-anchor="middle" dominant-baseline="middle">① 命令行入门</text>
<text class="ts" x="150" y="81" text-anchor="middle" dominant-baseline="middle">展开、引用、文件</text>
</a>
<line class="l" x1="250" y1="70" x2="280" y2="70" marker-end="url(#arr)"/>
<a href="#/text/pipe">
<rect class="b2" x="280" y="40" width="200" height="60" rx="10"/>
<text class="tb" x="380" y="60" text-anchor="middle" dominant-baseline="middle">② 文本处理</text>
<text class="ts" x="380" y="81" text-anchor="middle" dominant-baseline="middle">管道、grep、awk</text>
</a>
<line class="l" x1="480" y1="70" x2="510" y2="70" marker-end="url(#arr)"/>
<a href="#/script/basics">
<rect class="b3" x="510" y="40" width="200" height="60" rx="10"/>
<text class="tb" x="610" y="60" text-anchor="middle" dominant-baseline="middle">③ Shell 脚本</text>
<text class="ts" x="610" y="81" text-anchor="middle" dominant-baseline="middle">可靠、清理、加锁</text>
</a>
<a href="#/sys/permission">
<rect class="b5" x="50" y="148" width="200" height="60" rx="10"/>
<text class="tb" x="150" y="168" text-anchor="middle" dominant-baseline="middle">④ 系统管理</text>
<text class="ts" x="150" y="189" text-anchor="middle" dominant-baseline="middle">进程、服务、网络、SSH</text>
</a>
<line class="l" x1="250" y1="178" x2="280" y2="178" marker-end="url(#arr)"/>
<a href="#/git/model">
<rect class="b1" x="280" y="148" width="200" height="60" rx="10"/>
<text class="tb" x="380" y="168" text-anchor="middle" dominant-baseline="middle">⑤ Git</text>
<text class="ts" x="380" y="189" text-anchor="middle" dominant-baseline="middle">模型、分支、撤销、协作</text>
</a>
<line class="l" x1="480" y1="178" x2="510" y2="178" marker-end="url(#arr)"/>
<a href="#/review/cheatsheet">
<rect class="b2" x="510" y="148" width="200" height="60" rx="10"/>
<text class="tb" x="610" y="168" text-anchor="middle" dominant-baseline="middle">⑥ 速查与面试</text>
<text class="ts" x="610" y="189" text-anchor="middle" dominant-baseline="middle">场景题、易混点</text>
</a>
<line class="l" x1="610" y1="100" x2="610" y2="124"/>
<line class="l" x1="610" y1="124" x2="150" y2="124"/>
<line class="l" x1="150" y1="124" x2="150" y2="148" marker-end="url(#arr)"/>
</svg>
<figcaption>图 1：六个阶段的推荐顺序，方块可点击</figcaption>
</figure>

## 按目标选路线

| 你想做什么 | 怎么读 |
| --- | --- |
| **看懂并分析日志** | [管道](#/text/pipe) → [grep](#/text/grep) → [sed 与 awk](#/text/sed-awk) → [日志统计实战](#/text/log-stats) |
| **写能上生产的脚本** | [展开与引用](#/start/shell-basics) → [脚本基础](#/script/basics) → [可靠的脚本](#/script/robust) → [实战脚本](#/script/practice) |
| **上服务器排查问题** | [排障流程](#/sys/troubleshoot) → [进程](#/sys/process) → [磁盘](#/sys/storage) → [网络](#/sys/network) |
| **真正弄懂 Git** | [Git 模型](#/git/model) → [分支与变基](#/git/branch) → [撤销与找回](#/git/undo) → [远程协作](#/git/remote) |
| **准备面试** | [速查与易混概念](#/review/cheatsheet) → [高频题与场景题](#/review/interview) |

<div id="home-cats"></div>

## 每篇怎么用

- **先看「一句话版本」**，再跟着例子把命令自己敲一遍。同一页的命令要**从上到下**执行，后面的会用到前面建的文件。
- 标着「输出」的是实际运行结果；开头写着 `# 示意` 的只讲写法，需要真实服务器或者有破坏性，不要直接复制执行。
- 开头写着 `# 文件：hello.sh` 的是脚本：去掉这一行，存成对应的文件，再 `chmod +x` 加上执行权限。开头写着 `# 需要 Linux` 的，在 Git Bash 或 macOS 上结果可能不同。
- 以 Linux（Ubuntu）和 bash 为准。macOS 自带的 `sed`、`date`、`stat` 等选项不同，Windows 上可以用 WSL 或 Git Bash 练习大部分内容。
- **练习请用自己的虚拟机、容器或临时目录**，不要在生产服务器上试。
- 自测题标记掌握程度后，会按 1 / 3 / 7 / 14 / 30 天安排复习，进度只存在本机浏览器。
- 快捷键：<kbd>Ctrl</kbd> + <kbd>K</kbd> 或 <kbd>/</kbd> 打开全文搜索。

相关笔记站：[操作系统](https://hhb97.github.io/os-notes/)（进程、内存、文件系统的原理）、[计算机网络](https://hhb97.github.io/network-notes/)、[Java 运维](https://hhb97.github.io/java-ops-notes/)、[Python](https://hhb97.github.io/python-notes/)。
