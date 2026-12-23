---
level: 基础
tags: [grep, 正则, 上下文, 日志]
summary: grep 的常用选项、三种正则语法的区别，以及怎样从日志里准确找出需要的行和它的上下文。
---

# grep 与正则表达式

> [!ABSTRACT] 一句话版本
> - 日常记住 `-i -n -v -c -o -r -E` 和 `-A -B -C` 就够了。
> - 统一用 `grep -E`，正则写在**单引号**里。
> - 只找固定文本用 `-F`，更快，也不怕特殊字符。

## 一、准备与常用选项

```bash
cat > app.log <<'EOF'
10:00:01 INFO  收到请求 id=7 ip=10.0.0.5
10:00:02 WARN  重试 1 次 id=7
10:00:03 ERROR 数据库超时 id=7 cost=3000ms
10:00:03   at Dao.query(Dao.java:42)
10:00:04 INFO  返回 500 id=7
10:00:05 INFO  收到请求 id=17 ip=10.0.0.8
10:00:06 INFO  返回 200 id=17 cost=35ms
10:00:07 error 磁盘不足 free=2%
EOF
grep -n ERROR app.log                 # 带行号
grep -ic error app.log                # 不分大小写，只数行数
grep -v INFO app.log | wc -l          # 不包含 INFO 的行
grep -o 'id=[0-9]*' app.log | sort -u # 只输出匹配到的部分
```

```output
3:10:00:03 ERROR 数据库超时 id=7 cost=3000ms
2
4
id=17
id=7
```

| 选项 | 作用 |
| --- | --- |
| `-r` | 递归目录；配合 `--include='*.java'` |
| `-l` / `-L` | 只列出包含 / 不包含的文件名 |
| `-w` | 匹配整个词 |
| `-q` | 不输出，只要退出码，写脚本用 |
| `-F` | 不当正则，按固定文本找 |
| `-m 1` | 找到一条就停 |

## 二、看上下文

<figure class="fig">
<svg viewBox="0 0 760 190" class="dg" role="img" aria-label="图 1：带上下文的 grep 输出">
<rect class="b3" x="150" y="14" width="440" height="28"/>
<text class="tm" x="370" y="28" text-anchor="middle" dominant-baseline="middle">10:00:01 INFO 收到请求 id=7</text>
<rect class="b3" x="150" y="46" width="440" height="28"/>
<text class="tm" x="370" y="60" text-anchor="middle" dominant-baseline="middle">10:00:02 WARN 重试 1 次</text>
<rect class="b4" x="150" y="78" width="440" height="28"/>
<text class="tm" x="370" y="92" text-anchor="middle" dominant-baseline="middle">10:00:03 ERROR 数据库超时</text>
<rect class="b1" x="150" y="110" width="440" height="28"/>
<text class="tm" x="370" y="124" text-anchor="middle" dominant-baseline="middle">10:00:03   at Dao.query(Dao.java:42)</text>
<rect class="b1" x="150" y="142" width="440" height="28"/>
<text class="tm" x="370" y="156" text-anchor="middle" dominant-baseline="middle">10:00:04 INFO 返回 500</text>
<text class="ta" x="80" y="44" text-anchor="middle" dominant-baseline="middle">-B 2 前两行</text>
<text class="tb" x="80" y="92" text-anchor="middle" dominant-baseline="middle">匹配行</text>
<text class="ta" x="80" y="140" text-anchor="middle" dominant-baseline="middle">-A 2 后两行</text>
<text class="t" x="670" y="92" text-anchor="middle" dominant-baseline="middle">-C 2 前后各两行</text>
</svg>
<figcaption>图 1：错误的原因往往在它前面几行</figcaption>
</figure>

只看到 ERROR 那一行往往不够，还要看之前发生了什么、堆栈是什么：

```bash
grep -B 1 -A 1 'ERROR' app.log
```

```output
10:00:02 WARN  重试 1 次 id=7
10:00:03 ERROR 数据库超时 id=7 cost=3000ms
10:00:03   at Dao.query(Dao.java:42)
```

更好的办法是按请求 ID 把整条链路拉出来：

```bash
grep -w 'id=7' app.log
```

```output
10:00:01 INFO  收到请求 id=7 ip=10.0.0.5
10:00:02 WARN  重试 1 次 id=7
10:00:03 ERROR 数据库超时 id=7 cost=3000ms
10:00:04 INFO  返回 500 id=7
```

`-w` 保证不会匹配到别的编号，例如 `id=70`。

## 三、正则速成

| 写法 | 匹配 | 例子 |
| --- | --- | --- |
| `.` | 任意一个字符 | `a.c` |
| `[0-9]`、`[^,]` | 其中一个；不是逗号的一个 | |
| `*`、`+`、`?` | 0 次以上、1 次以上、0 或 1 次 | |
| `{2,4}` | 2 到 4 次 | `[0-9]{1,3}` |
| `^`、`$` | 行首、行尾 | `^$` 是空行 |
| `(a\|b)` | a 或 b | |
| `\b` | 词的边界 | `\berror\b` |

grep 有三种语法，区别在于哪些符号要加反斜杠：

```bash
echo 'aab' | grep -o 'a+'                    # 基本语法：+ 是普通字符，找不到
echo 'aab' | grep -oE 'a+'                   # 扩展语法：推荐
echo 'cost=35ms' | grep -oP 'cost=\K\d+'     # Perl 语法：支持 \d、\K、环视
```

```output
aa
35
```

`\K` 的意思是「前面的只用来定位，不算进结果」，提取字段非常方便。`-P` 只有 GNU grep 支持，macOS 自带的没有。

## 四、贪婪匹配

<figure class="fig">
<svg viewBox="0 0 760 210" class="dg" role="img" aria-label="图 2：贪婪匹配与非贪婪写法在同一段文本上的匹配范围">
<text class="t" x="20" y="40" dominant-baseline="middle">文本</text>
<rect class="b" x="90" y="24" width="560" height="32"/>
<text class="tm" x="370" y="40" text-anchor="middle" dominant-baseline="middle">&lt;b&gt;电压&lt;/b&gt; 正常 &lt;b&gt;电流&lt;/b&gt; 偏高</text>
<text class="tm" x="20" y="96" dominant-baseline="middle">&lt;b&gt;.*&lt;/b&gt;</text>
<rect class="b4" x="150" y="80" width="420" height="32"/>
<text class="tm" x="360" y="96" text-anchor="middle" dominant-baseline="middle">&lt;b&gt;电压&lt;/b&gt; 正常 &lt;b&gt;电流&lt;/b&gt;</text>
<text class="ta" x="670" y="96" text-anchor="middle" dominant-baseline="middle">吃到最后</text>
<text class="tm" x="20" y="152" dominant-baseline="middle">&lt;b&gt;[^&lt;]*&lt;/b&gt;</text>
<rect class="b2" x="150" y="136" width="150" height="32"/>
<text class="tm" x="225" y="152" text-anchor="middle" dominant-baseline="middle">&lt;b&gt;电压&lt;/b&gt;</text>
<rect class="b2" x="420" y="136" width="150" height="32"/>
<text class="tm" x="495" y="152" text-anchor="middle" dominant-baseline="middle">&lt;b&gt;电流&lt;/b&gt;</text>
<text class="ta" x="670" y="152" text-anchor="middle" dominant-baseline="middle">各自匹配</text>
<text class="ts" x="380" y="194" text-anchor="middle" dominant-baseline="middle">用「不是 &lt; 的字符」代替「任意字符」，边界就清楚了</text>
</svg>
<figcaption>图 2：.* 会一直吃到最后一个可能的位置</figcaption>
</figure>

`.*` 会尽可能多地匹配：

```bash
html='<b>电压</b> 正常 <b>电流</b> 偏高'
echo "$html" | grep -oE '<b>.*</b>'
echo '---'
echo "$html" | grep -oE '<b>[^<]*</b>'
```

```output
<b>电压</b> 正常 <b>电流</b>
---
<b>电压</b>
<b>电流</b>
```

用「排除某个字符」代替「任意字符」，既准确又快，这个技巧在 `sed` 里同样适用。

## 例子：找出慢请求

从日志里找耗时超过 1000 毫秒的记录。先写一个能想到的：

```bash
grep -E 'cost=[0-9]{4,}ms' app.log
```

```output
10:00:03 ERROR 数据库超时 id=7 cost=3000ms
```

「四位数以上」正好等于「不小于 1000」。如果阈值是 500，用正则就很别扭：`cost=([5-9][0-9]{2}|[0-9]{4,})ms`。这时该换 `awk`：

```bash
grep -oP 'cost=\K\d+(?=ms)' app.log | awk '$1 > 500'
awk 'match($0, /cost=[0-9]+/) { v = substr($0, RSTART + 5, RLENGTH - 5); if (v + 0 > 500) print }' app.log
```

```output
3000
10:00:03 ERROR 数据库超时 id=7 cost=3000ms
```

| 工具 | 擅长 | 不擅长 |
| --- | --- | --- |
| grep | 按**文本形状**找行 | 比大小、计算 |
| awk | 按**数值和列**判断 | 复杂的文本模式 |

见到正则越写越长，就该停下来换工具了。

## 深化：在代码和大文件里搜索

```bash
mkdir -p src/node_modules && echo 'TODO: 修这里' > src/A.java && echo 'TODO' > src/node_modules/x.js
grep -rn 'TODO' src --include='*.java' --exclude-dir=node_modules
```

```output
src/A.java:1:TODO: 修这里
```

在 Git 仓库里用 `git grep TODO` 更快，它只搜被跟踪的文件。

压缩过的日志不用先解压：

```bash
gzip -c app.log > app.log.1.gz
zgrep -c INFO app.log.1.gz
```

```output
4
```

超大文件的几个提速办法：能用 `-F` 就用；加 `LC_ALL=C` 按字节处理（只搜英文时）；知道时间范围就先用 `sed -n '/10:00/,/10:05/p'` 切出一段再搜。

## 常见坑

- **IP 里的点没转义**：`10.0.0.5` 也能匹配 `10.0.045`。写 `10\.0\.0\.5`，或直接 `grep -F`。
- **`ps aux | grep java` 把自己也找出来**：用 `pgrep -af java`，或写成 `grep '[j]ava'`。
- **找不到就让脚本退出**：没匹配时 grep 返回 1，配合 `set -e` 会终止脚本。允许找不到时写 `grep … || true`。
- **把 `-c` 当成出现次数**：它数的是**行数**，一行出现三次也只算 1。数次数用 `grep -o x | wc -l`。
- **正则没加引号**：`grep a* f` 里的 `*` 会先被 Shell 展开。

## 自测题

> [!QUESTION] `grep -c error f` 和 `grep -o error f | wc -l` 有什么区别？
> 前者数包含 error 的行数，后者数出现的总次数。一行里出现两次时，结果不同。

> [!QUESTION] 怎么找出不是空行也不是注释（以 # 开头）的配置行？
> `grep -vE '^\s*(#|$)' app.conf`。`-v` 取反，正则匹配空白后跟 # 或行尾。

> [!QUESTION] 为什么正则要写在单引号里？
> 防止 Shell 提前处理 `$`、`*`、`\` 等字符，让 grep 收到原样的表达式。

> [!QUESTION] `grep 'id=1' app.log` 会找到 `id=17` 吗？
> 会，它只要求包含 `id=1`。加 `-w`，或写成 `id=1\b`，才只匹配完整的编号。

> [!QUESTION] 想看错误发生前 20 行，用什么选项？
> `grep -B 20 ERROR app.log`。需要前后都看就用 `-C 20`。
