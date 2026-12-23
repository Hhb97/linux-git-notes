---
level: 进阶
tags: [日志分析, sort, uniq, jq, 分位数]
summary: 用 sort、uniq、cut、awk 和 jq 回答日志里的常见问题：谁最多、什么时候最多、多慢、错在哪。
---

# 日志统计实战：排序、去重与 jq

> [!ABSTRACT] 一句话版本
> - `sort | uniq -c | sort -rn | head` 是最常用的一条流水线，回答「谁最多」。
> - 看耗时用**分位数**，平均值会骗人。
> - JSON 日志用 `jq`，不要用 grep 和 awk 硬切。

## 一、准备数据

```bash
cat > access.log <<'EOF'
2026-12-01T10:00:01 10.0.0.5 GET /api/meters 200 35
2026-12-01T10:00:12 10.0.0.8 GET /api/meters 200 41
2026-12-01T10:00:32 10.0.0.5 POST /api/readings 201 88
2026-12-01T10:01:03 10.0.0.9 GET /api/meters 500 1203
2026-12-01T10:01:04 10.0.0.5 GET /login 200 12
2026-12-01T10:01:05 10.0.0.8 POST /api/readings 500 2010
2026-12-01T10:01:36 10.0.0.5 GET /api/meters 200 38
2026-12-01T10:02:07 10.0.0.5 GET /api/meters?page=2 200 44
2026-12-01T10:02:09 10.0.0.7 GET /favicon.ico 404 52
2026-12-01T10:02:10 10.0.0.5 GET /api/meters?page=3 200 60
EOF
wc -l < access.log
```

```output
10
```

## 二、谁最多

<figure class="fig">
<svg viewBox="0 0 760 200" class="dg" role="img" aria-label="图 1：排序去重统计的每一步数据变化">
<text class="tb" x="110" y="22" text-anchor="middle" dominant-baseline="middle">原始</text>
<rect class="b" x="60" y="38" width="100" height="26"/>
<text class="tm" x="110" y="51" text-anchor="middle" dominant-baseline="middle">200</text>
<rect class="b" x="60" y="66" width="100" height="26"/>
<text class="tm" x="110" y="79" text-anchor="middle" dominant-baseline="middle">500</text>
<rect class="b" x="60" y="94" width="100" height="26"/>
<text class="tm" x="110" y="107" text-anchor="middle" dominant-baseline="middle">200</text>
<rect class="b" x="60" y="122" width="100" height="26"/>
<text class="tm" x="110" y="135" text-anchor="middle" dominant-baseline="middle">404</text>
<rect class="b" x="60" y="150" width="100" height="26"/>
<text class="tm" x="110" y="163" text-anchor="middle" dominant-baseline="middle">200</text>
<line class="l" x1="168" y1="95" x2="232" y2="95" marker-end="url(#arr)"/>
<text class="tb" x="290" y="22" text-anchor="middle" dominant-baseline="middle">sort</text>
<rect class="b1" x="240" y="38" width="100" height="26"/>
<text class="tm" x="290" y="51" text-anchor="middle" dominant-baseline="middle">200</text>
<rect class="b1" x="240" y="66" width="100" height="26"/>
<text class="tm" x="290" y="79" text-anchor="middle" dominant-baseline="middle">200</text>
<rect class="b1" x="240" y="94" width="100" height="26"/>
<text class="tm" x="290" y="107" text-anchor="middle" dominant-baseline="middle">200</text>
<rect class="b1" x="240" y="122" width="100" height="26"/>
<text class="tm" x="290" y="135" text-anchor="middle" dominant-baseline="middle">404</text>
<rect class="b1" x="240" y="150" width="100" height="26"/>
<text class="tm" x="290" y="163" text-anchor="middle" dominant-baseline="middle">500</text>
<line class="l" x1="348" y1="95" x2="412" y2="95" marker-end="url(#arr)"/>
<text class="tb" x="470" y="22" text-anchor="middle" dominant-baseline="middle">uniq -c</text>
<rect class="b3" x="420" y="38" width="100" height="26"/>
<text class="tm" x="470" y="51" text-anchor="middle" dominant-baseline="middle">3 200</text>
<rect class="b3" x="420" y="66" width="100" height="26"/>
<text class="tm" x="470" y="79" text-anchor="middle" dominant-baseline="middle">1 404</text>
<rect class="b3" x="420" y="94" width="100" height="26"/>
<text class="tm" x="470" y="107" text-anchor="middle" dominant-baseline="middle">1 500</text>
<line class="l" x1="528" y1="95" x2="592" y2="95" marker-end="url(#arr)"/>
<text class="tb" x="650" y="22" text-anchor="middle" dominant-baseline="middle">sort -rn</text>
<rect class="b2" x="600" y="38" width="100" height="26"/>
<text class="tm" x="650" y="51" text-anchor="middle" dominant-baseline="middle">3 200</text>
<rect class="b2" x="600" y="66" width="100" height="26"/>
<text class="tm" x="650" y="79" text-anchor="middle" dominant-baseline="middle">1 500</text>
<rect class="b2" x="600" y="94" width="100" height="26"/>
<text class="tm" x="650" y="107" text-anchor="middle" dominant-baseline="middle">1 404</text>
<text class="ta" x="380" y="190" text-anchor="middle" dominant-baseline="middle">uniq 只合并相邻的行，所以前面必须先 sort</text>
</svg>
<figcaption>图 1：先聚到一起，再数，再排名</figcaption>
</figure>

```bash
echo "按状态码"; awk '{print $5}' access.log | sort | uniq -c | sort -rn
echo "按 IP 前 2"; awk '{print $2}' access.log | sort | uniq -c | sort -rn | head -2
echo "按路径，去掉问号后面的参数"; awk '{sub(/\?.*/, "", $4); print $4}' access.log | sort | uniq -c | sort -rn | head -2
```

```output
按状态码
      6 200
      2 500
      1 404
      1 201
按 IP 前 2
      6 10.0.0.5
      2 10.0.0.8
按路径，去掉问号后面的参数
      6 /api/meters
      2 /api/readings
```

第三条如果不去掉参数，`/api/meters?page=2` 和 `?page=3` 会各算一种，真正的热点被拆散了。统计前先**归一化**，是日志分析里最容易忽略的一步。

`sort` 的几个选项：

| 选项 | 作用 |
| --- | --- |
| `-n` / `-h` | 按数字 / 按 `10K`、`2G` 这种大小 |
| `-r` | 倒序 |
| `-k2,2` | 按第 2 列 |
| `-t,` | 指定分隔符 |
| `-u` | 去重 |

```bash
printf 'b 10\na 9\nc 100\n' > t
sort -k2,2 t | tr '\n' ';'; echo ' 按文本比，100 排在 9 前面'
sort -k2,2n t | tr '\n' ';'; echo ' 按数字比'
```

```output
b 10;c 100;a 9; 按文本比，100 排在 9 前面
a 9;b 10;c 100; 按数字比
```

## 三、什么时候最多

截取时间的前几位，就是按分钟、按小时分组：

```bash
cut -c1-16 access.log | uniq -c                          # 日志本来就按时间排好，不用再 sort
awk '$5 >= 500 {e[substr($1, 12, 5)]++} END {for (m in e) print m, e[m], "个 5xx"}' access.log | sort
```

```output
      3 2026-12-01T10:00
      4 2026-12-01T10:01
      3 2026-12-01T10:02
10:01 2 个 5xx
```

## 四、有多慢：分位数

<figure class="fig">
<svg viewBox="0 0 760 190" class="dg" role="img" aria-label="图 2：10 个耗时从小到大排列时 P50、P90 与平均值的位置">
<rect class="b2" x="40" y="60" width="68" height="38"/>
<text class="tm" x="74" y="79" text-anchor="middle" dominant-baseline="middle">12</text>
<rect class="b2" x="108" y="60" width="68" height="38"/>
<text class="tm" x="142" y="79" text-anchor="middle" dominant-baseline="middle">35</text>
<rect class="b2" x="176" y="60" width="68" height="38"/>
<text class="tm" x="210" y="79" text-anchor="middle" dominant-baseline="middle">38</text>
<rect class="b2" x="244" y="60" width="68" height="38"/>
<text class="tm" x="278" y="79" text-anchor="middle" dominant-baseline="middle">41</text>
<rect class="b2" x="312" y="60" width="68" height="38"/>
<text class="tm" x="346" y="79" text-anchor="middle" dominant-baseline="middle">44</text>
<rect class="b2" x="380" y="60" width="68" height="38"/>
<text class="tm" x="414" y="79" text-anchor="middle" dominant-baseline="middle">52</text>
<rect class="b2" x="448" y="60" width="68" height="38"/>
<text class="tm" x="482" y="79" text-anchor="middle" dominant-baseline="middle">60</text>
<rect class="b2" x="516" y="60" width="68" height="38"/>
<text class="tm" x="550" y="79" text-anchor="middle" dominant-baseline="middle">88</text>
<rect class="b4" x="584" y="60" width="68" height="38"/>
<text class="tm" x="618" y="79" text-anchor="middle" dominant-baseline="middle">1203</text>
<rect class="b4" x="652" y="60" width="68" height="38"/>
<text class="tm" x="686" y="79" text-anchor="middle" dominant-baseline="middle">2010</text>
<text class="ta" x="346" y="40" text-anchor="middle" dominant-baseline="middle">P50 = 44</text>
<line class="l" x1="346" y1="48" x2="346" y2="60" marker-end="url(#arr)"/>
<text class="ta" x="618" y="40" text-anchor="middle" dominant-baseline="middle">P90 = 1203</text>
<line class="l" x1="618" y1="48" x2="618" y2="60" marker-end="url(#arr)"/>
<text class="t" x="380" y="134" text-anchor="middle" dominant-baseline="middle">平均值 358 落在 88 和 1203 之间：没有任何一个请求真的是这么久</text>
<text class="ts" x="380" y="164" text-anchor="middle" dominant-baseline="middle">两个慢请求把平均值拉高了，看分位数才知道大多数人的体验</text>
</svg>
<figcaption>图 2：同一组数据，三个指标讲的是不同的故事</figcaption>
</figure>

```bash
awk '{print $6}' access.log | sort -n | awk '
    {v[NR] = $1; sum += $1}
    function pct(p,  i) { i = int(NR * p / 100 + 0.999999); return v[i < 1 ? 1 : i] }
    END {printf "数量 %d  平均 %.0f  P50 %d  P90 %d  最大 %d\n", NR, sum / NR, pct(50), pct(90), v[NR]}'
```

```output
数量 10  平均 358  P50 44  P90 1203  最大 2010
```

平均 358 毫秒，看起来「还行」；P50 是 44 毫秒，说明多数请求很快；P90 是 1203 毫秒，说明有十分之一以上的用户等了一秒多。三个数合在一起，才是完整的描述。

P90 的算法：10 个数从小到大排，第 `10 × 0.9 = 9` 个，就是 1203。

## 例子：一次 500 错误的排查

有人反馈接口偶尔报错，手里只有这份访问日志：

```bash
echo "1. 错误集中在哪些接口、什么时间"
awk '$5 >= 500 {print substr($1, 12, 8), $3, $4, $6 "ms"}' access.log
echo "2. 出错的请求都很慢吗"
awk '{k = ($5 >= 500 ? "失败" : "成功"); s[k] += $6; n[k]++} END {for (k in s) printf "%s %d 个，平均 %.0fms\n", k, n[k], s[k] / n[k]}' access.log | sort
echo "3. 同一时间有没有成功的"
awk '$1 ~ /T10:01:0/ {print $1, $4, $5, $6}' access.log | cut -c12-
```

```output
1. 错误集中在哪些接口、什么时间
10:01:03 GET /api/meters 1203ms
10:01:05 POST /api/readings 2010ms
2. 出错的请求都很慢吗
失败 2 个，平均 1606ms
成功 8 个，平均 46ms
3. 同一时间有没有成功的
10:01:03 /api/meters 500 1203
10:01:04 /login 200 12
10:01:05 /api/readings 500 2010
```

| 线索 | 推断 |
| --- | --- |
| 两个不同接口，两秒内先后出错 | 不是某个接口的代码问题，是**共用的东西** |
| 失败的都超过 1 秒 | 像是等待超时，而不是立即报错 |
| 同一时刻 `/login` 正常且很快 | 应用本身没有卡住；登录页不查数据库 |

三条合起来，指向 10:01:03 前后数据库响应慢或连接池耗尽。下一步去看应用日志里那一刻的堆栈，而不是继续翻访问日志。

## 深化：JSON 日志用 jq

结构化日志每行一个 JSON，用 `jq` 按字段取：

```bash
# 需要 Linux
cat > app.jsonl <<'EOF'
{"ts":"10:01:03","level":"ERROR","msg":"连接池耗尽","ctx":{"active":20,"waiting":7}}
{"ts":"10:01:04","level":"INFO","msg":"登录成功","user":"u1"}
{"ts":"10:01:05","level":"ERROR","msg":"连接池耗尽","ctx":{"active":20,"waiting":12}}
EOF
jq -r 'select(.level == "ERROR") | [.ts, .msg, .ctx.waiting] | @tsv' app.jsonl
jq -s 'group_by(.level) | map({level: .[0].level, n: length})' -c app.jsonl
jq -r '.user // "无"' app.jsonl | head -2
```

```output
10:01:03	连接池耗尽	7
10:01:05	连接池耗尽	12
[{"level":"ERROR","n":2},{"level":"INFO","n":1}]
无
u1
```

| jq 写法 | 含义 |
| --- | --- |
| `.a.b` | 取嵌套字段 |
| `select(条件)` | 过滤 |
| `// "默认"` | 字段不存在或为空时的默认值 |
| `-r` | 输出原始文本，不带引号 |
| `-s` | 把所有行读成一个数组，适合分组 |
| `@tsv`、`@csv` | 转成表格，交给 awk 或表格软件 |

混杂了非 JSON 的行时，用 `jq -R 'fromjson? // empty'` 跳过解析不了的。

## 常见坑

- **`uniq` 前面忘了 `sort`**：结果里同一个值出现好几次。
- **在生产机上对几十 GB 日志直接 `sort`**：会写大量临时文件到 `/tmp`，把磁盘占满。先用时间范围切小，或拷到别处分析，也可以用 `sort -T` 指定目录。
- **时区搞错**：日志是 UTC，告警是北京时间，差 8 小时就查错了时段。
- **只看一台机器**：有多个实例时，每台只有一部分请求。
- **日志里有换行**：Java 堆栈会让一条日志变成几十行，按行统计就不准。用 JSON 格式输出能避免。

## 自测题

> [!QUESTION] `sort | uniq -c | sort -rn` 里两次排序各是为了什么？
> 第一次让相同的行相邻，`uniq` 才能合并计数；第二次按次数从大到小排，方便看前几名。

> [!QUESTION] 平均耗时 100ms，P99 是 5000ms，说明什么？
> 多数请求很快，但有 1% 的请求等了 5 秒以上。平均值掩盖了长尾，应该单独去查那 1%。

> [!QUESTION] 按大小给 `du -h` 的结果排序用什么？
> `du -h | sort -h`。`-n` 会把 `2G` 当成 2，排在 `100M` 前面。

> [!QUESTION] 统计接口访问量时，为什么要先去掉查询参数和路径里的编号？
> 否则 `/meters/1`、`/meters/2` 会被当成不同接口，数量分散，看不出真正的热点。

> [!QUESTION] 100 个耗时数据，P95 是哪一个？
> 从小到大排列后的第 95 个，表示 95% 的请求不超过这个值。
