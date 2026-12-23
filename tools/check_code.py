#!/usr/bin/env python3
"""代码校验：在仓库根目录运行 `python tools/check_code.py [页面路径 ...]`，例如 `text/grep`；不带参数检查全部。

正文就是会话记录。每个页面的 ```bash 代码块在一个全新的目录和 HOME 里，从上到下在**同一个 Shell** 中执行，
变量、函数、当前目录都会保留；紧跟其后的 ```output 与它的输出（含标准错误）逐行比对，`...` 可匹配任意内容。

第一行可以写标记：
  # 示意         不执行（需要真实服务器、有破坏性、或只讲写法）
  # 需要 Linux   只在 Linux 上执行，其他系统跳过；CI 用 Ubuntu 全部执行
  # 文件：路径   把代码块写成文件（可执行），供后面使用
没有 output 的代码块，最后一条命令必须成功。
"""
import concurrent.futures as cf
import os
import pathlib
import platform
import re
import shutil
import subprocess
import sys
import tempfile

for s in (sys.stdout, sys.stderr):
    s.reconfigure(encoding='utf-8', errors='replace')

LINUX = platform.system() == 'Linux'
BLOCK = re.compile(r'^```(bash|output)[^\n]*\n([\s\S]*?)^```', re.M)
ENV = {
    'LC_ALL': 'C.UTF-8', 'LANG': 'C.UTF-8', 'TZ': 'UTC', 'TERM': 'dumb', 'PAGER': 'cat', 'GIT_PAGER': 'cat',
    # 固定作者和时间，提交哈希才能在任何机器上一致
    'GIT_CONFIG_NOSYSTEM': '1', 'GIT_EDITOR': 'true',
    'GIT_AUTHOR_NAME': 'Demo', 'GIT_AUTHOR_EMAIL': 'demo@example.com', 'GIT_AUTHOR_DATE': '2026-12-01T10:00:00Z',
    'GIT_COMMITTER_NAME': 'Demo', 'GIT_COMMITTER_EMAIL': 'demo@example.com', 'GIT_COMMITTER_DATE': '2026-12-01T10:00:00Z',
}


def matches(expect, actual):
    """expect 里的 ... 匹配任意内容（可跨行）；忽略行尾空白"""
    strip = lambda t: '\n'.join(l.rstrip() for l in t.strip('\n').split('\n'))
    pattern = '.*?'.join(re.escape(p) for p in strip(expect).split('...'))
    return re.fullmatch(pattern, strip(actual), re.S) is not None


def run_page(item):
    key, md = item
    text = md.read_text(encoding='utf-8')
    problems, steps = [], []            # steps: [行号, 代码, 期望输出或 None]
    skip = False
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp = pathlib.Path(tmp).resolve()
        work, home, box = tmp / 'work', tmp / 'home', tmp / 'box'
        for d in (work, home, box):
            d.mkdir()
        (home / '.gitconfig').write_text('[init]\n\tdefaultBranch = main\n[advice]\n\tdetachedHead = false\n', encoding='utf-8')
        for m in BLOCK.finditer(text):
            lang, body = m.groups()
            line = text.count('\n', 0, m.start()) + 1
            if lang == 'output':
                if not skip and steps:
                    steps[-1][2] = body
                continue
            first = body.split('\n', 1)[0].strip()
            skip = first.startswith('# 示意') or (first.startswith('# 需要 Linux') and not LINUX)
            if skip:
                continue
            f = re.match(r'# 文件：(\S+)', first)
            if f:                        # 去掉标记行，写成可执行文件
                code = body.split('\n', 1)[1]
                body = (f"mkdir -p \"$(dirname '{f.group(1)}')\"\ncat > '{f.group(1)}' <<'__EOF__'\n{code}__EOF__\n"
                        f"chmod +x '{f.group(1)}'\n")
            steps.append([line, body, None])
        master = []
        for i, (_, body, _) in enumerate(steps):
            (box / f'{i}.sh').write_text(body, encoding='utf-8', newline='\n')
            b = (box / str(i)).as_posix()
            master.append(f"source '{b}.sh' > '{b}.out' 2>&1 < /dev/null; echo $? > '{b}.rc'")
        (box / 'main.sh').write_text('\n'.join(master) + '\n', encoding='utf-8', newline='\n')
        env = dict(os.environ, **ENV, HOME=str(home))
        for k in ('GIT_DIR', 'BASH_ENV', 'GITHUB_ACTIONS', 'CI'):
            env.pop(k, None)
        try:
            subprocess.run([shutil.which('bash'), '--noprofile', '--norc', (box / 'main.sh').as_posix()], cwd=work, env=env,
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90)
        except subprocess.TimeoutExpired:
            problems.append(f'{key}: 运行超过 90 秒')
        for i, (line, _, expect) in enumerate(steps):
            rc, out = box / f'{i}.rc', box / f'{i}.out'
            if not rc.exists():
                problems.append(f'{key}: 第 {line} 行的代码块没有执行完')
                break
            actual = out.read_text(encoding='utf-8', errors='replace').replace('\r\n', '\n')
            actual = re.sub(r'^\S*/\d+\.sh: line \d+: ', 'bash: ', actual, flags=re.M)
            if expect is None:
                if rc.read_text().strip() != '0':
                    problems.append(f'{key}: 第 {line} 行的代码块失败（退出码 {rc.read_text().strip()}）\n{actual[-500:]}')
            elif not matches(expect, actual):
                problems.append(f'{key}: 第 {line} 行的输出不同\n--- 正文\n{expect}--- 实际\n{actual[:1500]}')
    return problems


def main():
    docs = pathlib.Path('docs').resolve()
    only = set(sys.argv[1:])
    items = [(p.relative_to(docs).as_posix()[:-3], p) for p in sorted(docs.rglob('*.md'))]
    items = [i for i in items if not only or i[0] in only]
    with cf.ThreadPoolExecutor(4) as ex:
        problems = [p for ps in ex.map(run_page, items) for p in ps]
    print('pages', len(items), '| Linux 专用代码块', '已执行' if LINUX else '已跳过')
    print('\n'.join(problems) if problems else 'NO PROBLEMS')
    if os.environ.get('GITHUB_ACTIONS'):     # 让差异直接显示在 Actions 的摘要里
        for p in problems:
            head, _, rest = p.partition('\n')
            print(f'::error title={head[:120].replace(",", "，").replace("::", "")}::' + rest.replace('%', '%25').replace('\r', '%0D').replace('\n', '%0A'))
    sys.exit(1 if problems else 0)


if __name__ == '__main__':
    main()
