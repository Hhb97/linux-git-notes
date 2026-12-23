---
level: 基础
tags: [权限, chmod, sudo, umask]
summary: 读懂 rwx，弄清文件和目录上权限含义的不同，会排查 Permission denied，并合理使用 sudo。
---

# 用户与权限

> [!ABSTRACT] 一句话版本
> - 三组权限依次是所有者、所属组、其他人；`r=4 w=2 x=1` 相加。
> - 目录的 `x` 表示**能进去**，`w` 表示**能增删里面的文件**，和文件自身的权限无关。
> - 遇到 `Permission denied`，从根目录开始逐级看，不要直接 `chmod 777`。

## 一、读懂权限

<figure class="fig">
<svg viewBox="0 0 760 230" class="dg" role="img" aria-label="图 1：ls -l 输出中权限部分的含义与八进制换算">
<text class="tm" x="40" y="36" dominant-baseline="middle">-rwxr-x---  1 app dev  2048 Dec  1 10:00 run.sh</text>
<rect class="b2" x="60" y="70" width="180" height="64" rx="8"/>
<text class="tm" x="150" y="92" text-anchor="middle" dominant-baseline="middle">rwx</text>
<text class="ts" x="150" y="113" text-anchor="middle" dominant-baseline="middle">4+2+1 = 7</text>
<text class="tb" x="150" y="154" text-anchor="middle" dominant-baseline="middle">所有者 app</text>
<rect class="b1" x="290" y="70" width="180" height="64" rx="8"/>
<text class="tm" x="380" y="92" text-anchor="middle" dominant-baseline="middle">r-x</text>
<text class="ts" x="380" y="113" text-anchor="middle" dominant-baseline="middle">4+0+1 = 5</text>
<text class="tb" x="380" y="154" text-anchor="middle" dominant-baseline="middle">组 dev</text>
<rect class="b4" x="520" y="70" width="180" height="64" rx="8"/>
<text class="tm" x="610" y="92" text-anchor="middle" dominant-baseline="middle">---</text>
<text class="ts" x="610" y="113" text-anchor="middle" dominant-baseline="middle">0</text>
<text class="tb" x="610" y="154" text-anchor="middle" dominant-baseline="middle">其他人</text>
<text class="ta" x="380" y="196" text-anchor="middle" dominant-baseline="middle">chmod 750 run.sh　r=4 读　w=2 写　x=1 执行</text>
</svg>
<figcaption>图 1：三位一组，每组相加得到一个数字</figcaption>
</figure>

```bash
# 需要 Linux
touch run.sh && chmod 750 run.sh
stat -c '%A %a %n' run.sh
chmod u+x,g-r,o+r run.sh; stat -c '%A %a' run.sh
chmod 644 run.sh;         stat -c '%A %a' run.sh
./run.sh || echo "退出码 $?"
```

```output
-rwxr-x--- 750 run.sh
-rwx--xr-- 714
-rw-r--r-- 644
bash: ./run.sh: Permission denied
退出码 126
```

| 权限 | 对文件 | 对目录 |
| --- | --- | --- |
| r | 读内容 | 列出文件名 |
| w | 改内容 | **新建、删除、改名**里面的文件 |
| x | 执行 | 进入，访问里面的文件 |

常用组合：`644` 普通文件，`755` 程序和目录，`600` 私钥和含密码的配置，`700` 私有目录。

## 二、能不能删，看目录

```bash
# 需要 Linux
mkdir d && echo x > d/readonly.txt && chmod 444 d/readonly.txt
rm -f d/readonly.txt && echo "只读文件照样能删"
echo y > d/b.txt && chmod 555 d
rm -f d/b.txt || echo "目录没有 w，删不掉"
echo z > d/b.txt && echo "但是文件本身可写，内容能改：$(cat d/b.txt)"
chmod 755 d
```

```output
只读文件照样能删
rm: cannot remove 'd/b.txt': Permission denied
目录没有 w，删不掉
但是文件本身可写，内容能改：z
```

删除文件，改动的是**目录**里的那条记录，所以由目录的 `w` 决定。`/tmp` 人人可写，靠的是粘滞位（权限显示为 `drwxrwxrwt`）：只有文件的主人才能删自己的文件。

## 三、排查 Permission denied

<figure class="fig">
<svg viewBox="0 0 760 200" class="dg" role="img" aria-label="图 2：访问 /data/app/a.txt 时逐级检查目录的执行权限">
<rect class="b1" x="30" y="50" width="150" height="60" rx="8"/>
<text class="tm" x="105" y="70" text-anchor="middle" dominant-baseline="middle">/</text>
<text class="ts" x="105" y="91" text-anchor="middle" dominant-baseline="middle">需要 x</text>
<line class="l" x1="180" y1="80" x2="214" y2="80" marker-end="url(#arr)"/>
<rect class="b1" x="214" y="50" width="150" height="60" rx="8"/>
<text class="tm" x="289" y="70" text-anchor="middle" dominant-baseline="middle">/data</text>
<text class="ts" x="289" y="91" text-anchor="middle" dominant-baseline="middle">需要 x</text>
<line class="l" x1="364" y1="80" x2="398" y2="80" marker-end="url(#arr)"/>
<rect class="b4" x="398" y="50" width="150" height="60" rx="8"/>
<text class="tm" x="473" y="70" text-anchor="middle" dominant-baseline="middle">/data/app</text>
<text class="ts" x="473" y="91" text-anchor="middle" dominant-baseline="middle">需要 x</text>
<line class="l" x1="548" y1="80" x2="582" y2="80" marker-end="url(#arr)"/>
<rect class="b2" x="582" y="50" width="150" height="60" rx="8"/>
<text class="tm" x="657" y="70" text-anchor="middle" dominant-baseline="middle">a.txt</text>
<text class="ts" x="657" y="91" text-anchor="middle" dominant-baseline="middle">需要 r</text>
<text class="ta" x="473" y="136" text-anchor="middle" dominant-baseline="middle">这一级没有 x，</text>
<text class="ta" x="473" y="156" text-anchor="middle" dominant-baseline="middle">文件本身 777 也打不开</text>
</svg>
<figcaption>图 2：要一路都能进，才摸得到最后的文件</figcaption>
</figure>

```bash
# 需要 Linux
mkdir -p data/app && echo ok > data/app/a.txt && chmod 777 data/app/a.txt
chmod 600 data                          # 目录去掉了 x
cat data/app/a.txt
chmod 700 data
namei -m data/app/a.txt                 # 逐级列出权限，一眼看出卡在哪
```

```output
cat: data/app/a.txt: Permission denied
f: data/app/a.txt
 drwx------ data
 drwx... app
 -rwxrwxrwx a.txt
```

按这个顺序查：

1. **是谁在访问**：`ps -o user= -p PID` 看服务进程的用户，而不是你自己。
2. **逐级权限**：`namei -l 完整路径`。
3. **以那个用户的身份试**：`sudo -u nginx cat /data/app/a.txt`。
4. 权限都对还不行：看挂载选项（`noexec`、只读）、SELinux 或 AppArmor、文件的不可变属性（`lsattr`）。

> [!CAUTION] 不要用 chmod -R 777
> 它让任何用户、任何被攻破的服务都能修改你的程序和配置。SSH 等程序还会因为权限过宽而**拒绝使用**密钥文件。正确做法是改所有者：`chown -R app:app /data/app`。

## 四、新文件的默认权限

`umask` 是要**去掉**的权限。文件从 666 开始减，目录从 777 开始减：

```bash
# 需要 Linux
umask 022; touch a; mkdir da; umask 027; touch b; mkdir db
stat -c '%a %n' a da b db
umask 022
```

```output
644 a
755 da
640 b
750 db
```

多人共用的目录，可以设置组和 setgid 位，新文件自动继承目录的组：`chgrp dev shared && chmod 2775 shared`。

## 五、用户与 sudo

```bash
# 示意
id app                                  # 用户的 uid、组
sudo useradd -r -s /usr/sbin/nologin app   # 给服务建一个不能登录的用户
sudo usermod -aG docker alice           # 加入组；漏了 -a 会把其他组都清掉
sudo -u app whoami                      # 以某个用户的身份执行
sudo visudo                             # 修改 sudo 规则，保存时检查语法
```

服务不要用 root 运行，每个服务一个专用用户，被攻破时损失有限。需要让某人重启某个服务，就只授权这一条命令：

```text
deploy ALL=(root) NOPASSWD: /usr/bin/systemctl restart myapp
```

写成 `systemctl *` 或允许 `vim`、`less`，等于给了完整的 root 权限，因为这些程序里都能再打开一个 Shell。

另外，把用户加进 `docker` 组，效果等同于给 root。

## 例子：Web 服务器报 403

静态文件放在 `/home/alice/site`，Nginx 返回 403，日志里是 `Permission denied`。

| 检查 | 结果 | 判断 |
| --- | --- | --- |
| Nginx 的工作进程用户 | `www-data` | 不是 alice，按「其他人」的权限算 |
| `index.html` | `-rw-r--r--` | 其他人可读，没问题 |
| `/home/alice/site` | `drwxr-xr-x` | 能进 |
| `/home/alice` | `drwxr-x---` | **其他人没有 x，进不去** |

模拟一下「其他人」能否一路走到文件：

```bash
# 需要 Linux
mkdir -p home/alice/site && echo hi > home/alice/site/index.html
chmod 750 home/alice; chmod 755 home home/alice/site; chmod 644 home/alice/site/index.html
check() {                                # 逐级检查「其他人」的权限
    local p=$1 cur='' part
    IFS=/ read -ra parts <<< "$p"
    for part in "${parts[@]}"; do
        cur="${cur:+$cur/}$part"
        local o=$(( 8#$(stat -c %a "$cur") % 8 ))
        if [[ -d $cur ]]; then (( o & 1 )) || { echo "卡在 $cur：目录缺 x"; return 1; }
        else (( o & 4 )) || { echo "卡在 $cur：文件缺 r"; return 1; }; fi
    done; echo "可以访问"
}
check home/alice/site/index.html
chmod o+x home/alice && check home/alice/site/index.html
```

```output
卡在 home/alice：目录缺 x
可以访问
```

给用户目录加 `o+x` 能解决，但更好的做法是把网站放到 `/var/www` 或 `/srv`，不要让服务进入个人目录。

## 深化：容器里的权限

容器里的 `root` 默认就是宿主机的 uid 0。挂载目录时看的是**数字 uid**，不是用户名：容器里 uid 1000 的进程写出的文件，在宿主机上属于 uid 1000 的用户，不管叫什么。

所以常见的「容器写不了挂载目录」，要让两边的 uid 一致：`docker run --user "$(id -u):$(id -g)"`，或在宿主机上 `chown 1000:1000 目录`。

## 常见坑

- **`usermod -G` 忘了 `-a`**：用户被移出所有其他附加组，可能连 sudo 都没了。
- **加了组但不生效**：组在登录时确定，要重新登录，或用 `newgrp`。
- **私钥权限 644**：SSH 拒绝使用，提示 `UNPROTECTED PRIVATE KEY FILE`，改成 600。
- **用 root 在应用目录里执行了一次命令**：生成的文件属于 root，之后应用写不了。用 `sudo -u app` 执行。
- **`chmod -R 755` 把所有文件都变成可执行**：用大写的 X，只给目录和本来就可执行的文件加：`chmod -R u=rwX,go=rX dir`。

## 自测题

> [!QUESTION] 权限 640 是什么意思？
> 所有者可读写（6 = 4 + 2），同组用户可读（4），其他人没有任何权限。

> [!QUESTION] 文件权限是 444，你为什么还能删掉它？
> 删除操作修改的是所在目录，只要对目录有 w 和 x 权限就能删，与文件自身权限无关。

> [!QUESTION] 目录有 r 没有 x，会怎样？
> 能看到文件名，但不能进入，也不能读取其中文件的内容或属性，`ls -l` 会显示一堆问号。

> [!QUESTION] umask 027 时，新建的文件和目录权限是多少？
> 文件 640，目录 750。从 666 和 777 中去掉组的写权限和其他人的全部权限。

> [!QUESTION] 允许普通用户 `sudo vim /etc/app.conf` 有什么风险？
> vim 里可以执行 `:!bash` 得到 root 的 Shell，等于给了全部权限。应改用 `sudoedit`，或提供一个只做这件事的脚本。
