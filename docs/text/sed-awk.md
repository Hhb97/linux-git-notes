---
level: 进阶
tags: [sed, awk, 列处理, 批量替换]
summary: sed 负责改，awk 负责算：掌握替换、删除、按列求和分组，以及批量改配置时怎么留后路。
---

# sed 与 awk

> [!ABSTRACT] 一句话版本
> - `sed` 按行做替换、删除、截取；`awk` 按列做筛选、计算、汇总。
> - `awk '条件 { 动作 }'`：条件省略就是每一行，动作省略就是打印整行。
> - `sed -i` 直接改文件，先不加 `-i` 看结果，或用 `-i.bak` 留备份。

## 一、sed：替换

<figure class="fig">
<svg viewBox="0 0 760 170" class="dg" role="img" aria-label="图 1：sed 替换命令各部分的含义">
<rect class="b" x="70" y="50" width="60" height="44"/>
<text class="tm" x="100" y="72" text-anchor="middle" dominant-baseline="middle">s</text>
<text class="ts" x="100" y="114" text-anchor="middle" dominant-baseline="middle">替换</text>
<rect class="b1" x="134" y="50" width="30" height="44"/>
<text class="tm" x="149" y="72" text-anchor="middle" dominant-baseline="middle">/</text>
<text class="ts" x="149" y="114" text-anchor="middle" dominant-baseline="middle">分隔符</text>
<rect class="b3" x="168" y="50" width="220" height="44"/>
<text class="tm" x="278" y="72" text-anchor="middle" dominant-baseline="middle">port=[0-9]+</text>
<text class="ts" x="278" y="114" text-anchor="middle" dominant-baseline="middle">要找的正则</text>
<rect class="b1" x="392" y="50" width="30" height="44"/>
<text class="tm" x="407" y="72" text-anchor="middle" dominant-baseline="middle">/</text>
<text class="ts" x="407" y="114" text-anchor="middle" dominant-baseline="middle">分隔符</text>
<rect class="b2" x="426" y="50" width="170" height="44"/>
<text class="tm" x="511" y="72" text-anchor="middle" dominant-baseline="middle">port=9090</text>
<text class="ts" x="511" y="114" text-anchor="middle" dominant-baseline="middle">换成什么</text>
<rect class="b1" x="600" y="50" width="30" height="44"/>
<text class="tm" x="615" y="72" text-anchor="middle" dominant-baseline="middle">/</text>
<text class="ts" x="615" y="114" text-anchor="middle" dominant-baseline="middle">分隔符</text>
<rect class="b5" x="634" y="50" width="60" height="44"/>
<text class="tm" x="664" y="72" text-anchor="middle" dominant-baseline="middle">g</text>
<text class="ts" x="664" y="114" text-anchor="middle" dominant-baseline="middle">整行都换</text>
<text class="ta" x="380" y="150" text-anchor="middle" dominant-baseline="middle">内容里有 / 时，换一个分隔符：s#/old/path#/new/path#</text>
</svg>
<figcaption>图 1：分隔符可以换成任意字符</figcaption>
</figure>

```bash
cat > app.conf <<'EOF'
# 服务配置
host=0.0.0.0
port=8080
admin_port=8080
path=/data/old/files
EOF
sed 's/8080/9090/' app.conf | grep port           # 只是打印，文件没变
echo '---'
sed -E 's/^port=[0-9]+/port=9090/' app.conf | grep port
echo '---'
sed 's#/data/old#/data/new#' app.conf | tail -1
```

```output
port=9090
admin_port=9090
---
port=9090
admin_port=8080
---
path=/data/new/files
```

第一条把 `admin_port` 也改了。加上 `^` 限定行首，才只改想改的那一行。

其他常用操作：

```bash
sed '/^#/d' app.conf | head -2        # 删除注释行
sed -n '2,3p' app.conf                # 只打印第 2～3 行
sed '3a timeout=30' app.conf | sed -n '3,4p'   # 第 3 行后面插入
```

```output
host=0.0.0.0
port=8080
host=0.0.0.0
port=8080
port=8080
timeout=30
```

用括号捕获，在替换里引用：

```bash
echo '2026-12-01' | sed -E 's/([0-9]+)-([0-9]+)-([0-9]+)/\3\/\2\/\1/'
```

```output
01/12/2026
```

## 二、直接改文件

```bash
sed -i.bak -E 's/^port=.*/port=9090/' app.conf
diff app.conf.bak app.conf
```

```output
3c3
< port=8080
---
> port=9090
```

`-i.bak` 会把原文件存成 `app.conf.bak`。改完用 `diff` 核对，这一步不能省。

> [!NOTE] macOS 上不一样
> BSD 版的 `sed -i` 后面必须跟备份后缀，不要备份得写 `sed -i ''`。`-i.bak` 连着写在两边都能用。

## 三、awk：按列处理

<figure class="fig">
<svg viewBox="0 0 760 230" class="dg" role="img" aria-label="图 2：awk 对每一行的处理过程，BEGIN 与 END 各执行一次">
<rect class="b3" x="20" y="80" width="130" height="60" rx="8"/>
<text class="tb" x="85" y="100" text-anchor="middle" dominant-baseline="middle">BEGIN</text>
<text class="ts" x="85" y="121" text-anchor="middle" dominant-baseline="middle">开始前一次</text>
<rect class="bg" x="200" y="30" width="350" height="160" rx="10"/>
<text class="tb" x="216" y="48" dominant-baseline="middle">每一行重复</text>
<rect class="b1" x="216" y="80" width="150" height="60" rx="8"/>
<text class="tb" x="291" y="100" text-anchor="middle" dominant-baseline="middle">条件 $5 &gt;= 500</text>
<text class="ts" x="291" y="121" text-anchor="middle" dominant-baseline="middle">成立才往下</text>
<rect class="b1" x="390" y="80" width="145" height="60" rx="8"/>
<text class="tb" x="462.5" y="100" text-anchor="middle" dominant-baseline="middle">{ 动作 }</text>
<text class="ts" x="462.5" y="121" text-anchor="middle" dominant-baseline="middle">sum += $6</text>
<rect class="b3" x="600" y="80" width="140" height="60" rx="8"/>
<text class="tb" x="670" y="100" text-anchor="middle" dominant-baseline="middle">END</text>
<text class="ts" x="670" y="121" text-anchor="middle" dominant-baseline="middle">全部读完一次</text>
<line class="l" x1="150" y1="110" x2="216" y2="110" marker-end="url(#arr)"/>
<line class="l" x1="366" y1="110" x2="390" y2="110" marker-end="url(#arr)"/>
<line class="l" x1="535" y1="110" x2="600" y2="110" marker-end="url(#arr)"/>
<text class="ts" x="375" y="170" text-anchor="middle" dominant-baseline="middle">$1、$2… 是各列，$0 是整行，NF 是列数，NR 是行号</text>
</svg>
<figcaption>图 2：中间那块对每一行执行一遍</figcaption>
</figure>

```bash
cat > access.log <<'EOF'
10:00:01 10.0.0.5 GET /api/meters 200 35
10:00:02 10.0.0.8 GET /api/meters 200 41
10:00:02 10.0.0.5 POST /api/readings 201 88
10:00:03 10.0.0.9 GET /api/meters 500 1203
10:00:05 10.0.0.8 POST /api/readings 500 2010
10:00:06 10.0.0.5 GET /api/meters 200 38
EOF
awk '$5 >= 500 {print $1, $4, $6 "ms"}' access.log
echo '---'
awk '{sum += $6} END {printf "共 %d 条，平均 %.1f ms\n", NR, sum / NR}' access.log
echo '---'
awk 'NR > 1 && NF == 6 {n++} END {print n}' access.log
```

```output
10:00:03 /api/meters 1203ms
10:00:05 /api/readings 2010ms
---
共 6 条，平均 569.2 ms
---
5
```

指定分隔符用 `-F`，把 Shell 变量传进去用 `-v`：

```bash
printf 'M1,东区,12.5\nM2,西区,30\nM3,东区,7.5\n' > kwh.csv
limit=10
awk -F, -v lim="$limit" '$3 > lim {print $1, $3}' kwh.csv
```

```output
M1 12.5
M2 30
```

不要把变量拼进程序文本里，例如 `awk "… $limit …"`：值里带引号或特殊字符时，轻则报错，重则执行了别的代码。

## 四、分组汇总

awk 的数组就是哈希表，这是它最有用的地方：

```bash
awk -F, '{sum[$2] += $3; n[$2]++}
         END {for (k in sum) printf "%s %d 块 %.1f\n", k, n[k], sum[k]}' kwh.csv | sort
```

```output
东区 2 块 20.0
西区 1 块 30.0
```

相当于 SQL 的 `SELECT 区, COUNT(*), SUM(kwh) GROUP BY 区`。`for (k in sum)` 的顺序不固定，需要稳定顺序就接一个 `sort`。

去重但保持原来的顺序：

```bash
printf 'b\na\nb\nc\na\n' | awk '!seen[$0]++' | tr '\n' ' '
```

```output
b a c
```

`seen[$0]++` 第一次返回 0，取反为真，打印；之后不为 0，跳过。

## 例子：两个文件按键关联

一个文件是电表归属，一个是用电量，要拼在一起：

```bash
printf 'M1 王工\nM2 李工\nM4 赵工\n' > owner.txt
awk 'NR == FNR {owner[$1] = $2; next}
     {split($0, a, ","); print a[1], a[3], (a[1] in owner ? owner[a[1]] : "未登记")}' owner.txt kwh.csv
```

```output
M1 12.5 王工
M2 30 李工
M3 7.5 未登记
```

| 阶段 | NR（总行号） | FNR（本文件行号） | 做什么 |
| --- | --- | --- | --- |
| 读 owner.txt | 1～3 | 1～3 | 两者相等，存进数组，`next` 跳过后面的规则 |
| 读 kwh.csv | 4～6 | 1～3 | 不相等，查数组并输出 |

`NR == FNR` 是一个固定套路，意思是「正在读第一个文件」。第一个文件为空时这个判断会失效，写脚本时先检查文件非空。

M4 有归属却没有数据，这里没有显示。要找出这种，就把两个文件的顺序对调再查一遍。

## 深化：什么时候该停手

```bash
echo '"Smith, John",42' | awk -F, '{print $2}'
```

```output
 John"
```

awk 不认识 CSV 的引号规则，字段里有逗号就切错。遇到这类情况，换 Python 的 `csv` 模块。

同样，**改 JSON、YAML、XML 不要用 sed**。缩进、换行、转义稍有变化就失效，用 `jq`、`yq` 这类懂格式的工具。

判断标准：程序超过三行，或者需要写注释才看得懂，就写成独立的脚本文件，而不是继续往一行里塞。

## 常见坑

- **awk 程序用了双引号**：`"{print $1}"` 里的 `$1` 会被 Shell 替换成空，变成打印整行。
- **数字比较变成了字符串比较**：字段看起来像数字才按数字比。从 `substr` 得到的值要加 0：`v + 0 > 500`。
- **`sed -i` 批量改全站**：先 `grep -rl` 看会影响哪些文件，在 Git 仓库里改，出错能还原。
- **`sed 's/a/b/'` 只换每行第一个**：全部替换要加 `g`。
- **替换内容里有 `&`**：在 sed 里它代表「匹配到的内容」，要写成 `\&`。

## 自测题

> [!QUESTION] 怎么打印每行的最后一列？倒数第二列呢？
> `awk '{print $NF}'` 和 `awk '{print $(NF-1)}'`。NF 是列数，`$NF` 就是最后一列。

> [!QUESTION] `awk '!seen[$0]++'` 和 `sort -u` 都能去重，区别是什么？
> 前者保留第一次出现的顺序，要把所有不同的行存在内存里；后者会改变顺序，但能处理比内存大的文件。

> [!QUESTION] `sed 's/8080/9090/' app.conf` 之后，文件变了吗？
> 没有，只是把结果打印出来。加 `-i` 才会修改文件，建议写成 `-i.bak` 留备份。

> [!QUESTION] 统计每个 IP 的总耗时并取前 3，怎么写？
> `awk '{s[$2] += $6} END {for (k in s) print s[k], k}' access.log | sort -rn | head -3`。

> [!QUESTION] `NR == FNR` 是什么意思？
> NR 是所有文件累计的行号，FNR 是当前文件内的行号，只有读第一个文件时两者相等。常用来先把第一个文件存进数组，再处理第二个。
