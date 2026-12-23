---
level: 进阶
tags: [reset, revert, restore, reflog]
summary: 每种「改错了」该用哪个命令撤销，reset 三种模式的差别，以及怎样用 reflog 找回以为丢掉的提交。
---

# 撤销与找回

> [!ABSTRACT] 一句话版本
> - 没推送的用 `reset`，推送过的用 `revert`：前者改写历史，后者新增一个反向提交。
> - 只要**提交过**，几乎都能用 `reflog` 找回来；没提交过的，丢了就真没了。
> - 执行 `--hard`、`clean` 之前，先 `git stash` 或做一次临时提交。

## 一、先选对命令

<figure class="fig">
<svg viewBox="0 0 760 230" class="dg" role="img" aria-label="图 1：按「改动在哪、推送过没有」选择撤销方式">
<rect class="b1" x="16" y="92" width="120" height="46" rx="8"/>
<text class="tb" x="76" y="115" text-anchor="middle" dominant-baseline="middle">要撤销什么？</text>
<rect class="b" x="210" y="10" width="160" height="40" rx="6"/>
<text class="t" x="290" y="30" text-anchor="middle" dominant-baseline="middle">工作区的修改</text>
<line class="l" x1="136" y1="115" x2="210" y2="30" marker-end="url(#arr)"/>
<line class="l" x1="370" y1="30" x2="430" y2="30" marker-end="url(#arr)"/>
<rect class="b2" x="430" y="10" width="300" height="40" rx="6"/>
<text class="tm" x="580" y="30" text-anchor="middle" dominant-baseline="middle">git restore 文件</text>
<rect class="b" x="210" y="64" width="160" height="40" rx="6"/>
<text class="t" x="290" y="84" text-anchor="middle" dominant-baseline="middle">已经 add</text>
<line class="l" x1="136" y1="115" x2="210" y2="84" marker-end="url(#arr)"/>
<line class="l" x1="370" y1="84" x2="430" y2="84" marker-end="url(#arr)"/>
<rect class="b2" x="430" y="64" width="300" height="40" rx="6"/>
<text class="tm" x="580" y="84" text-anchor="middle" dominant-baseline="middle">git restore --staged 文件</text>
<rect class="b" x="210" y="118" width="160" height="40" rx="6"/>
<text class="t" x="290" y="138" text-anchor="middle" dominant-baseline="middle">已提交，没推送</text>
<line class="l" x1="136" y1="115" x2="210" y2="138" marker-end="url(#arr)"/>
<line class="l" x1="370" y1="138" x2="430" y2="138" marker-end="url(#arr)"/>
<rect class="b2" x="430" y="118" width="300" height="40" rx="6"/>
<text class="tm" x="580" y="138" text-anchor="middle" dominant-baseline="middle">git reset / commit --amend</text>
<rect class="b4" x="210" y="172" width="160" height="40" rx="6"/>
<text class="t" x="290" y="192" text-anchor="middle" dominant-baseline="middle">已推送</text>
<line class="l" x1="136" y1="115" x2="210" y2="192" marker-end="url(#arr)"/>
<line class="l" x1="370" y1="192" x2="430" y2="192" marker-end="url(#arr)"/>
<rect class="b2" x="430" y="172" width="300" height="40" rx="6"/>
<text class="tm" x="580" y="192" text-anchor="middle" dominant-baseline="middle">git revert 编号</text>
</svg>
<figcaption>图 1：先想清楚改动走到了哪一步</figcaption>
</figure>

```bash
git init -q demo && cd demo
echo 1 > a.txt; git add . ; git commit -qm '一'
echo 2 > a.txt; git commit -qam '二'
echo 3 > a.txt; git commit -qam '三'

echo 改错了 > a.txt
git restore a.txt; cat a.txt                 # 丢弃工作区的修改
echo 4 > a.txt; git add a.txt
git restore --staged a.txt; git status -s     # 移出暂存区，修改保留
git restore a.txt
```

```output
3
 M a.txt
```

> [!CAUTION] `git restore 文件` 不可恢复
> 工作区的修改从来没有进过 Git，丢弃之后找不回来。IDE 的本地历史是最后的希望。

老教程里的 `git checkout -- 文件` 就是 `git restore 文件`，`git reset HEAD 文件` 就是 `git restore --staged 文件`。新命令把含义分开了，不容易用错。

## 二、reset 的三种模式

<figure class="fig">
<svg viewBox="0 0 760 240" class="dg" role="img" aria-label="图 2：reset 三种模式分别影响哪些区域">
<text class="tb" x="330" y="28" text-anchor="middle" dominant-baseline="middle">分支指针</text>
<text class="tb" x="480" y="28" text-anchor="middle" dominant-baseline="middle">暂存区</text>
<text class="tb" x="630" y="28" text-anchor="middle" dominant-baseline="middle">工作区</text>
<text class="tm" x="120" y="64" text-anchor="middle" dominant-baseline="middle">--soft</text>
<rect class="b4" x="270" y="46" width="120" height="36" rx="6"/>
<text class="t" x="330" y="64" text-anchor="middle" dominant-baseline="middle">退回</text>
<rect class="b" x="420" y="46" width="120" height="36" rx="6"/>
<text class="t" x="480" y="64" text-anchor="middle" dominant-baseline="middle">不动</text>
<rect class="b" x="570" y="46" width="120" height="36" rx="6"/>
<text class="t" x="630" y="64" text-anchor="middle" dominant-baseline="middle">不动</text>
<text class="tm" x="120" y="114" text-anchor="middle" dominant-baseline="middle">--mixed（默认）</text>
<rect class="b4" x="270" y="96" width="120" height="36" rx="6"/>
<text class="t" x="330" y="114" text-anchor="middle" dominant-baseline="middle">退回</text>
<rect class="b4" x="420" y="96" width="120" height="36" rx="6"/>
<text class="t" x="480" y="114" text-anchor="middle" dominant-baseline="middle">退回</text>
<rect class="b" x="570" y="96" width="120" height="36" rx="6"/>
<text class="t" x="630" y="114" text-anchor="middle" dominant-baseline="middle">不动</text>
<text class="tm" x="120" y="164" text-anchor="middle" dominant-baseline="middle">--hard</text>
<rect class="b4" x="270" y="146" width="120" height="36" rx="6"/>
<text class="t" x="330" y="164" text-anchor="middle" dominant-baseline="middle">退回</text>
<rect class="b4" x="420" y="146" width="120" height="36" rx="6"/>
<text class="t" x="480" y="164" text-anchor="middle" dominant-baseline="middle">退回</text>
<rect class="b4" x="570" y="146" width="120" height="36" rx="6"/>
<text class="t" x="630" y="164" text-anchor="middle" dominant-baseline="middle">退回</text>
<text class="ta" x="380" y="214" text-anchor="middle" dominant-baseline="middle">只有 --hard 会碰你的文件，也只有它可能丢失没提交的修改</text>
</svg>
<figcaption>图 2：从上到下，影响范围逐级扩大</figcaption>
</figure>

```bash
show() { printf '%-8s 提交:%s 暂存区:%s 工作区:%s\n' "$1" "$(git log -1 --format=%s)" "$(git show :a.txt)" "$(cat a.txt)"; }
top=$(git rev-parse HEAD)
show start
for m in soft mixed hard; do
    git reset -q --hard "$top"
    git reset -q --$m HEAD~1
    show "$m"
done
git reset -q --hard "$top"
```

```output
start    提交:三 暂存区:3 工作区:3
soft     提交:二 暂存区:3 工作区:3
mixed    提交:二 暂存区:2 工作区:3
hard     提交:二 暂存区:2 工作区:2
```

| 需求 | 命令 |
| --- | --- |
| 把最近 3 个提交合成一个 | `git reset --soft HEAD~3 && git commit` |
| 提交拆成几个 | `git reset HEAD~1`，再分批 add |
| 彻底回到某个状态 | `git reset --hard 编号` |

## 三、revert：公共分支的撤销

```bash
git revert --no-edit HEAD~1 2>&1 | grep -c CONFLICT      # 撤销「二」，但「三」也改了同一行
git revert --abort
git revert --no-edit HEAD > /dev/null                     # 撤销最近一个
git log --format=%s; cat a.txt
```

```output
1
Revert "三"
三
二
一
2
```

历史里既有「三」，也有对它的撤销，没有改写任何已有的提交，其他人正常拉取即可。

撤销中间的提交时，后面的提交如果改了同一处，就会冲突，需要手工决定结果。

> [!NOTE] 撤销一个合并
> `git revert -m 1 合并提交` 会撤掉整个合并。之后想再次合入同一个分支，Git 会认为那些提交已经合过了，**不会再带进来**。要先撤销那次撤销：`git revert 撤销提交`。

## 四、reflog：后悔药

Git 会记录 HEAD 每一次移动。误删分支、误 `reset --hard` 都能救：

```bash
git reset -q --hard HEAD~3                    # 「手滑」，一下子退了三个提交
git log --format=%s
git reflog --format='%gd %gs' | head -2
git reset -q --hard 'HEAD@{1}'                # 回到上一次移动之前
git log --format=%s | head -1
```

```output
一
HEAD@{0} reset: moving to HEAD~3
HEAD@{1} revert: Revert "三"
Revert "三"
```

找回误删的分支：

```bash
git switch -q -c feature; echo f > f.txt; git add .; git commit -qm '重要功能'
git switch -q main; git branch -D feature | sed 's/(was .*)/(was 编号)/'
id=$(git reflog --format='%h %gs' | awk '/重要功能/ {print $1; exit}')
git branch feature "$id" && git log -1 --format=%s feature
```

```output
Deleted branch feature (was 编号).
重要功能
```

reflog 只在**本地**，不会推送；默认保留 90 天（不被任何分支引用的提交是 30 天）。刚克隆下来的仓库没有以前的记录。

## 例子：三种事故的处理

| 事故 | 处理 | 理由 |
| --- | --- | --- |
| 在 main 上提交了，本该在功能分支 | `git branch feature`，再 `git reset --hard origin/main` | 先用分支把提交留住，再把 main 退回去 |
| 把密码推送到了远程 | **立即更换密码**，再考虑清理历史 | 推送过就视为泄露，删历史挡不住已经看到的人 |
| 错误的功能已经上线 | `git revert`，重新发布 | 不影响其他人的工作 |

第一种的完整过程：

```bash
echo oops > new.txt; git add .; git commit -qm '应该在功能分支上'
git branch login                              # 用新分支指住这个提交
git reset -q --hard HEAD~1                    # main 退回去
echo "main: $(git log -1 --format=%s main)"; echo "login: $(git log -1 --format=%s login)"
ls new.txt 2>/dev/null || echo "main 上已经没有这个文件"
```

```output
main: Revert "三"
login: 应该在功能分支上
main 上已经没有这个文件
```

顺序很重要：先建分支，提交就有了归属，之后怎么 reset 都不会丢。

## 深化：从历史里彻底删除文件

误提交了大文件或密钥，后来的提交里删掉是不够的，历史中仍然存在。需要重写所有相关提交，推荐用 `git filter-repo`（要单独安装）：

```bash
# 示意
git filter-repo --path secrets.env --invert-paths      # 从全部历史中删除这个文件
git push --force --all && git push --force --tags
```

影响很大：之后的所有提交编号都会变，**每个人都要重新克隆**，未合并的请求可能失效，托管平台的缓存和别人的派生仓库里仍可能有。所以真正有效的只有换密钥，清理历史是附加动作。

清理未跟踪的文件用 `git clean`，务必先演练：

```bash
touch tmp1 tmp2; mkdir -p out; touch out/x
git clean -nd                                 # -n 只显示，不删除
git clean -fdq && git status -s | wc -l
```

```output
Would remove out/
Would remove tmp1
Would remove tmp2
0
```

加 `-x` 会连被忽略的文件一起删，包括 `.env`、本地配置，很容易误伤。

## 常见坑

- **公共分支上 `reset` 再强推**：别人的提交可能被覆盖。用 `revert`。
- **以为 `reset --hard` 会删除新文件**：未跟踪的文件不受影响，要用 `clean`。
- **等到几个月后才想起找回**：reflog 有期限，重要的提交尽早用分支指住。
- **慌乱中继续操作**：越操作越难恢复。先停下，把整个目录复制一份，再动手。

## 自测题

> [!QUESTION] `git reset --soft HEAD~1` 之后，改动去哪了？
> 仍在暂存区，工作区也没变。适合重新写说明，或把几次提交合并成一次。

> [!QUESTION] 错误的提交已经推送到 main，用 reset 还是 revert？
> 用 revert。它新增一个反向提交，不改写历史，不影响已经拉取的人。

> [!QUESTION] `git reset --hard` 之后，之前没提交的修改能用 reflog 找回吗？
> 不能。reflog 只记录提交的移动。没提交的内容不在仓库里；如果曾经 `git add` 过，可以用 `git fsck --lost-found` 碰碰运气。

> [!QUESTION] 误删了没合并的分支，怎么恢复？
> 删除时的提示里有编号，直接 `git branch 名字 编号`；没记住就在 `git reflog` 里找那个分支最后一次提交。

> [!QUESTION] 撤销了一个合并，修好后再次合并同一分支，为什么代码没进来？
> 那些提交已经在历史里，Git 认为合并过了。需要先 revert 掉那次 revert，再合并新的修改。
