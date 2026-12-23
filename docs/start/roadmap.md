---
level: 基础
tags: [学习路线, 命令行, Unix 哲学]
summary: 为什么要学命令行、按什么顺序学，用一份 8 行的日志体会「小命令拼起来解决问题」。
---

# 学习路线：把命令行用顺手

> [!ABSTRACT] 一句话版本
> - 命令行的威力不在某个命令，而在**能拼接**：上一个的输出就是下一个的输入。
> - 先弄懂 Shell 怎么解释你敲的那一行，再记命令，能少踩一半的坑。
> - Git 也一样：先懂提交、分支是什么，再背命令。

## 一、六个阶段

<figure class="fig">
<svg viewBox="0 0 760 240" class="dg" role="img" aria-label="图 1：六个学习阶段的推荐顺序">
<rect class="b1" x="60" y="30" width="192" height="62" rx="8"/>
<text class="tb" x="156" y="51" text-anchor="middle" dominant-baseline="middle">① 命令行入门</text>
<text class="ts" x="156" y="72" text-anchor="middle" dominant-baseline="middle">展开、引用、文件</text>
<line class="l" x1="252" y1="61" x2="284" y2="61" marker-end="url(#arr)"/>
<rect class="b2" x="284" y="30" width="192" height="62" rx="8"/>
<text class="tb" x="380" y="51" text-anchor="middle" dominant-baseline="middle">② 文本处理</text>
<text class="ts" x="380" y="72" text-anchor="middle" dominant-baseline="middle">管道、grep、awk</text>
<line class="l" x1="476" y1="61" x2="508" y2="61" marker-end="url(#arr)"/>
<rect class="b3" x="508" y="30" width="192" height="62" rx="8"/>
<text class="tb" x="604" y="51" text-anchor="middle" dominant-baseline="middle">③ Shell 脚本</text>
<text class="ts" x="604" y="72" text-anchor="middle" dominant-baseline="middle">判断、清理、加锁</text>
<rect class="b5" x="60" y="150" width="192" height="62" rx="8"/>
<text class="tb" x="156" y="171" text-anchor="middle" dominant-baseline="middle">④ 系统管理</text>
<text class="ts" x="156" y="192" text-anchor="middle" dominant-baseline="middle">进程、服务、网络</text>
<line class="l" x1="252" y1="181" x2="284" y2="181" marker-end="url(#arr)"/>
<rect class="b1" x="284" y="150" width="192" height="62" rx="8"/>
<text class="tb" x="380" y="171" text-anchor="middle" dominant-baseline="middle">⑤ Git</text>
<text class="ts" x="380" y="192" text-anchor="middle" dominant-baseline="middle">模型、分支、撤销</text>
<line class="l" x1="476" y1="181" x2="508" y2="181" marker-end="url(#arr)"/>
<rect class="b2" x="508" y="150" width="192" height="62" rx="8"/>
<text class="tb" x="604" y="171" text-anchor="middle" dominant-baseline="middle">⑥ 速查与面试</text>
<text class="ts" x="604" y="192" text-anchor="middle" dominant-baseline="middle">场景题、易混点</text>
<line class="l" x1="604" y1="92" x2="604" y2="121"/>
<line class="l" x1="604" y1="121" x2="156" y2="121"/>
<line class="l" x1="156" y1="121" x2="156" y2="150" marker-end="url(#arr)"/>
</svg>
<figcaption>图 1：前三步是通用能力，后三步按需要深入</figcaption>
</figure>

| 你的情况 | 建议 |
| --- | --- |
| 只会 `cd`、`ls` | 按顺序读 ① 和 ②，每条命令都自己敲一遍 |
| 能用但总出怪问题 | [展开与引用](#/start/shell-basics) → [可靠的脚本](#/script/robust) |
| 要上服务器查问题 | [进程](#/sys/process) → [网络](#/sys/network) → [60 秒排障](#/sys/troubleshoot) |
| Git 只会三板斧 | [Git 模型](#/git/model) → [撤销与找回](#/git/undo) → [远程协作](#/git/remote) |

## 二、思路：小命令拼起来

<figure class="fig">
<svg viewBox="0 0 760 190" class="dg" role="img" aria-label="图 2：把三个小命令用管道接起来，得到访问最多的路径">
<rect class="b" x="14" y="56" width="134" height="60" rx="8"/>
<text class="tb" x="81" y="76" text-anchor="middle" dominant-baseline="middle">access.log</text>
<text class="ts" x="81" y="97" text-anchor="middle" dominant-baseline="middle">8 行日志</text>
<line class="l" x1="148" y1="86" x2="162" y2="86" marker-end="url(#arr)"/>
<rect class="b1" x="162" y="56" width="134" height="60" rx="8"/>
<text class="tb" x="229" y="76" text-anchor="middle" dominant-baseline="middle">awk '{print $4}'</text>
<text class="ts" x="229" y="97" text-anchor="middle" dominant-baseline="middle">取出路径这一列</text>
<line class="l" x1="296" y1="86" x2="310" y2="86" marker-end="url(#arr)"/>
<rect class="b1" x="310" y="56" width="134" height="60" rx="8"/>
<text class="tb" x="377" y="76" text-anchor="middle" dominant-baseline="middle">sort | uniq -c</text>
<text class="ts" x="377" y="97" text-anchor="middle" dominant-baseline="middle">相同的数一数</text>
<line class="l" x1="444" y1="86" x2="458" y2="86" marker-end="url(#arr)"/>
<rect class="b1" x="458" y="56" width="134" height="60" rx="8"/>
<text class="tb" x="525" y="76" text-anchor="middle" dominant-baseline="middle">sort -rn</text>
<text class="ts" x="525" y="97" text-anchor="middle" dominant-baseline="middle">按次数倒序</text>
<line class="l" x1="592" y1="86" x2="606" y2="86" marker-end="url(#arr)"/>
<rect class="b2" x="606" y="56" width="134" height="60" rx="8"/>
<text class="tb" x="673" y="76" text-anchor="middle" dominant-baseline="middle">head -1</text>
<text class="ts" x="673" y="97" text-anchor="middle" dominant-baseline="middle">4 /api/meters</text>
<text class="ta" x="380" y="150" text-anchor="middle" dominant-baseline="middle">每个命令只做一件事，中间传的是一行一行的文本</text>
</svg>
<figcaption>图 2：一条流水线，每一站只干一件事</figcaption>
</figure>

先造一份日志，每列依次是时间、IP、方法、路径、状态码、耗时（毫秒）：

```bash
cat > access.log <<'EOF'
10:00:01 10.0.0.5 GET /api/meters 200 35
10:00:02 10.0.0.8 GET /api/meters 200 41
10:00:02 10.0.0.5 POST /api/readings 201 88
10:00:03 10.0.0.9 GET /api/meters 500 1203
10:00:04 10.0.0.5 GET /login 200 12
10:00:05 10.0.0.8 POST /api/readings 500 2010
10:00:06 10.0.0.5 GET /api/meters 200 38
10:00:07 10.0.0.7 GET /favicon.ico 404 3
EOF
wc -l access.log
```

```output
8 access.log
```

问题：哪个路径访问最多？

```bash
awk '{print $4}' access.log | sort | uniq -c | sort -rn | head -3
```

```output
      4 /api/meters
      2 /api/readings
      1 /login
```

写成 Java 或 Python，要读文件、切分、建哈希表、排序，十几行。这里是五个小命令。更重要的是改起来快：想看出错的路径，前面加个条件就行。

```bash
awk '$5 >= 500 {print $4}' access.log | sort | uniq -c
```

```output
      1 /api/meters
      1 /api/readings
```

## 三、怎么敲、怎么查

不认识的命令，按这个顺序查：

```bash
type cd                      # 内置命令，不是一个程序文件
type -t grep awk             # 是外部程序还是别名、函数
help test | head -2          # 内置命令看 help
```

```output
cd is a shell builtin
file
file
test: test [expr]
    Evaluate conditional expression.
```

外部命令用 `命令 --help` 看概要，`man 命令` 看完整手册。在手册里按 `/` 搜索，`n` 跳到下一处，`q` 退出。

选项大多遵守同一套习惯：

| 写法 | 含义 |
| --- | --- |
| `-r -f`、`-rf` | 短选项可以合并 |
| `--recursive` | 长选项，写脚本时更易读 |
| `-n 5`、`-n5` | 选项带值 |
| `--` | 后面全是参数，不再当选项 |
| `-` | 多数命令里代表标准输入 |

```bash
touch -- -n.txt              # 文件名以减号开头
ls -- -n.txt
rm -- -n.txt
```

```output
-n.txt
```

## 例子：一步一步拼出命令

不要一上来就写一整行。每加一段，看一眼中间结果。目标：平均耗时最高的接口。

```bash
awk '{print $4, $6}' access.log | head -3
```

```output
/api/meters 35
/api/meters 41
/api/readings 88
```

```bash
awk '{sum[$4] += $6; n[$4]++} END {for (p in sum) printf "%.0f %s\n", sum[p]/n[p], p}' access.log | sort -rn
```

```output
1049 /api/readings
329 /api/meters
12 /login
3 /favicon.ico
```

| 步骤 | 验证什么 |
| --- | --- |
| 只取两列 | 列号有没有数错 |
| 累加和计数 | `/api/readings` 是 (88 + 2010) ÷ 2 = 1049，对得上 |
| 排序 | 最大的在最前面 |

拼错时也用同样的办法倒着拆：去掉最后一段，看前面的输出是不是你以为的样子。

## 深化：什么时候不该用命令行

一行命令超过三四个管道、需要嵌套判断、要处理带引号的 CSV 时，换 Python 更快，也更容易维护，可以看 [Python 笔记](https://hhb97.github.io/python-notes/)。命令行最适合的是**一次性的查询**和**把现成的程序串起来**。

另外，`awk`、`grep` 在不同系统上有差异：Linux 是 GNU 版本，macOS 自带的是 BSD 版本，选项不完全相同（例如 `sed -i`）。本站的命令和输出以 Linux（Ubuntu）为准。

## 常见坑

- **从网上复制命令直接用 root 执行**：先读懂每一段，尤其是 `rm`、`dd`、`>`、`curl … | bash`。
- **在生产机上练习**：开一台虚拟机或容器，弄坏了重来。
- **背选项**：常用的就那么十几个，其余的现查。
- **不看报错**：Linux 的报错通常写得很清楚，`Permission denied`、`No such file or directory` 已经说明了方向。

## 自测题

> [!QUESTION] `sort | uniq -c` 里为什么必须先排序？
> `uniq` 只合并**相邻**的相同行。不先排序，同一个路径分散在不同位置，会被数成好几份。

> [!QUESTION] `cd` 为什么是内置命令，不能是独立程序？
> 独立程序运行在子进程里，它改变的是自己的当前目录，退出后父进程的 Shell 不受影响。只有 Shell 自己执行，才能改变自己的目录。

> [!QUESTION] 怎么删除名为 `-rf` 的文件？
> `rm -- -rf`，或者 `rm ./-rf`。`--` 表示后面不再是选项。

> [!QUESTION] 例子中 `/api/readings` 平均 1049 毫秒，能说明这个接口慢吗？
> 不能只看平均值。它只有两次请求，一次 88 毫秒，一次 2010 毫秒且返回 500。真正的问题是那次失败，要看原始记录和更多样本。
