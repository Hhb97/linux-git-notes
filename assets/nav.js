// Linux、Shell 与 Git 目录：命令行入门 → 文本处理 → 脚本 → 系统管理 → Git → 速查与面试
window.NAV = [
  {
    id: 'start', title: '① 命令行入门', desc: '命令怎么被解释、文件怎么找、怎样敲得更快',
    children: [
      { title: '先用顺手', children: [
        { title: '学习路线：把命令行用顺手', path: 'start/roadmap' },
        { title: '命令行怎么工作：展开、引用与退出码', path: 'start/shell-basics' },
        { title: '文件与目录：从路径到 find', path: 'start/files' },
        { title: '终端效率：快捷键、别名与 tmux', path: 'start/efficiency' }
      ]}
    ]
  },
  {
    id: 'text', title: '② 文本处理', desc: '管道、grep、sed、awk：把日志变成答案',
    children: [
      { title: '一行命令解决问题', children: [
        { title: '管道与重定向', path: 'text/pipe' },
        { title: 'grep 与正则表达式', path: 'text/grep' },
        { title: 'sed 与 awk', path: 'text/sed-awk' },
        { title: '日志统计实战：排序、去重与 jq', path: 'text/log-stats' }
      ]}
    ]
  },
  {
    id: 'script', title: '③ Shell 脚本', desc: '从能跑到可靠：判断、循环、错误处理与加锁',
    children: [
      { title: '写成脚本', children: [
        { title: '脚本基础：变量、条件与循环', path: 'script/basics' },
        { title: '写可靠的脚本：出错、清理与加锁', path: 'script/robust' },
        { title: '实战脚本：备份、部署与批量执行', path: 'script/practice' }
      ]}
    ]
  },
  {
    id: 'sys', title: '④ 系统管理', desc: '权限、进程、服务、磁盘、网络与 SSH',
    children: [
      { title: '管好一台机器', children: [
        { title: '用户与权限', path: 'sys/permission' },
        { title: '进程、信号与后台任务', path: 'sys/process' },
        { title: 'systemd：服务、日志与定时任务', path: 'sys/systemd' },
        { title: '磁盘与空间排查', path: 'sys/storage' }
      ]},
      { title: '连得上、查得清', children: [
        { title: '网络命令：连通、端口与抓包', path: 'sys/network' },
        { title: 'SSH：密钥、配置与端口转发', path: 'sys/ssh' },
        { title: '排障流程：60 秒看清一台机器', path: 'sys/troubleshoot' }
      ]}
    ]
  },
  {
    id: 'git', title: '⑤ Git', desc: '先懂模型，再用命令：提交、分支、撤销与协作',
    children: [
      { title: '懂原理', children: [
        { title: 'Git 模型：对象、引用与三个区', path: 'git/model' },
        { title: '日常提交：暂存、差异与历史', path: 'git/daily' },
        { title: '分支、合并与变基', path: 'git/branch' },
        { title: '撤销与找回', path: 'git/undo' }
      ]},
      { title: '多人协作', children: [
        { title: '远程协作：拉取、推送与冲突', path: 'git/remote' },
        { title: '定位问题：blame、bisect 与历史搜索', path: 'git/debug' },
        { title: '团队流程：分支策略、提交规范与钩子', path: 'git/workflow' }
      ]}
    ]
  },
  {
    id: 'review', title: '⑥ 速查与面试', desc: '常用命令速查、易混概念与场景题',
    children: [
      { title: '复习', children: [
        { title: '命令速查与易混概念', path: 'review/cheatsheet' },
        { title: '面试高频题与场景题', path: 'review/interview' }
      ]}
    ]
  }
];
