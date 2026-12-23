---
level: 基础
tags: [管道, 重定向, 标准错误, xargs]
summary: 三个标准流各是什么，重定向的顺序为什么重要，管道、tee、xargs 和进程替换怎么用。
---

# 管道与重定向

> [!ABSTRACT] 一句话版本
> - 每个程序有三个流：0 输入、1 输出、2 错误；管道 `|` 只传 1。
> - 输出和错误都存文件，写 `> f 2>&1`，顺序不能反。
> - 管道的退出码默认是**最后一个命令**的，前面失败会被掩盖，脚本里要开 `pipefail`。

## 一、三个标准流

<figure class="fig">
<svg viewBox="0 0 760 230" class="dg" role="img" aria-label="图 1：每个进程的三个标准流，以及重定向与管道如何改变去向">
<rect class="b1" x="300" y="80" width="160" height="64" rx="8"/>
<text class="tb" x="380" y="102" text-anchor="middle" dominant-baseline="middle">程序</text>
<text class="ts" x="380" y="123" text-anchor="middle" dominant-baseline="middle">例如 grep</text>
<rect class="b" x="40" y="92" width="150" height="40" rx="6"/>
<text class="t" x="115" y="112" text-anchor="middle" dominant-baseline="middle">键盘 / 文件</text>
<rect class="b2" x="560" y="40" width="170" height="40" rx="6"/>
<text class="tb" x="645" y="60" text-anchor="middle" dominant-baseline="middle">1 标准输出</text>
<rect class="b4" x="560" y="144" width="170" height="40" rx="6"/>
<text class="tb" x="645" y="164" text-anchor="middle" dominant-baseline="middle">2 标准错误</text>
<line class="l" x1="190" y1="112" x2="300" y2="112" marker-end="url(#arr)"/>
<text class="ts" x="245" y="98" text-anchor="middle" dominant-baseline="middle">0 输入</text>
<line class="l" x1="460" y1="98" x2="560" y2="62" marker-end="url(#arr)"/>
<line class="l" x1="460" y1="126" x2="560" y2="162" marker-end="url(#arr)"/>
<text class="ta" x="645" y="96" text-anchor="middle" dominant-baseline="middle">| 只接这一条</text>
<text class="ts" x="645" y="204" text-anchor="middle" dominant-baseline="middle">默认也显示在屏幕上</text>
<text class="tm" x="245" y="180" text-anchor="middle" dominant-baseline="middle">&lt; 改输入　&gt; 改输出　2&gt; 改错误</text>
</svg>
<figcaption>图 1：管道接的是 1，不是 2</figcaption>
</figure>

把正常输出和错误信息分开，好处是管道里只有数据，报错仍能显示给人看：

```bash
echo data > ok.txt
cat ok.txt no.txt | wc -l            # 错误信息没有进管道，照样显示
cat ok.txt no.txt > out.txt 2> err.txt
echo "输出：$(cat out.txt)"; echo "错误：$(cat err.txt)"
```

```output
cat: no.txt: No such file or directory
1
输出：data
错误：cat: no.txt: No such file or directory
```

| 写法 | 效果 |
| --- | --- |
| `> f` | 输出写到文件，**先清空** |
| `>> f` | 追加 |
| `2> f` | 错误写到文件 |
| `> f 2>&1` | 两个都写到 f |
| `&> f` | 同上，bash 的简写 |
| `> /dev/null 2>&1` | 全部丢掉 |
| `< f` | 从文件读输入 |

## 二、顺序为什么重要

<figure class="fig">
<svg viewBox="0 0 760 210" class="dg" role="img" aria-label="图 2：两种重定向顺序的差别">
<text class="tm" x="20" y="60" dominant-baseline="middle">cmd &gt; f 2&gt;&amp;1</text>
<rect class="b1" x="170" y="40" width="180" height="40" rx="6"/>
<text class="t" x="260" y="60" text-anchor="middle" dominant-baseline="middle">1 → 文件 f</text>
<line class="l" x1="350" y1="60" x2="380" y2="60" marker-end="url(#arr)"/>
<rect class="b3" x="380" y="40" width="190" height="40" rx="6"/>
<text class="t" x="475" y="60" text-anchor="middle" dominant-baseline="middle">2 → 跟着 1，也是文件 f</text>
<text class="ta" x="660" y="60" text-anchor="middle" dominant-baseline="middle">两个都进文件</text>
<text class="tm" x="20" y="150" dominant-baseline="middle">cmd 2&gt;&amp;1 &gt; f</text>
<rect class="b1" x="170" y="130" width="180" height="40" rx="6"/>
<text class="t" x="260" y="150" text-anchor="middle" dominant-baseline="middle">2 → 跟着 1，是屏幕</text>
<line class="l" x1="350" y1="150" x2="380" y2="150" marker-end="url(#arr)"/>
<rect class="b3" x="380" y="130" width="190" height="40" rx="6"/>
<text class="t" x="475" y="150" text-anchor="middle" dominant-baseline="middle">1 → 文件 f</text>
<text class="ta" x="660" y="150" text-anchor="middle" dominant-baseline="middle">错误仍在屏幕上</text>
<text class="ts" x="380" y="196" text-anchor="middle" dominant-baseline="middle">从左往右逐个执行；&amp;1 的意思是「现在的 1 指向哪，就复制哪」</text>
</svg>
<figcaption>图 2：把它读成赋值语句，就不会记错</figcaption>
</figure>

```bash
both() { echo 正常; echo 出错 >&2; }
both > a.txt 2>&1
echo "a.txt 有 $(wc -l < a.txt) 行"
both 2>&1 > b.txt
echo "b.txt 有 $(wc -l < b.txt) 行"
```

```output
a.txt 有 2 行
出错
b.txt 有 1 行
```

第二种写法有正当用途：只想把**错误**送进管道时，`cmd 2>&1 >/dev/null | grep …`。

> [!CAUTION] 不能一边读一边写同一个文件
> `sort f > f` 会得到空文件：Shell 先执行 `> f` 清空它，`sort` 才开始读。用 `sort -o f f`，或先写临时文件再改名。

```bash
printf '3\n1\n2\n' > nums; cp nums nums2
sort nums > nums; echo "重定向到自己：$(wc -l < nums) 行"
sort -o nums2 nums2; echo "用 -o：$(tr '\n' ' ' < nums2)"
```

```output
重定向到自己：0 行
用 -o：1 2 3
```

## 三、管道的退出码

```bash
false | true; echo "默认：$?"
set -o pipefail
false | true; echo "pipefail：$?"
set +o pipefail
false | true | false; echo "每一段：${PIPESTATUS[*]}"
```

```output
默认：0
pipefail：1
每一段：1 0 1
```

`mysqldump … | gzip > db.sql.gz` 是典型事故：导出失败，但 `gzip` 成功，整体返回 0，留下一个几十字节的「备份」。脚本里一定要 `set -o pipefail`，见[可靠的脚本](#/script/robust)。

管道两边是**同时运行**的，不是前一个跑完再跑后一个。所以下面的命令能立刻结束：`head` 拿到三行就退出，`yes` 随后因为没有人读而被终止。

```bash
yes | head -3
```

```output
y
y
y
```

## 四、tee、xargs 与进程替换

`tee` 一边显示一边存文件：

```bash
echo "构建成功" | tee build.log
cat build.log
```

```output
构建成功
构建成功
```

它还能解决 `sudo echo x > /etc/f` 权限不足的问题：重定向由**当前用户**的 Shell 执行，`sudo` 管不到。改成 `echo x | sudo tee /etc/f`。

`xargs` 把标准输入变成**命令参数**，因为很多命令不读标准输入：

```bash
printf 'a.tmp\nb.tmp\n' | xargs touch
ls *.tmp
printf '%s\n' 1 2 3 4 5 | xargs -n 2 echo 一组：
printf '%s\n' web1 web2 | xargs -I{} echo "部署到 {}"
```

```output
a.tmp
b.tmp
一组： 1 2
一组： 3 4
一组： 5
部署到 web1
部署到 web2
```

加 `-P 4` 可以同时跑 4 个。文件名可能有空格时，配合 `find -print0 | xargs -0`。

进程替换 `<(cmd)` 让命令的输出看起来像一个文件，适合需要两个文件参数的程序：

```bash
printf 'M1\nM2\nM3\n' > registered
printf 'M3\nM2\nM9\n' > online
comm -3 <(sort registered) <(sort online)
```

```output
M1
	M9
```

左边一列是只在第一个文件里的（登记了没上线），缩进的一列是只在第二个里的（上线了没登记）。

## 例子：循环里的变量为什么没变

统计文件里有几行：

```bash
count=0
printf 'a\nb\nc\n' | while read -r line; do count=$((count + 1)); done
echo "管道写法：$count"

count=0
while read -r line; do count=$((count + 1)); done < <(printf 'a\nb\nc\n')
echo "进程替换：$count"
```

```output
管道写法：0
进程替换：3
```

| 写法 | `while` 运行在哪 | 循环后的 count |
| --- | --- | --- |
| `cmd \| while` | 管道的每一段都在**子 Shell**里 | 子 Shell 退出，修改丢失 |
| `while … < <(cmd)` | 当前 Shell | 保留 |

不需要变量带出来时，管道写法完全没问题。

## 深化：Here Document

把多行文本直接写在命令里：

```bash
name=prod
cat <<EOF > app.conf
env=$name
port=8080
EOF
cat <<'EOF' >> app.conf
raw=$name
EOF
cat app.conf
```

```output
env=prod
port=8080
raw=$name
```

结束标记加了引号，里面就完全不替换。生成包含 `$` 的脚本、Nginx 配置、SQL 时，记得用带引号的写法，否则变量会被当前 Shell 提前换掉。

只有一行时用 `<<<`：`grep -c a <<< "banana"`。

## 常见坑

- **`2>1`**：会把错误写进一个名叫 `1` 的文件，正确的是 `2>&1`。
- **`cmd | sudo tee f` 不想要屏幕输出**：再加 `> /dev/null`。
- **`rm` 不读标准输入**：`find … | rm` 无效，要用 `xargs rm` 或 `-delete`。
- **程序进了管道后输出变慢**：不是终端时，很多程序会攒满一块才输出。用 `grep --line-buffered` 或 `stdbuf -oL cmd`。
- **日志文件被 `>` 截断**：想追加却写成了一个大于号。可以 `set -o noclobber` 防止误覆盖。

## 自测题

> [!QUESTION] `cmd 2>&1 | grep error` 和 `cmd | grep error 2>&1` 有什么区别？
> 前者把 cmd 的错误也送进管道，能被 grep 过滤。后者重定向的是 grep 自己的错误，cmd 的错误仍直接显示。

> [!QUESTION] 定时任务里的 `> /dev/null 2>&1` 有什么副作用？
> 所有输出和报错都丢掉了，任务失败时没有任何线索。应该写到日志文件，至少保留错误。

> [!QUESTION] `sort f > f` 为什么得到空文件？
> 重定向由 Shell 先执行，打开文件时就清空了，`sort` 启动后读到的是空内容。

> [!QUESTION] `mysqldump … | gzip > a.gz` 怎样才能发现导出失败？
> 设置 `set -o pipefail`，管道中任一段失败，整体就返回非零；或者检查 `${PIPESTATUS[0]}`。

> [!QUESTION] `echo x | sudo tee /etc/f` 为什么能写成功？
> `tee` 本身以 root 身份运行，由它打开文件。而 `sudo echo x > /etc/f` 中，打开文件的是没有权限的当前 Shell。
