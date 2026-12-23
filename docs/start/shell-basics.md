---
level: 基础
tags: [展开, 引号, 退出码, 环境变量]
summary: 弄清 Shell 在执行命令之前做了哪些替换，单引号和双引号差在哪，以及退出码和环境变量怎么用。
---

# 命令行怎么工作：展开、引用与退出码

> [!ABSTRACT] 一句话版本
> - 你敲的一行，会先经过**变量替换、切分、通配符展开**，程序拿到的是结果。
> - 变量一律加双引号写成 `"$x"`；要原样传递就用单引号。
> - 每个命令结束都有退出码，0 是成功，`&&`、`||`、`if` 都靠它判断。

## 一、执行之前发生了什么

<figure class="fig">
<svg viewBox="0 0 760 230" class="dg" role="img" aria-label="图 1：Shell 执行一行命令之前的处理步骤">
<rect class="b" x="12" y="50" width="136" height="62" rx="8"/>
<text class="tb" x="80" y="71" text-anchor="middle" dominant-baseline="middle">读入一行</text>
<text class="ts" x="80" y="92" text-anchor="middle" dominant-baseline="middle">ls -l $dir/*.log</text>
<line class="l" x1="148" y1="81" x2="161" y2="81" marker-end="url(#arr)"/>
<rect class="b1" x="161" y="50" width="136" height="62" rx="8"/>
<text class="tb" x="229" y="71" text-anchor="middle" dominant-baseline="middle">变量、命令替换</text>
<text class="ts" x="229" y="92" text-anchor="middle" dominant-baseline="middle">$dir → my logs</text>
<line class="l" x1="297" y1="81" x2="310" y2="81" marker-end="url(#arr)"/>
<rect class="b4" x="310" y="50" width="136" height="62" rx="8"/>
<text class="tb" x="378" y="71" text-anchor="middle" dominant-baseline="middle">按空白切分</text>
<text class="ts" x="378" y="92" text-anchor="middle" dominant-baseline="middle">没加引号才会切</text>
<line class="l" x1="446" y1="81" x2="459" y2="81" marker-end="url(#arr)"/>
<rect class="b3" x="459" y="50" width="136" height="62" rx="8"/>
<text class="tb" x="527" y="71" text-anchor="middle" dominant-baseline="middle">通配符展开</text>
<text class="ts" x="527" y="92" text-anchor="middle" dominant-baseline="middle">*.log → 文件名</text>
<line class="l" x1="595" y1="81" x2="608" y2="81" marker-end="url(#arr)"/>
<rect class="b2" x="608" y="50" width="136" height="62" rx="8"/>
<text class="tb" x="676" y="71" text-anchor="middle" dominant-baseline="middle">执行命令</text>
<text class="ts" x="676" y="92" text-anchor="middle" dominant-baseline="middle">程序拿到参数列表</text>
<text class="ta" x="380" y="150" text-anchor="middle" dominant-baseline="middle">程序看不到 $dir，也看不到 *，它拿到的是处理完的结果</text>
<text class="t" x="380" y="180" text-anchor="middle" dominant-baseline="middle">红色那一步是大多数怪问题的来源：值里有空格，一个参数变成两个</text>
</svg>
<figcaption>图 1：从敲下回车到程序启动，中间有好几步替换</figcaption>
</figure>

用一个只负责显示参数的函数，就能看清程序到底收到了什么：

```bash
show() { echo "共 $# 个参数"; for a in "$@"; do echo "  [$a]"; done; }
touch a.log b.log "my file.log"
show *.log
show "*.log"
```

```output
共 3 个参数
  [a.log]
  [b.log]
  [my file.log]
共 1 个参数
  [*.log]
```

`*.log` 是 **Shell 展开的**，不是程序展开的。所以 `ls *.log` 和 `echo *.log` 看到的是同一份文件列表。

没有匹配的文件时，默认把 `*.log` 原样传过去，程序就会报「没有这个文件」：

```bash
ls *.xyz
```

```output
ls: cannot access '*.xyz': No such file or directory
```

## 二、引号

<figure class="fig">
<svg viewBox="0 0 760 180" class="dg" role="img" aria-label="图 2：不加引号与加引号时程序收到的参数个数">
<text class="tm" x="20" y="40" dominant-baseline="middle">f="my file.txt"</text>
<text class="tm" x="20" y="86" dominant-baseline="middle">rm $f</text>
<rect class="b4" x="170" y="68" width="110" height="34"/>
<text class="tm" x="225" y="85" text-anchor="middle" dominant-baseline="middle">my</text>
<rect class="b4" x="290" y="68" width="110" height="34"/>
<text class="tm" x="345" y="85" text-anchor="middle" dominant-baseline="middle">file.txt</text>
<text class="ta" x="430" y="85" dominant-baseline="middle">2 个参数：删了两个不相干的文件</text>
<text class="tm" x="20" y="140" dominant-baseline="middle">rm "$f"</text>
<rect class="b2" x="170" y="122" width="230" height="34"/>
<text class="tm" x="285" y="139" text-anchor="middle" dominant-baseline="middle">my file.txt</text>
<text class="t" x="430" y="139" dominant-baseline="middle">1 个参数：正确</text>
</svg>
<figcaption>图 2：双引号的作用，就是阻止切分</figcaption>
</figure>

```bash
name="my file.log"; n=3
show $name
show "$name"
echo '单引号：$name $(date) 都不处理'
echo "双引号：$name，$((n + 1))，$(echo 命令的输出)"
```

```output
共 2 个参数
  [my]
  [file.log]
共 1 个参数
  [my file.log]
单引号：$name $(date) 都不处理
双引号：my file.log，4，命令的输出
```

| 写法 | 变量替换 | 切分和通配 | 用在哪 |
| --- | --- | --- | --- |
| `$x` | 有 | **有** | 基本不用 |
| `"$x"` | 有 | 没有 | 默认写法 |
| `'$x'` | 没有 | 没有 | awk、sed 程序，正则表达式 |
| `$'\t'` | 没有 | 没有 | 需要制表符、换行等转义字符 |

> [!CAUTION] 变量为空时的灾难
> `rm -rf $dir/` 在 `$dir` 没有定义时，会变成 `rm -rf /`。写成 `rm -rf "${dir:?没有设置}/"`，变量为空就直接报错停下。

```bash
unset dir
( echo "准备删除 ${dir:?没有设置}/" )
```

```output
bash: dir: 没有设置
```

## 三、变量的常用写法

```bash
f=/var/log/app/server.log.gz
echo "${f##*/}"              # 去掉最长的前缀 */，得到文件名
echo "${f%/*}"               # 去掉最短的后缀 /*，得到目录
echo "${f%.gz}"              # 去掉后缀
echo "${port:-8080}"         # 没有值就用默认值
s="M1,M2,M3"; echo "${s//,/ } 长度 ${#s}"
```

```output
server.log.gz
/var/log/app
/var/log/app/server.log
8080
M1 M2 M3 长度 8
```

记忆办法：`#` 在键盘上 `$` 的左边，去掉左边；`%` 在右边，去掉右边。写两个表示尽量多去。

花括号还能生成序列，它在变量替换**之前**执行，所以里面不能用变量：

```bash
echo file{1..3}.txt {a,b}{1,2}
mkdir -p proj/{src,test,docs} && ls proj
```

```output
file1.txt file2.txt file3.txt a1 a2 b1 b2
docs
src
test
```

## 四、退出码

```bash
grep -q root /etc/passwd-none 2>/dev/null; echo "文件不存在：$?"
echo hello | grep -q xyz;                  echo "没找到：$?"
echo hello | grep -q ell;                  echo "找到了：$?"
no_such_cmd 2>/dev/null;                   echo "命令不存在：$?"
```

```output
文件不存在：2
没找到：1
找到了：0
命令不存在：127
```

| 退出码 | 常见含义 |
| --- | --- |
| 0 | 成功 |
| 1、2 | 失败或用法错误，具体看程序 |
| 126 | 找到了但没有执行权限 |
| 127 | 找不到命令 |
| 128 + n | 被信号 n 终止，例如 137 = 128 + 9，被强制杀死 |

`&&` 表示成功才继续，`||` 表示失败才执行：

```bash
mkdir -p build && echo 建好了
false || echo 前面失败了
true && false || echo 注意：这里也会执行
```

```output
建好了
前面失败了
注意：这里也会执行
```

第三行说明 `A && B || C` **不等于 if-else**：A 成功但 B 失败时，C 也会执行。需要分支时老老实实写 `if`。

## 例子：带空格的文件名

目录里有三个文件，要逐个处理。常见的错误写法：

```bash
for f in $(ls *.log); do echo "处理 [$f]"; done
```

```output
处理 [a.log]
处理 [b.log]
处理 [my]
处理 [file.log]
```

正确写法是让 Shell 直接展开：

```bash
for f in *.log; do echo "处理 [$f]"; done
```

```output
处理 [a.log]
处理 [b.log]
处理 [my file.log]
```

| 写法 | 经过的步骤 | 结果 |
| --- | --- | --- |
| `$(ls *.log)` | 命令替换得到一段文本，再按空白切分 | 文件名里的空格被当成分隔符 |
| `*.log` | 通配符展开，**之后不再切分** | 每个文件名都是完整的一个参数 |

所以有一条通用规则：**不要解析 `ls` 的输出**。

## 深化：环境变量与子进程

普通变量只在当前 Shell 里有效，`export` 之后才会传给子进程。子进程改了什么，父进程都看不到：

```bash
A=1; export B=2
bash -c 'echo "A=[$A] B=[$B]"; B=99'
echo "回到父进程 B=$B"
APP_ENV=test bash -c 'echo "只对这一条命令生效：$APP_ENV"'
echo "之后：[${APP_ENV}]"
```

```output
A=[] B=[2]
回到父进程 B=2
只对这一条命令生效：test
之后：[]
```

这解释了几件常见的事：

- 执行 `./setenv.sh` 设置的变量不生效，要用 `source setenv.sh`，在当前 Shell 里执行；
- 在终端里能用的命令，定时任务里提示找不到，因为定时任务没有加载你的配置，`PATH` 很短；
- `sudo` 默认会清掉大部分环境变量。

配置文件的加载时机：登录时读 `~/.profile`（或 `~/.bash_profile`），打开交互式终端时读 `~/.bashrc`。别名写进 `~/.bashrc`，改完 `source ~/.bashrc` 或重开终端。

`PATH` 决定去哪些目录找命令，**从左到右，先找到的先用**：

```bash
mkdir -p mybin && printf '#!/bin/bash\necho 我的版本\n' > mybin/hello && chmod +x mybin/hello
PATH="$PWD/mybin:$PATH" bash -c hello
```

```output
我的版本
```

## 常见坑

- **赋值时加空格**：`x = 1` 会去执行名为 `x` 的命令，必须写 `x=1`。
- **变量后面紧跟文字**：`$name_v2` 找的是 `name_v2`，要写 `${name}_v2`。
- **单引号里放单引号**：不行，要写成 `'it'\''s'`，或改用双引号。
- **用反引号做命令替换**：`` `cmd` `` 嵌套困难，统一用 `$(cmd)`。
- **`echo` 输出不可控内容**：内容是 `-n` 时会被当成选项，用 `printf '%s\n' "$x"`。

## 自测题

> [!QUESTION] `grep error *.log` 里的 `*` 是谁处理的？
> Shell。它先把 `*.log` 展开成文件名列表，再启动 `grep`，`grep` 收到的是具体的文件名。

> [!QUESTION] `f="a b.txt"; rm $f` 会删除什么？
> 试图删除 `a` 和 `b.txt` 两个文件，而不是 `a b.txt`。没加引号，值被按空格切成了两个参数。

> [!QUESTION] 退出码 137 说明什么？
> 137 − 128 = 9，进程被 SIGKILL 杀死。常见原因是有人执行了 `kill -9`，或者内存不足被系统或容器平台杀掉。

> [!QUESTION] `${f%.*}` 和 `${f%%.*}` 对 `app.tar.gz` 各得到什么？
> 前者去掉最短的后缀，得到 `app.tar`；后者去掉最长的后缀，得到 `app`。

> [!QUESTION] 在脚本里 `cd /data`，脚本结束后终端为什么还在原来的目录？
> 脚本在子进程里运行，改变的是子进程自己的目录。用 `source` 执行，才会影响当前终端。
