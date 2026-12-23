---
level: 基础
tags: [add, commit, diff, log, stash]
summary: 写出干净的提交：分块暂存、看清差异、写好说明，并熟练翻历史和临时保存现场。
---

# 日常提交：暂存、差异与历史

> [!ABSTRACT] 一句话版本
> - 一次提交只做一件事，提交前用 `git diff --staged` 从头到尾看一遍。
> - 说明写**为什么改**，代码已经说明了改了什么。
> - 中途被打断，用 `git stash` 或临时提交保存现场。

## 一、第一次使用的配置

```bash
# 示意
git config --global user.name  '你的名字'
git config --global user.email 'you@example.com'
git config --global init.defaultBranch main
git config --global pull.ff only              # 拉取时不自动产生合并提交
git config --global core.autocrlf input       # Linux / macOS；Windows 用 true
```

公司和个人项目用不同邮箱时，进仓库目录后去掉 `--global` 单独设置。提交前确认一下 `git config user.email`，提交过再改就要重写历史了。

## 二、暂存与差异

```bash
git init -q shop && cd shop
printf 'def total(x):\n    return x\n\n\n\n\n\n\ndef name():\n    return "shop"\n' > app.py
printf '*.log\n__pycache__/\n.env\n' > .gitignore
git add . && git commit -qm '初始版本'

sed -i 's/return x$/return round(x, 2)/; s/"shop"/"Shop"/' app.py
touch debug.log
git status -s                                  # debug.log 被忽略，不会出现
git diff --stat
git diff -U0 | grep '^[-+] '
```

```output
 M app.py
 app.py | 4 ++--
 1 file changed, 2 insertions(+), 2 deletions(-)
-    return x
+    return round(x, 2)
-    return "shop"
+    return "Shop"
```

| 命令 | 比较的是 |
| --- | --- |
| `git diff` | 工作区 与 暂存区（还没 add 的） |
| `git diff --staged` | 暂存区 与 上次提交（**即将提交的**） |
| `git diff HEAD` | 工作区 与 上次提交（全部改动） |
| `git diff main...feature` | feature 从分叉点以来的改动，评审看的就是这个 |

<figure class="fig">
<svg viewBox="0 0 760 200" class="dg" role="img" aria-label="图 1：git add -p 把一个文件里的多处修改拆成两次提交">
<rect class="b" x="30" y="30" width="190" height="140" rx="8"/>
<text class="tb" x="125" y="50" text-anchor="middle" dominant-baseline="middle">app.py 的修改</text>
<rect class="b2" x="46" y="68" width="158" height="36" rx="5"/>
<text class="t" x="125" y="86" text-anchor="middle" dominant-baseline="middle">修复超时</text>
<rect class="b3" x="46" y="116" width="158" height="36" rx="5"/>
<text class="t" x="125" y="134" text-anchor="middle" dominant-baseline="middle">顺手改的格式</text>
<rect class="b2" x="470" y="36" width="250" height="50" rx="8"/>
<text class="tb" x="595" y="51" text-anchor="middle" dominant-baseline="middle">提交 1：修复超时</text>
<text class="ts" x="595" y="72" text-anchor="middle" dominant-baseline="middle">能单独回滚、单独合入</text>
<rect class="b3" x="470" y="116" width="250" height="50" rx="8"/>
<text class="tb" x="595" y="131" text-anchor="middle" dominant-baseline="middle">提交 2：格式调整</text>
<text class="ts" x="595" y="152" text-anchor="middle" dominant-baseline="middle">评审时一眼带过</text>
<line class="l" x1="204" y1="86" x2="470" y2="62" marker-end="url(#arr)"/>
<line class="l" x1="204" y1="134" x2="470" y2="140" marker-end="url(#arr)"/>
<text class="tm" x="340" y="100" text-anchor="middle" dominant-baseline="middle">git add -p</text>
</svg>
<figcaption>图 1：拆开之后，每个提交都说得清楚</figcaption>
</figure>

`git add -p` 会逐块询问要不要暂存。常用回答：`y` 要，`n` 不要，`s` 再拆小，`e` 手工编辑，`q` 结束。这里用管道模拟输入：

```bash
printf 'y\nn\n' | git add -p > /dev/null
git diff --staged -U0 | grep '^[-+] '
git commit -qm 'fix: 金额保留两位小数'
git commit -qam 'style: 店名首字母大写'         # -a 自动暂存已跟踪文件的修改
git log --oneline | cut -d' ' -f2-
```

```output
-    return x
+    return round(x, 2)
style: 店名首字母大写
fix: 金额保留两位小数
初始版本
```

> [!WARNING] 慎用 `git add .`
> 会把临时文件、密钥、IDE 配置一起带进去。先写好 `.gitignore`，提交前看一眼 `git status`。`-a` 不包含新文件，容易漏提交。

## 三、写提交说明

<figure class="fig">
<svg viewBox="0 0 760 170" class="dg" role="img" aria-label="图 2：一条提交说明的结构">
<rect class="b2" x="120" y="20" width="520" height="34" rx="5"/>
<text class="t" x="380" y="37" text-anchor="middle" dominant-baseline="middle">fix(billing): 修复跨天读数重复计费</text>
<rect class="b1" x="120" y="62" width="520" height="56" rx="5"/>
<text class="t" x="380" y="80" text-anchor="middle" dominant-baseline="middle">补传的数据没有按采集时刻去重，导致同一读数入账两次。</text>
<text class="t" x="380" y="102" text-anchor="middle" dominant-baseline="middle">改为以「表号 + 采集时刻」作为唯一键。</text>
<rect class="b3" x="120" y="126" width="520" height="30" rx="5"/>
<text class="tm" x="380" y="141" text-anchor="middle" dominant-baseline="middle">Refs: METER-123</text>
<text class="tb" x="60" y="38" text-anchor="middle" dominant-baseline="middle">标题</text>
<text class="tb" x="60" y="90" text-anchor="middle" dominant-baseline="middle">为什么</text>
<text class="tb" x="60" y="142" text-anchor="middle" dominant-baseline="middle">关联</text>
</svg>
<figcaption>图 2：标题给人扫，正文给以后查</figcaption>
</figure>

标题一行说清楚做了什么，空一行，再写原因和影响。半年后你用 `git blame` 找到这一行时，最想知道的就是「当初为什么这样改」。

「修改 bug」「更新代码」「优化」这类说明没有任何信息量，等于没写。

刚提交完发现写错了，或者漏了文件，可以改最近一次提交（**没有推送过**的前提下）：

```bash
echo '# shop' > README.md && git add README.md
git commit -q --amend -m 'style: 店名首字母大写，补 README'
git show --stat --format=%s HEAD
```

```output
style: 店名首字母大写，补 README

 README.md | 1 +
 app.py    | 2 +-
 2 files changed, 2 insertions(+), 1 deletion(-)
```

## 四、看历史

```bash
git log --oneline -2 | cut -d' ' -f2-
git log --format='%ad %an %s' --date=short -1
git log --oneline -- README.md | wc -l          # 只看某个文件的历史
git show HEAD~1:app.py | sed -n '2p'             # 查看旧版本的文件内容
```

```output
style: 店名首字母大写，补 README
fix: 金额保留两位小数
2026-12-01 Demo style: 店名首字母大写，补 README
1
    return round(x, 2)
```

| 命令 | 用途 |
| --- | --- |
| `git log --graph --oneline --all` | 看分支图 |
| `git log -p -- 文件` | 某文件每次改了什么 |
| `git log --author=名字 --since='2 weeks ago'` | 按人和时间 |
| `git shortlog -sn` | 每个人的提交数 |
| `git log main..feature` | feature 比 main 多了哪些提交 |

## 例子：改到一半，要先修线上问题

```bash
echo 'def discount(): pass   # 写到一半' >> app.py
echo 'draft' > notes.txt
git stash push -u -q -m '折扣功能写到一半'        # -u 包含未跟踪的新文件
git status -s | wc -l
git switch -q -c hotfix && sed -i 's/round(x, 2)/round(x, 3)/' app.py && git commit -qam 'fix: 精度' && git switch -q main
git stash list
git stash pop -q && git status -s
```

```output
0
stash@{0}: On main: 折扣功能写到一半
 M app.py
?? notes.txt
```

| 时刻 | 工作区 | stash |
| --- | --- | --- |
| 写到一半 | 有改动 | 空 |
| `stash push` 之后 | 干净，可以切分支 | 1 条 |
| 修完回来 `pop` | 恢复原样 | 空 |

`pop` 时有冲突，记录不会被删，解决后手动 `git stash drop`。stash 不属于任何分支，也不会推送，放久了容易忘。需要隔夜的，建议直接在分支上做一次临时提交。

更省事的办法是 `git worktree`：同一个仓库再开一个目录，两边互不影响：

```bash
git stash -q -u
git worktree add -q ../shop-hotfix hotfix
git worktree list | awk '{print $NF}'
git worktree remove ../shop-hotfix
```

```output
[main]
[hotfix]
```

## 深化：.gitignore 不生效

规则只对**没有被跟踪**的文件起作用。已经提交过的，要先移出跟踪：

```bash
echo 'SECRET=1' > .env && git add -f .env && git commit -qm '误提交 .env'
echo 'SECRET=2' > .env && git status -s
git rm -q --cached .env && git commit -qm '停止跟踪 .env'
echo 'SECRET=3' > .env && git status -s && ls .env
git check-ignore -v debug.log                   # 查是哪条规则忽略了它
```

```output
 M .env
.env
.gitignore:1:*.log	debug.log
```

`--cached` 只从 Git 里删除，本地文件保留。但要注意：**历史里仍然有**，提交过的密钥必须当作已泄露，立即更换。

## 常见坑

- **一次提交几十个文件、五件事**：没法评审，也没法单独回滚。
- **提交了调试代码**：提交前 `git diff --staged` 看一遍，几乎能避免所有这类问题。
- **换行符导致整个文件都显示修改**：统一在仓库里放 `.gitattributes`，写 `* text=auto eol=lf`。
- **中文文件名显示成 `\346\265\213`**：`git config --global core.quotepath false`。

## 自测题

> [!QUESTION] `git diff` 什么都没显示，但 `git status` 说有修改，为什么？
> 修改已经 add 到暂存区了。`git diff` 只比较工作区和暂存区，要看暂存的内容用 `git diff --staged`。

> [!QUESTION] 已经推送的提交，能用 `--amend` 修改说明吗？
> 技术上可以，但会产生新的提交编号，需要强制推送，影响已经拉取的人。公共分支上不要这样做，自己独占的分支可以。

> [!QUESTION] `git stash` 默认会保存新建的文件吗？
> 不会，只保存已跟踪文件的修改。要包含新文件加 `-u`。

> [!QUESTION] 把 `config.local` 加进了 `.gitignore`，为什么修改后仍然出现在 status 里？
> 它之前已经被提交，属于被跟踪的文件，忽略规则不起作用。用 `git rm --cached config.local` 移出跟踪。

> [!QUESTION] 评审一个分支时，为什么用 `main...feature` 而不是 `main..feature`？
> 对 diff 来说，三个点是从分叉点比较到 feature，只包含 feature 自己的改动。两个点是直接比较两个分支的最新状态，会混入 main 后来的变化。
