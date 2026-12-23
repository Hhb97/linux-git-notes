---
level: 进阶
tags: [进程, 信号, kill, 后台任务]
summary: 看懂进程状态和资源占用，正确停止一个程序，弄清信号、后台任务和文件描述符。
---

# 进程、信号与后台任务

> [!ABSTRACT] 一句话版本
> - 停止程序先用 `kill`（TERM），等它收尾；超时再 `kill -9`。
> - 占 CPU 看 `top`，占内存看 RES；`D` 状态说明卡在 I/O。
> - 端口、文件、socket 都占文件描述符，用完会报 `Too many open files`。

## 一、看进程

```bash
# 需要 Linux
sleep 300 & pid=$!
ps -o pid,ppid,stat,etime,args -p "$pid" | sed "s/$pid/PID/; s/$$/PPID/" | tail -1 | tr -s ' '
pgrep -af 'sleep 300' | cut -d' ' -f2-
```

```output
 PID PPID S... sleep 300
sleep 300
```

| 命令 | 用途 |
| --- | --- |
| `ps aux --sort=-%mem \| head` | 按内存排序 |
| `ps -ef --forest` | 看父子关系 |
| `pgrep -af 关键字` | 按完整命令行查找，不会找到自己 |
| `top`，按 `P` / `M` | 按 CPU / 内存排序；按 `1` 看每个核 |
| `top -H -p PID` | 看某进程内的线程 |

内存看 **RES**（实际占用的物理内存），不看 VIRT（地址空间，Java 进程动辄几十 GB，不代表真的用了）。

<figure class="fig">
<svg viewBox="0 0 760 200" class="dg" role="img" aria-label="图 1：进程状态及常见原因">
<rect class="b2" x="12" y="40" width="140" height="62" rx="8"/>
<text class="th" x="82" y="61" text-anchor="middle" dominant-baseline="middle">R</text>
<text class="ts" x="82" y="82" text-anchor="middle" dominant-baseline="middle">正在运行或排队</text>
<text class="ts" x="82" y="126" text-anchor="middle" dominant-baseline="middle">CPU 高时很多</text>
<rect class="b" x="161" y="40" width="140" height="62" rx="8"/>
<text class="th" x="231" y="61" text-anchor="middle" dominant-baseline="middle">S</text>
<text class="ts" x="231" y="82" text-anchor="middle" dominant-baseline="middle">等待事件，可中断</text>
<text class="ts" x="231" y="126" text-anchor="middle" dominant-baseline="middle">绝大多数进程</text>
<rect class="b4" x="310" y="40" width="140" height="62" rx="8"/>
<text class="th" x="380" y="61" text-anchor="middle" dominant-baseline="middle">D</text>
<text class="ts" x="380" y="82" text-anchor="middle" dominant-baseline="middle">等 I/O，不可中断</text>
<text class="ts" x="380" y="126" text-anchor="middle" dominant-baseline="middle">磁盘或网络存储卡住</text>
<rect class="b3" x="459" y="40" width="140" height="62" rx="8"/>
<text class="th" x="529" y="61" text-anchor="middle" dominant-baseline="middle">T</text>
<text class="ts" x="529" y="82" text-anchor="middle" dominant-baseline="middle">被暂停</text>
<text class="ts" x="529" y="126" text-anchor="middle" dominant-baseline="middle">Ctrl+Z</text>
<rect class="b5" x="608" y="40" width="140" height="62" rx="8"/>
<text class="th" x="678" y="61" text-anchor="middle" dominant-baseline="middle">Z</text>
<text class="ts" x="678" y="82" text-anchor="middle" dominant-baseline="middle">已结束，未被回收</text>
<text class="ts" x="678" y="126" text-anchor="middle" dominant-baseline="middle">父进程没调用 wait</text>
<text class="ta" x="380" y="170" text-anchor="middle" dominant-baseline="middle">D 状态的进程连 kill -9 都杀不掉，要先解决它在等的 I/O</text>
</svg>
<figcaption>图 1：STAT 一列的第一个字母</figcaption>
</figure>

## 二、信号

<figure class="fig">
<svg viewBox="0 0 760 230" class="dg" role="img" aria-label="图 2：优雅停止的过程：先发 TERM，等待，超时才用 KILL">
<rect class="b1" x="30" y="30" width="190" height="60" rx="8"/>
<text class="tb" x="125" y="50" text-anchor="middle" dominant-baseline="middle">kill PID</text>
<text class="ts" x="125" y="71" text-anchor="middle" dominant-baseline="middle">发送 TERM (15)</text>
<line class="l" x1="220" y1="60" x2="270" y2="60" marker-end="url(#arr)"/>
<rect class="b2" x="270" y="30" width="190" height="60" rx="8"/>
<text class="tb" x="365" y="50" text-anchor="middle" dominant-baseline="middle">程序收尾</text>
<text class="ts" x="365" y="71" text-anchor="middle" dominant-baseline="middle">停止接收、写完、关连接</text>
<line class="l" x1="460" y1="60" x2="510" y2="60" marker-end="url(#arr)"/>
<rect class="b2" x="510" y="30" width="190" height="60" rx="8"/>
<text class="tb" x="605" y="50" text-anchor="middle" dominant-baseline="middle">正常退出</text>
<text class="ts" x="605" y="71" text-anchor="middle" dominant-baseline="middle">数据完整</text>
<rect class="b3" x="270" y="140" width="190" height="60" rx="8"/>
<text class="tb" x="365" y="160" text-anchor="middle" dominant-baseline="middle">等了 30 秒还在</text>
<text class="ts" x="365" y="181" text-anchor="middle" dominant-baseline="middle">卡住了</text>
<rect class="b4" x="510" y="140" width="190" height="60" rx="8"/>
<text class="tb" x="605" y="160" text-anchor="middle" dominant-baseline="middle">kill -9</text>
<text class="ts" x="605" y="181" text-anchor="middle" dominant-baseline="middle">内核直接终止，没有收尾</text>
<line class="ld" x1="365" y1="90" x2="365" y2="140" marker-end="url(#arr)"/>
<line class="l" x1="460" y1="170" x2="510" y2="170" marker-end="url(#arr)"/>
</svg>
<figcaption>图 2：先礼后兵</figcaption>
</figure>

```bash
kill -l 15 9 1 2 | tr '\n' ' '; echo
```

```output
TERM KILL HUP INT 
```

| 信号 | 含义 | 能否捕获 |
| --- | --- | --- |
| TERM (15) | 请结束，`kill` 的默认值 | 能 |
| INT (2) | Ctrl+C | 能 |
| HUP (1) | 终端断开；很多服务用它表示「重新加载配置」 | 能 |
| QUIT (3) | Java 进程收到后打印线程堆栈，不退出 | 能 |
| KILL (9) | 立即终止 | **不能** |

程序可以捕获 TERM 做收尾：

```bash
# 需要 Linux
cat > server.sh <<'EOF'
#!/usr/bin/env bash
trap 'echo "收到 TERM，保存进度"; exit 0' TERM
echo "启动"
while :; do sleep 0.1; done
EOF
chmod +x server.sh
./server.sh > s1.log & p=$!; sleep 0.5; kill "$p"; wait "$p"; echo "TERM 后退出码 $?"
./server.sh > s2.log & p=$!; sleep 0.5; kill -9 "$p"; wait "$p" 2>/dev/null; echo "KILL 后退出码 $?"
echo "s1:"; cat s1.log; echo "s2:"; cat s2.log
```

```output
TERM 后退出码 0
...KILL 后退出码 137
s1:
启动
收到 TERM，保存进度
s2:
启动
```

用 `kill -9` 时程序没有机会收尾：数据可能只写了一半，临时文件和锁残留，正在处理的请求全部中断。容器平台停止容器时也是先 TERM，默认 30 秒（Docker 是 10 秒）后 KILL。

> [!TIP] 容器里收不到 TERM
> 用 `CMD java -jar app.jar`（Shell 形式）时，1 号进程可能是 `sh`，它不转发信号，每次停止都要等到超时被强杀。写成 `CMD ["java", "-jar", "app.jar"]`，或在启动脚本末尾用 `exec java …`。

## 三、后台任务

```bash
# 示意
cmd &                   # 后台运行，输出仍会打到屏幕
Ctrl+Z 然后 bg           # 把正在跑的前台任务放到后台
jobs; fg %1             # 查看、拿回前台
nohup cmd > out.log 2>&1 &    # 断开终端也继续
```

脚本里并行几个任务，再一起等：

```bash
work() { sleep "0.$1"; echo "任务 $1 完成"; [[ $1 != 2 ]]; }
pids=()
for i in 1 2 3; do work $i & pids+=($!); done
fail=0
for p in "${pids[@]}"; do wait "$p" || fail=$((fail + 1)); done
echo "失败 $fail 个"
```

```output
任务 1 完成
任务 2 完成
任务 3 完成
失败 1 个
```

逐个 `wait PID` 才能拿到每个任务的退出码，不带参数的 `wait` 总是返回 0。

## 四、文件描述符

```bash
# 需要 Linux
exec 7> /tmp/fd-demo.txt                 # 当前 Shell 打开一个文件
readlink /proc/$$/fd/7
echo "上限 $(ulimit -n)，已用 $(ls /proc/$$/fd | wc -l)" | sed 's/[0-9]\+/N/g'
rm /tmp/fd-demo.txt
readlink /proc/$$/fd/7                   # 文件删了，进程仍然占着
exec 7>&-
```

```output
/tmp/fd-demo.txt
上限 N，已用 N
/tmp/fd-demo.txt (deleted)
```

`Too many open files` 有两种可能：上限太低，或者程序泄漏（打开不关）。判断方法是隔几分钟数一次 `ls /proc/PID/fd | wc -l`，一直涨就是泄漏，调大上限只是推迟出事。再用 `ls -l /proc/PID/fd` 看是哪类文件最多。

注意 `ulimit -n` 改的是当前终端，systemd 启动的服务要在单元文件里写 `LimitNOFILE=65535`。

## 例子：端口被占用

启动服务时报 `Address already in use`：

```bash
# 需要 Linux
python3 -m http.server 18080 --bind 127.0.0.1 > /dev/null 2>&1 & srv=$!
sleep 1
ss -ltnp 'sport = :18080' | tail -1 | grep -oP 'users:\(\("\K[^"]+(?=",pid=\d+)'
found=$(ss -ltnp 'sport = :18080' | grep -oP 'pid=\K\d+')
[[ $found == "$srv" ]] && echo "找到了占用端口的进程"
kill "$found"; wait "$srv" 2>/dev/null
ss -ltn 'sport = :18080' | tail -n +2 | wc -l
```

```output
python3
找到了占用端口的进程
...0
```

| 步骤 | 命令 | 注意 |
| --- | --- | --- |
| 找到进程 | `ss -ltnp 'sport = :端口'` | 别人的进程要加 `sudo` 才看得到名字 |
| 确认是什么 | `ps -fp PID` | 别看到就杀，先弄清楚它是谁 |
| 停掉 | `kill PID` | 如果由 systemd 管理，用 `systemctl stop`，否则会被自动拉起 |

## 深化：僵尸进程与孤儿进程

- **僵尸**（Z）：子进程已经退出，父进程没有回收它的退出状态。它不占内存和 CPU，只占一个进程号。杀它没用，要处理它的**父进程**。少量无害，持续增多说明父进程有 bug。
- **孤儿**：父进程先退出，子进程被 1 号进程接管，由它负责回收，一般没有问题。

容器里如果 1 号进程是你的应用，而它不会回收子进程，僵尸就会堆积。需要启动子进程的应用，用 `docker run --init` 或 `tini` 当 1 号进程。

负载（load average）包含**正在运行和 D 状态**的进程数。所以 CPU 不高、负载却很高时，要去看磁盘或网络存储，见[排障流程](#/sys/troubleshoot)。

进程和线程的原理见[操作系统笔记](https://hhb97.github.io/os-notes/#/process/process-thread)，Java 进程 CPU 飙高怎么定位到代码，见 [Java 笔记的线上排查](https://hhb97.github.io/java-notes/#/infra/linux)。

## 常见坑

- **习惯性 `kill -9`**：数据库、消息队列被强杀后，重启要做恢复，可能很久。
- **`killall java`**：把机器上所有 Java 进程都停了。用 `pkill -f 精确的特征`，执行前先用 `pgrep -af` 看一遍。
- **`nohup` 后直接关窗口**：有的终端仍会影响任务，长期运行的交给 [systemd](#/sys/systemd)。
- **被 OOM 杀死却查不到日志**：应用自己来不及写。查 `dmesg -T | grep -i 'killed process'` 或 `journalctl -k`。

## 自测题

> [!QUESTION] `kill -9` 之后，程序的清理代码会执行吗？
> 不会。SIGKILL 由内核直接处理，程序收不到。所以应先发 TERM 并等待一段时间。

> [!QUESTION] 进程处于 D 状态，`kill -9` 没有反应，怎么办？
> 它在等不可中断的 I/O，例如挂掉的 NFS 或故障磁盘。要解决底层存储问题，恢复后信号才会被处理，实在不行只能重启。

> [!QUESTION] 退出码 143 是什么意思？
> 128 + 15，被 TERM 信号终止，说明是被正常要求停止的，例如发布时的重启。137 才是被强制杀死。

> [!QUESTION] CPU 使用率 10%，负载却是 30，可能是什么原因？
> 有大量进程处于 D 状态，在等待磁盘或网络存储。用 `ps -eo stat,pid,args | grep '^D'` 找出来。

> [!QUESTION] `Too many open files`，只把上限调大行不行？
> 要先看是不是泄漏。描述符数量持续增长就是程序没有关闭资源，调大上限只会晚一点再出错。
