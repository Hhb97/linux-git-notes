---
level: 进阶
tags: [面试, 场景题, 排障, Git]
summary: 高频概念题和场景题的回答要点，重点是把排查思路讲清楚，附几道现场写命令的题。
---

# 面试高频题与场景题

> [!ABSTRACT] 一句话版本
> - 场景题比命令题更重要：讲清楚**为什么先看这个**，看到什么结果会往哪走。
> - 现场写命令，先说思路再写，写完自己找边界问题。
> - 有真实经历就讲经历，时间、现象、判断、处理、改进，五句话说完。

## 一、怎么答场景题

<figure class="fig">
<svg viewBox="0 0 760 200" class="dg" role="img" aria-label="图 1：场景题的回答结构">
<rect class="b1" x="20" y="44" width="156" height="62" rx="8"/>
<text class="tb" x="98" y="65" text-anchor="middle" dominant-baseline="middle">先问清楚</text>
<text class="ts" x="98" y="86" text-anchor="middle" dominant-baseline="middle">影响面、什么时候开始</text>
<line class="l" x1="176" y1="75" x2="208" y2="75" marker-end="url(#arr)"/>
<rect class="b3" x="208" y="44" width="156" height="62" rx="8"/>
<text class="tb" x="286" y="65" text-anchor="middle" dominant-baseline="middle">说思路</text>
<text class="ts" x="286" y="86" text-anchor="middle" dominant-baseline="middle">从整体到局部</text>
<line class="l" x1="364" y1="75" x2="396" y2="75" marker-end="url(#arr)"/>
<rect class="b2" x="396" y="44" width="156" height="62" rx="8"/>
<text class="tb" x="474" y="65" text-anchor="middle" dominant-baseline="middle">给命令</text>
<text class="ts" x="474" y="86" text-anchor="middle" dominant-baseline="middle">看什么、怎么判断</text>
<line class="l" x1="552" y1="75" x2="584" y2="75" marker-end="url(#arr)"/>
<rect class="b5" x="584" y="44" width="156" height="62" rx="8"/>
<text class="tb" x="662" y="65" text-anchor="middle" dominant-baseline="middle">收尾</text>
<text class="ts" x="662" y="86" text-anchor="middle" dominant-baseline="middle">止血、根因、预防</text>
<text class="ta" x="380" y="146" text-anchor="middle" dominant-baseline="middle">面试官想听的是「为什么先看这个」，而不是命令清单</text>
</svg>
<figcaption>图 1：命令是证据，思路才是答案</figcaption>
</figure>

## 二、高频场景题

### 1. 服务器很慢，怎么查？

先确认影响范围和开始时间，再看最近有没有变更。登录后按 [60 秒清单](#/sys/troubleshoot)看一遍，按结果分流：

- CPU 高：`top` 找进程，`top -H` 找线程，Java 用线程号对应 `jstack`；
- CPU 不高、负载高：`vmstat` 看 `b` 和 `wa`，`iostat` 看磁盘；
- 有换页：内存不足，看谁占得多；
- 都正常：在等别人，看慢 SQL、下游、连接池。

### 2. 磁盘满了，怎么办？

`df -h` 和 `df -i` 确认是空间还是 inode；`du -xh --max-depth=1` 逐层找；两者对不上就查 `lsof +L1`。先释放能安全删除的恢复服务，正在写的日志用 `truncate`。最后配置轮转和提前告警。

### 3. 服务连不上，怎么查？

先区分「拒绝」和「超时」。拒绝说明到了机器但没人监听，去看进程和监听地址；超时说明包被丢弃，查安全组、防火墙、路由。再用抓包确认包到底有没有到。详见[网络命令](#/sys/network)。

### 4. 把密钥提交并推送到 GitHub 了，怎么办？

**第一步是立即作废并更换密钥**，然后检查这段时间有没有被使用。之后才是清理历史，并加上密钥扫描。先说删历史、不提换密钥，是这道题最常见的失分点。

### 5. 误执行了 `git reset --hard`，提交丢了？

`git reflog` 找到之前的编号，`git reset --hard 编号` 或 `git branch 名字 编号`。没提交过的修改找不回来。

## 三、高频概念题

| 问题 | 要点 |
| --- | --- |
| 硬链接和软链接 | 硬链接是同一个 inode 的另一个名字；软链接是存着路径的独立文件，可以跨分区，目标删除后失效 |
| 进程和线程 | 资源分配的单位；调度的单位，共享地址空间 |
| 僵尸进程 | 已退出但父进程没有回收，杀它没用，要处理父进程 |
| load average | 运行中加不可中断等待的进程数，要和核数比较 |
| `kill` 和 `kill -9` | TERM 可以捕获并收尾；KILL 由内核直接终止 |
| merge 和 rebase | 是否保留分叉；是否改写提交；公共分支不变基 |
| fetch 和 pull | pull = fetch + 合并或变基 |
| reset 和 revert | 移动指针，改写历史；新增反向提交，不改写历史 |
| 文件删了空间没释放 | 有进程仍打开着它，inode 引用没有归零 |

<figure class="fig">
<svg viewBox="0 0 760 180" class="dg" role="img" aria-label="图 2：打开一个文件时文件描述符、打开文件表与 inode 的关系">
<rect class="b1" x="40" y="50" width="170" height="60" rx="8"/>
<text class="tb" x="125" y="70" text-anchor="middle" dominant-baseline="middle">进程的描述符表</text>
<text class="ts" x="125" y="91" text-anchor="middle" dominant-baseline="middle">0、1、2、3…</text>
<rect class="b3" x="300" y="50" width="170" height="60" rx="8"/>
<text class="tb" x="385" y="70" text-anchor="middle" dominant-baseline="middle">打开的文件</text>
<text class="ts" x="385" y="91" text-anchor="middle" dominant-baseline="middle">位置、读写方式</text>
<rect class="b2" x="560" y="50" width="160" height="60" rx="8"/>
<text class="tb" x="640" y="70" text-anchor="middle" dominant-baseline="middle">inode</text>
<text class="ts" x="640" y="91" text-anchor="middle" dominant-baseline="middle">数据块、链接数</text>
<line class="l" x1="210" y1="80" x2="300" y2="80" marker-end="url(#arr)"/>
<line class="l" x1="470" y1="80" x2="560" y2="80" marker-end="url(#arr)"/>
<text class="ta" x="380" y="144" text-anchor="middle" dominant-baseline="middle">rm 只减少链接数；链接数为 0 且没有进程打开，数据才真正删除</text>
</svg>
<figcaption>图 2：为什么删了文件空间却不释放</figcaption>
</figure>

## 四、现场写命令

**题目一**：统计日志中每分钟的请求数，找出最多的一分钟。

```bash
printf '10:00:01 a\n10:00:30 b\n10:01:02 c\n10:01:05 d\n10:01:59 e\n10:02:00 f\n' > log
cut -c1-5 log | sort | uniq -c | sort -rn | head -1
```

```output
      3 10:01
```

**题目二**：找出当前目录下重复的文件（内容相同）。

```bash
mkdir -p dup && cd dup && echo 1 > a; echo 1 > "b c"; echo 2 > d; echo 1 > e
find . -type f -exec sha256sum {} + | sort | awk '{h = $1; sub(/^[^ ]+ +\*?/, ""); if (h == last) print prev " = " $0; else prev = $0; last = h}'
cd ..
```

```output
./a = ./b c
./a = ./e
```

说完主动补充优化：先按大小分组，大小不同的不可能相同，就不用算哈希。

**题目三**：写一个脚本，进程不在就启动它。

```bash
# 示意
pgrep -f 'java.*app.jar' > /dev/null || nohup java -jar app.jar > app.log 2>&1 &
```

写完要主动说问题：这只检查了进程存在，不代表服务正常；会和人工停机冲突；**正确做法是交给 [systemd](#/sys/systemd)** 的 `Restart=on-failure`。能说出最后一句，比写对命令更加分。

**题目四**：把最近三个提交合并成一个。

```bash
git init -q demo && cd demo
for i in 1 2 3 4; do echo $i > f; git add f; git commit -qm "提交 $i"; done
git reset -q --soft HEAD~3 && git commit -qm '合并后的提交'
git log --format=%s; cat f
```

```output
合并后的提交
提交 1
4
```

也可以用 `git rebase -i HEAD~3`。没有推送过才能这样做。

## 例子：把一次真实经历讲成两分钟

| 部分 | 示例 |
| --- | --- |
| 现象 | 早上 9 点，接口 P99 从 80ms 涨到 4s，只有一台机器异常 |
| 判断 | 先把它从负载均衡摘掉止血；`vmstat` 显示 `b=20`，`wa=65`，是磁盘问题 |
| 定位 | `pidstat -d` 看到日志压缩任务在全速写盘，和业务日志在同一块盘 |
| 处理 | `ionice` 降低优先级，几秒内恢复 |
| 改进 | 压缩任务移到凌晨并限速；日志换独立磁盘；增加磁盘延迟告警 |

上面是示例，要换成自己真实经历过的事。面试官会顺着细节追问，「你怎么确定是磁盘而不是网络？」编的故事经不起第二个问题。

## 深化：容易被追问的三个点

**管道的退出码**：`cmd1 | cmd2` 默认只返回 cmd2 的，脚本里要 `set -o pipefail`。能举出「备份失败却返回成功」的例子最好。

**`2>&1` 的顺序**：重定向从左到右执行，`> f 2>&1` 两个都进文件，`2>&1 > f` 错误仍在屏幕。

**Git 提交是快照还是差异**：逻辑上是完整快照，没变的文件指向同一个对象；底层打包时会用差异压缩节省空间，但那是存储优化，不是模型。

## 常见坑

- **只背命令，说不出为什么**：被问「如果这个指标正常呢」就答不下去。
- **一上来就重启、扩容**：显得没有排查思路。可以先止血，但要说清楚保留了什么现场。
- **把 `kill -9`、`chmod 777`、`--force` 当常规操作说出来**：会让人担心你操作生产环境。
- **不承认不会**：可以说「没遇到过，我会先看……」，把推理过程讲出来。

## 自测题

> [!QUESTION] 执行 `ls -l` 时，Shell 做了什么？
> 解析命令行，展开变量和通配符；在 `PATH` 中找到 `ls`；`fork` 出子进程，子进程用 `exec` 加载 `ls` 程序；父进程等待它结束并取得退出码。

> [!QUESTION] 一台机器 `Too many open files`，怎么处理？
> 先看 `/proc/PID/limits` 和 `/proc/PID/fd` 的数量。持续增长是泄漏，按类型找到没关闭的资源；数量稳定但上限太低，再调整 `LimitNOFILE`。

> [!QUESTION] 怎么实时统计日志里每秒的错误数？
> `tail -F app.log | grep --line-buffered ERROR | awk '{print substr($1, 1, 8); fflush()}' | uniq -c`。要注意管道里的缓冲，否则输出会延迟；长期统计应该用监控系统。

> [!QUESTION] 同事强推覆盖了你推送过的提交，怎么恢复？
> 自己本地的分支还在，直接重新推送或让对方合并；本地没有时，看其他同事的仓库，或托管平台的活动记录里的旧编号。之后给分支开启保护，禁止强推。

> [!QUESTION] 为什么说 `ps aux | grep java | wc -l` 数出来的进程数不准？
> 结果里包含了 `grep java` 这条命令自己，也可能匹配到路径里含有 java 的其他进程。用 `pgrep -fc` 并写精确的特征。
