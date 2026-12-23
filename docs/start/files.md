---
level: 基础
tags: [路径, find, 软链接, inode]
summary: 目录结构怎么记、软硬链接的区别、用 find 找到并批量处理文件，以及删除前怎么避免误伤。
---

# 文件与目录：从路径到 find

> [!ABSTRACT] 一句话版本
> - 一切从 `/` 开始；配置在 `/etc`，日志在 `/var/log`，程序数据多在 `/var/lib` 或 `/opt`。
> - 文件名只是指向 inode 的一条记录，所以才有硬链接、软链接，和「删了文件空间没释放」。
> - `find` 批量处理前先只打印，确认范围再动手。

## 一、常见目录

| 目录 | 放什么 |
| --- | --- |
| `/etc` | 系统和服务的配置 |
| `/var/log` | 日志 |
| `/var/lib` | 服务的数据，如数据库、Docker |
| `/usr/bin`、`/usr/local/bin` | 系统装的程序、自己装的程序 |
| `/opt` | 独立安装的第三方软件 |
| `/home/用户名`、`/root` | 用户目录 |
| `/tmp` | 临时文件，可能被定期清理 |
| `/proc`、`/sys` | 内核提供的虚拟文件，不占磁盘 |

路径的几个写法：`.` 当前目录，`..` 上级，`~` 用户目录，`-` 上一次所在的目录（`cd -`）。

## 二、日常操作

```bash
mkdir -p logs/2026/12 conf
echo "port=8080" > conf/app.conf
cp conf/app.conf conf/app.conf.bak       # 改配置之前先备份
cp -r conf conf2                         # 复制目录要 -r
mv conf2 conf-old                        # 移动和改名是同一个命令
ls conf-old
```

```output
app.conf
app.conf.bak
```

看文件的几种方式：

```bash
seq 1 100 > n.txt
head -n 2 n.txt; echo ...省略...; tail -n 2 n.txt
sed -n '50,52p' n.txt                    # 只看第 50～52 行
```

```output
1
2
...省略...
99
100
50
51
52
```

| 需求 | 命令 |
| --- | --- |
| 大文件翻页、搜索 | `less`：`/` 搜索，`G` 到末尾，`q` 退出 |
| 实时看日志 | `tail -f`；日志会轮转时用 `tail -F` |
| 比较两个文件 | `diff -u a b` |
| 看文件是什么类型 | `file x` |
| 看详细信息 | `stat x` |

不要用 `cat` 或编辑器打开几个 GB 的日志，会刷屏甚至占满内存，用 `less` 或 `tail`。

## 三、软链接与硬链接

<figure class="fig">
<svg viewBox="0 0 760 230" class="dg" role="img" aria-label="图 1：硬链接与软链接指向的对象不同">
<rect class="b1" x="30" y="30" width="120" height="40" rx="6"/>
<text class="tm" x="90" y="50" text-anchor="middle" dominant-baseline="middle">a.txt</text>
<rect class="b1" x="30" y="96" width="120" height="40" rx="6"/>
<text class="tm" x="90" y="116" text-anchor="middle" dominant-baseline="middle">hard.txt</text>
<rect class="b3" x="30" y="162" width="120" height="40" rx="6"/>
<text class="tm" x="90" y="182" text-anchor="middle" dominant-baseline="middle">soft.txt</text>
<rect class="b2" x="330" y="46" width="170" height="60" rx="8"/>
<text class="tb" x="415" y="66" text-anchor="middle" dominant-baseline="middle">inode 1234</text>
<text class="ts" x="415" y="87" text-anchor="middle" dominant-baseline="middle">链接数 2</text>
<rect class="b" x="590" y="46" width="140" height="60" rx="8"/>
<text class="tb" x="660" y="66" text-anchor="middle" dominant-baseline="middle">数据块</text>
<text class="ts" x="660" y="87" text-anchor="middle" dominant-baseline="middle">hello</text>
<line class="l" x1="150" y1="50" x2="330" y2="66" marker-end="url(#arr)"/>
<line class="l" x1="150" y1="116" x2="330" y2="88" marker-end="url(#arr)"/>
<line class="l" x1="500" y1="76" x2="590" y2="76" marker-end="url(#arr)"/>
<line class="ld" x1="90" y1="162" x2="90" y2="136" marker-end="url(#arr)"/>
<line class="ld" x1="150" y1="182" x2="240" y2="182"/>
<text class="t" x="350" y="182" text-anchor="middle" dominant-baseline="middle">软链接里只存了一个路径：a.txt</text>
<text class="ta" x="420" y="214" text-anchor="middle" dominant-baseline="middle">删掉 a.txt：hard.txt 照常能读，soft.txt 失效</text>
</svg>
<figcaption>图 1：硬链接是同一份数据的两个名字，软链接只记着一个路径</figcaption>
</figure>

```bash
# 需要 Linux
echo hello > a.txt
ln a.txt hard.txt                        # 硬链接：另一个名字
ln -s a.txt soft.txt                     # 软链接：一个指向路径的小文件
stat -c '%n 链接数 %h' a.txt hard.txt
rm a.txt
cat hard.txt
cat soft.txt
```

```output
a.txt 链接数 2
hard.txt 链接数 2
hello
cat: soft.txt: No such file or directory
```

| | 硬链接 | 软链接 |
| --- | --- | --- |
| 存的是什么 | 直接指向 inode | 目标的路径 |
| 能否跨分区、指向目录 | 不能 | 能 |
| 删除原文件后 | 仍可访问 | 失效 |

软链接最常见的用途是切换版本：`current -> releases/v2`，回滚只要改一下指向，见[实战脚本](#/script/practice)。

删除文件其实是删掉一个名字。只有**名字和打开它的进程都没有了**，空间才会释放。这就是删了大日志、`df` 却没变化的原因，处理方法见[磁盘排查](#/sys/storage)。

## 四、find

<figure class="fig">
<svg viewBox="0 0 760 200" class="dg" role="img" aria-label="图 2：find 命令的结构：从哪找、找什么、做什么">
<rect class="b1" x="40" y="64" width="150" height="62" rx="8"/>
<text class="tm" x="115" y="85" text-anchor="middle" dominant-baseline="middle">logs</text>
<text class="ts" x="115" y="106" text-anchor="middle" dominant-baseline="middle">从哪里开始</text>
<rect class="b3" x="210" y="64" width="300" height="62" rx="8"/>
<text class="tm" x="360" y="85" text-anchor="middle" dominant-baseline="middle">-name "*.log" -mtime +7</text>
<text class="ts" x="360" y="106" text-anchor="middle" dominant-baseline="middle">条件，同时满足</text>
<rect class="b2" x="530" y="64" width="190" height="62" rx="8"/>
<text class="tm" x="625" y="85" text-anchor="middle" dominant-baseline="middle">-delete</text>
<text class="ts" x="625" y="106" text-anchor="middle" dominant-baseline="middle">对找到的做什么</text>
<text class="tb" x="115" y="40" text-anchor="middle" dominant-baseline="middle">① 起点</text>
<text class="tb" x="360" y="40" text-anchor="middle" dominant-baseline="middle">② 条件</text>
<text class="tb" x="625" y="40" text-anchor="middle" dominant-baseline="middle">③ 动作</text>
<text class="ta" x="380" y="164" text-anchor="middle" dominant-baseline="middle">先用 -print 看清楚找到了什么，再换成 -delete</text>
</svg>
<figcaption>图 2：条件写在动作前面</figcaption>
</figure>

```bash
mkdir -p app/logs app/src
touch app/src/Main.java app/src/Util.java app/logs/a.log
touch -d '10 days ago' app/logs/old.log
head -c 2000000 /dev/zero > app/logs/big.log

find app -name '*.java' | sort
echo "--- 7 天以前的日志"
find app -name '*.log' -mtime +7
echo "--- 大于 1 MB"
find app -type f -size +1M
```

```output
app/src/Main.java
app/src/Util.java
--- 7 天以前的日志
app/logs/old.log
--- 大于 1 MB
app/logs/big.log
```

对找到的文件执行命令：

```bash
find app -name '*.java' -exec wc -c {} +             # 合并成一次调用，快
find app -type f -print0 | xargs -0 ls -d | wc -l    # 用空字符分隔，文件名有空格也安全
```

```output
0 app/src/Main.java
0 app/src/Util.java
0 total
5
```

| 写法 | 特点 |
| --- | --- |
| `-exec cmd {} \;` | 每个文件启动一次程序，文件多时很慢 |
| `-exec cmd {} +` | 尽量多的文件一次传进去，推荐 |
| `-print0 \| xargs -0` | 可以并行：`xargs -0 -P 4` |

> [!WARNING] 参数的顺序有意义
> `find . -delete -name '*.log'` 会先执行 `-delete`，把**所有文件**都删掉。条件必须写在动作前面。

## 例子：安全地清理旧日志

需求：删除 7 天前的日志，但保留 `important` 开头的。

```bash
cd app/logs
touch -d '30 days ago' important.log error-1.log "error 2.log"
echo "第一步：只看"
find . -name '*.log' -mtime +7 ! -name 'important*' -print | sort
echo "第二步：确认无误，把 -print 换成 -delete"
find . -name '*.log' -mtime +7 ! -name 'important*' -delete
ls
cd ../..
```

```output
第一步：只看
./error 2.log
./error-1.log
./old.log
第二步：确认无误，把 -print 换成 -delete
a.log
big.log
important.log
```

| 文件 | 多少天前 | 匹配条件 | 结果 |
| --- | --- | --- | --- |
| a.log | 今天 | 时间不符合 | 保留 |
| big.log | 今天 | 时间不符合 | 保留 |
| old.log | 10 | 符合 | 删除 |
| error-1.log、error 2.log | 30 | 符合，空格没有造成问题 | 删除 |
| important.log | 30 | 被 `!` 排除 | 保留 |

`-mtime +7` 的意思是「按整天计算，大于 7」，也就是至少 8 天前。要精确到分钟，用 `-mmin +10080`。

## 深化：文件时间的三种含义

| 时间 | 何时更新 | find 选项 |
| --- | --- | --- |
| mtime | **内容**改变 | `-mtime`、`-mmin` |
| ctime | 内容或属性（权限、所有者、链接数）改变 | `-ctime` |
| atime | 被读取（多数系统默认不每次更新） | `-atime` |

ctime 不是「创建时间」，它不能被 `touch` 随意改成过去的时间，所以排查「谁动了这个文件」时更可信。`cp` 默认会让新文件的 mtime 变成现在，想保留原时间和权限，用 `cp -p` 或 `cp -a`。

## 常见坑

- **`rm -rf` 后面用了变量或通配符**：先把 `rm` 换成 `echo` 或 `ls` 看一遍展开结果。
- **`cp 源目录 目标目录`，结果随目标是否存在而不同**：目标存在时复制到它里面，不存在时复制成它。
- **`mv` 覆盖同名文件没有提示**：重要操作加 `-i` 或 `-n`。
- **隐藏文件漏了**：`*` 不匹配以点开头的文件，备份时用目录名而不是 `目录/*`。
- **`find` 的通配符没加引号**：`-name *.log` 会先被 Shell 展开，当前目录恰好有日志文件时结果就错了。

## 自测题

> [!QUESTION] 删除软链接会删掉原文件吗？
> 不会，只删除链接本身。但要小心结尾的斜杠：对指向目录的链接执行 `rm -rf link/`，可能会删除目标目录里的内容。

> [!QUESTION] `tail -f` 和 `tail -F` 差在哪？
> `-f` 跟踪打开的那个文件，日志轮转改名后，它还在盯旧文件。`-F` 按文件名重新打开，轮转后会自动跟到新文件。

> [!QUESTION] 为什么 `find . -name *.txt` 有时能用，有时报错？
> 没加引号时由 Shell 先展开。当前目录没有匹配的文件，原样传给 find，能用；有一个匹配，只会找这一个名字；有多个，find 收到多余参数而报错。

> [!QUESTION] 硬链接的两个名字，哪个是「原文件」？
> 没有区别，它们是同一个 inode 的两个平等的名字。删掉任何一个，另一个都不受影响。

> [!QUESTION] `-exec rm {} \;` 和 `-exec rm {} +` 处理一万个文件有什么不同？
> 前者启动一万次 `rm`，后者把文件名成批传入，只启动几次，快得多。
