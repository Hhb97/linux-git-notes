---
level: 进阶
tags: [分支策略, 提交规范, 钩子, 代码评审]
summary: 团队怎么用 Git：选哪种分支策略、提交说明怎么统一、哪些检查放钩子哪些放 CI，以及合并方式怎么选。
---

# 团队流程：分支策略、提交规范与钩子

> [!ABSTRACT] 一句话版本
> - 能持续发布的团队用**主干开发**：短分支、小合并请求、main 随时可发布。
> - 本地钩子是为了早点发现问题，真正的把关必须在 CI 和分支保护里。
> - 规则越少越容易坚持：分支保护、CI 必过、一人评审，先做到这三条。

## 一、分支策略

<figure class="fig">
<svg viewBox="0 0 760 240" class="dg" role="img" aria-label="图 1：主干开发流程：短分支、合并请求、自动检查、合入与发布">
<rect class="b1" x="12" y="50" width="136" height="62" rx="8"/>
<text class="tb" x="80" y="71" text-anchor="middle" dominant-baseline="middle">建短分支</text>
<text class="ts" x="80" y="92" text-anchor="middle" dominant-baseline="middle">1～2 天内完成</text>
<line class="l" x1="148" y1="81" x2="161" y2="81" marker-end="url(#arr)"/>
<rect class="b1" x="161" y="50" width="136" height="62" rx="8"/>
<text class="tb" x="229" y="71" text-anchor="middle" dominant-baseline="middle">推送、开请求</text>
<text class="ts" x="229" y="92" text-anchor="middle" dominant-baseline="middle">小于 400 行</text>
<line class="l" x1="297" y1="81" x2="310" y2="81" marker-end="url(#arr)"/>
<rect class="b3" x="310" y="50" width="136" height="62" rx="8"/>
<text class="tb" x="378" y="71" text-anchor="middle" dominant-baseline="middle">CI + 评审</text>
<text class="ts" x="378" y="92" text-anchor="middle" dominant-baseline="middle">都通过才能合</text>
<line class="l" x1="446" y1="81" x2="459" y2="81" marker-end="url(#arr)"/>
<rect class="b2" x="459" y="50" width="136" height="62" rx="8"/>
<text class="tb" x="527" y="71" text-anchor="middle" dominant-baseline="middle">合入 main</text>
<text class="ts" x="527" y="92" text-anchor="middle" dominant-baseline="middle">随时可发布</text>
<line class="l" x1="595" y1="81" x2="608" y2="81" marker-end="url(#arr)"/>
<rect class="b5" x="608" y="50" width="136" height="62" rx="8"/>
<text class="tb" x="676" y="71" text-anchor="middle" dominant-baseline="middle">打标签发布</text>
<text class="ts" x="676" y="92" text-anchor="middle" dominant-baseline="middle">v1.4.0</text>
<line class="ld" x1="378" y1="112" x2="378" y2="150"/>
<line class="ld" x1="378" y1="150" x2="229" y2="150"/>
<line class="ld" x1="229" y1="150" x2="229" y2="112" marker-end="url(#arr)"/>
<text class="ts" x="303" y="166" text-anchor="middle" dominant-baseline="middle">没通过，继续改</text>
<text class="ta" x="380" y="206" text-anchor="middle" dominant-baseline="middle">main 受保护：不能直接推送，不能强推</text>
</svg>
<figcaption>图 1：分支越短，合并越轻松</figcaption>
</figure>

| 策略 | 做法 | 适合 |
| --- | --- | --- |
| 主干开发 / GitHub Flow | 只有 main 长期存在，功能分支几天内合入 | Web 服务，随时发布 |
| 主干 + 发布分支 | 发布前拉 `release/1.4`，只合修复 | 需要测试周期，或同时维护几个版本 |
| Git Flow | main、develop、feature、release、hotfix | 按版本交付的软件；对多数 Web 团队过重 |

功能没做完也能合入主干，靠**功能开关**：代码先进去，默认关闭。这比一个活了两个月的分支安全得多，后者最后的合并往往是一场灾难。

发布分支上修复问题的顺序：先在 main 修，再 `cherry-pick -x` 到发布分支。反过来做，很容易忘了合回 main，下个版本同样的问题又出现。

```bash
git init -q app && cd app
c() { echo "$1" >> "${2:-log.txt}"; git add -A; git commit -qm "$1"; }
c 'feat: 一期功能'; git switch -q -c release/1.4; git switch -q main
c 'feat: 二期功能' two.txt
c 'fix: 修复超时' fix.txt; fix=$(git rev-parse HEAD)
git switch -q release/1.4 && git cherry-pick -x "$fix" > /dev/null
git log --format=%s
git log -1 --format=%b | sed -E 's/[0-9a-f]{40}/编号/'
git switch -q main
```

```output
fix: 修复超时
feat: 一期功能
(cherry picked from commit 编号)
```

发布分支只多了修复，没有带上「二期功能」。`-x` 自动记录来源，方便以后追查。

## 二、提交说明规范

常用的约定是 Conventional Commits：`类型(范围): 说明`。

| 类型 | 含义 | 版本号 |
| --- | --- | --- |
| `feat` | 新功能 | 次版本 +1 |
| `fix` | 修复 | 修订号 +1 |
| `feat!` 或正文写 `BREAKING CHANGE` | 不兼容 | 主版本 +1 |
| `docs`、`test`、`refactor`、`chore`、`ci` | 其他 | 不变 |

<figure class="fig">
<svg viewBox="0 0 760 190" class="dg" role="img" aria-label="图 2：语义化版本号三段的含义">
<rect class="b4" x="150" y="30" width="110" height="60" rx="8"/>
<text class="th" x="205" y="60" text-anchor="middle" dominant-baseline="middle">2</text>
<text class="tb" x="205" y="112" text-anchor="middle" dominant-baseline="middle">主版本</text>
<text class="ts" x="205" y="136" text-anchor="middle" dominant-baseline="middle">不兼容的改动</text>
<rect class="b3" x="320" y="30" width="110" height="60" rx="8"/>
<text class="th" x="375" y="60" text-anchor="middle" dominant-baseline="middle">4</text>
<text class="tb" x="375" y="112" text-anchor="middle" dominant-baseline="middle">次版本</text>
<text class="ts" x="375" y="136" text-anchor="middle" dominant-baseline="middle">新增功能，兼容</text>
<rect class="b2" x="490" y="30" width="110" height="60" rx="8"/>
<text class="th" x="545" y="60" text-anchor="middle" dominant-baseline="middle">1</text>
<text class="tb" x="545" y="112" text-anchor="middle" dominant-baseline="middle">修订号</text>
<text class="ts" x="545" y="136" text-anchor="middle" dominant-baseline="middle">修复问题，兼容</text>
<text class="th" x="290" y="70" text-anchor="middle" dominant-baseline="middle">.</text>
<text class="th" x="460" y="70" text-anchor="middle" dominant-baseline="middle">.</text>
<text class="ta" x="380" y="170" text-anchor="middle" dominant-baseline="middle">使用方看版本号就知道能不能放心升级</text>
</svg>
<figcaption>图 2：2.4.1 三段各有含义</figcaption>
</figure>

统一格式的好处是能自动生成变更日志：

```bash
git tag v1.0.0 HEAD~2
echo "## 自 v1.0.0 以来"
git log v1.0.0..HEAD --format=%s | sed -nE 's/^feat[^:]*: /新增：/p; s/^fix[^:]*: /修复：/p' | sort
```

```output
## 自 v1.0.0 以来
修复：修复超时
新增：二期功能
```

## 三、钩子

钩子是放在 `.git/hooks/` 里的脚本，在特定时刻自动执行，返回非零就中止操作。

```bash
mkdir -p .githooks
cat > .githooks/commit-msg <<'EOF'
#!/usr/bin/env bash
if ! head -1 "$1" | grep -qE '^(feat|fix|docs|refactor|test|chore|ci)(\([a-z-]+\))?!?: .{4,}'; then
    echo "提交说明格式应为：类型(范围): 至少四个字的说明" >&2; exit 1
fi
EOF
cat > .githooks/pre-commit <<'EOF'
#!/usr/bin/env bash
if git diff --cached -U0 | grep -E '^\+.*(password|secret|api_key) *= *["'\''][^"'\'']{6,}' >&2; then
    echo "疑似提交了密钥" >&2; exit 1
fi
EOF
chmod +x .githooks/*
git config core.hooksPath .githooks              # 钩子随仓库走，每人执行一次这条即可

echo x > a.txt; git add a.txt
git commit -m '改了点东西'; echo "退出码 $?"
echo 'password = "hunter2024"' > conf.py; git add conf.py
git commit -m 'feat: 增加配置文件'; echo "退出码 $?"
git rm -q --cached conf.py; rm conf.py
git add .githooks && git commit -qm 'feat: 增加示例文件' && git log -1 --format=%s
```

```output
提交说明格式应为：类型(范围): 至少四个字的说明
退出码 1
+password = "hunter2024"
疑似提交了密钥
退出码 1
feat: 增加示例文件
```

| 钩子 | 时机 | 适合放 |
| --- | --- | --- |
| `pre-commit` | 提交前 | 格式化、密钥扫描，**几秒内完成** |
| `commit-msg` | 写完说明后 | 检查格式 |
| `pre-push` | 推送前 | 跑得快的单元测试 |

> [!IMPORTANT] 钩子可以被跳过
> `git commit --no-verify` 就绕过去了，而且每个人要自己启用。所以钩子只是方便自己，**同样的检查必须在 CI 里再做一遍**，由分支保护强制执行。

实际项目可以用 `pre-commit` 框架或 `husky` 管理钩子。密钥扫描用 `gitleaks` 这类专门的工具，比自己写的正则可靠。

## 四、合并方式

| 方式 | main 上的历史 | 适合 |
| --- | --- | --- |
| 合并提交（merge commit） | 保留全部提交和分叉 | 提交本身就很规整 |
| **压缩合并（squash）** | 每个请求变成一个提交 | 多数团队，回滚方便 |
| 变基合并（rebase） | 一条直线，保留每个提交 | 提交规整，且喜欢直线历史 |

选一种，在仓库设置里关掉另外两种。压缩合并之后，原分支不能再继续使用：它的提交和 main 上的那个没有关联，继续开发再合并会出现奇怪的冲突。应从最新的 main 重新建分支。

## 例子：一个合并请求的完整过程

需求：给导出功能加上时间范围。

| 步骤 | 做什么 | 要点 |
| --- | --- | --- |
| 1 | `git switch -c feat/export-range origin/main` | 从**最新的**远程主干开始 |
| 2 | 两三个小提交 | 每个都能通过测试 |
| 3 | 推送前自己看一遍 `git diff origin/main...` | 删掉调试代码、无关改动 |
| 4 | 推送，发起请求 | 描述写：为什么、怎么验证、有什么风险 |
| 5 | CI 运行，同事评审 | 评审意见用 `--fixup` 提交，方便对方看增量 |
| 6 | 整理提交，合入，删除分支 | |

评审效率和大小直接相关。衡量一下改动规模：

```bash
git switch -q -c feat/export-range
for i in $(seq 1 30); do echo "line $i"; done > export.py; git add .; git commit -qm 'feat: 导出支持时间范围'
read -r files add del < <(git diff --numstat main... | awk '{a += $1; d += $2} END {print NR, a, d}')
echo "$files 个文件，+$add -$del"
(( add + del > 400 )) && echo "建议拆分" || echo "大小合适"
```

```output
1 个文件，+30 -0
大小合适
```

超过 400 行，评审基本就流于形式了。拆分的办法：先提交纯重构（行为不变），再提交功能；数据库变更单独一个请求。

## 深化：仓库里应该有的文件

| 文件 | 作用 |
| --- | --- |
| `README.md` | 是什么、怎么跑起来、怎么测试 |
| `.gitignore` | 忽略构建产物、依赖目录、本地配置 |
| `.gitattributes` | 统一换行符，标记二进制文件 |
| `.env.example` | 列出需要的配置项，不含真实值 |
| `CODEOWNERS` | 某个目录的改动自动请对应的人评审 |
| `.github/pull_request_template.md` | 合并请求的描述模板 |

仓库里**不应该有**的：密钥、构建产物、`node_modules`、几百兆的数据文件、个人 IDE 配置。

CI 与发布流水线的设计，见 [Java 笔记的 CI/CD](https://hhb97.github.io/java-notes/#/infra/cicd)。

## 常见坑

- **分支名没有规则**：`test`、`new`、`fix2`，两周后没人知道是什么。用 `类型/简短描述`，或带上任务号。
- **合并后不删分支**：几百个分支没法看。在平台上开启自动删除。
- **CI 要跑 40 分钟**：大家会想办法绕过。把慢的测试拆出去，合入前的检查控制在 10 分钟内。
- **评审只挑格式**：格式交给工具自动处理，人看逻辑、边界和可维护性。
- **标签打错了直接移动**：已经发布的标签不要改，别人可能已经拉取。发一个新的修订版本。

## 自测题

> [!QUESTION] 为什么不能只依赖本地钩子来保证代码质量？
> 钩子要每个人自己启用，也能用 `--no-verify` 跳过。强制的检查必须放在 CI，并通过分支保护要求通过后才能合入。

> [!QUESTION] 发布分支上发现问题，应该先在哪里修？
> 先在 main 修复并合入，再 cherry-pick 到发布分支。这样不会漏掉主干，避免下个版本再次出现。

> [!QUESTION] 从 1.4.2 开始，加了一个兼容的新功能，下一个版本号是多少？
> 1.5.0。次版本加一，修订号归零。

> [!QUESTION] 压缩合并后，继续在原来的功能分支上开发会有什么问题？
> 原分支的提交与 main 上压缩后的提交没有关联，再次合并时 Git 会重复比较已合入的内容，产生冲突。应从最新 main 新建分支。

> [!QUESTION] 功能要做一个月，怎么避免长期分支？
> 拆成多个能独立合入的小步，未完成的部分用功能开关关闭，持续合入主干。
