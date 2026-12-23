---
level: 基础
tags: [Git 原理, 对象, 引用, 暂存区]
summary: 提交是快照、分支是指针、暂存区是下次提交的草稿：弄懂这三点，大部分命令都能推出来。
---

# Git 模型：对象、引用与三个区

> [!ABSTRACT] 一句话版本
> - 每个提交是整个项目的一份**快照**，加上作者、说明和父提交。
> - 分支只是一个文件，里面写着某个提交的编号，新建和删除几乎没有成本。
> - 文件有三个位置：工作区、暂存区、仓库；大多数命令都是在它们之间搬东西。

## 一、三个区

<figure class="fig">
<svg viewBox="0 0 760 230" class="dg" role="img" aria-label="图 1：工作区、暂存区与仓库之间的命令">
<rect class="b" x="40" y="80" width="170" height="64" rx="8"/>
<text class="tb" x="125" y="102" text-anchor="middle" dominant-baseline="middle">工作区</text>
<text class="ts" x="125" y="123" text-anchor="middle" dominant-baseline="middle">你看到的文件</text>
<rect class="b3" x="290" y="80" width="170" height="64" rx="8"/>
<text class="tb" x="375" y="102" text-anchor="middle" dominant-baseline="middle">暂存区</text>
<text class="ts" x="375" y="123" text-anchor="middle" dominant-baseline="middle">下次提交的内容</text>
<rect class="b2" x="540" y="80" width="170" height="64" rx="8"/>
<text class="tb" x="625" y="102" text-anchor="middle" dominant-baseline="middle">仓库</text>
<text class="ts" x="625" y="123" text-anchor="middle" dominant-baseline="middle">提交历史</text>
<line class="l" x1="210" y1="96" x2="290" y2="96" marker-end="url(#arr)"/>
<text class="tm" x="250" y="82" text-anchor="middle" dominant-baseline="middle">git add</text>
<line class="l" x1="460" y1="96" x2="540" y2="96" marker-end="url(#arr)"/>
<text class="tm" x="500" y="82" text-anchor="middle" dominant-baseline="middle">git commit</text>
<line class="ld" x1="540" y1="130" x2="460" y2="130" marker-end="url(#arr)"/>
<text class="tm" x="500" y="164" text-anchor="middle" dominant-baseline="middle">restore --staged</text>
<line class="ld" x1="290" y1="130" x2="210" y2="130" marker-end="url(#arr)"/>
<text class="tm" x="250" y="164" text-anchor="middle" dominant-baseline="middle">git restore</text>
<text class="ts" x="250" y="36" text-anchor="middle" dominant-baseline="middle">git diff 比较这两个</text>
<line class="l" x1="130" y1="48" x2="370" y2="48"/>
<text class="ts" x="500" y="20" text-anchor="middle" dominant-baseline="middle">git diff --staged 比较这两个</text>
<line class="l" x1="380" y1="32" x2="620" y2="32"/>
<text class="ts" x="380" y="206" text-anchor="middle" dominant-baseline="middle">实线：往仓库里放　虚线：往外拿</text>
</svg>
<figcaption>图 1：记住三个框和四条箭头，命令就不用死背</figcaption>
</figure>

```bash
git init -q demo && cd demo
echo 'v1' > a.txt; echo 'b' > b.txt
git add . && git commit -qm '第一次提交'
echo 'v2' > a.txt && git add a.txt        # 放进暂存区
echo 'v3' > a.txt                         # 又改了，没有 add
git status -s
echo "仓库 $(git show HEAD:a.txt) | 暂存区 $(git show :a.txt) | 工作区 $(cat a.txt)"
```

```output
MM a.txt
仓库 v1 | 暂存区 v2 | 工作区 v3
```

同一个文件，三个区可以是三个不同的版本。`git status -s` 的两列：左边是「暂存区相对仓库」，右边是「工作区相对暂存区」。

这时提交，进入仓库的是 **v2**，不是 v3：

```bash
git commit -qm '改成 v2' && git show HEAD:a.txt && git status -s
```

```output
v2
 M a.txt
```

暂存区的价值就在这里：改了一堆东西，可以只挑一部分组成一次干净的提交。

## 二、对象

<figure class="fig">
<svg viewBox="0 0 760 250" class="dg" role="img" aria-label="图 2：提交、树与文件对象的引用关系，分支只是指向提交的名字">
<rect class="b5" x="30" y="30" width="90" height="30" rx="5"/>
<text class="tm" x="75" y="45" text-anchor="middle" dominant-baseline="middle">HEAD</text>
<rect class="b2" x="30" y="96" width="90" height="30" rx="5"/>
<text class="tm" x="75" y="111" text-anchor="middle" dominant-baseline="middle">main</text>
<line class="l" x1="75" y1="60" x2="75" y2="96" marker-end="url(#arr)"/>
<rect class="b1" x="200" y="84" width="130" height="54" rx="8"/>
<text class="tb" x="265" y="101" text-anchor="middle" dominant-baseline="middle">提交 C2</text>
<text class="ts" x="265" y="122" text-anchor="middle" dominant-baseline="middle">作者、说明</text>
<rect class="b1" x="200" y="178" width="130" height="54" rx="8"/>
<text class="tb" x="265" y="195" text-anchor="middle" dominant-baseline="middle">提交 C1</text>
<text class="ts" x="265" y="216" text-anchor="middle" dominant-baseline="middle">第一次</text>
<line class="l" x1="120" y1="111" x2="200" y2="111" marker-end="url(#arr)"/>
<line class="l" x1="265" y1="138" x2="265" y2="178" marker-end="url(#arr)"/>
<text class="ts" x="300" y="158" text-anchor="middle" dominant-baseline="middle">父提交</text>
<rect class="b3" x="400" y="84" width="110" height="54" rx="8"/>
<text class="tb" x="455" y="101" text-anchor="middle" dominant-baseline="middle">树</text>
<text class="ts" x="455" y="122" text-anchor="middle" dominant-baseline="middle">目录</text>
<rect class="b3" x="400" y="178" width="110" height="54" rx="8"/>
<text class="tb" x="455" y="195" text-anchor="middle" dominant-baseline="middle">树</text>
<text class="ts" x="455" y="216" text-anchor="middle" dominant-baseline="middle">目录</text>
<line class="l" x1="330" y1="111" x2="400" y2="111" marker-end="url(#arr)"/>
<line class="l" x1="330" y1="205" x2="400" y2="205" marker-end="url(#arr)"/>
<rect class="b" x="590" y="60" width="140" height="34" rx="5"/>
<text class="t" x="660" y="77" text-anchor="middle" dominant-baseline="middle">a.txt 第 2 版</text>
<rect class="b" x="590" y="130" width="140" height="34" rx="5"/>
<text class="t" x="660" y="147" text-anchor="middle" dominant-baseline="middle">b.txt</text>
<rect class="b" x="590" y="196" width="140" height="34" rx="5"/>
<text class="t" x="660" y="213" text-anchor="middle" dominant-baseline="middle">a.txt 第 1 版</text>
<line class="l" x1="510" y1="104" x2="590" y2="77" marker-end="url(#arr)"/>
<line class="l" x1="510" y1="118" x2="590" y2="143" marker-end="url(#arr)"/>
<line class="l" x1="510" y1="196" x2="590" y2="152" marker-end="url(#arr)"/>
<line class="l" x1="510" y1="212" x2="590" y2="213" marker-end="url(#arr)"/>
<text class="ta" x="660" y="30" text-anchor="middle" dominant-baseline="middle">没变的文件只存一份</text>
</svg>
<figcaption>图 2：分支指向提交，提交指向树，树指向文件内容</figcaption>
</figure>

Git 的仓库是一个「内容 → 编号」的数据库，编号是内容的哈希值。

```bash
echo -n 'hello' | git hash-object --stdin
echo -n 'hello' | git hash-object --stdin     # 内容相同，编号一定相同
git cat-file -t HEAD; git cat-file -p HEAD
echo '--- 树'
git cat-file -p 'HEAD^{tree}'
```

```output
b6fc4c620b67d95f953a5c1c1230aaab5db5a1b0
b6fc4c620b67d95f953a5c1c1230aaab5db5a1b0
commit
tree df4f2d43e0205a6d918a8429e1a82a8c99829759
parent 56748cb0ff696886d22e4178ece7bd4afe2ed0f0
author Demo <demo@example.com> 1796119200 +0000
committer Demo <demo@example.com> 1796119200 +0000

改成 v2
--- 树
100644 blob 8c1384d825dbbe41309b7dc18ee7991a9085c46e	a.txt
100644 blob 61780798228d17af2d34fce4cfbdf35556832472	b.txt
```

| 对象 | 存什么 |
| --- | --- |
| blob | 文件的**内容**，不含文件名 |
| tree | 目录：文件名、权限，以及指向的 blob 或子目录 |
| commit | 指向一棵树、父提交、作者、时间、说明 |

由此能推出几件事：

- **提交不可修改**。改任何一点，哈希都会变，得到的是一个新提交。所谓「修改历史」，其实是新建一串提交，再把分支指过去。
- 两次提交之间没变的文件，指向同一个 blob，不重复占空间。
- 提交里包含父提交的编号，所以改动较早的提交，后面**所有**提交的编号都会变。

## 三、分支和 HEAD 都是指针

```bash
cat .git/HEAD
cat .git/refs/heads/main | cut -c1-7
git branch feature                        # 新建分支 = 新建一个 41 字节的文件
wc -c < .git/refs/heads/feature
git switch -q feature && cat .git/HEAD
```

```output
ref: refs/heads/main
08fb390
41
ref: refs/heads/feature
```

- **分支**：指向某个提交的名字。在分支上提交，指针自动往前移。
- **HEAD**：你现在在哪，通常指向一个分支。
- **标签**：指向提交，但不会移动。

指定一个提交有很多种写法：

| 写法 | 含义 |
| --- | --- |
| `HEAD~1`、`HEAD~3` | 往前第 1、第 3 个父提交 |
| `HEAD^2` | 合并提交的第二个父提交 |
| `main@{1}` | main 上一次指向的位置，见[撤销与找回](#/git/undo) |
| `a..b` | 在 b 里但不在 a 里的提交 |
| `a1b2c3d` | 编号的前几位，不重复就行 |

## 例子：一次提交前后发生了什么

```bash
git switch -q main && git restore a.txt
git log --oneline --all --decorate
echo new > c.txt && git add c.txt && git commit -qm '新增 c'
git log --oneline --all --decorate
```

```output
08fb390 (HEAD -> main, feature) 改成 v2
56748cb 第一次提交
08fb390 (feature) 改成 v2
9e4f5df (HEAD -> main) 新增 c
56748cb 第一次提交
```

| 动作 | 新建了什么 | 移动了什么 |
| --- | --- | --- |
| `git add c.txt` | 一个 blob | 更新暂存区 |
| `git commit` | 一棵树、一个提交 | `main` 指向新提交 |
| | | `feature` **没动**，还在原来的地方 |

HEAD 指向 main，main 指向新提交，所以 HEAD 也跟着「前进」了。feature 没有被移动，两个分支从此分开。

## 深化：分离头指针

直接切换到某个提交（而不是分支）时，HEAD 里写的是提交编号，叫分离头指针：

```bash
git switch -q --detach HEAD~1
cat .git/HEAD | cut -c1-7
echo tmp > d.txt && git add d.txt && git commit -qm '在分离状态下提交'
lost=$(git rev-parse --short HEAD)
git switch -q main 2>/dev/null
git branch --contains "$lost" | wc -l        # 没有任何分支包含它
git branch rescue "$lost" && git log --oneline -1 rescue
```

```output
08fb390
0
c8d34c9 在分离状态下提交
```

分离状态下的提交没有分支指着它，切走之后就「看不见」了。它还在仓库里，记得编号就能用 `git branch 名字 编号` 救回来；放着不管，几周后会被垃圾回收清掉。

所以想基于旧版本改东西，直接建分支：`git switch -c fix-old v1.2.0`。

## 常见坑

- **以为 `git add` 的是文件**：add 的是那一刻的**内容**，之后再改要重新 add。
- **以为提交存的是差异**：逻辑上是完整快照，差异是显示时现算的。
- **空目录提交不了**：Git 只记录文件。放一个 `.gitkeep` 占位。
- **大小写改名**：Windows 和 macOS 默认不区分大小写，`Readme.md` 改 `README.md` 要用 `git mv`。
- **把大文件提交进去再删掉**：历史里仍然有，仓库不会变小。大文件用 Git LFS，或者不要放进仓库。

## 自测题

> [!QUESTION] 新建一个分支要复制多少文件？
> 一个都不用。分支只是一个指向提交的引用，创建时只写入一个提交编号。

> [!QUESTION] `git add` 之后又改了文件，直接 commit，提交的是哪个版本？
> add 时的版本。后来的修改还在工作区，需要重新 add 才会进入提交。

> [!QUESTION] 为什么修改较早的一个提交，后面的编号全变了？
> 每个提交的内容里包含父提交的编号。父提交变了，子提交的内容就变了，哈希也跟着变，一直传到最新的提交。

> [!QUESTION] 状态显示 `AM file.txt`，是什么意思？
> 左列 A：文件是新增的，已放进暂存区；右列 M：放进去之后，工作区又修改过。

> [!QUESTION] 在分离头指针状态下做的提交，切换分支后还能找回来吗？
> 能。用 `git reflog` 找到编号，再 `git branch 名字 编号`。不要拖太久，没有引用的提交最终会被清理。
