---
level: 进阶
tags: [排障, 性能, load, vmstat]
summary: 接到「服务器变慢了」之后，用一分钟看清 CPU、内存、磁盘、网络，再决定往哪个方向查。
---

# 排障流程：60 秒看清一台机器

> [!ABSTRACT] 一句话版本
> - 先看全貌，再钻细节；先恢复，再找根因。
> - 负载高不等于 CPU 忙，可能是卡在磁盘；CPU 低也可能很慢，因为在等别人。
> - 每一步都记下时间和输出，重启之前先保留现场。

## 一、60 秒清单

<figure class="fig">
<svg viewBox="0 0 760 240" class="dg" role="img" aria-label="图 1：60 秒检查顺序，从整体负载到具体资源">
<rect class="b1" x="20" y="24" width="170" height="60" rx="8"/>
<text class="tm" x="105" y="44" text-anchor="middle" dominant-baseline="middle">uptime</text>
<text class="ts" x="105" y="65" text-anchor="middle" dominant-baseline="middle">负载在涨还是降</text>
<line class="l" x1="190" y1="54" x2="206" y2="54" marker-end="url(#arr)"/>
<rect class="b1" x="206" y="24" width="170" height="60" rx="8"/>
<text class="tm" x="291" y="44" text-anchor="middle" dominant-baseline="middle">dmesg -T | tail</text>
<text class="ts" x="291" y="65" text-anchor="middle" dominant-baseline="middle">OOM、磁盘错误</text>
<line class="l" x1="376" y1="54" x2="392" y2="54" marker-end="url(#arr)"/>
<rect class="b2" x="392" y="24" width="170" height="60" rx="8"/>
<text class="tm" x="477" y="44" text-anchor="middle" dominant-baseline="middle">vmstat 1 5</text>
<text class="ts" x="477" y="65" text-anchor="middle" dominant-baseline="middle">r、b、si/so、wa</text>
<line class="l" x1="562" y1="54" x2="578" y2="54" marker-end="url(#arr)"/>
<rect class="b2" x="578" y="24" width="170" height="60" rx="8"/>
<text class="tm" x="663" y="44" text-anchor="middle" dominant-baseline="middle">free -h</text>
<text class="ts" x="663" y="65" text-anchor="middle" dominant-baseline="middle">看 available</text>
<rect class="b3" x="20" y="134" width="170" height="60" rx="8"/>
<text class="tm" x="105" y="154" text-anchor="middle" dominant-baseline="middle">iostat -xz 1 3</text>
<text class="ts" x="105" y="175" text-anchor="middle" dominant-baseline="middle">磁盘忙不忙</text>
<line class="l" x1="190" y1="164" x2="206" y2="164" marker-end="url(#arr)"/>
<rect class="b3" x="206" y="134" width="170" height="60" rx="8"/>
<text class="tm" x="291" y="154" text-anchor="middle" dominant-baseline="middle">ss -s</text>
<text class="ts" x="291" y="175" text-anchor="middle" dominant-baseline="middle">连接数</text>
<line class="l" x1="376" y1="164" x2="392" y2="164" marker-end="url(#arr)"/>
<rect class="b5" x="392" y="134" width="170" height="60" rx="8"/>
<text class="tm" x="477" y="154" text-anchor="middle" dominant-baseline="middle">top</text>
<text class="ts" x="477" y="175" text-anchor="middle" dominant-baseline="middle">谁在用</text>
<line class="l" x1="562" y1="164" x2="578" y2="164" marker-end="url(#arr)"/>
<rect class="b4" x="578" y="134" width="170" height="60" rx="8"/>
<text class="tm" x="663" y="154" text-anchor="middle" dominant-baseline="middle">journalctl -p err</text>
<text class="ts" x="663" y="175" text-anchor="middle" dominant-baseline="middle">最近的错误</text>
<line class="l" x1="663" y1="84" x2="663" y2="110"/>
<line class="l" x1="663" y1="110" x2="105" y2="110"/>
<line class="l" x1="105" y1="110" x2="105" y2="134" marker-end="url(#arr)"/>
<text class="ta" x="380" y="220" text-anchor="middle" dominant-baseline="middle">先花一分钟看全貌，再决定往哪个方向深入</text>
</svg>
<figcaption>图 1：八条命令，一分钟</figcaption>
</figure>

```bash
# 示意
uptime                         # 1、5、15 分钟负载，看趋势
dmesg -T | tail -20            # 内核有没有报 OOM、磁盘错误
vmstat 1 5                     # 整体情况，忽略第一行（开机以来的平均）
free -h                        # 内存
iostat -xz 1 3                 # 磁盘（需要 sysstat）
ss -s                          # 连接数
top -b -n 1 | head -20         # 谁在用资源
journalctl -p err --since '30 min ago' | tail
```

## 二、每个数字怎么看

**负载**：正在运行和等待（包括等磁盘）的进程数。要和核数比：

```bash
# 需要 Linux
judge() { awk -v l="$1" -v n="$2" 'BEGIN {r = l / n; print l, "/", n, "核 =", sprintf("%.2f", r), (r > 1 ? "→ 在排队" : "→ 还有余量")}'; }
judge 6 8; judge 12 4
[[ $(nproc) -ge 1 ]] && awk '{print "本机有三个负载值：", ($1 >= 0 && $2 >= 0 && $3 >= 0) ? "是" : "否"}' /proc/loadavg
```

```output
6 / 8 核 = 0.75 → 还有余量
12 / 4 核 = 3.00 → 在排队
本机有三个负载值： 是
```

1 分钟的值比 15 分钟高很多，说明问题刚发生；反过来说明正在恢复。

**vmstat** 的关键列：

| 列 | 含义 | 需要警惕 |
| --- | --- | --- |
| `r` | 等 CPU 的进程数 | 长期大于核数 |
| `b` | 卡在 I/O 的进程数 | 不为 0 |
| `si`、`so` | 从交换区换入、换出 | 持续不为 0，内存不够 |
| `us`、`sy` | 用户态、内核态 CPU | sy 很高，系统调用或中断多 |
| `wa` | CPU 空闲且在等磁盘 | 高，去看 `iostat` |
| `st` | 被宿主机拿走的时间 | 高，说明云主机被邻居挤占或额度用完 |

**内存**看 `available`，不看 `free`：

```bash
# 需要 Linux
sample='               total        used        free      shared  buff/cache   available
Mem:            16Gi       5.2Gi       0.4Gi       0.1Gi        10Gi        10Gi'
echo "$sample" | awk '/Mem/ {print "free", $4, "看着快没了；available", $7, "其实很充足"}'
```

```output
free 0.4Gi 看着快没了；available 10Gi 其实很充足
```

Linux 会用空闲内存做文件缓存，需要时随时能让出来。「释放缓存」通常没有意义，反而让磁盘变忙。

## 三、按现象分流

<figure class="fig">
<svg viewBox="0 0 760 230" class="dg" role="img" aria-label="图 2：根据 CPU、负载与等待判断瓶颈类型">
<rect class="b1" x="20" y="90" width="130" height="48" rx="8"/>
<text class="tb" x="85" y="114" text-anchor="middle" dominant-baseline="middle">接口变慢</text>
<rect class="b4" x="230" y="14" width="170" height="42" rx="6"/>
<text class="t" x="315" y="35" text-anchor="middle" dominant-baseline="middle">CPU 接近 100%</text>
<line class="l" x1="150" y1="114" x2="230" y2="35" marker-end="url(#arr)"/>
<text class="t" x="500" y="35" text-anchor="middle" dominant-baseline="middle">计算或死循环</text>
<text class="ts" x="660" y="35" text-anchor="middle" dominant-baseline="middle">top -H、火焰图</text>
<rect class="b3" x="230" y="70" width="170" height="42" rx="6"/>
<text class="t" x="315" y="91" text-anchor="middle" dominant-baseline="middle">CPU 低，负载高</text>
<line class="l" x1="150" y1="114" x2="230" y2="91" marker-end="url(#arr)"/>
<text class="t" x="500" y="91" text-anchor="middle" dominant-baseline="middle">有进程卡在 I/O</text>
<text class="ts" x="660" y="91" text-anchor="middle" dominant-baseline="middle">iostat、D 状态</text>
<rect class="b5" x="230" y="126" width="170" height="42" rx="6"/>
<text class="t" x="315" y="147" text-anchor="middle" dominant-baseline="middle">CPU 低，负载低</text>
<line class="l" x1="150" y1="114" x2="230" y2="147" marker-end="url(#arr)"/>
<text class="t" x="500" y="147" text-anchor="middle" dominant-baseline="middle">在等别人</text>
<text class="ts" x="660" y="147" text-anchor="middle" dominant-baseline="middle">数据库、下游、锁</text>
<rect class="b2" x="230" y="182" width="170" height="42" rx="6"/>
<text class="t" x="315" y="203" text-anchor="middle" dominant-baseline="middle">si/so 不为 0</text>
<line class="l" x1="150" y1="114" x2="230" y2="203" marker-end="url(#arr)"/>
<text class="t" x="500" y="203" text-anchor="middle" dominant-baseline="middle">内存不够在换页</text>
<text class="ts" x="660" y="203" text-anchor="middle" dominant-baseline="middle">free、谁占得多</text>
</svg>
<figcaption>图 2：同样是「慢」，走哪条路由数据决定</figcaption>
</figure>

最容易忽略的是第三种：**CPU、负载、磁盘全都正常，但就是慢**。这时机器在等别人：慢 SQL、下游接口、连接池排队、锁。要去看应用的线程在干什么（Java 用 `jstack`，见 [Java 笔记的线上排查](https://hhb97.github.io/java-notes/#/infra/linux)），而不是继续盯着系统指标。

不确定程序卡在哪个系统调用时，用 `strace`：

```bash
# 示意
sudo strace -f -p PID -tt -T            # 每个系统调用的时间和耗时
sudo strace -f -p PID -c                # 统计，按 Ctrl+C 结束
```

它会让程序明显变慢，生产环境上短时间使用。

## 四、保留现场

重启能恢复服务，也会毁掉证据。重启之前花十几秒，把现场存下来：

```bash
# 文件：snapshot.sh
#!/usr/bin/env bash
# 用法：snapshot.sh [PID]，把现场信息收集到一个目录
set -uo pipefail                                  # 不用 -e：某条命令没有也要继续
out="snap-$(date +%Y%m%d-%H%M%S)"; mkdir -p "$out"
save() { local f=$1; shift; { echo "\$ $*"; timeout 10 "$@"; } > "$out/$f" 2>&1; }
save uptime.txt   uptime
save memory.txt   free -m
save top.txt      top -b -n 1 -w 200
save ps.txt       ps -eo pid,ppid,user,stat,%cpu,%mem,etime,args --sort=-%cpu
save disk.txt     df -h
save socket.txt   ss -s
if [[ -n ${1:-} && -d /proc/$1 ]]; then
    save limits.txt cat "/proc/$1/limits"
    save fds.txt    ls -l "/proc/$1/fd"
    save stack.txt  ps -L -o tid,stat,%cpu,wchan:30,comm -p "$1"
fi
tar czf "$out.tar.gz" "$out" && echo "已保存 $(ls "$out" | wc -l) 个文件"
```

```bash
# 需要 Linux
./snapshot.sh $$
head -1 snap-*/ps.txt | cut -c1-20
ls snap-*.tar.gz | wc -l
```

```output
已保存 9 个文件
$ ps -eo pid,ppid,us
1
```

平时就把这个脚本放在每台机器上，出事时不用现想。Java 进程再加上线程堆栈（隔 5 秒取一次，取 3 次）和堆转储。

## 例子：CPU 不高，但所有请求都慢

现象：接口从 50 毫秒变成 3 秒，CPU 使用率 15%，负载 28（8 核）。

| 步骤 | 看到什么 | 推断 |
| --- | --- | --- |
| `uptime` | 负载 28、12、5 | 几分钟内快速上升 |
| `vmstat 1` | `r=1`，`b=26`，`wa=70` | 不是 CPU 排队，是 26 个进程卡在 I/O |
| `iostat -xz 1` | `sda` 的 `%util` 100，`w_await` 400ms | 磁盘写满负荷，每次写要 400 毫秒 |
| `pidstat -d 1`（或 `iotop`） | `rsync` 每秒写 180 MB | 找到了元凶 |
| 查 `ps -fp` | 由 cron 启动的备份任务 | 白天被人手动触发 |

处理：先 `ionice -c3 -p PID` 把它降到最低优先级，或暂停 `kill -STOP PID`，服务立即恢复；之后把备份移到低峰，并加上 `--bwlimit`。

关键判断是第二步：负载高有两种来源，`r` 大是抢 CPU，`b` 大是等磁盘。只看到「负载 28」就去扩容 CPU，一点用都没有。

用一个小程序把这个判断写下来：

```bash
classify() {   # 参数：核数 r b wa si
    local n=$1 r=$2 b=$3 wa=$4 si=$5
    if (( si > 0 ));          then echo "内存不足，正在换页"
    elif (( b > 0 && wa > 20 )); then echo "磁盘 I/O 瓶颈"
    elif (( r > n ));         then echo "CPU 排队"
    else                           echo "本机资源正常，去查下游和锁"; fi
}
classify 8 1 26 70 0; classify 8 20 0 0 0; classify 8 1 0 0 0; classify 8 3 4 30 800
```

```output
磁盘 I/O 瓶颈
CPU 排队
本机资源正常，去查下游和锁
内存不足，正在换页
```

先判断换页，因为内存不足本身就会造成大量磁盘读写，从现象上看像是磁盘问题。

## 深化：排障的顺序和纪律

1. **影响面**：所有用户还是部分？所有机器还是一台？只有一台异常时，先摘掉它。
2. **最近变了什么**：发布、配置、流量、定时任务。大多数故障都和变更有关，`last`、发布记录、`git log` 比性能工具更快找到答案。
3. **先止血**：回滚、限流、扩容、重启。根因可以慢慢找。
4. **一次只改一处**：同时改三个参数，好了也不知道是哪个起作用。
5. **记录时间线**：几点几分看到什么、做了什么。复盘时靠它，不靠回忆。

容器环境里，`free`、`top` 看到的是**整台宿主机**，要看容器自己的限额和用量：`docker stats`，或 `/sys/fs/cgroup/memory.max` 和 `memory.current`。CPU 被限流时，`cpu.stat` 里的 `nr_throttled` 会增长，表现为 CPU 使用率不高但偶尔卡顿。

## 常见坑

- **一上来就重启**：问题会再来，而且没有任何线索。
- **只看平均值**：每分钟平均 CPU 40%，可能是 10 秒 100% 加 50 秒 28%。
- **看见什么改什么**：调了一堆内核参数，最后发现是一条慢 SQL。
- **在故障机器上执行很重的命令**：全盘 `find`、`du`，会让磁盘更忙。
- **`%util` 100 就认为磁盘到极限**：SSD 能并行处理很多请求，要结合 `await` 一起看。

## 自测题

> [!QUESTION] 8 核机器负载 28，CPU 使用率 15%，最可能是什么问题？
> 大量进程卡在 I/O（D 状态），它们计入负载但不消耗 CPU。看 `vmstat` 的 `b` 和 `wa`，再用 `iostat` 确认。

> [!QUESTION] `free` 显示空闲只有 200 MB，需要加内存吗？
> 先看 `available`。空闲内存被用作文件缓存是正常的。available 充足且没有换页，就不缺内存。

> [!QUESTION] 系统指标全部正常，接口仍然很慢，去哪里查？
> 查应用在等什么：慢 SQL、下游接口、连接池、锁。看线程堆栈和链路追踪。

> [!QUESTION] `vmstat` 第一行数据为什么要忽略？
> 它是开机以来的平均值，不反映当前情况。从第二行开始才是每个间隔内的实际数据。

> [!QUESTION] 为什么重启之前要保存现场？
> 重启后线程堆栈、内存、连接、打开的文件全部消失，无法分析根因，同样的问题会反复发生。
