---
level: 进阶
tags: [set -e, trap, flock, shellcheck]
summary: 让脚本出错就停、退出必清理、不会重复运行，并知道 set -e 在哪些情况下不管用。
---

# 写可靠的脚本：出错、清理与加锁

> [!ABSTRACT] 一句话版本
> - 开头写 `set -euo pipefail`：出错即停、未定义变量报错、管道失败不掩盖。
> - 用 `trap 清理函数 EXIT` 保证临时文件和锁一定被清掉。
> - `set -e` 有盲区，关键步骤仍要显式检查；写完用 `shellcheck` 扫一遍。

## 一、默认行为有多危险

<figure class="fig">
<svg viewBox="0 0 760 230" class="dg" role="img" aria-label="图 1：没有 set -e 与有 set -e 时脚本在中间出错后的行为">
<text class="tm" x="20" y="68" dominant-baseline="middle">默认</text>
<rect class="b1" x="190" y="40" width="172" height="56" rx="8"/>
<text class="tb" x="276" y="58" text-anchor="middle" dominant-baseline="middle">cd /data/app</text>
<text class="ts" x="276" y="79" text-anchor="middle" dominant-baseline="middle">失败</text>
<line class="l" x1="362" y1="68" x2="378" y2="68" marker-end="url(#arr)"/>
<rect class="b4" x="378" y="40" width="172" height="56" rx="8"/>
<text class="tb" x="464" y="58" text-anchor="middle" dominant-baseline="middle">rm -rf old/*</text>
<text class="ts" x="464" y="79" text-anchor="middle" dominant-baseline="middle">在错误的目录里执行</text>
<line class="l" x1="550" y1="68" x2="566" y2="68" marker-end="url(#arr)"/>
<rect class="b4" x="566" y="40" width="172" height="56" rx="8"/>
<text class="tb" x="652" y="58" text-anchor="middle" dominant-baseline="middle">echo 完成</text>
<text class="ts" x="652" y="79" text-anchor="middle" dominant-baseline="middle">还报告成功</text>
<text class="tm" x="20" y="168" dominant-baseline="middle">set -euo pipefail</text>
<rect class="b1" x="190" y="140" width="172" height="56" rx="8"/>
<text class="tb" x="276" y="158" text-anchor="middle" dominant-baseline="middle">cd /data/app</text>
<text class="ts" x="276" y="179" text-anchor="middle" dominant-baseline="middle">失败</text>
<line class="l" x1="362" y1="168" x2="378" y2="168" marker-end="url(#arr)"/>
<rect class="b2" x="378" y="140" width="172" height="56" rx="8"/>
<text class="tb" x="464" y="158" text-anchor="middle" dominant-baseline="middle">脚本停止</text>
<text class="ts" x="464" y="179" text-anchor="middle" dominant-baseline="middle">退出码非 0</text>
<line class="l" x1="550" y1="168" x2="566" y2="168" marker-end="url(#arr)"/>
<rect class="b" x="566" y="140" width="172" height="56" rx="8"/>
<text class="tb" x="652" y="158" text-anchor="middle" dominant-baseline="middle">后面都不执行</text>
<text class="ts" x="652" y="179" text-anchor="middle" dominant-baseline="middle">trap 负责清理</text>
</svg>
<figcaption>图 1：默认情况下，脚本会带着错误一路跑到底</figcaption>
</figure>

```bash
# 文件：bad.sh
#!/usr/bin/env bash
cd /no/such/dir
echo "当前目录没变，继续执行危险操作"
echo "完成"
```

```bash
./bad.sh 2>/dev/null; echo "退出码 $?"
```

```output
当前目录没变，继续执行危险操作
完成
退出码 0
```

`cd` 失败了，后面照样执行，最后还返回成功。如果中间是 `rm -rf *`，删的就是启动脚本时所在的目录。

## 二、三个开关

```bash
# 文件：good.sh
#!/usr/bin/env bash
set -euo pipefail
cd /no/such/dir
echo "不会执行到这里"
```

```bash
./good.sh 2>/dev/null; echo "退出码 $?"
bash -c 'set -u; echo "$typo"' 2>&1 | sed 's/^.*line [0-9]*: //; s/^bash: //'
bash -c 'set -e; false | cat; echo 没开 pipefail，继续'
bash -c 'set -eo pipefail; false | cat; echo 不会显示' || echo "开了，退出码 $?"
```

```output
退出码 1
...typo: unbound variable
没开 pipefail，继续
开了，退出码 1
```

| 开关 | 作用 |
| --- | --- |
| `-e` | 命令失败就退出 |
| `-u` | 使用未定义的变量就报错，能抓住拼写错误 |
| `-o pipefail` | 管道中任一段失败，整体算失败 |
| `-x` | 执行前打印每条命令，调试用 |

## 三、set -e 的盲区

它不是万能的，下面几种情况**不会**退出：

```bash
cat > blind.sh <<'EOF'
set -e
check() { false; echo "函数里的失败被忽略了"; }
if check; then echo "1. 在 if 条件里调用，整个函数内 -e 都失效"; fi
false || true
echo "2. 用 || 接住的不算失败"
f() { local x=$(false); echo "3. local x=\$(…) 失败看不出来"; }
f
n=0
((n++)) || echo "4. ((n++)) 结果为 0 时返回 1，不接住就会退出"
EOF
bash blind.sh
```

```output
函数里的失败被忽略了
1. 在 if 条件里调用，整个函数内 -e 都失效
2. 用 || 接住的不算失败
3. local x=$(…) 失败看不出来
4. ((n++)) 结果为 0 时返回 1，不接住就会退出
```

第 1 条最隐蔽：同一个函数，单独调用时出错会停，放进 `if` 或 `&&` 里就不停了。第 4 条相反，好好的计数会让脚本莫名退出，改写成 `n=$((n + 1))`。

所以关键操作不要只依赖 `-e`，显式处理：

```bash
die() { echo "错误：$*" >&2; exit 1; }
( cd /no/such/dir 2>/dev/null || die "目录不存在" ); echo "退出码 $?"
```

```output
错误：目录不存在
退出码 1
```

## 四、trap：退出时一定清理

<figure class="fig">
<svg viewBox="0 0 760 190" class="dg" role="img" aria-label="图 2：trap EXIT 在各种退出方式下都会执行">
<rect class="b2" x="40" y="20" width="170" height="30" rx="6"/>
<text class="t" x="125" y="35" text-anchor="middle" dominant-baseline="middle">正常结束</text>
<line class="l" x1="210" y1="35" x2="330" y2="92" marker-end="url(#arr)"/>
<rect class="b4" x="40" y="58" width="170" height="30" rx="6"/>
<text class="t" x="125" y="73" text-anchor="middle" dominant-baseline="middle">set -e 出错</text>
<line class="l" x1="210" y1="73" x2="330" y2="92" marker-end="url(#arr)"/>
<rect class="b4" x="40" y="96" width="170" height="30" rx="6"/>
<text class="t" x="125" y="111" text-anchor="middle" dominant-baseline="middle">exit 3</text>
<line class="l" x1="210" y1="111" x2="330" y2="92" marker-end="url(#arr)"/>
<rect class="b3" x="40" y="134" width="170" height="30" rx="6"/>
<text class="t" x="125" y="149" text-anchor="middle" dominant-baseline="middle">Ctrl+C / kill</text>
<line class="l" x1="210" y1="149" x2="330" y2="92" marker-end="url(#arr)"/>
<rect class="b1" x="330" y="62" width="180" height="62" rx="8"/>
<text class="tb" x="420" y="83" text-anchor="middle" dominant-baseline="middle">trap cleanup EXIT</text>
<text class="ts" x="420" y="104" text-anchor="middle" dominant-baseline="middle">清理函数</text>
<line class="l" x1="510" y1="93" x2="570" y2="93" marker-end="url(#arr)"/>
<rect class="b" x="570" y="62" width="170" height="62" rx="8"/>
<text class="tb" x="655" y="83" text-anchor="middle" dominant-baseline="middle">删临时文件</text>
<text class="ts" x="655" y="104" text-anchor="middle" dominant-baseline="middle">释放锁、恢复现场</text>
<text class="ta" x="420" y="160" text-anchor="middle" dominant-baseline="middle">唯一拦不住的是 kill -9</text>
</svg>
<figcaption>图 2：不管怎么退出，都会经过清理</figcaption>
</figure>

```bash
# 文件：job.sh
#!/usr/bin/env bash
set -euo pipefail
tmp=$(mktemp -d)                       # 名字随机，不会和别人冲突
cleanup() { local code=$?; rm -rf "$tmp"; echo "清理完成，退出码 $code"; }
trap cleanup EXIT
echo data > "$tmp/part"
[[ ${1:-} == fail ]] && false
echo "处理完成"
```

```bash
./job.sh
./job.sh fail || true
```

```output
处理完成
清理完成，退出码 0
清理完成，退出码 1
```

注意 `cleanup` 的第一句先保存 `$?`，否则它会被后面的命令覆盖。

还有一个细节：第一次运行时 `[[ … ]] && false` 里的条件不成立，返回了 1，为什么没触发 `-e`？因为 `&&` 左边的失败不算，这也是盲区之一。如果这一行恰好是函数的**最后一行**，函数就会返回 1，让调用处退出。这类单行判断写成完整的 `if` 更安全。

## 五、防止重复运行

定时任务每 5 分钟跑一次，某次跑了 8 分钟，两个实例就会同时操作同一份数据。用 `flock` 加锁：

```bash
# 需要 Linux
cat > cron-job.sh <<'EOF'
#!/usr/bin/env bash
exec 9> /tmp/demo-job.lock             # 打开锁文件，占用 9 号描述符
if ! flock -n 9; then echo "上一次还没结束，跳过"; exit 0; fi
echo "开始"; sleep 1; echo "结束"
EOF
chmod +x cron-job.sh
./cron-job.sh & sleep 0.3
./cron-job.sh
wait
./cron-job.sh
```

```output
开始
上一次还没结束，跳过
结束
开始
结束
```

不要自己用「文件存在就算锁住」来实现：脚本被 `kill -9` 后文件残留，以后永远不运行了。`flock` 的锁由内核管理，进程一退出就自动释放。

## 例子：把脆弱的脚本改可靠

原来的备份脚本：

```bash
# 示意
cd $BACKUP_DIR
mysqldump app | gzip > app.sql.gz
find . -mtime +7 | xargs rm
```

三行里有五个问题。改写后：

```bash
# 文件：backup.sh
#!/usr/bin/env bash
set -euo pipefail
dir=${BACKUP_DIR:?必须设置 BACKUP_DIR}
cd "$dir"
tmp=$(mktemp ./.backup.XXXXXX)
trap 'rm -f "$tmp"' EXIT
dump() { echo "CREATE TABLE t(id int);"; [[ ${FAIL:-} != 1 ]]; }    # 这里代替 mysqldump
dump | gzip > "$tmp"
gzip -t "$tmp"                                    # 校验压缩包完整
mv "$tmp" "app-$(date +%F).sql.gz"                # 成功后才改成正式名字
find . -name 'app-*.sql.gz' -mtime +7 -delete
echo "备份成功：$(ls app-*.sql.gz | wc -l) 份"
```

```bash
mkdir bk; touch -d '10 days ago' bk/app-old.sql.gz
BACKUP_DIR=bk ./backup.sh
FAIL=1 BACKUP_DIR=bk ./backup.sh || echo "失败了，退出码 $?"
ls -A bk | sed "s/$(date +%F)/今天/"
```

```output
备份成功：1 份
失败了，退出码 1
app-今天.sql.gz
```

| 原来的问题 | 后果 | 改法 |
| --- | --- | --- |
| `$BACKUP_DIR` 没设置 | `cd` 到用户目录，在那里删文件 | `${VAR:?}` |
| 没加引号 | 路径有空格就错 | `"$dir"` |
| 导出失败被 `gzip` 掩盖 | 留下空备份，还以为成功 | `pipefail` |
| 直接写正式文件名 | 失败时覆盖了好的备份 | 先写临时文件再 `mv` |
| `find` 没限定名字 | 误删目录里的其他文件 | `-name` |

失败那次没有留下半成品，也没有影响已有的备份。这就是「先写临时文件，成功再改名」的价值。

## 深化：调试与静态检查

```bash
bash -n job.sh && echo "语法没问题"
PS4='+ 第${LINENO}行: ' bash -x -c 'a=1; echo $((a + 1))' 2>&1 | tail -2
```

```output
语法没问题
+ 第1行: echo 2
2
```

`shellcheck` 能找出没加引号、错误的比较、管道里的变量等大部分常见问题，值得放进 CI：

```bash
# 需要 Linux
printf '#!/bin/bash\nf=$1\nrm $f\n' > x.sh
shellcheck -f gcc x.sh
```

```output
x.sh:3:4: note: Double quote to prevent globbing and word splitting. [SC2086]
```

脚本超过一两百行，或者需要复杂的数据结构，就换 Python。Shell 适合把命令串起来，不适合写业务逻辑。

## 常见坑

- **`set -e` 和 `grep`**：没找到返回 1，脚本退出。预期可能找不到时写 `grep … || true`。
- **`trap` 里用了单引号还是双引号**：双引号会在设置时就把变量替换掉，通常应该用单引号或函数。
- **临时文件用固定名字**：`/tmp/out.txt` 会被别的进程覆盖，也有安全风险，用 `mktemp`。
- **定时任务里用相对路径**：工作目录是用户目录，不是脚本所在目录。开头加 `cd "$(dirname "$0")"`。
- **删除旧文件写在备份之前**：备份失败时旧的已经删了。先成功，再清理。

## 自测题

> [!QUESTION] `set -e` 之后，`false || echo x` 会退出吗？
> 不会。用 `||` 处理了失败，不算未处理的错误，会继续执行。

> [!QUESTION] 为什么备份要先写临时文件再 `mv`？
> 直接写正式文件时，中途失败会留下损坏的文件，还可能覆盖上一次的好备份。同一分区内的 `mv` 是原子操作，别人看到的要么是旧的，要么是完整的新的。

> [!QUESTION] 锁文件和 `flock` 有什么本质区别？
> 判断文件是否存在，进程异常退出后文件会残留，造成死锁。`flock` 的锁绑定在打开的文件描述符上，进程结束时内核自动释放。

> [!QUESTION] `local x=$(cmd)` 为什么检查不到 cmd 失败？
> 整行的退出码是 `local` 这个命令的，它总是成功。应该先 `local x`，再单独写 `x=$(cmd)`。

> [!QUESTION] 脚本被 `kill -9` 时，trap 会执行吗？
> 不会。SIGKILL 不能被捕获。所以清理逻辑不能是唯一保障，例如启动时也要检查上次有没有残留。
