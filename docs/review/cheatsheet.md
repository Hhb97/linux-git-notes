---
level: 基础
tags: [速查, 命令, 易混概念, 复习]
summary: 全站常用命令按「要解决的问题」归类，附易混概念对照和危险命令清单。
---

# 命令速查与易混概念

> [!ABSTRACT] 一句话版本
> - 按「我要做什么」来查，不要按命令名字背。
> - 危险操作有固定的安全写法：先预览、先备份、先确认变量。
> - 易混的概念成对记，记住差别在哪。

## 一、文件与文本

<figure class="fig">
<svg viewBox="0 0 760 210" class="dg" role="img" aria-label="图 1：按问题类型选择命令">
<rect class="b1" x="16" y="20" width="170" height="36" rx="8"/>
<text class="tb" x="101" y="38" text-anchor="middle" dominant-baseline="middle">找东西</text>
<rect class="b" x="16" y="66" width="170" height="30" rx="5"/>
<text class="t" x="101" y="81" text-anchor="middle" dominant-baseline="middle">find 按文件名</text>
<rect class="b" x="16" y="104" width="170" height="30" rx="5"/>
<text class="t" x="101" y="119" text-anchor="middle" dominant-baseline="middle">grep 按内容</text>
<rect class="b" x="16" y="142" width="170" height="30" rx="5"/>
<text class="t" x="101" y="157" text-anchor="middle" dominant-baseline="middle">git log -S 按历史</text>
<rect class="b2" x="202" y="20" width="170" height="36" rx="8"/>
<text class="tb" x="287" y="38" text-anchor="middle" dominant-baseline="middle">数东西</text>
<rect class="b" x="202" y="66" width="170" height="30" rx="5"/>
<text class="t" x="287" y="81" text-anchor="middle" dominant-baseline="middle">wc -l</text>
<rect class="b" x="202" y="104" width="170" height="30" rx="5"/>
<text class="t" x="287" y="119" text-anchor="middle" dominant-baseline="middle">sort | uniq -c</text>
<rect class="b" x="202" y="142" width="170" height="30" rx="5"/>
<text class="t" x="287" y="157" text-anchor="middle" dominant-baseline="middle">awk 求和</text>
<rect class="b3" x="388" y="20" width="170" height="36" rx="8"/>
<text class="tb" x="473" y="38" text-anchor="middle" dominant-baseline="middle">看状态</text>
<rect class="b" x="388" y="66" width="170" height="30" rx="5"/>
<text class="t" x="473" y="81" text-anchor="middle" dominant-baseline="middle">ps / top 进程</text>
<rect class="b" x="388" y="104" width="170" height="30" rx="5"/>
<text class="t" x="473" y="119" text-anchor="middle" dominant-baseline="middle">ss 端口</text>
<rect class="b" x="388" y="142" width="170" height="30" rx="5"/>
<text class="t" x="473" y="157" text-anchor="middle" dominant-baseline="middle">df / du 磁盘</text>
<rect class="b5" x="574" y="20" width="170" height="36" rx="8"/>
<text class="tb" x="659" y="38" text-anchor="middle" dominant-baseline="middle">改东西</text>
<rect class="b" x="574" y="66" width="170" height="30" rx="5"/>
<text class="t" x="659" y="81" text-anchor="middle" dominant-baseline="middle">sed -i.bak 文本</text>
<rect class="b" x="574" y="104" width="170" height="30" rx="5"/>
<text class="t" x="659" y="119" text-anchor="middle" dominant-baseline="middle">chmod / chown 权限</text>
<rect class="b" x="574" y="142" width="170" height="30" rx="5"/>
<text class="t" x="659" y="157" text-anchor="middle" dominant-baseline="middle">systemctl 服务</text>
<text class="ta" x="380" y="196" text-anchor="middle" dominant-baseline="middle">先想清楚「我要做哪一类事」，再去查具体选项</text>
</svg>
<figcaption>图 1：四类问题，对应四组命令</figcaption>
</figure>

| 要做什么 | 命令 |
| --- | --- |
| 找 7 天前的大文件 | `find /data -xdev -type f -mtime +7 -size +100M` |
| 在代码里搜 | `grep -rn 'TODO' src --include='*.java'` |
| 看错误前后文 | `grep -C 5 ERROR app.log` |
| 统计出现最多的 | `… \| sort \| uniq -c \| sort -rn \| head` |
| 某列求和 | `awk '{s += $3} END {print s}' f` |
| 按列分组求和 | `awk '{s[$1] += $2} END {for (k in s) print k, s[k]}' f` |
| 去重但保持顺序 | `awk '!seen[$0]++' f` |
| 批量替换并备份 | `sed -i.bak 's/old/new/g' f` |
| 取 JSON 字段 | `jq -r '.data[].name' f.json` |
| 两个文件的差集 | `comm -23 <(sort a) <(sort b)` |
| 看某个时间段的日志 | `sed -n '/10:00:/,/10:05:/p' app.log` |

```bash
printf 'a 1\nb 2\na 3\n' > f
awk '{s[$1] += $2} END {for (k in s) print k, s[k]}' f | sort
printf '1\n2\n3\n' > x; printf '2\n4\n' > y
echo "只在 x 里：$(comm -23 <(sort x) <(sort y) | tr '\n' ' ')"
```

```output
a 4
b 2
只在 x 里：1 3 
```

## 二、系统

| 要做什么 | 命令 |
| --- | --- |
| 谁占了端口 | `sudo ss -ltnp 'sport = :8080'` |
| 占内存最多的进程 | `ps aux --sort=-%mem \| head` |
| 哪个目录最大 | `du -xh --max-depth=1 /var \| sort -rh \| head` |
| 已删除但没释放的文件 | `sudo lsof +L1` |
| 服务日志 | `journalctl -u app --since '10 min ago'` |
| 有没有被 OOM | `journalctl -k \| grep -i 'killed process'` |
| 端口通不通 | `nc -zv 主机 端口` |
| 接口各阶段耗时 | `curl -s -o /dev/null -w '%{time_connect} %{time_total}\n' URL` |
| 逐级看权限 | `namei -l /path/to/file` |
| 连内网数据库 | `ssh -N -L 13306:db:3306 jump` |

## 三、Git

| 要做什么 | 命令 |
| --- | --- |
| 看即将提交的内容 | `git diff --staged` |
| 分块暂存 | `git add -p` |
| 丢弃某文件的修改 | `git restore 文件` |
| 移出暂存区 | `git restore --staged 文件` |
| 改最近一次提交 | `git commit --amend` |
| 撤销已推送的提交 | `git revert 编号` |
| 找回丢失的提交 | `git reflog`，再 `git branch 名字 编号` |
| 更新自己的分支 | `git fetch && git rebase origin/main` |
| 安全地强推 | `git push --force-with-lease` |
| 某段代码何时被删 | `git log -S '代码片段'` |
| 哪次提交弄坏的 | `git bisect start 坏 好`，`git bisect run 脚本` |
| 比较分支的改动 | `git diff main...feature` |

## 四、易混概念

<figure class="fig">
<svg viewBox="0 0 760 190" class="dg" role="img" aria-label="图 2：容易混淆的几组命令的差别">
<rect class="b1" x="30" y="14" width="200" height="32" rx="5"/>
<text class="t" x="130" y="30" text-anchor="middle" dominant-baseline="middle">&gt;  清空再写</text>
<rect class="b3" x="250" y="14" width="200" height="32" rx="5"/>
<text class="t" x="350" y="30" text-anchor="middle" dominant-baseline="middle">&gt;&gt;  追加</text>
<text class="t" x="480" y="30" dominant-baseline="middle">少一个箭头，文件就没了</text>
<rect class="b1" x="30" y="56" width="200" height="32" rx="5"/>
<text class="t" x="130" y="72" text-anchor="middle" dominant-baseline="middle">kill  请退出</text>
<rect class="b3" x="250" y="56" width="200" height="32" rx="5"/>
<text class="t" x="350" y="72" text-anchor="middle" dominant-baseline="middle">kill -9  强制</text>
<text class="t" x="480" y="72" dominant-baseline="middle">后者没有机会收尾</text>
<rect class="b1" x="30" y="98" width="200" height="32" rx="5"/>
<text class="t" x="130" y="114" text-anchor="middle" dominant-baseline="middle">git revert  新增反向提交</text>
<rect class="b3" x="250" y="98" width="200" height="32" rx="5"/>
<text class="t" x="350" y="114" text-anchor="middle" dominant-baseline="middle">git reset  移动指针</text>
<text class="t" x="480" y="114" dominant-baseline="middle">推送过的用前者</text>
<rect class="b1" x="30" y="140" width="200" height="32" rx="5"/>
<text class="t" x="130" y="156" text-anchor="middle" dominant-baseline="middle">df  文件系统统计</text>
<rect class="b3" x="250" y="140" width="200" height="32" rx="5"/>
<text class="t" x="350" y="156" text-anchor="middle" dominant-baseline="middle">du  逐个文件累加</text>
<text class="t" x="480" y="156" dominant-baseline="middle">差值多半是已删未释放</text>
</svg>
<figcaption>图 2：成对记忆，重点记差别</figcaption>
</figure>

| 容易混 | 区别 |
| --- | --- |
| `"$x"` 与 `'$x'` | 前者替换变量，后者原样 |
| `"$@"` 与 `$*` | 前者保持每个参数独立 |
| `[[ a > b ]]` 与 `(( a > b ))` | 按字符串比，按数字比 |
| `return` 与 `exit` | 退出函数，退出整个 Shell |
| `source x.sh` 与 `./x.sh` | 在当前 Shell 执行，在子进程执行 |
| 硬链接与软链接 | 同一个 inode，指向路径 |
| `Connection refused` 与 `timed out` | 没人监听，包被丢弃 |
| `127.0.0.1` 与 `0.0.0.0` | 仅本机，所有网卡 |
| `enable` 与 `start` | 开机自启，现在启动 |
| `free` 与 `available` | 完全没用的内存，实际可用的内存 |
| `fetch` 与 `pull` | 只更新记录，还要合进来 |
| `merge` 与 `rebase` | 保留分叉，重做提交 |
| `a..b` 与 `a...b`（diff） | 直接比较两端，从分叉点开始比较 |

## 五、危险命令的安全写法

| 危险 | 安全的做法 |
| --- | --- |
| `rm -rf $dir/*` | `rm -rf -- "${dir:?}"/*`，变量为空会报错停下 |
| `find … -delete` | 先用 `-print` 看一遍 |
| `rsync --delete` | 先加 `--dry-run` |
| `sed -i` | `sed -i.bak`，再 `diff` |
| `> 日志文件` | 确认不是想 `>>` |
| `chmod -R 777` | 找到真正缺权限的那一级，改所有者 |
| `kill -9` | 先 `kill`，等一段时间 |
| `git reset --hard` | 先 `git stash` 或建一个备份分支 |
| `git push --force` | `--force-with-lease` |
| `git clean -fd` | 先 `git clean -nd` |
| `mkfs`、`dd` | 用 `lsblk` 反复核对设备名 |

## 例子：把速查组合起来

问题：今天的日志里，返回 500 的请求来自哪些 IP，按次数排列，只看前两名。拆成四步，每一步都在表里：

```bash
cat > access.log <<'EOF'
10:00 10.0.0.5 /a 500
10:01 10.0.0.8 /b 200
10:02 10.0.0.5 /a 500
10:03 10.0.0.9 /c 500
10:04 10.0.0.5 /a 200
10:05 10.0.0.7 /c 404
EOF
awk '$4 == 500 {print $2}' access.log | sort | uniq -c | sort -rn | head -2 | awk '{print $2, $1 "次"}'
```

```output
10.0.0.5 2次
10.0.0.9 1次
```

| 步骤 | 命令 | 输出 |
| --- | --- | --- |
| 筛选、取列 | `awk '$4 == 500 {print $2}'` | 3 个 IP |
| 聚到一起、计数 | `sort \| uniq -c` | 2 行 |
| 排名、取前几 | `sort -rn \| head -2` | |
| 调整格式 | `awk '{print $2, …}'` | |

## 深化：建立自己的速查表

别人的表总不如自己的好用。每次查到一条有用的命令，就记进一个文件，用函数搜索：

```bash
cat > cheats.txt <<'EOF'
端口 占用 | sudo ss -ltnp 'sport = :8080'
磁盘 大目录 | du -xh --max-depth=1 / | sort -rh | head
git 找回 提交 | git reflog
EOF
cheat() { grep -i -- "$1" cheats.txt | sed 's/ | /\n    /'; }
cheat 磁盘
```

```output
磁盘 大目录
    du -xh --max-depth=1 / | sort -rh | head
```

描述部分写你**遇到问题时会想到的词**，而不是命令的名字。

## 常见坑

- **照抄命令不看选项**：不同系统、不同版本的选项可能不同，先 `--help` 确认。
- **在错误的机器上执行**：把主机名和环境写进提示符，生产环境用显眼的颜色。
- **复制了带有弯引号或不可见字符的命令**：从网页、文档复制后报奇怪的错，先检查引号。
- **以为记住了就不用验证**：每次对生产环境执行有破坏性的命令之前，都先预览。

## 自测题

> [!QUESTION] 怎么找出两个文件里只在第一个文件出现的行？
> `comm -23 <(sort a) <(sort b)`。`-2` 去掉只在第二个文件的，`-3` 去掉共有的，剩下的就是只在第一个里的。

> [!QUESTION] `enable --now` 做了哪两件事？
> 设置开机自启，并且立即启动服务。

> [!QUESTION] 执行 `git reset --hard` 之前，怎样给自己留后路？
> 有未提交的修改就先 `git stash -u` 或做一次临时提交；再 `git branch backup` 指住当前位置。提交过的内容还可以靠 reflog 找回。

> [!QUESTION] `rm -rf "${dir:?}"/*` 比 `rm -rf $dir/*` 好在哪？
> 变量为空或未定义时，前者直接报错退出，不会变成删除根目录下的内容；加了引号，路径有空格也安全。
