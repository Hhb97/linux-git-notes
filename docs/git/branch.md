---
level: 进阶
tags: [merge, rebase, 冲突, 交互式变基]
summary: 弄清快进、合并提交与变基的区别，学会解决冲突，并用交互式变基把零碎提交整理干净。
---

# 分支、合并与变基

> [!ABSTRACT] 一句话版本
> - `merge` 保留分叉的历史，`rebase` 把提交重做一遍，接成一条直线。
> - 黄金规则：**别人可能已经拉取的提交，不要变基**。
> - 冲突不可怕：看懂三段标记，改成想要的结果，跑一遍测试再提交。

## 一、快进合并

```bash
git init -q demo && cd demo
c() { echo "$1" >> "${2:-log.txt}"; git add -A; git commit -qm "$1"; }     # 演示用：快速造一个提交
c A; c B
git switch -q -c feature; c D feature.txt
git switch -q main
git merge feature | tail -1
git log --oneline --format=%s | tr '\n' ' '
```

```output
 create mode 100644 feature.txt
D B A 
```

main 在 feature 分出去之后没有新提交，合并只需要把指针往前移，这叫快进（fast-forward），不产生新提交。

## 二、分叉之后：合并或变基

<figure class="fig">
<svg viewBox="0 0 760 250" class="dg" role="img" aria-label="图 1：合并与变基得到的不同历史">
<text class="tb" x="20" y="24" dominant-baseline="middle">原来</text>
<line class="l" x1="123" y1="70" x2="87" y2="70" marker-end="url(#arr)"/>
<line class="l" x1="193" y1="70" x2="157" y2="70" marker-end="url(#arr)"/>
<circle class="b1" cx="70" cy="70" r="17"/>
<text class="tb" x="70" y="70" text-anchor="middle" dominant-baseline="middle">A</text>
<circle class="b1" cx="140" cy="70" r="17"/>
<text class="tb" x="140" y="70" text-anchor="middle" dominant-baseline="middle">B</text>
<circle class="b1" cx="210" cy="70" r="17"/>
<text class="tb" x="210" y="70" text-anchor="middle" dominant-baseline="middle">C</text>
<circle class="b3" cx="210" cy="130" r="17"/>
<text class="tb" x="210" y="130" text-anchor="middle" dominant-baseline="middle">D</text>
<line class="l" x1="197.1" y1="118.9" x2="152.9" y2="81.1" marker-end="url(#arr)"/>
<rect class="b2" x="245" y="57" width="70" height="26" rx="5"/>
<text class="tm" x="280" y="70" text-anchor="middle" dominant-baseline="middle">main</text>
<rect class="b3" x="242" y="117" width="76" height="26" rx="5"/>
<text class="tm" x="280" y="130" text-anchor="middle" dominant-baseline="middle">feature</text>
<text class="tb" x="400" y="24" dominant-baseline="middle">merge：多一个合并提交 M</text>
<line class="l" x1="473" y1="70" x2="447" y2="70" marker-end="url(#arr)"/>
<line class="l" x1="533" y1="70" x2="507" y2="70" marker-end="url(#arr)"/>
<circle class="b1" cx="430" cy="70" r="17"/>
<text class="tb" x="430" y="70" text-anchor="middle" dominant-baseline="middle">A</text>
<circle class="b1" cx="490" cy="70" r="17"/>
<text class="tb" x="490" y="70" text-anchor="middle" dominant-baseline="middle">B</text>
<circle class="b1" cx="550" cy="70" r="17"/>
<text class="tb" x="550" y="70" text-anchor="middle" dominant-baseline="middle">C</text>
<circle class="b3" cx="550" cy="130" r="17"/>
<text class="tb" x="550" y="130" text-anchor="middle" dominant-baseline="middle">D</text>
<line class="l" x1="538" y1="118" x2="502" y2="82" marker-end="url(#arr)"/>
<circle class="b5" cx="630" cy="70" r="17"/>
<text class="tb" x="630" y="70" text-anchor="middle" dominant-baseline="middle">M</text>
<line class="l" x1="613" y1="70" x2="567" y2="70" marker-end="url(#arr)"/>
<line class="l" x1="616.4" y1="80.2" x2="563.6" y2="119.8" marker-end="url(#arr)"/>
<text class="tb" x="400" y="186" dominant-baseline="middle">rebase：把 D 重做一遍，接在 C 后面</text>
<line class="l" x1="473" y1="220" x2="447" y2="220" marker-end="url(#arr)"/>
<line class="l" x1="533" y1="220" x2="507" y2="220" marker-end="url(#arr)"/>
<circle class="b1" cx="430" cy="220" r="17"/>
<text class="tb" x="430" y="220" text-anchor="middle" dominant-baseline="middle">A</text>
<circle class="b1" cx="490" cy="220" r="17"/>
<text class="tb" x="490" y="220" text-anchor="middle" dominant-baseline="middle">B</text>
<circle class="b1" cx="550" cy="220" r="17"/>
<text class="tb" x="550" y="220" text-anchor="middle" dominant-baseline="middle">C</text>
<circle class="b3" cx="630" cy="220" r="17"/>
<text class="tb" x="630" y="220" text-anchor="middle" dominant-baseline="middle">D'</text>
<line class="l" x1="613" y1="220" x2="567" y2="220" marker-end="url(#arr)"/>
<text class="ta" x="700" y="220" text-anchor="middle" dominant-baseline="middle">新编号</text>
<text class="t" x="150" y="190" text-anchor="middle" dominant-baseline="middle">merge 保留真实过程</text>
<text class="t" x="150" y="214" text-anchor="middle" dominant-baseline="middle">rebase 得到一条直线</text>
</svg>
<figcaption>图 1：同样的内容，两种不同的历史</figcaption>
</figure>

```bash
git reset -q --hard HEAD~1                       # 退回到 B，重新造一个分叉
c C
git branch feature2 feature                      # 复制一份，等会儿演示变基
git merge -q -m 'M: 合并 feature' feature
git log --graph --oneline --format=%s
```

```output
*   M: 合并 feature
|\  
| * D
* | C
|/  
* B
* A
```

```bash
git switch -q feature2
echo "变基前 $(git log -1 --format='%h %s')"
git rebase -q main~1
echo "变基后 $(git log -1 --format='%h %s')"
git log --graph --format=%s
```

```output
变基前 baf9be1 D
变基后 b311a64 D
* D
* C
* B
* A
```

提交 D 的内容没变，编号变了：它是一个**新的提交**，只是说明相同。

| | merge | rebase |
| --- | --- | --- |
| 历史 | 如实保留分叉和合并 | 一条直线，容易阅读 |
| 是否改写提交 | 否 | **是** |
| 冲突 | 一次性解决 | 每个提交可能各解决一次 |
| 适合 | 把功能分支合入主分支 | 合入前，把自己的分支更新到最新 |

常见的团队约定是：在自己的分支上 `git rebase main` 保持更新，合入时用合并提交或压缩合并。

> [!CAUTION] 不要变基公共分支
> 对 main 变基并强制推送后，同事本地仍是旧提交，他们一合并，旧的又回来了，历史里同一个改动出现两遍。

## 三、解决冲突

两边改了同一处，Git 不知道该要哪个：

```bash
git switch -q main && echo 'timeout = 10' > conf && git add conf && git commit -qm '加配置'
git switch -q -c slow && echo 'timeout = 60' > conf && git commit -qam '超时改成 60'
git switch -q main      && echo 'timeout = 30' > conf && git commit -qam '超时改成 30'
git merge slow; echo "退出码 $?"
cat conf
```

```output
Auto-merging conf
CONFLICT (content): Merge conflict in conf
Automatic merge failed; fix conflicts and then commit the result.
退出码 1
<<<<<<< HEAD
timeout = 30
=======
timeout = 60
>>>>>>> slow
```

<figure class="fig">
<svg viewBox="0 0 760 190" class="dg" role="img" aria-label="图 2：冲突标记各部分的含义">
<rect class="b" x="120" y="16" width="260" height="28"/>
<text class="tm" x="250" y="30" text-anchor="middle" dominant-baseline="middle">&lt;&lt;&lt;&lt;&lt;&lt;&lt; HEAD</text>
<text class="t" x="410" y="30" dominant-baseline="middle">开始</text>
<rect class="b1" x="120" y="48" width="260" height="28"/>
<text class="tm" x="250" y="62" text-anchor="middle" dominant-baseline="middle">timeout = 30</text>
<text class="t" x="410" y="62" dominant-baseline="middle">当前分支的内容</text>
<rect class="b" x="120" y="80" width="260" height="28"/>
<text class="tm" x="250" y="94" text-anchor="middle" dominant-baseline="middle">=======</text>
<text class="t" x="410" y="94" dominant-baseline="middle">分隔</text>
<rect class="b3" x="120" y="112" width="260" height="28"/>
<text class="tm" x="250" y="126" text-anchor="middle" dominant-baseline="middle">timeout = 60</text>
<text class="t" x="410" y="126" dominant-baseline="middle">要合进来的内容</text>
<rect class="b" x="120" y="144" width="260" height="28"/>
<text class="tm" x="250" y="158" text-anchor="middle" dominant-baseline="middle">&gt;&gt;&gt;&gt;&gt;&gt;&gt; feature</text>
<text class="t" x="410" y="158" dominant-baseline="middle">结束</text>
<text class="ta" x="640" y="80" text-anchor="middle" dominant-baseline="middle">改成你要的结果</text>
<text class="ta" x="640" y="104" text-anchor="middle" dominant-baseline="middle">并删掉三行标记</text>
</svg>
<figcaption>图 2：标记之间是两个版本，你来决定留下什么</figcaption>
</figure>

处理步骤：

```bash
git status -s                                    # UU 表示两边都改了
echo 'timeout = 60' > conf                       # 编辑成最终想要的内容
grep -c '<<<<<<<\|>>>>>>>' conf                  # 确认标记都删干净了
git add conf && git commit -qm '合并 slow：超时取 60'
git log --format=%s -1
```

```output
UU conf
0
合并 slow：超时取 60
```

有用的几个命令：

| 命令 | 作用 |
| --- | --- |
| `git merge --abort` | 放弃合并，回到之前的状态 |
| `git checkout --ours 文件` / `--theirs` | 整个文件取某一边 |
| `git diff` | 冲突期间，显示两边各自的差异 |
| `git config --global merge.conflictStyle zdiff3` | 冲突标记里多显示**原来的内容**，更容易判断 |

> [!WARNING] 变基时 ours 和 theirs 是反的
> 变基是把你的提交往对方分支上重放，所以 `ours` 是**对方分支**，`theirs` 才是你自己的提交。

没有冲突标记，也不代表合并正确：一边改了函数名，另一边新增了对旧名字的调用，文本上不冲突，编译却失败。所以合并后必须跑测试。

## 四、交互式变基：整理提交

开发时的提交往往很零碎，推送前整理一下：

```bash
git switch -q -c tidy
c '新增导出功能' export.txt; c 'wip' export.txt; c '修个错别字' export.txt; c '补测试' test.txt
git log --format=%s main..tidy
```

```output
补测试
修个错别字
wip
新增导出功能
```

`git rebase -i main` 会打开一个列表，**最早的在最上面**，把每行开头改成需要的动作：

| 动作 | 效果 |
| --- | --- |
| `pick` | 保留 |
| `reword` | 保留，修改说明 |
| `squash` | 合到上一个提交，合并说明 |
| `fixup` | 合到上一个提交，丢掉这条说明 |
| `drop` | 删除 |
| `edit` | 停下来，可以修改这个提交 |
| 调整行的顺序 | 调整提交顺序 |

这里用 `sed` 代替手工编辑，把第 2、3 行改成 `fixup`：

```bash
GIT_SEQUENCE_EDITOR="sed -i '2,3s/^pick/fixup/'" git rebase -q -i main
git log --format=%s main..tidy
cat export.txt | tr '\n' ' '
```

```output
补测试
新增导出功能
新增导出功能 wip 修个错别字 
```

四个提交变成两个，内容一点没丢。

## 例子：评审后补改

评审指出第一个提交有问题。不要在末尾加一个「按评审修改」，而是让修复归到它该在的提交里：

```bash
target=$(git log --format=%h --grep='新增导出功能' -1)
echo '处理空文件' >> export.txt
git commit -qa --fixup="$target"
git log --format=%s main..tidy
GIT_SEQUENCE_EDITOR=true git rebase -q -i --autosquash main
echo '--- 整理之后'
git log --format=%s main..tidy
```

```output
fixup! 新增导出功能
补测试
新增导出功能
--- 整理之后
补测试
新增导出功能
```

| 步骤 | 作用 |
| --- | --- |
| `commit --fixup=编号` | 生成一个以 `fixup!` 开头的提交，标记它属于谁 |
| `rebase -i --autosquash` | 自动把它移到目标后面，并设为 `fixup` |

整理后编号变了，已经推送过的分支要用 `git push --force-with-lease`，见[远程协作](#/git/remote)。

## 深化：挑选与重放

只要另一个分支上的某一个提交，用 `cherry-pick`：

```bash
git switch -q main
git cherry-pick "$(git log --format=%h --grep='补测试' -1 tidy)" > /dev/null
git log --format=%s -1
git cherry -v main tidy | cut -d' ' -f1,3         # - 表示 main 已有等价的改动
```

```output
补测试
+ 新增导出功能
- 补测试
```

典型用途是把修复从主分支挪到发布分支。它会产生编号不同、内容相同的提交，所以不要拿它代替正常的合并，大量使用会让历史很难追踪。

变基到一半越弄越乱时，`git rebase --abort` 能完全恢复原状。已经完成了才后悔，用 `git reset --hard ORIG_HEAD` 或 [reflog](#/git/undo) 找回。

## 常见坑

- **功能分支活了一个月**：冲突会越积越多。小步合入，或每天同步一次主分支。
- **变基时同一处冲突反复出现**：先把自己的提交压缩成一个再变基；或打开 `rerere`，让 Git 记住解决方法。
- **解决冲突时误删了对方的代码**：提交前 `git diff HEAD` 看一遍，确认只有预期的变化。
- **冲突标记被提交进去**：在 CI 里加一条检查，`git diff --check` 能发现。

## 自测题

> [!QUESTION] 什么情况下合并不会产生合并提交？
> 当前分支在分叉之后没有新提交，只需移动指针（快进）。想强制留下合并记录用 `--no-ff`。

> [!QUESTION] 为什么变基之后提交编号变了？
> 提交包含父提交的编号。变基换了父提交，内容不同，哈希就不同，得到的是新提交。

> [!QUESTION] 自己的功能分支已经推送，但只有自己在用，能变基吗？
> 可以，变基后用 `git push --force-with-lease` 更新。有别人在同一分支上工作时，就不要变基。

> [!QUESTION] 冲突解决完，应该先提交还是先测试？
> 先测试。没有标记只说明文本处理完了，逻辑可能仍不兼容，例如函数改名后仍有旧的调用。

> [!QUESTION] `squash` 和 `fixup` 有什么区别？
> 都把提交合到上一个里。`squash` 会让你编辑合并后的说明，`fixup` 直接丢弃这一条的说明。
