---
level: 进阶
tags: [SSH, 密钥, 端口转发, 跳板机]
summary: 用密钥登录、写好 ssh config、通过跳板机访问内网，用端口转发连数据库，并看懂常见报错。
---

# SSH：密钥、配置与端口转发

> [!ABSTRACT] 一句话版本
> - 用 `ed25519` 密钥代替密码，私钥加口令，配合 `ssh-agent` 使用。
> - 常用机器写进 `~/.ssh/config`，以后只要 `ssh web1`。
> - 端口转发能把内网的数据库「搬」到本地，不用把端口开放到公网。

## 一、密钥登录

<figure class="fig">
<svg viewBox="0 0 760 220" class="dg" role="img" aria-label="图 1：公钥认证的过程">
<rect class="b1" x="20" y="50" width="200" height="120" rx="10"/>
<text class="tb" x="120" y="72" text-anchor="middle" dominant-baseline="middle">你的电脑</text>
<rect class="b4" x="40" y="92" width="160" height="34" rx="6"/>
<text class="ts" x="120" y="109" text-anchor="middle" dominant-baseline="middle">私钥 id_ed25519</text>
<text class="ta" x="120" y="148" text-anchor="middle" dominant-baseline="middle">永远不离开这里</text>
<rect class="b2" x="540" y="50" width="200" height="120" rx="10"/>
<text class="tb" x="640" y="72" text-anchor="middle" dominant-baseline="middle">服务器</text>
<rect class="b" x="556" y="92" width="168" height="34" rx="6"/>
<text class="ts" x="640" y="109" text-anchor="middle" dominant-baseline="middle">authorized_keys 里的公钥</text>
<text class="t" x="640" y="148" text-anchor="middle" dominant-baseline="middle">可以公开</text>
<line class="l" x1="220" y1="78" x2="540" y2="78" marker-end="url(#arr)"/>
<text class="t" x="380" y="64" text-anchor="middle" dominant-baseline="middle">① 我要用这把公钥登录</text>
<line class="l" x1="540" y1="110" x2="220" y2="110" marker-end="url(#arr)"/>
<text class="t" x="380" y="98" text-anchor="middle" dominant-baseline="middle">② 出一道题</text>
<line class="l" x1="220" y1="146" x2="540" y2="146" marker-end="url(#arr)"/>
<text class="t" x="380" y="134" text-anchor="middle" dominant-baseline="middle">③ 用私钥签名作答</text>
<text class="ts" x="380" y="196" text-anchor="middle" dominant-baseline="middle">服务器用公钥验证签名，私钥从头到尾没有在网络上传输</text>
</svg>
<figcaption>图 1：证明「我有私钥」，但不出示私钥</figcaption>
</figure>

```bash
# 需要 Linux
mkdir -p ~/.ssh && chmod 700 ~/.ssh
ssh-keygen -t ed25519 -C 'demo@laptop' -N '' -f ~/.ssh/id_demo -q      # -N 是口令，演示用空口令
stat -c '%a %n' ~/.ssh/id_demo ~/.ssh/id_demo.pub | sed "s#$HOME#~#"
cut -d' ' -f1,3 ~/.ssh/id_demo.pub
```

```output
600 ~/.ssh/id_demo
644 ~/.ssh/id_demo.pub
ssh-ed25519 demo@laptop
```

把**公钥**放到服务器上：

```bash
# 示意
ssh-copy-id -i ~/.ssh/id_demo.pub app@10.0.0.8
ssh -i ~/.ssh/id_demo app@10.0.0.8
```

实际使用时私钥要设口令，用 `ssh-agent` 记住，一次开机只输一次：`eval "$(ssh-agent)"; ssh-add ~/.ssh/id_demo`。

> [!WARNING] 私钥泄露的常见方式
> 提交到 Git 仓库；放进 Docker 镜像；用聊天工具传给同事；拷到跳板机上。每个人、每台设备用自己的密钥，离职或丢失时只删对应的公钥。

## 二、ssh config

```bash
# 需要 Linux
cat > ~/.ssh/config <<'EOF'
Host jump
    HostName jump.example.com
    User alice
    Port 2222

Host web*
    User app
    ProxyJump jump
    IdentityFile ~/.ssh/id_demo

Host web1
    HostName 10.0.0.11

Host *
    ServerAliveInterval 30
    ServerAliveCountMax 3
EOF
chmod 600 ~/.ssh/config
ssh -F ~/.ssh/config -G web1 2>/dev/null | grep -E '^(hostname|user|port|proxyjump|serveraliveinterval) ' | sort
```

```output
hostname 10.0.0.11
port 22
proxyjump jump
serveraliveinterval 30
user app
```

`ssh -G 主机` 不会真的连接，只打印最终生效的配置（`-F` 指定配置文件，平时用默认位置，可以省略），排查「为什么没用我指定的密钥」非常方便。

匹配规则是**从上到下，每个选项取第一个遇到的值**。所以具体的写前面，`Host *` 的默认值放最后。

`ServerAliveInterval` 每 30 秒发一次保活，能解决「放着不动几分钟就断开」。

## 三、跳板机与端口转发

<figure class="fig">
<svg viewBox="0 0 760 230" class="dg" role="img" aria-label="图 2：本地转发与跳板机的连接路径">
<text class="tm" x="20" y="24" dominant-baseline="middle">本地转发：ssh -L 13306:db:3306 jump</text>
<rect class="b1" x="20" y="40" width="150" height="40" rx="6"/>
<text class="t" x="95" y="60" text-anchor="middle" dominant-baseline="middle">你的电脑 :13306</text>
<rect class="b3" x="300" y="40" width="150" height="40" rx="6"/>
<text class="t" x="375" y="60" text-anchor="middle" dominant-baseline="middle">跳板机 jump</text>
<rect class="b2" x="580" y="40" width="150" height="40" rx="6"/>
<text class="t" x="655" y="60" text-anchor="middle" dominant-baseline="middle">db:3306</text>
<line class="la" x1="170" y1="60" x2="300" y2="60" marker-end="url(#arr-a)"/>
<text class="ta" x="235" y="76" text-anchor="middle" dominant-baseline="middle">加密隧道</text>
<line class="l" x1="450" y1="60" x2="580" y2="60" marker-end="url(#arr)"/>
<text class="ts" x="515" y="48" text-anchor="middle" dominant-baseline="middle">内网</text>
<text class="tm" x="20" y="132" dominant-baseline="middle">跳板：ssh -J jump web1</text>
<rect class="b1" x="20" y="150" width="150" height="40" rx="6"/>
<text class="t" x="95" y="170" text-anchor="middle" dominant-baseline="middle">你的电脑</text>
<rect class="b3" x="300" y="150" width="150" height="40" rx="6"/>
<text class="t" x="375" y="170" text-anchor="middle" dominant-baseline="middle">跳板机 jump</text>
<rect class="b2" x="580" y="150" width="150" height="40" rx="6"/>
<text class="t" x="655" y="170" text-anchor="middle" dominant-baseline="middle">web1</text>
<line class="l" x1="170" y1="170" x2="300" y2="170" marker-end="url(#arr)"/>
<line class="l" x1="450" y1="170" x2="580" y2="170" marker-end="url(#arr)"/>
<text class="ts" x="380" y="212" text-anchor="middle" dominant-baseline="middle">到 web1 的连接是端到端加密的，跳板机只转发，看不到内容，也不需要放私钥</text>
</svg>
<figcaption>图 2：转发是借道访问某个端口，跳板是借道登录</figcaption>
</figure>

```bash
# 示意
ssh -J jump app@10.0.0.11                         # 经跳板机登录
scp -J jump app.jar app@10.0.0.11:/opt/app/

ssh -N -L 13306:10.0.0.20:3306 jump               # 本地 13306 → 内网数据库
mysql -h 127.0.0.1 -P 13306 -u app -p             # 另开一个终端

ssh -N -R 8080:127.0.0.1:3000 server              # 反向：让服务器的 8080 访问到你本地的 3000
ssh -N -D 1080 jump                               # 当作 SOCKS 代理
```

| 参数 | 方向 | 典型用途 |
| --- | --- | --- |
| `-L 本地端口:目标:端口` | 本地 → 远端网络 | 连内网数据库、看内网监控页面 |
| `-R 远端端口:目标:端口` | 远端 → 本地 | 让外面访问开发机，如调试回调 |
| `-D 端口` | 动态 | 浏览器经由跳板机访问内网 |
| `-N` | | 只转发，不开终端 |

`-L` 里的目标地址是**从跳板机的角度**去解析的，所以写 `127.0.0.1` 指的是跳板机自己。

> [!CAUTION] 公司环境先确认允许
> 反向转发和动态代理可能绕过网络隔离策略。在公司环境里使用前，先确认安全规定。

## 四、远程执行与文件传输

```bash
# 示意
ssh web1 'df -h / && uptime'                       # 执行一条命令
ssh web1 "echo $HOME"                              # 双引号：$HOME 是本地的
ssh web1 'echo $HOME'                              # 单引号：$HOME 是远端的
ssh web1 'bash -s' < local.sh                      # 在远端执行本地脚本
tar czf - dir | ssh web1 'tar xzf - -C /data'      # 边压缩边传，适合大量小文件
rsync -avP dir/ web1:/data/dir/                    # 增量、可续传，优先用它
```

脚本里用 SSH 要加 `-o BatchMode=yes -o ConnectTimeout=5`：需要输密码时直接失败，不会一直卡住。

## 例子：Permission denied (publickey)

加 `-v` 看客户端试了什么：

```bash
# 示意
$ ssh -v app@10.0.0.11
debug1: Offering public key: /home/me/.ssh/id_rsa
debug1: Authentications that can continue: publickey
debug1: No more authentication methods to try.
```

| 日志 | 说明 | 处理 |
| --- | --- | --- |
| 没有 `Offering` 你要的那把 | 客户端没找到密钥 | `-i` 指定，或写进 config |
| 有 `Offering`，但被拒绝 | 服务器不认这把公钥 | 检查 `authorized_keys` 和**登录的用户名** |
| 有，且公钥也在 | 服务器端权限问题 | 见下 |
| `Too many authentication failures` | agent 里密钥太多，试了几把就被断开 | 加 `IdentitiesOnly yes` |

服务器会拒绝使用权限过宽的文件，这一条最难想到，因为客户端看不到原因：

```bash
# 需要 Linux
mkdir -p srv/.ssh && touch srv/.ssh/authorized_keys
chmod 777 srv; chmod 755 srv/.ssh; chmod 664 srv/.ssh/authorized_keys
check() { for p in srv srv/.ssh srv/.ssh/authorized_keys; do
    m=$(stat -c %a "$p"); (( 8#$m & 8#022 )) && echo "$p $m：组或其他人可写，会被拒绝"; done; return 0; }
check
chmod 755 srv; chmod 700 srv/.ssh; chmod 600 srv/.ssh/authorized_keys
check; echo "检查完毕"
```

```output
srv 777：组或其他人可写，会被拒绝
srv/.ssh/authorized_keys 664：组或其他人可写，会被拒绝
检查完毕
```

服务器日志里会写明：`journalctl -u ssh -e` 中的 `bad ownership or modes for directory /home/app`。

## 深化：主机指纹与加固

第一次连接时会问是否信任对方的指纹。之后如果出现 `REMOTE HOST IDENTIFICATION HAS CHANGED`，有两种可能：服务器重装过，或者有人在中间拦截。先通过别的渠道确认，再 `ssh-keygen -R 主机名` 删掉旧记录。

脚本里不要用 `StrictHostKeyChecking=no`，它等于放弃了防中间人攻击。用 `accept-new`：新主机自动接受，**变了**仍然拒绝。

服务器端 `/etc/ssh/sshd_config` 的基本加固：

```text
PermitRootLogin no
PasswordAuthentication no
AllowUsers alice app
```

> [!WARNING] 改 sshd 配置的安全步骤
> 先 `sudo sshd -t` 检查语法，再 `systemctl reload ssh`；**保留当前连接不要断开**，新开一个终端确认能登录，再关掉旧的。

## 常见坑

- **把公钥粘贴到 `authorized_keys` 时断成了多行**：必须是完整的一行，用 `ssh-copy-id`。
- **`ssh host cmd` 里的 `$` 被本地展开**：整条命令用单引号。
- **`while read` 循环里 ssh 只执行一次**：加 `-n`，见[脚本基础](#/script/basics)。
- **代理转发 `-A` 随便开**：跳板机上的 root 可以借用你的密钥登录其他机器。用 `ProxyJump` 代替。
- **终端卡死退不出来**：依次按回车、`~`、`.`，强制断开 SSH。

## 自测题

> [!QUESTION] 登录过程中，私钥会发送到服务器吗？
> 不会。客户端用私钥对服务器给出的数据签名，服务器用公钥验证签名，私钥始终留在本地。

> [!QUESTION] `ssh -L 13306:127.0.0.1:3306 jump` 里的 127.0.0.1 是哪台机器？
> 是 jump。目标地址由远端解析，所以这里连的是跳板机自己的 3306 端口。

> [!QUESTION] 公钥已经放好，仍然 `Permission denied (publickey)`，服务器端检查什么？
> 用户目录、`.ssh` 和 `authorized_keys` 的所有者和权限，不能让组或其他人可写；再看 sshd 日志里的具体原因。

> [!QUESTION] 为什么用 `ProxyJump` 而不是把私钥拷到跳板机？
> `ProxyJump` 时跳板机只转发加密流量，不接触私钥。拷上去之后，能访问跳板机的人都可能拿到你的私钥。

> [!QUESTION] 出现「主机指纹已改变」的警告，应该怎么做？
> 先向管理员确认服务器是否重装或更换过，核对新指纹，确认无误后用 `ssh-keygen -R` 删除旧记录再连接。不要直接关闭检查。
