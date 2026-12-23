---
level: 进阶
tags: [ss, curl, dig, tcpdump, 端口]
summary: 连不上时按层排查：域名、路由、端口、监听地址和应用，学会从「拒绝」和「超时」读出不同的原因。
---

# 网络命令：连通、端口与抓包

> [!ABSTRACT] 一句话版本
> - `Connection refused` 是到了机器但没人监听；`timed out` 是包被丢了，多半是防火墙或安全组。
> - 服务监听在 `127.0.0.1` 时，外面永远连不上。
> - `curl -v` 能同时看到解析、连接、证书和响应，是最好用的网络排查工具。

TCP、DNS、TLS 的原理见[计算机网络笔记](https://hhb97.github.io/network-notes/)，这里只讲怎么查。

## 一、按层排查

<figure class="fig">
<svg viewBox="0 0 760 230" class="dg" role="img" aria-label="图 1：连不上时从下往上逐层检查的顺序与对应命令">
<rect class="b1" x="12" y="46" width="136" height="62" rx="8"/>
<text class="tb" x="80" y="67" text-anchor="middle" dominant-baseline="middle">① 名字</text>
<text class="ts" x="80" y="88" text-anchor="middle" dominant-baseline="middle">dig / getent</text>
<text class="ts" x="80" y="130" text-anchor="middle" dominant-baseline="middle">解析到了哪个 IP</text>
<line class="l" x1="148" y1="77" x2="161" y2="77" marker-end="url(#arr)"/>
<rect class="b1" x="161" y="46" width="136" height="62" rx="8"/>
<text class="tb" x="229" y="67" text-anchor="middle" dominant-baseline="middle">② 路由</text>
<text class="ts" x="229" y="88" text-anchor="middle" dominant-baseline="middle">ip route get</text>
<text class="ts" x="229" y="130" text-anchor="middle" dominant-baseline="middle">从哪块网卡出去</text>
<line class="l" x1="297" y1="77" x2="310" y2="77" marker-end="url(#arr)"/>
<rect class="b3" x="310" y="46" width="136" height="62" rx="8"/>
<text class="tb" x="378" y="67" text-anchor="middle" dominant-baseline="middle">③ 端口</text>
<text class="ts" x="378" y="88" text-anchor="middle" dominant-baseline="middle">nc -zv / curl</text>
<text class="ts" x="378" y="130" text-anchor="middle" dominant-baseline="middle">拒绝还是超时</text>
<line class="l" x1="446" y1="77" x2="459" y2="77" marker-end="url(#arr)"/>
<rect class="b2" x="459" y="46" width="136" height="62" rx="8"/>
<text class="tb" x="527" y="67" text-anchor="middle" dominant-baseline="middle">④ 服务</text>
<text class="ts" x="527" y="88" text-anchor="middle" dominant-baseline="middle">ss -ltnp</text>
<text class="ts" x="527" y="130" text-anchor="middle" dominant-baseline="middle">监听在哪个地址</text>
<line class="l" x1="595" y1="77" x2="608" y2="77" marker-end="url(#arr)"/>
<rect class="b5" x="608" y="46" width="136" height="62" rx="8"/>
<text class="tb" x="676" y="67" text-anchor="middle" dominant-baseline="middle">⑤ 应用</text>
<text class="ts" x="676" y="88" text-anchor="middle" dominant-baseline="middle">curl -v</text>
<text class="ts" x="676" y="130" text-anchor="middle" dominant-baseline="middle">返回了什么</text>
<text class="ta" x="380" y="176" text-anchor="middle" dominant-baseline="middle">前一步通了，才有必要查下一步；④ 要到服务器上执行</text>
</svg>
<figcaption>图 1：按顺序来，不要东一下西一下</figcaption>
</figure>

| 命令 | 看什么 |
| --- | --- |
| `ip addr`、`ip route` | 本机地址、路由表（代替 `ifconfig`、`route`） |
| `ip route get 10.0.0.8` | 去某个地址会走哪块网卡、用哪个源地址 |
| `getent hosts 域名` | 程序实际会解析到的结果，包含 `/etc/hosts` |
| `dig +short 域名` | 只问 DNS 服务器 |
| `ping` | 能通说明网络可达；**不通不代表有问题**，很多环境禁了 ICMP |
| `ss -ltnp` | 本机监听的端口和进程（代替 `netstat`） |

```bash
# 需要 Linux
getent hosts localhost | awk '{print $2}'
ip route get 127.0.0.1 | grep -o 'dev [a-z0-9]*'
```

```output
localhost
dev lo
```

`getent` 和 `dig` 结果不同时，多半是 `/etc/hosts` 里写过，或者本地有缓存。

## 二、拒绝与超时

<figure class="fig">
<svg viewBox="0 0 760 210" class="dg" role="img" aria-label="图 2：拒绝连接与超时的区别">
<rect class="b" x="20" y="30" width="120" height="56" rx="8"/>
<text class="tb" x="80" y="48" text-anchor="middle" dominant-baseline="middle">客户端</text>
<text class="ts" x="80" y="69" text-anchor="middle" dominant-baseline="middle">发 SYN</text>
<rect class="b1" x="330" y="30" width="130" height="56" rx="8"/>
<text class="tb" x="395" y="48" text-anchor="middle" dominant-baseline="middle">服务器</text>
<text class="ts" x="395" y="69" text-anchor="middle" dominant-baseline="middle">没有程序监听</text>
<line class="l" x1="140" y1="48" x2="330" y2="48" marker-end="url(#arr)"/>
<line class="la" x1="330" y1="70" x2="140" y2="70" marker-end="url(#arr-a)"/>
<text class="ts" x="235" y="34" text-anchor="middle" dominant-baseline="middle">SYN</text>
<text class="ta" x="235" y="88" text-anchor="middle" dominant-baseline="middle">RST，立刻返回</text>
<text class="t" x="610" y="58" text-anchor="middle" dominant-baseline="middle">Connection refused：到了，没人接</text>
<rect class="b" x="20" y="126" width="120" height="56" rx="8"/>
<text class="tb" x="80" y="144" text-anchor="middle" dominant-baseline="middle">客户端</text>
<text class="ts" x="80" y="165" text-anchor="middle" dominant-baseline="middle">发 SYN</text>
<rect class="b4" x="330" y="126" width="130" height="56" rx="8"/>
<text class="tb" x="395" y="144" text-anchor="middle" dominant-baseline="middle">防火墙</text>
<text class="ts" x="395" y="165" text-anchor="middle" dominant-baseline="middle">直接丢弃</text>
<line class="l" x1="140" y1="154" x2="330" y2="154" marker-end="url(#arr)"/>
<text class="ts" x="235" y="140" text-anchor="middle" dominant-baseline="middle">SYN，没有回应</text>
<text class="t" x="610" y="154" text-anchor="middle" dominant-baseline="middle">timed out：包没到，或回不来</text>
</svg>
<figcaption>图 2：两种失败，方向完全不同</figcaption>
</figure>

```bash
# 需要 Linux
curl -sS --max-time 3 http://127.0.0.1:18099/ ; echo "退出码 $?"
curl -sS --max-time 2 http://10.255.255.1/ ; echo "退出码 $?"
```

```output
curl: (7) Failed to connect to 127.0.0.1 port 18099 ...
退出码 7
curl: (28) ...
退出码 28
```

| 现象 | 说明 | 下一步 |
| --- | --- | --- |
| 立刻 `refused` | 机器可达，端口没人监听 | 到服务器上 `ss -ltnp` |
| 等很久 `timed out` | 包被丢弃 | 查安全组、防火墙、路由 |
| `No route to host` | 路由不通或对方明确拒绝 | `ip route get`，查防火墙 |
| `Connection reset` | 连上后被断开 | 看服务日志、代理的空闲超时 |
| `Could not resolve host` | 域名解析失败 | `dig`、`/etc/resolv.conf` |

只测端口通不通，不想管协议：

```bash
# 需要 Linux
python3 -m http.server 18081 --bind 127.0.0.1 > /dev/null 2>&1 & srv=$!; sleep 1
nc -zv 127.0.0.1 18081 2>&1 | grep -o 'succeeded'
timeout 2 bash -c '< /dev/tcp/127.0.0.1/18081' && echo "没装 nc 时，用 bash 自带的办法"
kill $srv; wait $srv 2>/dev/null; true
```

```output
succeeded
没装 nc 时，用 bash 自带的办法
```

## 三、监听地址

```bash
# 需要 Linux
python3 -m http.server 18082 --bind 127.0.0.1 > /dev/null 2>&1 & a=$!
python3 -m http.server 18083 --bind 0.0.0.0   > /dev/null 2>&1 & b=$!
sleep 1
ss -ltn 'sport = :18082 or sport = :18083' | awk 'NR > 1 {print $4}' | sort
kill $a $b; wait 2>/dev/null; true
```

```output
0.0.0.0:18083
127.0.0.1:18082
```

- `127.0.0.1:端口`：只有本机能访问。
- `0.0.0.0:端口` 或 `*:端口`：所有网卡都能访问。
- `10.0.0.8:端口`：只有通过这个地址才能访问，本机用 `localhost` 反而连不上。

在容器里尤其常见：应用监听了容器内的 `127.0.0.1`，端口映射写得再对，也访问不到。

看连接数量分布，用来判断连接泄漏或被打满：

```bash
# 示意
ss -s                                             # 汇总
ss -tan | awk 'NR > 1 {print $1}' | sort | uniq -c   # 各状态的数量
ss -tn state established '( dport = :3306 )' | wc -l  # 到数据库的连接数
```

大量 `CLOSE-WAIT` 是**自己的程序**没有关闭连接；大量 `TIME-WAIT` 是主动关闭方的正常现象，短连接多时才明显。

## 四、curl

```bash
# 需要 Linux
mkdir -p www && echo '{"ok":true}' > www/health
(cd www && exec python3 -m http.server 18084 --bind 127.0.0.1) > /dev/null 2>&1 & srv=$!; sleep 1
curl -s  http://127.0.0.1:18084/health
curl -s  -o /dev/null -w '%{http_code}\n' http://127.0.0.1:18084/none
curl -fsS http://127.0.0.1:18084/none; echo "加了 -f，退出码 $?"
curl -sI http://127.0.0.1:18084/health | head -1
curl -s -o /dev/null -w '解析 %{time_namelookup} 连接 %{time_connect} 首字节 %{time_starttransfer} 总共 %{time_total}\n' http://127.0.0.1:18084/health | sed 's/[0-9.]\+/N/g'
kill $srv; wait $srv 2>/dev/null; true
```

```output
{"ok":true}
404
curl: (22) The requested URL returned error: 404
加了 -f，退出码 22
HTTP/1.0 200 OK
解析 N 连接 N 首字节 N 总共 N
```

| 选项 | 作用 |
| --- | --- |
| `-f` | HTTP 4xx/5xx 时返回失败，**写脚本必须加** |
| `-sS` | 不显示进度，但保留错误信息 |
| `-v` | 显示连接、证书、请求头、响应头 |
| `-H`、`-d`、`-X` | 请求头、请求体、方法 |
| `-L` | 跟随跳转 |
| `--resolve 域名:443:IP` | 指定域名解析到某台机器，用来绕过负载均衡逐台测试 |
| `--max-time`、`--retry` | 超时和重试 |

`-w` 输出的几个时间很有用：首字节减去连接时间，大约就是服务端处理耗时；解析时间占大头，就去查 DNS。

## 例子：外面访问不到新部署的服务

| 步骤 | 命令 | 结果 | 结论 |
| --- | --- | --- | --- |
| 1 | 自己电脑上 `curl http://app.example.com:8080` | 超时 | 不是没人监听，是包丢了 |
| 2 | `dig +short app.example.com` | 正确的 IP | 解析没问题 |
| 3 | 服务器上 `curl localhost:8080` | 200 | 应用正常 |
| 4 | 服务器上 `ss -ltnp` | `*:8080` | 监听地址没问题 |
| 5 | 服务器上抓包 | 外面请求时**一个包都没有** | 被前面的设备拦了 |
| 6 | 云控制台安全组 | 没放行 8080 | 根因 |

如果第 5 步能看到 SYN 进来，却没有回应，问题就在本机防火墙（`sudo nft list ruleset` 或 `iptables -L -n`）。

抓包的命令：

```bash
# 示意
sudo tcpdump -nn -i any port 8080                      # 看有没有包进来
sudo tcpdump -nn -i any host 10.0.0.5 and port 8080 -c 20
sudo tcpdump -i any port 8080 -w out.pcap              # 存下来，用 Wireshark 分析
```

`-nn` 不解析名字，否则抓包本身会触发 DNS 查询，又慢又干扰判断。

## 深化：下载、传输与限速

```bash
# 示意
curl -fL -o app.tar.gz https://example.com/app.tar.gz
curl -fL -C - -o big.iso https://example.com/big.iso       # 断点续传
sha256sum -c app.tar.gz.sha256                              # 校验完整性
rsync -avP --bwlimit=5000 dir/ user@host:/data/dir/         # 限速 5 MB/s，可续传
```

校验和的用法：

```bash
echo hello > f.txt
sha256sum f.txt > f.sha256
sha256sum -c f.sha256
echo changed > f.txt
sha256sum -c f.sha256 2>/dev/null || echo "文件被改过"
```

```output
f.txt: OK
f.txt: FAILED
文件被改过
```

> [!CAUTION] `curl … | sudo bash`
> 相当于让对方以 root 身份执行任意命令；下载中断时，还可能只执行了半个脚本。先下载，看一遍，再执行。

## 常见坑

- **用 `ping` 判断服务是否正常**：ping 通只说明机器在线，端口可能没开；ping 不通也可能只是禁了 ICMP。
- **代理环境变量**：设置了 `http_proxy` 后，访问内网地址也会走代理。用 `curl --noproxy '*'` 对比一下。
- **改了 `/etc/hosts` 不生效**：Java 等程序自己缓存解析结果，要重启。
- **IPv6 优先**：域名同时有 AAAA 记录而 IPv6 不通时，会先等超时。用 `curl -4` 对比。

## 自测题

> [!QUESTION] `Connection refused` 和 `Connection timed out` 分别说明什么？
> 前者说明包到达了机器，但端口没有程序监听，对方立即回了 RST。后者说明没有收到任何回应，通常是防火墙或安全组丢弃了包，或者路由不通。

> [!QUESTION] 服务监听 `127.0.0.1:8080`，别的机器能访问吗？
> 不能。回环地址只接受本机连接，要改成 `0.0.0.0` 或具体的网卡地址，同时确认防火墙和鉴权。

> [!QUESTION] 健康检查脚本里的 `curl http://…/health` 为什么要加 `-f`？
> 不加时，只要连接成功，返回 500 也算退出码 0，脚本会误以为健康。`-f` 让 4xx、5xx 返回非零。

> [!QUESTION] 大量 CLOSE-WAIT 连接是谁的问题？
> 本机程序的问题。对方已经关闭，本机应用没有调用 close，属于连接泄漏，要检查代码里是否释放了连接。

> [!QUESTION] 负载均衡后面有三台机器，怎么单独测其中一台的 HTTPS？
> `curl --resolve app.example.com:443:10.0.0.12 https://app.example.com/health`。域名和证书校验都正常，但连接到指定的机器。
