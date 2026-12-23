---
level: 进阶
tags: [fetch, pull, push, force-with-lease]
summary: 弄清 origin/main 到底是什么，推送被拒绝时怎么办，以及为什么强制推送要用 --force-with-lease。
---

# 远程协作：拉取、推送与冲突

> [!ABSTRACT] 一句话版本
> - `origin/main` 是本地保存的「上次看到的远程状态」，不 fetch 就不会更新。
> - 推送被拒绝，先 `git pull --rebase`，再推；**不要 `--force`**。
> - 必须强推自己的分支时，用 `--force-with-lease`，它会在别人推过时拒绝。

## 一、三个 main

<figure class="fig">
<svg viewBox="0 0 760 230" class="dg" role="img" aria-label="图 1：远程仓库、远程跟踪分支与本地分支的关系">
<rect class="b2" x="40" y="30" width="190" height="60" rx="8"/>
<text class="tb" x="135" y="50" text-anchor="middle" dominant-baseline="middle">远程仓库的 main</text>
<text class="ts" x="135" y="71" text-anchor="middle" dominant-baseline="middle">GitHub 上的</text>
<rect class="b3" x="300" y="30" width="190" height="60" rx="8"/>
<text class="tb" x="395" y="50" text-anchor="middle" dominant-baseline="middle">origin/main</text>
<text class="ts" x="395" y="71" text-anchor="middle" dominant-baseline="middle">上次看到的样子</text>
<rect class="b1" x="560" y="30" width="170" height="60" rx="8"/>
<text class="tb" x="645" y="50" text-anchor="middle" dominant-baseline="middle">本地 main</text>
<text class="ts" x="645" y="71" text-anchor="middle" dominant-baseline="middle">你在用的</text>
<line class="l" x1="230" y1="60" x2="300" y2="60" marker-end="url(#arr)"/>
<text class="tm" x="265" y="46" text-anchor="middle" dominant-baseline="middle">fetch</text>
<line class="l" x1="490" y1="60" x2="560" y2="60" marker-end="url(#arr)"/>
<text class="tm" x="525" y="46" text-anchor="middle" dominant-baseline="middle">merge</text>
<line class="la" x1="645" y1="90" x2="645" y2="140"/>
<line class="la" x1="645" y1="140" x2="135" y2="140"/>
<line class="la" x1="135" y1="140" x2="135" y2="90" marker-end="url(#arr-a)"/>
<text class="tm" x="390" y="156" text-anchor="middle" dominant-baseline="middle">git push</text>
<text class="ta" x="380" y="196" text-anchor="middle" dominant-baseline="middle">pull = fetch + merge（或 rebase）；origin/main 只在 fetch、pull、push 时更新</text>
</svg>
<figcaption>图 1：三个 main 是三个不同的东西</figcaption>
</figure>

用本地目录模拟远程仓库，两个人各克隆一份：

```bash
git init -q --bare server.git
git clone -q server.git alice 2>/dev/null; git clone -q server.git bob 2>/dev/null
c() { echo "$1" >> "${2:-log.txt}"; git add -A; git commit -qm "$1"; }
cd alice; c A; git push -q -u origin main 2>/dev/null; cd ..
cd bob && git pull -q origin main && git branch -q -u origin/main
git branch -vv | tr -s ' ' | sed -E 's/[0-9a-f]{7}/编号/'
```

```output
* main 编号 [origin/main] A
```

Alice 推送了新提交，Bob 这边并不知道，直到 fetch：

```bash
(cd ../alice && c B && git push -q)
git status -sb | head -1
git fetch -q
git status -sb | head -1
git log --format=%s main..origin/main           # 远程比我多了什么
git merge -q --ff-only && git log -1 --format=%s
```

```output
## main...origin/main
## main...origin/main [behind 1]
B
B
```

所以 `git status` 说「已是最新」，只代表和**上次 fetch 时**一致。

## 二、推送被拒绝

<figure class="fig">
<svg viewBox="0 0 760 200" class="dg" role="img" aria-label="图 2：push 被拒绝的原因与 rebase 之后的历史">
<text class="tb" x="20" y="24" dominant-baseline="middle">被拒绝：远程有你没有的提交 X</text>
<line class="l" x1="103" y1="70" x2="67" y2="70" marker-end="url(#arr)"/>
<circle class="b1" cx="50" cy="70" r="17"/>
<text class="tb" x="50" y="70" text-anchor="middle" dominant-baseline="middle">A</text>
<circle class="b1" cx="120" cy="70" r="17"/>
<text class="tb" x="120" y="70" text-anchor="middle" dominant-baseline="middle">B</text>
<circle class="b2" cx="200" cy="50" r="17"/>
<text class="tb" x="200" y="50" text-anchor="middle" dominant-baseline="middle">X</text>
<circle class="b3" cx="200" cy="110" r="17"/>
<text class="tb" x="200" y="110" text-anchor="middle" dominant-baseline="middle">你</text>
<line class="l" x1="183.5" y1="54.1" x2="136.5" y2="65.9" marker-end="url(#arr)"/>
<line class="l" x1="184.8" y1="102.4" x2="135.2" y2="77.6" marker-end="url(#arr)"/>
<text class="t" x="280" y="50" text-anchor="middle" dominant-baseline="middle">远程 main</text>
<text class="t" x="280" y="110" text-anchor="middle" dominant-baseline="middle">本地 main</text>
<text class="tb" x="420" y="24" dominant-baseline="middle">git pull --rebase 之后</text>
<line class="l" x1="493" y1="80" x2="457" y2="80" marker-end="url(#arr)"/>
<circle class="b1" cx="440" cy="80" r="17"/>
<text class="tb" x="440" y="80" text-anchor="middle" dominant-baseline="middle">A</text>
<circle class="b1" cx="510" cy="80" r="17"/>
<text class="tb" x="510" y="80" text-anchor="middle" dominant-baseline="middle">B</text>
<circle class="b2" cx="580" cy="80" r="17"/>
<text class="tb" x="580" y="80" text-anchor="middle" dominant-baseline="middle">X</text>
<line class="l" x1="563" y1="80" x2="527" y2="80" marker-end="url(#arr)"/>
<circle class="b3" cx="650" cy="80" r="17"/>
<text class="tb" x="650" y="80" text-anchor="middle" dominant-baseline="middle">你'</text>
<line class="l" x1="633" y1="80" x2="597" y2="80" marker-end="url(#arr)"/>
<text class="ta" x="560" y="130" text-anchor="middle" dominant-baseline="middle">接在后面，可以正常推送</text>
<text class="ta" x="380" y="176" text-anchor="middle" dominant-baseline="middle">千万不要用 --force 解决：X 会被你覆盖掉</text>
</svg>
<figcaption>图 2：先接上别人的，再推自己的</figcaption>
</figure>

```bash
(cd ../alice && c X && git push -q)
c 'Bob 的改动' bob.txt
git push 2>&1 | grep -oE '\[rejected\]|fetch first'
git pull -q --rebase && git push -q 2>/dev/null
git log --format=%s
```

```output
[rejected]
fetch first
Bob 的改动
X
B
A
```

`git pull` 默认是合并，会产生一堆 `Merge branch 'main' of …` 的提交，没有任何信息量。建议设置其中一个：

| 设置 | 效果 |
| --- | --- |
| `pull.rebase true` | 拉取时自动变基，历史是直的 |
| `pull.ff only` | 不能快进就停下来，由你决定怎么办 |

拉取前工作区有没提交的修改时，变基会拒绝执行，可以加 `--autostash` 自动暂存再恢复。

## 三、强制推送

变基、`--amend` 之后，本地历史和远程不一致，普通推送会被拒绝。这时确实需要强推，但要用安全的版本：

```bash
git switch -q -c feature; c 'F1' f.txt; git push -q -u origin feature 2>/dev/null
(cd ../alice && git fetch -q && git switch -q feature && c 'Alice 加的' f2.txt && git push -q)   # 别人也推了
git commit -q --amend -m 'F1（改了说明）'
git push --force-with-lease 2>&1 | grep -oE 'rejected|stale info'
git fetch -q; git log --format=%s feature..origin/feature
```

```output
rejected
stale info
Alice 加的
F1
```

| | `--force` | `--force-with-lease` |
| --- | --- | --- |
| 行为 | 无条件覆盖 | 远程还是我上次看到的样子，才覆盖 |
| 上面的场景 | Alice 的提交**消失** | 拒绝，提醒你先看看 |

它的依据是 `origin/feature`。所以如果先 fetch 了却没看，再执行 `--force-with-lease`，保护就失效了，因为「上次看到的」已经是最新的。IDE 会在后台自动 fetch，也有同样的问题。更严格的写法是加上 `--force-if-includes`。

主分支要在托管平台上设置**分支保护**：禁止强推、禁止直接推送、必须通过评审和 CI。

## 四、常用的远程操作

```bash
cd ..; git clone -q server.git carol && cd carol
git remote -v | head -1 | sed 's#\t.*/#\t…/#'
git branch -r
git push -q origin --delete feature 2>/dev/null   # 删除远程分支
cd ../bob && git fetch -q --prune && git branch -r | grep -v HEAD
```

```output
origin	…/server.git (fetch)
  origin/HEAD -> origin/main
  origin/feature
  origin/main
  origin/main
```

远程分支被删除后，本地的 `origin/xxx` 不会自动消失，加 `--prune` 才清理。可以设置 `fetch.prune true` 一劳永逸。

标签要单独推送：

```bash
git switch -q main
git tag -a v1.0.0 -m '第一个正式版本'             # 附注标签：带作者、时间和说明
git push -q origin v1.0.0 && git ls-remote --tags origin | grep -c 'v1.0.0'
git describe --tags
```

```output
2
v1.0.0
```

（附注标签会列出两行：标签对象自己，和它指向的提交。）

## 例子：参与一个没有写权限的项目

派生（fork）之后有两个远程：`origin` 是自己的，`upstream` 是原项目的。

```bash
cd .. && git clone -q --bare server.git myfork.git
git clone -q myfork.git work && cd work
git remote add upstream "$(cd ../server.git && pwd)"
(cd ../alice && git switch -q main && git pull -q && c '上游的新提交' && git push -q)
git fetch -q upstream
git merge -q --ff-only upstream/main && git push -q origin main 2>/dev/null
git switch -q -c fix-typo && c '修正拼写' fix.txt && git push -q -u origin fix-typo 2>/dev/null
git log --format=%s upstream/main..fix-typo
```

```output
修正拼写
```

| 步骤 | 目的 |
| --- | --- |
| 添加 `upstream` | 能拉到原项目的更新 |
| 同步自己的 main | main 只用来跟踪上游，**不在上面开发** |
| 每件事一个分支 | 合并请求互不影响 |
| 推送到 `origin` | 再到网页上向上游发起合并请求 |

最后一条命令显示的，就是合并请求里会包含的提交。发起之前先看一眼，避免带上无关的内容。

## 深化：认证与多账号

- HTTPS 方式用个人访问令牌或凭据管理器，不能用登录密码；SSH 方式用[密钥](#/sys/ssh)。
- 同一台电脑有公司和个人两个账号时，用 SSH config 区分：

```text
Host github-work
    HostName github.com
    User git
    IdentityFile ~/.ssh/id_work
    IdentitiesOnly yes
```

克隆时把地址里的 `github.com` 换成 `github-work`。

> [!WARNING] 令牌不要写进远程地址
> `https://token@github.com/…` 会明文保存在 `.git/config` 里，也会出现在命令历史和 CI 日志中。

大仓库只需要最新代码时，用浅克隆：`git clone --depth 1`。只想要部分历史和文件，用 `--filter=blob:none`，文件内容用到时才下载，比浅克隆更适合日常开发。

## 常见坑

- **看到 rejected 就 `--force`**：会覆盖同事的提交。先 fetch，看清楚多了什么。
- **`git pull` 之后出现意外的合并提交**：设置 `pull.ff only`。
- **强推覆盖了别人的提交**：让对方从他本地重新推送；或在他的 `reflog` 里找。
- **推送时提示没有上游分支**：第一次用 `git push -u origin 分支名`，或设置 `push.autoSetupRemote true`。
- **在 CI 里用浅克隆后算版本号失败**：`git describe` 找不到标签，要拉取完整历史。

## 自测题

> [!QUESTION] `git fetch` 和 `git pull` 的区别？
> fetch 只更新 `origin/*`，不碰你的分支和文件；pull 在 fetch 之后，还会把更新合并或变基到当前分支。

> [!QUESTION] 推送提示 `rejected (fetch first)`，应该怎么做？
> 远程有本地没有的提交。先 `git pull --rebase`，解决可能的冲突，再推送。

> [!QUESTION] `--force-with-lease` 在什么情况下保护不了？
> 刚刚 fetch 过，本地记录的远程状态已经包含别人的新提交，但你没有看也没有合并，这时强推仍会覆盖。

> [!QUESTION] 本地还显示着已经在远程删除的分支，怎么清理？
> `git fetch --prune` 清理 `origin/xxx`；本地分支要自己 `git branch -d` 删除。

> [!QUESTION] 为什么派生项目里不要直接在 main 上开发？
> main 需要和上游保持一致才能方便地快进同步。在上面提交后就会分叉，每次同步都要合并，合并请求里也会混入无关提交。
