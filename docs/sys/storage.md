---
level: 进阶
tags: [磁盘, df, du, inode, 挂载]
summary: 磁盘满了怎么一步步找到占用者、安全释放，以及挂载、inode 和日志轮转的常见问题。
---

# 磁盘与空间排查

> [!ABSTRACT] 一句话版本
> - 先 `df -h` 看哪个分区满，再 `du -xh --max-depth=1` 一层层往下找。
> - 空间没满却报 `No space left`，查 `df -i`，可能是 inode 用完了。
> - 正在写的日志用**截断**，不要 `rm`，否则空间不会释放。

## 一、哪里满了

```bash
# 需要 Linux
df -hT / | awk 'NR == 2 {print "类型", $2, "| 使用率", $6, "| 挂载点", $7}' | sed -E 's/[0-9]+%/N%/'
mkdir -p data/{logs,cache,db}
head -c 3M /dev/zero > data/logs/app.log; head -c 1M /dev/zero > data/db/a; echo > data/cache/x
du -xh --max-depth=1 data | sort -rh
```

```output
类型 ext4 | 使用率 N% | 挂载点 /
4.1M	data
3.1M	data/logs
1.1M	data/db
8.0K	data/cache
```

实际操作就是从 `/` 开始，每次进入最大的那个目录，三四步就能找到：

```bash
# 示意
sudo du -xh --max-depth=1 / | sort -rh | head
sudo find / -xdev -type f -size +500M -exec ls -lh {} + 2>/dev/null
```

`-x`（以及 find 的 `-xdev`）表示不跨越分区，否则会把其他磁盘、网络存储也算进来，又慢又乱。

常见的大户：`/var/log`、`/var/lib/docker`、`/var/lib/mysql`、核心转储文件、忘了删的安装包和备份。

## 二、删了文件，空间没释放

<figure class="fig">
<svg viewBox="0 0 760 230" class="dg" role="img" aria-label="图 1：df 与 du 结果不一致的两个原因">
<rect class="b1" x="290" y="16" width="180" height="54" rx="8"/>
<text class="tb" x="380" y="33" text-anchor="middle" dominant-baseline="middle">df 说用了 90 GB</text>
<text class="ts" x="380" y="54" text-anchor="middle" dominant-baseline="middle">du 加起来只有 60 GB</text>
<rect class="b4" x="60" y="120" width="280" height="64" rx="8"/>
<text class="tb" x="200" y="142" text-anchor="middle" dominant-baseline="middle">文件删了，进程还开着</text>
<text class="ts" x="200" y="163" text-anchor="middle" dominant-baseline="middle">du 看不到，空间没释放</text>
<rect class="b3" x="420" y="120" width="280" height="64" rx="8"/>
<text class="tb" x="560" y="142" text-anchor="middle" dominant-baseline="middle">被挂载点盖住的旧文件</text>
<text class="ts" x="560" y="163" text-anchor="middle" dominant-baseline="middle">du 走进去的是新磁盘</text>
<line class="l" x1="340" y1="70" x2="230" y2="120" marker-end="url(#arr)"/>
<line class="l" x1="420" y1="70" x2="530" y2="120" marker-end="url(#arr)"/>
<text class="ta" x="200" y="206" text-anchor="middle" dominant-baseline="middle">lsof +L1，重启进程或截断</text>
<text class="ta" x="560" y="206" text-anchor="middle" dominant-baseline="middle">mount --bind / /mnt 再看</text>
</svg>
<figcaption>图 1：两个数对不上，通常就是这两种情况</figcaption>
</figure>

```bash
# 需要 Linux
mkdir -p t && head -c 5M /dev/zero > t/big.log
tail -f t/big.log > /dev/null & p=$!; sleep 0.3
rm t/big.log
du -sh t | cut -f1
ls -l /proc/$p/fd | grep -o 'big.log (deleted)'       # 进程还开着它
fd=$(ls -l /proc/$p/fd | awk '/deleted/ {print $9; exit}')      # 它是几号描述符
stat -Lc '%s 字节还占着' "/proc/$p/fd/$fd"
kill $p; wait $p 2>/dev/null; true
```

```output
4.0K
big.log (deleted)
5242880 字节还占着
```

全局查找这类文件用 `sudo lsof +L1`，它列出链接数为 0 但仍被打开的文件。处理办法有两个：重启那个进程；或者不重启，直接把内容清空：

```bash
# 示意
sudo truncate -s 0 /proc/PID/fd/描述符编号
```

所以清理**正在写**的日志，正确做法是截断：

```bash
echo "很多内容" > app.log
truncate -s 0 app.log          # 或者 : > app.log
wc -c < app.log
```

```output
0
```

## 三、空间够，却写不进去

```bash
# 示意
$ touch x
touch: cannot touch 'x': No space left on device
$ df -h /data      →  使用率 40%
$ df -i /data      →  IUse% 100%
```

每个文件占一个 inode，几千万个小文件（会话文件、缓存、邮件队列）会先把 inode 用完。找出文件最多的目录：

```bash
mkdir -p d/{a,b}; touch d/a/{1..30} d/b/{1..5}
for x in d/*/; do printf '%s %s\n' "$(find "$x" | wc -l)" "$x"; done | sort -rn
```

```output
31 d/a/
6 d/b/
```

其他会让写入失败的原因：

| 现象 | 检查 |
| --- | --- |
| `Read-only file system` | 磁盘出错后内核会把它变成只读，看 `dmesg`，**先备份再修复** |
| 普通用户写不进，root 可以 | ext4 默认给 root 保留 5% |
| `Disk quota exceeded` | 用户配额 |

## 四、挂载与扩容

<figure class="fig">
<svg viewBox="0 0 760 190" class="dg" role="img" aria-label="图 2：从磁盘到目录的层次">
<rect class="b" x="20" y="50" width="156" height="60" rx="8"/>
<text class="tb" x="98" y="70" text-anchor="middle" dominant-baseline="middle">磁盘 /dev/sda</text>
<text class="ts" x="98" y="91" text-anchor="middle" dominant-baseline="middle">lsblk</text>
<line class="l" x1="176" y1="80" x2="208" y2="80" marker-end="url(#arr)"/>
<rect class="b1" x="208" y="50" width="156" height="60" rx="8"/>
<text class="tb" x="286" y="70" text-anchor="middle" dominant-baseline="middle">分区或 LVM</text>
<text class="ts" x="286" y="91" text-anchor="middle" dominant-baseline="middle">sda1、vg-data</text>
<line class="l" x1="364" y1="80" x2="396" y2="80" marker-end="url(#arr)"/>
<rect class="b3" x="396" y="50" width="156" height="60" rx="8"/>
<text class="tb" x="474" y="70" text-anchor="middle" dominant-baseline="middle">文件系统</text>
<text class="ts" x="474" y="91" text-anchor="middle" dominant-baseline="middle">ext4、xfs</text>
<line class="l" x1="552" y1="80" x2="584" y2="80" marker-end="url(#arr)"/>
<rect class="b2" x="584" y="50" width="156" height="60" rx="8"/>
<text class="tb" x="662" y="70" text-anchor="middle" dominant-baseline="middle">挂载点</text>
<text class="ts" x="662" y="91" text-anchor="middle" dominant-baseline="middle">/data</text>
<text class="ta" x="380" y="150" text-anchor="middle" dominant-baseline="middle">扩容要逐层做：先扩磁盘，再扩分区，最后扩文件系统</text>
</svg>
<figcaption>图 2：在哪一层出的问题，就去哪一层查</figcaption>
</figure>

```bash
# 示意
lsblk -f                              # 磁盘、分区、文件系统、挂载点
sudo mkfs.ext4 /dev/sdb1              # 格式化，会清空数据，反复确认设备名
sudo mount /dev/sdb1 /data
echo 'UUID=xxxx /data ext4 defaults,nofail 0 2' | sudo tee -a /etc/fstab
sudo mount -a                         # 测试 fstab 写得对不对，必须做
```

- `/etc/fstab` 用 **UUID**，不用 `/dev/sdb1`：重启或加磁盘后，名字可能变。
- 加 `nofail`：否则这块盘出问题时，整台机器起不来。
- 云盘扩容后，还要扩分区（`growpart /dev/sda 1`）和文件系统（ext4 用 `resize2fs`，xfs 用 `xfs_growfs`），`df` 才会变。

## 例子：磁盘 100%，服务已经挂了

按「先恢复，再找原因」的顺序：

| 步骤 | 做什么 | 说明 |
| --- | --- | --- |
| 1 | `df -h`、`df -i` | 确认是空间还是 inode，哪个分区 |
| 2 | 找能**立即安全释放**的 | 旧的压缩日志、包管理器缓存、`journalctl --vacuum-size=500M` |
| 3 | 截断最大的活跃日志 | 先留下末尾一段用于分析 |
| 4 | 确认服务恢复 | 数据库在磁盘满之后，可能需要手动处理 |
| 5 | 找出为什么涨得这么快 | 是日志级别改成了 DEBUG，还是轮转失效 |

第 3 步的写法：

```bash
seq 1 100000 > server.log
tail -n 1000 server.log > server.tail.log && truncate -s 0 server.log
wc -l < server.tail.log; wc -c < server.log
```

```output
1000
0
```

不要做的事：删除 `/var/lib` 下面看不懂的文件；删除数据库的日志文件（`ib_logfile`、`pg_wal`）来腾空间，会导致数据库无法启动。

## 深化：日志轮转

根治办法是让日志自动轮转。`/etc/logrotate.d/myapp`：

```text
/var/log/myapp/*.log {
    daily
    rotate 14
    maxsize 500M
    compress
    delaycompress
    missingok
    notifempty
    copytruncate
}
```

`copytruncate` 是先复制再截断原文件，程序不用做任何配合，代价是两步之间写入的几行会丢。更严谨的做法是改名后通知程序重新打开日志（`postrotate` 里发 HUP 信号），前提是程序支持。

验证轮转真的会执行：

```bash
# 需要 Linux
mkdir -p rot && echo line > rot/app.log
printf '%s/rot/app.log {\n  rotate 2\n  copytruncate\n}\n' "$PWD" > rot.conf
chmod 644 rot.conf
/usr/sbin/logrotate -f -s "$PWD/state" rot.conf
ls rot; wc -c < rot/app.log
```

```output
app.log
app.log.1
0
```

Docker 的容器日志不归 logrotate 管，要在 `/etc/docker/daemon.json` 里设置 `max-size` 和 `max-file`，只对之后**新建**的容器生效。

## 常见坑

- **`du -sh /*` 很慢还报一堆错**：加 `-x`，并把错误重定向掉。
- **`docker system prune -a --volumes`**：会删掉没在使用的数据卷，里面可能是数据库。先不带 `--volumes`。
- **监控只看空间不看 inode**：两个都要告警。
- **磁盘 95% 才告警**：来不及处理。用增长趋势预测「还有几天满」更有用。

## 自测题

> [!QUESTION] `df` 显示满了，`du` 加起来却差 30 GB，先查什么？
> 已删除但仍被进程打开的文件，用 `sudo lsof +L1` 查看。找到后重启对应进程，或截断它的文件描述符。

> [!QUESTION] 为什么清理正在写的日志要用 `truncate` 而不是 `rm`？
> 进程还持有打开的文件，`rm` 只删掉名字，空间不释放，而且新日志会继续写到一个看不见的文件里。截断则立即释放空间，进程照常写。

> [!QUESTION] 空间使用率 40%，创建文件却报空间不足？
> 多半是 inode 用完了，用 `df -i` 确认，然后找出包含大量小文件的目录。

> [!QUESTION] fstab 里写错一行，重启后可能会怎样？
> 系统可能进入紧急模式起不来。所以修改后要 `mount -a` 验证，非关键磁盘加 `nofail`。

> [!QUESTION] 云盘从 100G 扩到 200G，`df` 还是 100G，漏了什么？
> 只扩了底层磁盘。还要扩展分区，再扩展文件系统，三层都做完才能看到新容量。
