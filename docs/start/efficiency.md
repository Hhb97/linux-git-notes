---
level: 基础
tags: [快捷键, 历史, 别名, tmux]
summary: 用快捷键、历史搜索、别名和 tmux 让终端顺手，断网也不丢正在跑的任务。
---

# 终端效率：快捷键、别名与 tmux

> [!ABSTRACT] 一句话版本
> - 学会 `Ctrl+R`、`Ctrl+A/E`、`Ctrl+W` 和 Tab 补全，敲命令的速度就翻倍了。
> - 重复三次以上的长命令，写成别名或函数。
> - 在服务器上跑耗时任务，先开 `tmux`，断线也不会中断。

## 一、编辑快捷键

<figure class="fig">
<svg viewBox="0 0 760 200" class="dg" role="img" aria-label="图 1：命令行编辑快捷键在一行命令上的作用位置">
<rect class="b1" x="60" y="70" width="640" height="44" rx="6"/>
<text class="tm" x="80" y="92" dominant-baseline="middle">docker compose -f prod.yml logs --tail 100 api</text>
<line class="la" x1="330" y1="62" x2="330" y2="122"/>
<text class="ta" x="330" y="48" text-anchor="middle" dominant-baseline="middle">光标</text>
<line class="l" x1="74" y1="142" x2="326" y2="142"/>
<text class="t" x="200" y="158" text-anchor="middle" dominant-baseline="middle">Ctrl+U 删到行首</text>
<line class="l" x1="334" y1="142" x2="690" y2="142"/>
<text class="t" x="512" y="158" text-anchor="middle" dominant-baseline="middle">Ctrl+K 删到行尾</text>
<text class="t" x="110" y="30" text-anchor="middle" dominant-baseline="middle">Ctrl+A 行首</text>
<text class="t" x="640" y="30" text-anchor="middle" dominant-baseline="middle">Ctrl+E 行尾</text>
<text class="ts" x="380" y="186" text-anchor="middle" dominant-baseline="middle">Ctrl+W 删前一个词　Alt+B / Alt+F 按词移动　Ctrl+R 搜索历史</text>
</svg>
<figcaption>图 1：删除和移动都不用一个字符一个字符来</figcaption>
</figure>

| 快捷键 | 作用 |
| --- | --- |
| `Tab` | 补全命令、路径；按两次列出候选 |
| `Ctrl+R` | 反向搜索历史，继续按跳到更早的一条 |
| `Ctrl+C` | 终止当前命令 |
| `Ctrl+Z` | 暂停，之后 `fg` 继续、`bg` 放到后台 |
| `Ctrl+D` | 输入结束；空行时等于退出 |
| `Ctrl+L` | 清屏 |
| `Alt+.` | 粘贴上一条命令的最后一个参数 |
| `Ctrl+X Ctrl+E` | 用编辑器编辑当前这行长命令 |

终端突然「卡死」、敲什么都没反应，很可能是误按了 `Ctrl+S`（暂停输出），按 `Ctrl+Q` 恢复。

## 二、历史

```bash
# 示意
!!                     # 上一条命令，常用于 sudo !!
!$                     # 上一条命令的最后一个参数
!curl                  # 最近一条以 curl 开头的命令
history | grep docker  # 找用过的命令
```

加到 `~/.bashrc` 的建议配置：

```bash
# 示意
HISTSIZE=50000                     # 内存里保留多少条
HISTFILESIZE=100000                # 文件里保留多少条
HISTCONTROL=ignoreboth             # 忽略重复的，以及空格开头的
HISTTIMEFORMAT='%F %T '            # 记录时间
shopt -s histappend                # 多个终端退出时追加，不互相覆盖
```

> [!WARNING] 密码不要出现在命令行里
> 命令会进历史文件，别的用户用 `ps` 也能看到参数。用交互输入、环境变量文件或专门的配置文件传密码。设置了 `ignoreboth` 时，行首加一个空格，这条命令就不进历史。

## 三、别名与函数

别名只是文本替换，需要参数时用函数：

```bash
shopt -s expand_aliases
alias ll='ls -lh'
alias gs='git status -sb'
mkcd() { mkdir -p "$1" && cd "$1"; }             # 建目录并进入
bak()  { cp -p "$1" "$1.$(date +%F).bak"; }       # 备份一个文件

mkcd demo && echo "port=80" > app.conf && bak app.conf
ls | sed "s/$(date +%F)/今天日期/"
cd ..
type -t ll mkcd
```

```output
app.conf
app.conf.今天日期.bak
alias
function
```

不要给危险命令起掩盖性的别名。把 `rm` 设成 `rm -i`，会养成依赖提示的习惯，换到没有别名的机器上就出事。

## 四、tmux

<figure class="fig">
<svg viewBox="0 0 760 220" class="dg" role="img" aria-label="图 2：tmux 会话在断线后继续运行">
<rect class="b" x="20" y="40" width="140" height="60" rx="8"/>
<text class="tb" x="90" y="60" text-anchor="middle" dominant-baseline="middle">你的电脑</text>
<text class="ts" x="90" y="81" text-anchor="middle" dominant-baseline="middle">SSH 连接</text>
<rect class="bg" x="300" y="20" width="430" height="180" rx="10"/>
<text class="tb" x="316" y="38" dominant-baseline="middle">服务器</text>
<rect class="b1" x="330" y="60" width="150" height="60" rx="8"/>
<text class="tb" x="405" y="80" text-anchor="middle" dominant-baseline="middle">tmux 会话</text>
<text class="ts" x="405" y="101" text-anchor="middle" dominant-baseline="middle">deploy</text>
<rect class="b2" x="550" y="50" width="160" height="40" rx="8"/>
<text class="tb" x="630" y="60" text-anchor="middle" dominant-baseline="middle">窗口 1</text>
<text class="ts" x="630" y="81" text-anchor="middle" dominant-baseline="middle">编译中</text>
<rect class="b2" x="550" y="110" width="160" height="40" rx="8"/>
<text class="tb" x="630" y="120" text-anchor="middle" dominant-baseline="middle">窗口 2</text>
<text class="ts" x="630" y="141" text-anchor="middle" dominant-baseline="middle">tail -F 日志</text>
<line class="ld" x1="160" y1="70" x2="330" y2="86" marker-end="url(#arr)"/>
<text class="ta" x="230" y="60" text-anchor="middle" dominant-baseline="middle">断线 ✕</text>
<line class="l" x1="480" y1="80" x2="550" y2="70" marker-end="url(#arr)"/>
<line class="l" x1="480" y1="100" x2="550" y2="128" marker-end="url(#arr)"/>
<text class="ts" x="515" y="180" text-anchor="middle" dominant-baseline="middle">会话属于服务器，重连后 tmux attach 接着用</text>
<text class="ts" x="90" y="130" text-anchor="middle" dominant-baseline="middle">随时可以断开</text>
</svg>
<figcaption>图 2：任务跟着会话走，不跟着你的网络走</figcaption>
</figure>

SSH 断开时，终端里运行的程序会收到挂断信号而退出。tmux 让会话留在服务器上：

```bash
# 示意
tmux new -s deploy          # 新建名为 deploy 的会话
# …运行耗时任务，然后按 Ctrl+B 再按 D 离开…
tmux ls                     # 看有哪些会话
tmux attach -t deploy       # 重新接上
```

常用按键，都是先按 `Ctrl+B` 松开，再按后面的键：

| 按键 | 作用 |
| --- | --- |
| `D` | 离开，任务继续跑 |
| `C` / `N` / `P` | 新窗口 / 下一个 / 上一个 |
| `%` / `"` | 左右分屏 / 上下分屏 |
| 方向键 | 在分屏间移动 |
| `[` | 进入滚动模式，可翻看历史输出，`Q` 退出 |

也能用命令控制，适合脚本：

```bash
# 需要 Linux
tmux new-session -d -s job 'echo 开始; sleep 0.3; echo 完成 > result.txt'
tmux ls | cut -d: -f1
sleep 1.5; cat result.txt
tmux ls 2>/dev/null || echo "任务结束，会话自动关闭"
```

```output
job
完成
任务结束，会话自动关闭
```

只有一条命令、不需要再看屏幕时，用 `nohup cmd > out.log 2>&1 &` 也行；长期运行的服务则应该交给 [systemd](#/sys/systemd)。

## 例子：把重复操作变成函数

每次排查都要敲：进目录、找最新的日志、看最后几行里的错误。写成函数：

```bash
logerr() {
    local dir=${1:-.} n=${2:-3} f
    f=$(ls -t "$dir"/*.log 2>/dev/null | head -1)       # 只取一个名字，且文件名可控，可以用 ls
    [ -n "$f" ] || { echo "$dir 下没有日志" >&2; return 1; }
    echo "== $f"
    grep -i error "$f" | tail -n "$n"
}

mkdir -p logs
printf 'INFO start\nERROR db timeout\nINFO ok\nerror retry failed\n' > logs/new.log
touch -d '1 day ago' logs/old.log
logerr logs 1
logerr /tmp/none-xyz
```

```output
== logs/new.log
error retry failed
/tmp/none-xyz 下没有日志
```

| 细节 | 作用 |
| --- | --- |
| `${1:-.}` | 不传目录时用当前目录 |
| `local` | 变量不污染外面的终端 |
| `>&2` | 错误信息走标准错误，不会混进结果 |
| `return 1` | 用 `exit` 会把整个终端关掉 |

## 深化：几个值得装的工具

| 工具 | 替代 | 好在哪 |
| --- | --- | --- |
| `fzf` | `Ctrl+R` | 模糊搜索历史和文件，提升最明显 |
| `rg`（ripgrep） | `grep -r` | 快，自动跳过 `.gitignore` 里的文件 |
| `fd` | `find` | 语法简单 |
| `bat` | `cat` | 语法高亮、行号 |
| `jq` | 肉眼看 JSON | 见[日志统计](#/text/log-stats) |
| `htop` | `top` | 更直观 |

在自己电脑上装。写给别人用的脚本，只依赖系统自带的命令，或者开头检查一下有没有。

## 常见坑

- **在 tmux 里又开 tmux**：快捷键会被外层截获。先看窗口底部有没有绿色状态栏。
- **`nohup` 忘了重定向**：输出会写进当前目录的 `nohup.out`，可能越来越大。
- **别名在脚本里不生效**：脚本默认不展开别名，用函数或写全命令。
- **`.bashrc` 改坏了登不进去**：改之前保留一个已登录的终端，在新窗口测试成功后再关。

## 自测题

> [!QUESTION] 怎么快速找回昨天用过的一条很长的 `rsync` 命令？
> 按 `Ctrl+R` 输入 `rsync`，继续按 `Ctrl+R` 往前翻；或者 `history | grep rsync`。

> [!QUESTION] 已经在跑的前台任务，忘了用 tmux，现在要下班怎么办？
> 按 `Ctrl+Z` 暂停，`bg` 放到后台，再 `disown -h` 让它不受挂断信号影响。但之后看不到它的输出，所以更好的习惯是先开 tmux。

> [!QUESTION] 函数里为什么用 `return` 而不用 `exit`？
> 函数在当前 Shell 里执行，`exit` 会退出整个终端。`return` 只结束函数。

> [!QUESTION] 为什么不要把 `rm` 别名成 `rm -i`？
> 会让人习惯不看清楚就回车，等着提示拦截。换到没有这个别名的机器或脚本里，保护不存在，更容易误删。
