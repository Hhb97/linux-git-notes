---
level: 基础
tags: [脚本, 条件判断, 循环, 函数]
summary: 从第一行怎么写开始，讲清参数、判断、循环和函数，重点是和其他语言不一样的地方。
---

# 脚本基础：变量、条件与循环

> [!ABSTRACT] 一句话版本
> - `if` 判断的是**命令成不成功**，不是布尔值；`[[ … ]]` 本身就是一个命令。
> - 转发参数用 `"$@"`，变量一律加双引号。
> - 函数用 `return` 返回状态，用 `echo` 返回数据。

## 一、第一个脚本

```bash
# 文件：hello.sh
#!/usr/bin/env bash
# 用法：hello.sh 名字 [次数]
name=${1:?用法：hello.sh 名字 [次数]}
times=${2:-1}
for ((i = 1; i <= times; i++)); do
    echo "$i. 你好，$name"
done
```

```bash
./hello.sh 小王 2
./hello.sh 2>&1 | sed 's/^.*: //'
```

```output
1. 你好，小王
2. 你好，小王
用法：hello.sh 名字 [次数]
```

第一行叫 shebang，指定用哪个解释器。写 `#!/bin/sh` 时，Ubuntu 上实际是 `dash`，不支持 `[[ ]]`、数组等 bash 语法。用了 bash 的特性，就写 bash。

| 变量 | 含义 |
| --- | --- |
| `$1`、`$2`、`${10}` | 第几个参数 |
| `$#` | 参数个数 |
| `"$@"` | 全部参数，各自独立 |
| `$0` | 脚本的名字 |
| `$?` | 上一条命令的退出码 |
| `$$`、`$!` | 当前进程号、最近一个后台进程号 |

<figure class="fig">
<svg viewBox="0 0 760 190" class="dg" role="img" aria-label="图 1："$@" 与 $* 传递参数的区别">
<text class="tm" x="20" y="34" dominant-baseline="middle">./run.sh 'a b' c</text>
<text class="tm" x="20" y="84" dominant-baseline="middle">"$@"</text>
<rect class="b2" x="150" y="68" width="120" height="34"/>
<text class="tm" x="210" y="85" text-anchor="middle" dominant-baseline="middle">a b</text>
<rect class="b2" x="280" y="68" width="80" height="34"/>
<text class="tm" x="320" y="85" text-anchor="middle" dominant-baseline="middle">c</text>
<text class="ta" x="560" y="85" text-anchor="middle" dominant-baseline="middle">原样转发，2 个参数</text>
<text class="tm" x="20" y="140" dominant-baseline="middle">$*</text>
<rect class="b4" x="150" y="124" width="60" height="34"/>
<text class="tm" x="180" y="141" text-anchor="middle" dominant-baseline="middle">a</text>
<rect class="b4" x="220" y="124" width="60" height="34"/>
<text class="tm" x="250" y="141" text-anchor="middle" dominant-baseline="middle">b</text>
<rect class="b4" x="290" y="124" width="60" height="34"/>
<text class="tm" x="320" y="141" text-anchor="middle" dominant-baseline="middle">c</text>
<text class="t" x="560" y="141" text-anchor="middle" dominant-baseline="middle">空格被切开，变成 3 个</text>
</svg>
<figcaption>图 1：双引号加 @，参数才不会散架</figcaption>
</figure>

## 二、条件判断

<figure class="fig">
<svg viewBox="0 0 760 210" class="dg" role="img" aria-label="图 2：if 语句判断的是命令的退出码">
<rect class="b1" x="30" y="70" width="190" height="62" rx="8"/>
<text class="tb" x="125" y="91" text-anchor="middle" dominant-baseline="middle">if grep -q x f</text>
<text class="ts" x="125" y="112" text-anchor="middle" dominant-baseline="middle">执行一个命令</text>
<rect class="b" x="290" y="70" width="150" height="62" rx="8"/>
<text class="tb" x="365" y="91" text-anchor="middle" dominant-baseline="middle">退出码</text>
<text class="ts" x="365" y="112" text-anchor="middle" dominant-baseline="middle">$?</text>
<rect class="b2" x="530" y="24" width="190" height="52" rx="8"/>
<text class="tb" x="625" y="40" text-anchor="middle" dominant-baseline="middle">0 → then</text>
<text class="ts" x="625" y="61" text-anchor="middle" dominant-baseline="middle">成功就是真</text>
<rect class="b4" x="530" y="124" width="190" height="52" rx="8"/>
<text class="tb" x="625" y="140" text-anchor="middle" dominant-baseline="middle">非 0 → else</text>
<text class="ts" x="625" y="161" text-anchor="middle" dominant-baseline="middle">失败就是假</text>
<line class="l" x1="220" y1="101" x2="290" y2="101" marker-end="url(#arr)"/>
<line class="l" x1="440" y1="92" x2="530" y2="56" marker-end="url(#arr)"/>
<line class="l" x1="440" y1="110" x2="530" y2="144" marker-end="url(#arr)"/>
<text class="ta" x="260" y="170" text-anchor="middle" dominant-baseline="middle">[[ … ]] 也是一个命令，成立时返回 0</text>
</svg>
<figcaption>图 2：Shell 里没有布尔值，只有成功和失败</figcaption>
</figure>

```bash
touch app.conf
if [[ -f app.conf && ! -s app.conf ]]; then echo "配置存在但是空的"; fi
if grep -q port app.conf; then echo 有端口; else echo 没有端口; fi
env=prod
if [[ $env == prod* ]]; then echo "生产环境"; fi
if [[ "v1.12" =~ ^v([0-9]+)\.([0-9]+)$ ]]; then echo "主版本 ${BASH_REMATCH[1]}，次版本 ${BASH_REMATCH[2]}"; fi
```

```output
配置存在但是空的
没有端口
生产环境
主版本 1，次版本 12
```

| 类型 | 写法 |
| --- | --- |
| 文件 | `-f` 是文件，`-d` 是目录，`-e` 存在，`-s` 非空，`-x` 可执行 |
| 字符串 | `==`、`!=`、`-z` 为空、`-n` 非空 |
| 数字 | `-eq -ne -lt -le -gt -ge`，或 `(( a > b ))` |
| 组合 | `&&`、`\|\|`、`!` |

```bash
a=10; b=9
[[ $a > $b ]] && echo "按数字" || echo "[[ > ]] 比的是字符串，10 排在 9 前面"
(( a > b )) && echo "(( )) 才是比数字"
```

```output
[[ > ]] 比的是字符串，10 排在 9 前面
(( )) 才是比数字
```

统一用 `[[ ]]`，不用 `[ ]`。后者是普通命令，变量为空或含空格时，不加引号就会出错。

## 三、循环

```bash
for host in web1 web2; do echo "检查 $host"; done

printf 'M1 12.5\nM2 30\n' > data.txt
while read -r meter kwh; do
    echo "$meter → $kwh"
done < data.txt

n=0
until (( n >= 3 )); do n=$((n + 1)); done; echo "n=$n"
```

```output
检查 web1
检查 web2
M1 → 12.5
M2 → 30
n=3
```

逐行读文件的标准写法是 `while IFS= read -r line; do … done < file`：`-r` 防止反斜杠被吃掉，`IFS=` 防止行首空白被去掉。

> [!WARNING] 循环里的 ssh 会吃掉输入
> `while read host; do ssh "$host" uptime; done < hosts` 只会执行第一台，因为 `ssh` 把剩下的行当成自己的输入读走了。写成 `ssh -n "$host" …`，或者加 `< /dev/null`。

## 四、数组

需要拼命令参数时用数组，不要拼字符串：

```bash
show() { printf '[%s]' "$@"; echo; }
opts=(--name "my app" --port 8080)
opts+=(--debug)
show "${opts[@]}"
echo "共 ${#opts[@]} 个，第 2 个是 ${opts[1]}"

bad='--name "my app"'
show $bad                      # 引号成了内容的一部分，空格照样切开
```

```output
[--name][my app][--port][8080][--debug]
共 5 个，第 2 个是 my app
[--name]["my][app"]
```

关联数组相当于 Map：

```bash
declare -A port=([web]=80 [db]=5432)
port[cache]=6379
for k in "${!port[@]}"; do echo "$k ${port[$k]}"; done | sort
```

```output
cache 6379
db 5432
web 80
```

## 五、函数

```bash
disk_status() {                      # 参数：使用率
    local used=$1
    if (( used >= 90 )); then echo 严重; return 2; fi
    if (( used >= 80 )); then echo 警告; return 1; fi
    echo 正常
}
for u in 50 85 95; do
    msg=$(disk_status "$u"); code=$?
    echo "$u% $msg（返回码 $code）"
done
```

```output
50% 正常（返回码 0）
85% 警告（返回码 1）
95% 严重（返回码 2）
```

`return` 只能返回 0～255 的整数，用来表示成功或失败。数据通过标准输出传出去，由调用方用 `$( )` 接收。

## 例子：带选项的脚本

```bash
# 文件：report.sh
#!/usr/bin/env bash
usage() { echo "用法：$0 [-n 条数] [-v] 文件" >&2; exit 2; }
num=3; verbose=0
while getopts 'n:vh' opt; do
    case $opt in
        n) num=$OPTARG ;;
        v) verbose=1 ;;
        *) usage ;;
    esac
done
shift $((OPTIND - 1))                # 去掉已处理的选项，剩下的就是普通参数
[[ $# -eq 1 && -f $1 ]] || usage
(( verbose )) && echo "读取 $1，取前 $num 条"
sort -k2,2 -rn "$1" | head -n "$num"
```

```bash
printf 'M1 12\nM2 30\nM3 25\n' > kwh.txt
./report.sh -v -n 2 kwh.txt
./report.sh nofile; echo "退出码 $?"
```

```output
读取 kwh.txt，取前 2 条
M2 30
M3 25
用法：./report.sh [-n 条数] [-v] 文件
退出码 2
```

| 参数 | getopts 看到 | 变量 |
| --- | --- | --- |
| `-v` | v | verbose=1 |
| `-n 2` | n，OPTARG=2 | num=2 |
| `kwh.txt` | 不是选项，停止 | `shift` 后成为 `$1` |

`n:` 里的冒号表示这个选项要带值。`getopts` 不支持 `--long` 形式；需要长选项时，用 `case` 手动解析，或者换 Python。

## 深化：命令替换里丢了什么

```bash
x=$(printf 'a\n\n\n')
echo "长度 ${#x}"                    # 结尾的换行都被去掉
files=$(printf 'one\ntwo\n')
echo $files                          # 没加引号，换行变成空格
echo "$files"
```

```output
长度 1
one two
one
two
```

要把多行输出放进数组，用 `mapfile -t arr < <(cmd)`，每行一个元素，不受空格影响：

```bash
mapfile -t arr < <(printf 'a b\nc\n')
echo "${#arr[@]} 个，第一个是 [${arr[0]}]"
```

```output
2 个，第一个是 [a b]
```

## 常见坑

- **Windows 换行符**：报错 `bad interpreter: /bin/bash^M` 或 `$'\r': command not found`，用 `sed -i 's/\r$//' x.sh` 或 `dos2unix`。
- **`if [ $a == "x" ]` 在变量为空时报语法错误**：用 `[[ ]]`。
- **函数里的变量默认是全局的**：一律写 `local`。
- **`local x=$(cmd)` 之后检查 `$?`**：得到的是 `local` 的退出码，永远是 0。先声明，再赋值。
- **八进制陷阱**：`$((08 + 1))` 报错，因为 0 开头被当成八进制。写 `$((10#08 + 1))`。

## 自测题

> [!QUESTION] `if cmd; then` 里的条件是什么？
> cmd 的退出码。0 为真，执行 then；非 0 为假，执行 else。所以可以直接写 `if grep -q …`，不需要先取 `$?`。

> [!QUESTION] `"$@"` 和 `"$*"` 有什么区别？
> `"$@"` 展开成多个独立的参数；`"$*"` 把所有参数合成一个字符串。转发参数时永远用 `"$@"`。

> [!QUESTION] `[[ 10 > 9 ]]` 是真是假？
> 假。`[[ ]]` 里的 `>` 按字符串比较，"1" 小于 "9"。比数字要用 `(( 10 > 9 ))` 或 `-gt`。

> [!QUESTION] 函数怎么返回一个字符串？
> 用 `echo` 或 `printf` 输出，调用处写 `x=$(func)`。函数内的提示信息要输出到标准错误，以免混进结果。

> [!QUESTION] 为什么 `while read` 循环里用 ssh 只处理了第一台主机？
> ssh 会读取标准输入，把主机列表剩下的内容都读走了。加 `-n` 选项或重定向 `< /dev/null`。
