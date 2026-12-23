---
level: 进阶
tags: [systemd, journalctl, 定时器, 开机自启]
summary: 把程序做成系统服务：写单元文件、看日志、设置自动重启和资源限制，用定时器代替 cron。
---

# systemd：服务、日志与定时任务

> [!ABSTRACT] 一句话版本
> - 长期运行的程序都交给 systemd：开机自启、崩溃重启、日志、资源限制一次解决。
> - 改了单元文件要 `daemon-reload`，再 `restart`。
> - 服务起不来，先看 `systemctl status` 和 `journalctl -u 服务名 -e`。

## 一、写一个服务

```bash
# 需要 Linux
cat > myapp.service <<'EOF'
[Unit]
Description=My App
After=network-online.target
Wants=network-online.target

[Service]
User=nobody
WorkingDirectory=/tmp
Environment=PORT=8080
ExecStart=/usr/bin/python3 -m http.server ${PORT}
Restart=on-failure
RestartSec=5
TimeoutStopSec=30
LimitNOFILE=65535
MemoryMax=512M

[Install]
WantedBy=multi-user.target
EOF
systemd-analyze verify ./myapp.service && echo "单元文件没有问题"
```

```output
...单元文件没有问题
```

| 配置 | 作用 |
| --- | --- |
| `After` | 只管**顺序**，不保证对方成功 |
| `Wants` / `Requires` | 启动时一并拉起；后者在对方失败时自己也不启动 |
| `User` | 不要用 root 运行 |
| `EnvironmentFile` | 从文件读环境变量，密码放这里，权限设 600 |
| `Restart=on-failure` | 异常退出才重启；`always` 正常退出也重启 |
| `WantedBy` | `enable` 时挂到哪里，决定开机自启 |

放到 `/etc/systemd/system/` 之后：

```bash
# 示意
sudo systemctl daemon-reload              # 改过单元文件必须执行
sudo systemctl enable --now myapp         # 开机自启，并立即启动
systemctl status myapp
sudo systemctl restart myapp
```

`enable` 只设置开机自启，不会启动；`start` 只启动，重启机器后就没了。`--now` 两件事一起做。

<figure class="fig">
<svg viewBox="0 0 760 230" class="dg" role="img" aria-label="图 1：systemd 管理服务的状态变化，以及异常退出后的自动重启">
<rect class="b" x="30" y="70" width="140" height="60" rx="8"/>
<text class="tm" x="100" y="90" text-anchor="middle" dominant-baseline="middle">inactive</text>
<text class="ts" x="100" y="111" text-anchor="middle" dominant-baseline="middle">没启动</text>
<rect class="b1" x="230" y="70" width="140" height="60" rx="8"/>
<text class="tm" x="300" y="90" text-anchor="middle" dominant-baseline="middle">activating</text>
<text class="ts" x="300" y="111" text-anchor="middle" dominant-baseline="middle">ExecStart</text>
<rect class="b2" x="430" y="70" width="140" height="60" rx="8"/>
<text class="tm" x="500" y="90" text-anchor="middle" dominant-baseline="middle">active</text>
<text class="ts" x="500" y="111" text-anchor="middle" dominant-baseline="middle">运行中</text>
<rect class="b4" x="620" y="70" width="120" height="60" rx="8"/>
<text class="tm" x="680" y="90" text-anchor="middle" dominant-baseline="middle">failed</text>
<text class="ts" x="680" y="111" text-anchor="middle" dominant-baseline="middle">重启次数用完</text>
<line class="l" x1="170" y1="100" x2="230" y2="100" marker-end="url(#arr)"/>
<text class="ts" x="200" y="86" text-anchor="middle" dominant-baseline="middle">start</text>
<line class="l" x1="370" y1="100" x2="430" y2="100" marker-end="url(#arr)"/>
<line class="l" x1="570" y1="100" x2="620" y2="100" marker-end="url(#arr)"/>
<line class="l" x1="500" y1="130" x2="500" y2="176"/>
<line class="l" x1="500" y1="176" x2="300" y2="176"/>
<line class="l" x1="300" y1="176" x2="300" y2="130" marker-end="url(#arr)"/>
<text class="ta" x="400" y="192" text-anchor="middle" dominant-baseline="middle">异常退出 → 等 RestartSec → 再启动</text>
<line class="l" x1="500" y1="70" x2="500" y2="34"/>
<line class="l" x1="500" y1="34" x2="100" y2="34"/>
<line class="l" x1="100" y1="34" x2="100" y2="70" marker-end="url(#arr)"/>
<text class="ts" x="300" y="22" text-anchor="middle" dominant-baseline="middle">stop：发 TERM，等 TimeoutStopSec，再 KILL</text>
</svg>
<figcaption>图 1：崩溃后自动拉起，短时间内失败太多次才放弃</figcaption>
</figure>

## 二、看日志

程序把日志打到标准输出即可，journald 负责收集：

```bash
# 示意
journalctl -u myapp -e                        # 跳到末尾
journalctl -u myapp -f                        # 实时跟踪
journalctl -u myapp --since '10 min ago'
journalctl -u myapp --since '2026-12-01 10:00' --until '10:30'
journalctl -u myapp -p err -b                 # 本次开机以来的错误
journalctl -k                                 # 内核日志，查 OOM 用
journalctl --disk-usage                       # 日志占了多少空间
```

日志默认可能只保存在内存里，重启就没了。需要保留时建目录 `/var/log/journal`，并在 `/etc/systemd/journald.conf` 里用 `SystemMaxUse=2G` 限制大小。

## 三、服务起不来怎么查

`systemctl status` 里的退出码能直接指出方向：

| 显示 | 含义 | 处理 |
| --- | --- | --- |
| `status=203/EXEC` | 程序找不到或不能执行 | 路径写绝对路径，检查执行权限和 shebang |
| `status=200/CHDIR` | 工作目录不存在或进不去 | 检查 `WorkingDirectory` |
| `status=217/USER` | 用户不存在 | 先建用户 |
| `status=1/FAILURE` | 程序自己报错 | 看 `journalctl` 里的内容 |
| `code=killed, signal=KILL` | 被强杀 | 查内存限制和 OOM |
| `Start request repeated too quickly` | 短时间内反复失败 | 先修根因，再 `systemctl reset-failed` |

最常见的困惑是「手动能跑，做成服务就不行」。原因是环境不同：没有你的 `PATH`，没有 `~/.bashrc`，工作目录是 `/`，用户也不同。用近似的环境手动试：

```bash
# 示意
sudo -u app env -i PATH=/usr/bin:/bin sh -c 'cd /opt/app && ./start.sh'
```

## 四、定时任务

cron 的写法是「分 时 日 月 周」：

```text
30 2 * * *   /opt/app/backup.sh >> /var/log/backup.log 2>&1    每天 2:30
*/5 * * * *  /opt/app/check.sh                                 每 5 分钟
0 9 * * 1-5  /opt/app/report.sh                                工作日 9:00
```

systemd 定时器多写一个文件，但能看日志、能补跑、不会重叠：

<figure class="fig">
<svg viewBox="0 0 760 170" class="dg" role="img" aria-label="图 2：OnCalendar 时间表达式的各个部分">
<rect class="b3" x="110" y="40" width="130" height="44"/>
<text class="tm" x="175" y="62" text-anchor="middle" dominant-baseline="middle">Mon..Fri</text>
<text class="ts" x="175" y="104" text-anchor="middle" dominant-baseline="middle">星期，可省略</text>
<rect class="b1" x="254" y="40" width="170" height="44"/>
<text class="tm" x="339" y="62" text-anchor="middle" dominant-baseline="middle">*-*-*</text>
<text class="ts" x="339" y="104" text-anchor="middle" dominant-baseline="middle">年-月-日</text>
<rect class="b2" x="438" y="40" width="170" height="44"/>
<text class="tm" x="523" y="62" text-anchor="middle" dominant-baseline="middle">02:30:00</text>
<text class="ts" x="523" y="104" text-anchor="middle" dominant-baseline="middle">时:分:秒</text>
<text class="ta" x="380" y="142" text-anchor="middle" dominant-baseline="middle">*:0/15 每 15 分钟　daily 每天 0 点　Mon *-*-1..7 每月第一个周一</text>
</svg>
<figcaption>图 2：从左到右，越来越细</figcaption>
</figure>

```bash
# 需要 Linux
cat > backup.timer <<'EOF'
[Unit]
Description=每天凌晨备份

[Timer]
OnCalendar=*-*-* 02:30:00
RandomizedDelaySec=10min
Persistent=true

[Install]
WantedBy=timers.target
EOF
systemd-analyze calendar 'Mon..Fri *-*-* 09:00' | grep 'Normalized'
systemd-analyze calendar --base-time='2026-12-01 10:07:00 UTC' --iterations=3 '*:0/15' | grep -oP '(Next elapse|Iteration #\d): \K.*(?= UTC)'
```

```output
Normalized form: Mon..Fri *-*-* 09:00:00
Tue 2026-12-01 10:15:00
Tue 2026-12-01 10:30:00
Tue 2026-12-01 10:45:00
```

`systemd-analyze calendar` 能算出接下来的执行时间，写完表达式先验证一下。

| 对比 | cron | systemd timer |
| --- | --- | --- |
| 关机错过的任务 | 不补 | `Persistent=true` 开机后补跑 |
| 上一次没跑完 | 照样再启动一个 | 不会重叠 |
| 日志 | 自己重定向 | `journalctl -u` |
| 看下次执行时间 | 靠推算 | `systemctl list-timers` |
| 随机错峰 | 自己写 `sleep $((RANDOM % 600))` | `RandomizedDelaySec` |

## 例子：cron 里不执行

手动执行正常，放进 cron 没有反应。逐项排除：

```bash
# 需要 Linux
mkdir -p bin && printf '#!/usr/bin/env bash\necho "工具运行了"\n' > bin/mytool && chmod +x bin/mytool
export PATH="$PWD/bin:$PATH"
echo "终端里：$(mytool)"
env -i HOME="$HOME" PATH=/usr/bin:/bin /bin/sh -c 'mytool; echo "cron 里：退出码 $?"' 2>&1 | tail -1
env -i HOME="$HOME" PATH=/usr/bin:/bin TOOL="$PWD/bin/mytool" /bin/sh -c '$TOOL'
```

```output
终端里：工具运行了
cron 里：退出码 127
工具运行了
```

| 差别 | 现象 | 办法 |
| --- | --- | --- |
| `PATH` 很短 | 退出码 127 | 用绝对路径，或在 crontab 开头写 `PATH=` |
| 用 `/bin/sh` 执行 | `[[` 报错 | 把逻辑写进 bash 脚本，cron 只调用脚本 |
| 工作目录是用户目录 | 找不到相对路径的文件 | 脚本里先 `cd` |
| `%` 有特殊含义 | `date +%F` 被截断 | 写成 `\%`，或放进脚本 |
| 时区 | 时间差 8 小时 | 确认系统时区 `timedatectl` |

## 深化：资源限制与安全加固

单元文件里几行配置，就能显著缩小服务出问题时的影响范围：

```ini
[Service]
MemoryMax=512M             # 超过就在服务内部触发 OOM，不影响整台机器
CPUQuota=150%              # 最多用一个半核
NoNewPrivileges=true       # 不能通过 setuid 提权
ProtectSystem=strict       # 整个文件系统只读
ReadWritePaths=/var/lib/myapp
PrivateTmp=true            # 独立的 /tmp
```

修改系统自带的服务，不要直接编辑原文件，升级时会被覆盖。用 `systemctl edit nginx` 生成一个覆盖片段。列表类配置（如 `ExecStart`）要先清空再写：

```ini
[Service]
ExecStart=
ExecStart=/usr/sbin/nginx -g 'daemon off;'
```

## 常见坑

- **改完没有 `daemon-reload`**：重启后用的还是旧配置，`status` 会有提示，别忽略。
- **程序自己转到后台**：`Type=simple` 时，主进程一退出，systemd 就认为服务结束了。让程序在前台运行。
- **日志又写文件又打标准输出**：占两份空间。二选一。
- **`Restart=always` 掩盖了崩溃**：每 5 秒重启一次，看起来一直在运行。监控 `NRestarts`：`systemctl show myapp -p NRestarts`。
- **`ExecStart` 里写管道或 `&&`**：它不经过 Shell。需要时写成 `/bin/bash -c '…'`，或放进脚本。

## 自测题

> [!QUESTION] `systemctl enable` 之后服务启动了吗？
> 没有，只是设置了开机自启。还要 `systemctl start`，或直接用 `enable --now`。

> [!QUESTION] 状态显示 `203/EXEC`，首先检查什么？
> `ExecStart` 的路径是否存在、是否是绝对路径、有没有执行权限，以及脚本第一行的解释器是否正确。

> [!QUESTION] `After=mysql.service` 能保证数据库可用吗？
> 不能。它只保证在 MySQL 服务启动之后再启动自己，数据库可能还没有准备好接受连接。应用要自己重试。

> [!QUESTION] 机器凌晨 2:30 关着，8 点开机，备份会补跑吗？
> cron 不会。systemd 定时器设置了 `Persistent=true` 时，开机后会补跑一次。

> [!QUESTION] 手动运行正常，做成服务就报找不到命令，为什么？
> 服务不会加载你的 Shell 配置，`PATH` 不同，工作目录和用户也不同。应写绝对路径，并显式设置环境变量。
