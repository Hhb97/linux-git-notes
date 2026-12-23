---
level: 进阶
tags: [部署, 回滚, 备份轮转, 并行]
summary: 三个能直接改来用的脚本：带自动回滚的发布、按数量保留的备份、对多台机器并行执行。
---

# 实战脚本：备份、部署与批量执行

> [!ABSTRACT] 一句话版本
> - 发布 = 新目录 + 切换软链接 + 健康检查，失败就把链接指回去。
> - 清理旧版本要「按数量保留」，并且永远不删正在用的那个。
> - 批量执行要有并发上限、超时和汇总，知道哪几台失败了。

## 一、带回滚的发布脚本

<figure class="fig">
<svg viewBox="0 0 760 230" class="dg" role="img" aria-label="图 1：用软链接切换版本，回滚只需把链接指回去">
<rect class="b3" x="30" y="86" width="140" height="44" rx="6"/>
<text class="tm" x="100" y="108" text-anchor="middle" dominant-baseline="middle">current</text>
<text class="ts" x="100" y="150" text-anchor="middle" dominant-baseline="middle">软链接</text>
<rect class="b" x="330" y="20" width="200" height="54" rx="8"/>
<text class="tm" x="430" y="37" text-anchor="middle" dominant-baseline="middle">releases/20261129</text>
<text class="ts" x="430" y="58" text-anchor="middle" dominant-baseline="middle">上上版</text>
<rect class="b1" x="330" y="86" width="200" height="54" rx="8"/>
<text class="tm" x="430" y="103" text-anchor="middle" dominant-baseline="middle">releases/20261130</text>
<text class="ts" x="430" y="124" text-anchor="middle" dominant-baseline="middle">上一版</text>
<rect class="b2" x="330" y="152" width="200" height="54" rx="8"/>
<text class="tm" x="430" y="169" text-anchor="middle" dominant-baseline="middle">releases/20261201</text>
<text class="ts" x="430" y="190" text-anchor="middle" dominant-baseline="middle">新版</text>
<line class="l" x1="170" y1="116" x2="330" y2="170" marker-end="url(#arr)"/>
<line class="ld" x1="170" y1="100" x2="330" y2="114" marker-end="url(#arr)"/>
<text class="ta" x="240" y="82" text-anchor="middle" dominant-baseline="middle">回滚</text>
<text class="ta" x="230" y="160" text-anchor="middle" dominant-baseline="middle">发布</text>
<text class="t" x="640" y="108" text-anchor="middle" dominant-baseline="middle">Nginx、systemd</text>
<text class="t" x="640" y="128" text-anchor="middle" dominant-baseline="middle">只认 current</text>
<text class="ts" x="640" y="160" text-anchor="middle" dominant-baseline="middle">切换是一瞬间的事</text>
</svg>
<figcaption>图 1：实线是发布，虚线是回滚</figcaption>
</figure>

直接覆盖正在运行的目录，会出现「一半新一半旧」的状态，也没法回滚。用版本目录加软链接解决：

<figure class="fig">
<svg viewBox="0 0 760 180" class="dg" role="img" aria-label="图 2：发布流程中的检查点与自动回滚">
<rect class="b1" x="20" y="30" width="156" height="58" rx="8"/>
<text class="tb" x="98" y="49" text-anchor="middle" dominant-baseline="middle">准备新目录</text>
<text class="ts" x="98" y="70" text-anchor="middle" dominant-baseline="middle">复制、装依赖</text>
<line class="l" x1="176" y1="59" x2="208" y2="59" marker-end="url(#arr)"/>
<rect class="b1" x="208" y="30" width="156" height="58" rx="8"/>
<text class="tb" x="286" y="49" text-anchor="middle" dominant-baseline="middle">切换链接</text>
<text class="ts" x="286" y="70" text-anchor="middle" dominant-baseline="middle">ln -sfn</text>
<line class="l" x1="364" y1="59" x2="396" y2="59" marker-end="url(#arr)"/>
<rect class="b3" x="396" y="30" width="156" height="58" rx="8"/>
<text class="tb" x="474" y="49" text-anchor="middle" dominant-baseline="middle">健康检查</text>
<text class="ts" x="474" y="70" text-anchor="middle" dominant-baseline="middle">重试几次</text>
<line class="l" x1="552" y1="59" x2="584" y2="59" marker-end="url(#arr)"/>
<rect class="b2" x="584" y="30" width="156" height="58" rx="8"/>
<text class="tb" x="662" y="49" text-anchor="middle" dominant-baseline="middle">清理旧版</text>
<text class="ts" x="662" y="70" text-anchor="middle" dominant-baseline="middle">保留 3 个</text>
<rect class="b4" x="396" y="126" width="156" height="36" rx="6"/>
<text class="t" x="474" y="144" text-anchor="middle" dominant-baseline="middle">失败：指回旧版</text>
<line class="l" x1="474" y1="88" x2="474" y2="126" marker-end="url(#arr)"/>
<text class="ts" x="640" y="144" text-anchor="middle" dominant-baseline="middle">旧版目录还在，所以能立刻回滚</text>
</svg>
<figcaption>图 2：健康检查不通过，就不算上线</figcaption>
</figure>

```bash
# 文件：deploy.sh
#!/usr/bin/env bash
set -euo pipefail
src=${1:?用法：deploy.sh 源目录 版本号}; ver=${2:?缺少版本号}
root=${ROOT:-./site}; keep=${KEEP:-3}
log() { echo "[deploy] $*"; }

health() {                                       # 实际项目里换成 curl -fsS http://127.0.0.1:8080/health
    for i in 1 2 3; do
        [[ $(cat "$root/current/status") == ok ]] && return 0
        sleep "${WAIT:-0.1}"
    done
    return 1
}

new="$root/releases/$ver"
[[ ! -e $new ]] || { log "版本 $ver 已存在"; exit 1; }
mkdir -p "$root/releases"
cp -r "$src" "$new"

old=$(readlink "$root/current" || true)          # 第一次发布时没有旧版本
ln -sfn "releases/$ver" "$root/current"
if health; then
    log "$ver 上线成功"
else
    log "$ver 健康检查失败"
    if [[ -n $old ]]; then ln -sfn "$old" "$root/current"; log "已回滚到 ${old##*/}"; fi
    rm -rf "$new"
    exit 1
fi

cd "$root/releases"
ls -1 | sort -r | tail -n +$((keep + 1)) | while read -r v; do
    if [[ "releases/$v" != "$(readlink ../current)" ]]; then rm -rf "$v"; log "清理 $v"; fi
done
```

发布四个好的版本，再发布一个坏的：

```bash
# 需要 Linux
mkdir good bad; echo ok > good/status; echo broken > bad/status
for v in v1 v2 v3 v4; do ./deploy.sh good $v; done
./deploy.sh bad v5 || echo "脚本返回 $?"
readlink site/current; ls site/releases
```

```output
[deploy] v1 上线成功
[deploy] v2 上线成功
[deploy] v3 上线成功
[deploy] v4 上线成功
[deploy] 清理 v1
[deploy] v5 健康检查失败
[deploy] 已回滚到 v4
脚本返回 1
releases/v4
v2
v3
v4
```

几个关键细节：

| 写法 | 原因 |
| --- | --- |
| `ln -sfn` | 不加 `-n`，`current` 已指向目录时，新链接会建到那个**目录里面** |
| 链接里用相对路径 | 整个目录搬家后仍然有效 |
| 版本号按时间命名 | `sort -r` 才能得到正确的新旧顺序；`v10` 会排在 `v2` 前面，可改用 `sort -V` |
| 清理时检查 current | 回滚之后，正在用的可能不是最新的那个 |

严格来说 `ln -sfn` 是先删后建，中间有极短的空档。要求完全原子时，先建一个临时链接，再 `mv -T 临时链接 current`。

需要重启进程的服务（如 Java），切换后还要 `systemctl restart`，健康检查的等待时间要覆盖启动耗时。多实例滚动发布见 [Java 运维笔记](https://hhb97.github.io/java-ops-notes/#/deploy/release)。

## 二、按数量保留的备份

按天数删除有个隐患：备份任务悄悄坏了 10 天，「删除 7 天前的」会把最后一份好的也删掉。按**数量**保留更安全：

```bash
rotate() {                                        # rotate 目录 前缀 保留份数
    local dir=$1 prefix=$2 keep=$3 f
    ls -1 "$dir" | grep "^$prefix" | sort -r | tail -n +$((keep + 1)) | while read -r f; do
        rm -f -- "$dir/$f"; echo "删除 $f"
    done
}
mkdir bk && touch bk/db-2026-12-0{1..5}.gz bk/readme.txt
rotate bk db- 3
ls bk
```

```output
删除 db-2026-12-02.gz
删除 db-2026-12-01.gz
db-2026-12-03.gz
db-2026-12-04.gz
db-2026-12-05.gz
readme.txt
```

备份还有三条比脚本更重要的规则：**至少一份放在另一台机器上**；定期真的恢复一次；备份失败要有人知道。

跨机器同步用 `rsync`，只传变化的部分：

```bash
# 需要 Linux
mkdir -p src dst; echo 1 > src/a; echo 2 > src/b; echo old > dst/c
rsync -a --delete --dry-run --itemize-changes src/ dst/      # 先看会做什么
rsync -a --delete src/ dst/
ls dst
```

```output
*deleting   c
...a
...b
a
b
```

`src/` 结尾的斜杠表示「里面的内容」，不写就会得到 `dst/src/`。`--delete` 会删掉目标多出来的文件，**源目录写错或为空时，等于清空目标**，所以一定先 `--dry-run`。

## 三、对多台机器并行执行

```bash
# 文件：each.sh
#!/usr/bin/env bash
# 用法：each.sh 主机列表文件 命令…
set -uo pipefail                                  # 不用 -e：一台失败不应影响其他
hosts=$1; shift
out=$(mktemp -d); trap 'rm -rf "$out"' EXIT
run_one() {
    local h=$1; shift
    # 实际使用：timeout 20 ssh -n -o BatchMode=yes -o ConnectTimeout=5 "$h" "$@"
    if [[ $h == bad* ]]; then echo "连接超时" >&2; return 255; fi
    echo "$h: $*"
}
export -f run_one; export out
xargs -P 5 -I{} bash -c 'h=$1; shift; run_one "$h" "$@" > "$out/$h.log" 2>&1; echo $? > "$out/$h.rc"' _ {} "$@" < "$hosts"

fail=0
while read -r h; do
    rc=$(cat "$out/$h.rc")
    printf '%-6s %s  %s\n' "$h" "$([[ $rc == 0 ]] && echo 成功 || echo "失败($rc)")" "$(tail -1 "$out/$h.log")"
    [[ $rc == 0 ]] || fail=$((fail + 1))
done < "$hosts"
echo "失败 $fail 台"; exit $(( fail > 0 ))
```

```bash
printf 'web1\nbad2\nweb3\n' > hosts
./each.sh hosts uptime || echo "整体返回 $?"
```

```output
web1   成功  web1: uptime
bad2   失败(255)  连接超时
web3   成功  web3: uptime
失败 1 台
整体返回 1
```

要点：每台的输出先写到各自的文件，最后按顺序打印，不会互相穿插；`BatchMode=yes` 保证需要密码时直接失败，而不是一直等输入；机器多、操作复杂时，直接用 Ansible，它已经处理好了这些问题。

## 例子：先演练再执行

任何会修改现场的脚本，都值得加一个「只打印不执行」的开关：

```bash
run() { if [[ ${DRY_RUN:-0} == 1 ]]; then echo "[演练] $(printf '%q ' "$@")"; else "$@"; fi; }
clean() { run rm -f "$1"; run mkdir -p "$2"; }
touch "old file"
DRY_RUN=1 clean "old file" newdir; ls -d "old file"
clean "old file" newdir;           ls -d newdir "old file" 2>/dev/null || true
```

```output
[演练] rm -f old\ file 
[演练] mkdir -p newdir 
old file
newdir
```

| 设计 | 作用 |
| --- | --- |
| `"$@"` | 参数原样传递，带空格也没问题 |
| `printf '%q'` | 打印出可以直接复制执行的形式 |
| 默认真正执行，加开关才演练 | 也可以反过来：默认演练，加 `--apply` 才执行，更安全 |

## 深化：幂等

脚本可能执行到一半失败，再跑一次应该得到正确结果，而不是报错或重复操作：

| 不幂等 | 幂等 |
| --- | --- |
| `mkdir dir` | `mkdir -p dir` |
| `ln -s a b` | `ln -sfn a b` |
| `echo line >> conf` | 先 `grep -qxF 'line' conf \|\|` 再追加 |
| `useradd app` | `id app >/dev/null 2>&1 \|\| useradd app` |

```bash
add_line() { grep -qxF -- "$2" "$1" 2>/dev/null || echo "$2" >> "$1"; }
add_line app.conf 'max=100'; add_line app.conf 'max=100'
cat app.conf
```

```output
max=100
```

`-x` 要求整行匹配，`-F` 按固定文本匹配，避免 `max=1000` 被误认为已经存在。

## 常见坑

- **发布脚本里写 `rm -rf $dir/*`**：变量为空就是灾难，用 `${dir:?}`。
- **健康检查只看进程在不在**：进程在但连不上数据库也是坏的，要请求一个真正的检查接口。
- **回滚时忘了数据库**：代码能切回去，已经改掉的表结构不能。数据库变更要向前兼容。
- **并发数不设上限**：对 500 台机器同时操作，先被打垮的可能是配置中心或镜像仓库。
- **备份从来没恢复过**：没有验证过的备份不算备份。

## 自测题

> [!QUESTION] 为什么用软链接切换，而不是直接覆盖文件？
> 覆盖需要时间，中途新旧文件混在一起，出错也没有旧版本可回。切换软链接是一瞬间的事，旧版目录完整保留，回滚只要指回去。

> [!QUESTION] `ln -sfn` 里的 `-n` 不加会怎样？
> `current` 已经是指向目录的链接时，`ln` 会跟着它进入那个目录，在里面创建新链接，`current` 本身没有改变。

> [!QUESTION] 按天数清理备份有什么风险？
> 备份任务失败后没有新备份产生，但清理照常进行，最终把所有旧备份删光。按数量保留，或清理前先确认今天的备份成功。

> [!QUESTION] `rsync -a --delete src dst` 和 `src/ dst` 有什么不同？
> 没有斜杠会把 `src` 这个目录本身复制进去，得到 `dst/src`；有斜杠是复制它里面的内容。配合 `--delete` 写错时，可能删掉目标里的所有文件。

> [!QUESTION] 批量执行脚本里为什么不用 `set -e`？
> 一台机器失败就会让整个脚本退出，其他机器不再执行。应收集每台的结果，最后统一汇报。
