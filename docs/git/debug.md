---
level: 进阶
tags: [blame, bisect, log -S, 考古]
summary: 用历史来查问题：这一行为什么这样写、这个函数什么时候没的、哪次提交把功能弄坏了。
---

# 定位问题：blame、bisect 与历史搜索

> [!ABSTRACT] 一句话版本
> - `blame` 看每一行最后是谁改的，再看那次提交的说明，理解**为什么**。
> - `log -S` 找某段文字出现和消失的时间，被删掉的代码也能找到。
> - `bisect` 二分查找引入问题的提交，能写出测试命令时可以全自动。

## 一、各自回答什么

<figure class="fig">
<svg viewBox="0 0 760 180" class="dg" role="img" aria-label="图 1：三种查历史的命令分别回答什么问题">
<rect class="b1" x="20" y="40" width="228" height="64" rx="8"/>
<text class="tm" x="134" y="62" text-anchor="middle" dominant-baseline="middle">git blame</text>
<text class="ts" x="134" y="83" text-anchor="middle" dominant-baseline="middle">这一行是谁、哪次改的</text>
<text class="ts" x="134" y="130" text-anchor="middle" dominant-baseline="middle">找到提交编号</text>
<rect class="b3" x="266" y="40" width="228" height="64" rx="8"/>
<text class="tm" x="380" y="62" text-anchor="middle" dominant-baseline="middle">git log -S</text>
<text class="ts" x="380" y="83" text-anchor="middle" dominant-baseline="middle">这段文字何时出现或消失</text>
<text class="ts" x="380" y="130" text-anchor="middle" dominant-baseline="middle">找到引入或删除它的提交</text>
<rect class="b2" x="512" y="40" width="228" height="64" rx="8"/>
<text class="tm" x="626" y="62" text-anchor="middle" dominant-baseline="middle">git bisect</text>
<text class="ts" x="626" y="83" text-anchor="middle" dominant-baseline="middle">哪次提交弄坏的</text>
<text class="ts" x="626" y="130" text-anchor="middle" dominant-baseline="middle">只知道好和坏，不知道原因</text>
</svg>
<figcaption>图 1：先想清楚自己知道什么、想知道什么</figcaption>
</figure>

```bash
git init -q demo && cd demo
c() { git add -A; git commit -qm "$1"; }
printf 'def price(x):\n    return x * 0.6\n' > bill.py; c '初始版本'
printf 'def price(x):\n    return round(x * 0.6, 2)\n' > bill.py; c 'fix: 金额四舍五入，财务对账要求'
printf 'def price(x):\n    # 单位：元\n    return round(x * 0.6, 2)\n\ndef legacy_tax(x):\n    return x * 0.13\n' > bill.py; c 'feat: 增加税额计算'
printf 'def price(x):\n    # 单位：元\n    return round(x * 0.6, 2)\n' > bill.py; c 'refactor: 清理无用代码'
git blame -s bill.py | cut -d' ' -f2-
```

```output
1) def price(x):
2)     # 单位：元
3)     return round(x * 0.6, 2)
```

第 3 行为什么要四舍五入？从 blame 找到提交，再看说明：

```bash
id=$(git blame -L3,3 --porcelain bill.py | head -1 | cut -d' ' -f1)
git show -s --format=%s "$id"
```

```output
fix: 金额四舍五入，财务对账要求
```

知道是财务要求，就不会把它当成多余的代码删掉。这也反过来说明了为什么提交说明要写原因。

| 选项 | 作用 |
| --- | --- |
| `-L 10,20` | 只看这几行 |
| `-w` | 忽略空白变化，跳过纯格式化的提交 |
| `-C` | 识别从别的文件移动过来的代码 |
| `--ignore-rev 编号` | 跳过某次大规模格式化 |

## 二、按内容搜索历史

`legacy_tax` 函数现在找不到了，什么时候删的？

```bash
grep -c legacy_tax bill.py
git log -S 'legacy_tax' --format='%s'
git log -L '/def price/,+3:bill.py' --format='== %s' -s | cat      # 某个函数的演变
```

```output
0
refactor: 清理无用代码
feat: 增加税额计算
== feat: 增加税额计算
== fix: 金额四舍五入，财务对账要求
== 初始版本
```

`-S` 找的是「这段文字的**出现次数**发生变化」的提交，正好是新增和删除。`-G 正则` 则是找改动的行里匹配的，范围更大。

把删掉的代码找回来：

```bash
del=$(git log -S 'legacy_tax' --format=%h -1)
git show "$del~1:bill.py" | sed -n '/legacy_tax/,$p'
```

```output
def legacy_tax(x):
    return x * 0.13
```

`$del~1` 是删除之前的那个提交。

其他搜索方式：

| 命令 | 用途 |
| --- | --- |
| `git log --grep='对账'` | 按提交说明 |
| `git log --follow -- 文件` | 跨越改名 |
| `git log --diff-filter=D --name-only` | 找被删除的文件 |
| `git grep 关键字 v1.0.0` | 在旧版本里搜索 |

## 三、bisect：二分找出坏提交

<figure class="fig">
<svg viewBox="0 0 760 220" class="dg" role="img" aria-label="图 2：bisect 在 16 个提交中用 4 次测试找到引入问题的那一个">
<rect class="b2" x="30" y="60" width="38" height="34" rx="5"/>
<text class="tb" x="49" y="77" text-anchor="middle" dominant-baseline="middle">1</text>
<rect class="b2" x="74" y="60" width="38" height="34" rx="5"/>
<text class="tb" x="93" y="77" text-anchor="middle" dominant-baseline="middle">2</text>
<rect class="b2" x="118" y="60" width="38" height="34" rx="5"/>
<text class="tb" x="137" y="77" text-anchor="middle" dominant-baseline="middle">3</text>
<rect class="b2" x="162" y="60" width="38" height="34" rx="5"/>
<text class="tb" x="181" y="77" text-anchor="middle" dominant-baseline="middle">4</text>
<rect class="b2" x="206" y="60" width="38" height="34" rx="5"/>
<text class="tb" x="225" y="77" text-anchor="middle" dominant-baseline="middle">5</text>
<rect class="b2" x="250" y="60" width="38" height="34" rx="5"/>
<text class="tb" x="269" y="77" text-anchor="middle" dominant-baseline="middle">6</text>
<rect class="b2" x="294" y="60" width="38" height="34" rx="5"/>
<text class="tb" x="313" y="77" text-anchor="middle" dominant-baseline="middle">7</text>
<rect class="b2" x="338" y="60" width="38" height="34" rx="5"/>
<text class="tb" x="357" y="77" text-anchor="middle" dominant-baseline="middle">8</text>
<rect class="b2" x="382" y="60" width="38" height="34" rx="5"/>
<text class="tb" x="401" y="77" text-anchor="middle" dominant-baseline="middle">9</text>
<rect class="b2" x="426" y="60" width="38" height="34" rx="5"/>
<text class="tb" x="445" y="77" text-anchor="middle" dominant-baseline="middle">10</text>
<rect class="b4" x="470" y="60" width="38" height="34" rx="5"/>
<text class="tb" x="489" y="77" text-anchor="middle" dominant-baseline="middle">11</text>
<rect class="b4" x="514" y="60" width="38" height="34" rx="5"/>
<text class="tb" x="533" y="77" text-anchor="middle" dominant-baseline="middle">12</text>
<rect class="b4" x="558" y="60" width="38" height="34" rx="5"/>
<text class="tb" x="577" y="77" text-anchor="middle" dominant-baseline="middle">13</text>
<rect class="b4" x="602" y="60" width="38" height="34" rx="5"/>
<text class="tb" x="621" y="77" text-anchor="middle" dominant-baseline="middle">14</text>
<rect class="b4" x="646" y="60" width="38" height="34" rx="5"/>
<text class="tb" x="665" y="77" text-anchor="middle" dominant-baseline="middle">15</text>
<rect class="b4" x="690" y="60" width="38" height="34" rx="5"/>
<text class="tb" x="709" y="77" text-anchor="middle" dominant-baseline="middle">16</text>
<line class="la" x1="357" y1="118" x2="357" y2="96" marker-end="url(#arr-a)"/>
<text class="t" x="357" y="128" text-anchor="middle" dominant-baseline="middle">① 好</text>
<line class="la" x1="533" y1="136" x2="533" y2="96" marker-end="url(#arr-a)"/>
<text class="t" x="533" y="146" text-anchor="middle" dominant-baseline="middle">② 坏</text>
<line class="la" x1="445" y1="154" x2="445" y2="96" marker-end="url(#arr-a)"/>
<text class="t" x="445" y="164" text-anchor="middle" dominant-baseline="middle">③ 好</text>
<line class="la" x1="489" y1="172" x2="489" y2="96" marker-end="url(#arr-a)"/>
<text class="t" x="489" y="182" text-anchor="middle" dominant-baseline="middle">④ 坏</text>
<text class="ta" x="490" y="40" text-anchor="middle" dominant-baseline="middle">第 11 个引入了问题</text>
<text class="ts" x="150" y="40" text-anchor="middle" dominant-baseline="middle">绿：正常　红：有问题</text>
<text class="t" x="150" y="170" text-anchor="middle" dominant-baseline="middle">每次排除一半</text>
<text class="ta" x="150" y="192" text-anchor="middle" dominant-baseline="middle">1000 个提交也只要 10 次</text>
</svg>
<figcaption>图 2：第 8、12、10、11 个，四次锁定</figcaption>
</figure>

造 16 个提交，第 11 个悄悄引入错误：

```bash
cd .. && git init -q bug && cd bug
for i in $(seq 1 16); do
    if (( i < 11 )); then echo 'echo $(( $1 * 2 ))'; else echo 'echo $(( $1 * 2 + 1 ))'; fi > calc.sh
    echo "$i" > version; git add -A; git commit -qm "提交 $i"
done
bash calc.sh 5
```

```output
11
```

写一条能判断好坏的命令，退出码 0 表示好，1～127（125 除外）表示坏，然后交给 Git：

```bash
git bisect start HEAD HEAD~15 > /dev/null          # 先写坏的，再写好的
git bisect run bash -c '[ "$(bash calc.sh 5)" = 10 ]' > bisect.log 2>&1
git show -s --format=%s refs/bisect/bad
echo "一共测试了 $(git bisect log | grep -cE '^git bisect (good|bad)') 次"
git bisect reset > /dev/null 2>&1; git log -1 --format=%s
```

```output
提交 11
一共测试了 4 次
提交 16
```

16 个提交测了几次就找到了；1000 个也只要 10 次左右。手工操作时，在每个停下的版本上测试后执行 `git bisect good` 或 `git bisect bad`。

某个版本编译不过、没法判断，就 `git bisect skip`（自动模式下让脚本返回 125）。

结束后一定要 `git bisect reset` 回到原来的分支，否则会停在分离头指针状态。

## 例子：线上某接口变慢，不知道是哪次发布

已知 v1.4 正常，v1.7 变慢，中间 230 个提交。

| 步骤 | 做法 |
| --- | --- |
| 1. 缩小范围 | `git log --oneline v1.4..v1.7 -- src/order/`，只有 12 个提交碰过相关目录 |
| 2. 写判断脚本 | 启动服务，请求接口 10 次，中位数超过 200ms 就返回 1 |
| 3. 二分 | `git bisect start v1.7 v1.4 -- src/order/`，只在相关提交里找 |
| 4. 看结果 | 某次「重构查询」把批量查询改成了循环查询 |

判断脚本的写法很关键，要让**构建失败**和**结果不好**区分开：

```bash
# 文件：judge.sh
#!/usr/bin/env bash
build() { [[ ${BROKEN:-0} == 0 ]]; }
build || exit 125                       # 编译不过：跳过这个版本，不算坏
ms=${MS:-100}                           # 实际项目里是测出来的中位数
(( ms <= 200 ))                         # 最后一条命令的结果就是判断结果
```

```bash
MS=80  ./judge.sh; echo "快：$?"
MS=900 ./judge.sh; echo "慢：$?"
BROKEN=1 ./judge.sh; echo "编译失败：$?"
```

```output
快：0
慢：1
编译失败：125
```

性能测试有波动，要多测几次取中位数，并把阈值设在「正常」和「变慢」的中间。偶然误判一次，整个二分的结论就是错的。

## 深化：让历史可以被二分

bisect 有效的前提是**每个提交都能编译、能运行**。这对日常习惯提出了要求：

- 一次提交只做一件事，找到坏提交时，改动只有几十行，一眼看出原因；如果是一个 3000 行的大提交，找到了也没用。
- 不要提交编译不过的中间状态。零碎的提交在推送前用[交互式变基](#/git/branch)整理。
- 合并时压缩成一个提交（squash merge）的团队，每个合并请求要足够小。

用 `git bisect start --first-parent`，只沿着主线查找，不进入功能分支内部，适合用合并提交的仓库。

## 常见坑

- **blame 全是同一次格式化提交**：加 `-w`，或把它写进 `.git-blame-ignore-revs`，配置 `blame.ignoreRevsFile`，GitHub 也认这个文件。
- **看到名字就去责怪人**：最后修改的人可能只是移动了代码。要看当时的上下文和原因。
- **bisect 时测试脚本本身在旧版本里不存在**：把脚本放到仓库外面。
- **忘了 `bisect reset`**：之后的提交都做在了分离头指针上。

## 自测题

> [!QUESTION] 1000 个提交里找引入问题的那一个，bisect 大约要测几次？
> 约 10 次。每次排除一半，2 的 10 次方是 1024。

> [!QUESTION] 一个函数在当前代码里已经搜不到，怎么找到它是哪次删除的？
> `git log -S '函数名'`，结果中最近的一条就是删除它的提交。再用 `git show 编号~1:文件` 查看删除前的内容。

> [!QUESTION] bisect 的自动脚本返回 125 是什么意思？
> 告诉 Git 这个版本无法判断，跳过它。常用于编译失败的版本，避免被误当成坏提交。

> [!QUESTION] blame 显示某行是「统一代码格式」那次提交改的，怎么看到真正的修改？
> 加 `-w` 忽略空白；或用 `--ignore-rev 编号` 跳过那次提交；也可以对那次提交的父提交再执行一次 blame。

> [!QUESTION] 为什么说小而完整的提交有利于排查问题？
> 二分找到坏提交后，要靠阅读改动确定原因。提交越小，范围越窄；每个提交都能运行，才能对任意版本进行测试。
