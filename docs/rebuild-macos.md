# macOS 恢复约定

目标：重装后通过 chezmoi 恢复工作环境，重新连接外盘中的长期数据。
SSH 使用手动恢复的本地目录；其他数据按各工具的恢复约定处理。

## 数据放在哪里

| 内容 | 位置 | 恢复方式 |
| --- | --- | --- |
| Shell、Git、编辑器等无密钥配置 | chezmoi 仓库 | `chezmoi apply` |
| 软件清单 | `Brewfile-core` / `Brewfile` | `brew bundle install` |
| Intel Monterey 软件清单 | `.chezmoiscripts/run_onchange_after_macports-tools.sh.tmpl` | `chezmoi apply` |
| 运行时与全局开发工具清单 | mise 配置 | `mise install` |
| Git 项目 | 现有 `/Volumes/Vault/dev/pj` | 保留完整目录，并推送应保留的分支到对应 GitHub 仓库 |
| 项目 `.env`、数据库、上传内容和私人输入 | 项目外盘目录或独立加密存储 | 单独备份；不因项目上 GitHub 而加入 Git |
| AI 会话、附件及应用持久数据 | 建议 `/Volumes/Vault/mac-state/<tool>` | 使用工具支持的数据目录，或经验证的目录链接 |
| 私钥、恢复码、令牌 | 密码管理器或加密存储 | 重装后取回或重新登录 |
| 缓存、依赖、可下载模型、编译产物 | 可留系统盘；大文件也可放外盘 | 重新生成或下载 |

不把整个 Home、`~/Library` 或 `~/.config` 链接到外盘。
先拆分配置、凭据、运行状态；混合目录必要时整体放外盘，只把无敏感内容的配置模板加入 chezmoi。
应用沙盒目录及钥匙串不强行重定向。

`Brewfile` 是完整软件清单，`Brewfile-core` 是基础工作环境。完整清单中的 App Store
应用可能需要先登录。GUI 应用继续按用户自己的方式检查和管理。
`~/.homebrew/brew.env` 将 `brew bundle dump` 限定为 tap、brew、cask 和 mas；
不导出 VS Code 扩展、Go、uv、Cargo、npm、Krew、Flatpak 或 WinGet 包。
`~/.config/homebrew/brew.env` 链接到同一份配置，兼容 `XDG_CONFIG_HOME=~/.config`。
mise 当前使用 `latest`，所以能重建工具种类，但不是固定版本复现；项目应自行固定所需版本。

## MacPorts Zsh

2016 款 MacBook 使用 Intel 版 macOS 12 Monterey。每次运行 chezmoi 时，
`.chezmoitemplates/is-macports-zsh` 根据架构和 `sw_vers -productVersion` 判断，匹配 12.x 的所有补丁版本。
此模式通过 MacPorts 恢复 Zsh、插件和命令行工具，无需挂载 Vault。
同一次恢复也会设置 Finder 的默认列表视图和状态栏。
内建键盘会恢复 Caps Lock → 右 Control，iTerm2 会恢复 Control + 反斜杠的全局快捷键。
Sublime Text 4 会读到仓库中的用户偏好，包括主题、字号和编辑设置。
chezmoi 管理 `~/Library/Application Support/Sublime Text/Packages/User/Preferences.sublime-settings`，应用本体通过官网安装。
应用放入 `/Applications` 或 `~/Applications` 后，在新开的 Zsh 窗口里可以用 `subl .` 打开当前目录。[Sublime Text 命令行文档](https://www.sublimetext.com/docs/command_line.html#mac)
如果将来升级 macOS，先检查 `chezmoi managed`，确认是否已切换到完整恢复模式。

先按 [MacPorts 官方说明](https://www.macports.org/install.php) 准备 Command Line Tools
和 Monterey 安装包，使用默认路径 `/opt/local`。首次从 GitHub 恢复时，以普通用户运行

```sh
sudo /opt/local/bin/port -N install chezmoi && /opt/local/bin/chezmoi init --apply https://github.com/czqme/dotfiles.git
```

- 已有从 GitHub 初始化的源目录时，运行 `/opt/local/bin/chezmoi update` 拉取并应用。
- 从本地副本恢复时，先把仓库放在 `~/.local/share/chezmoi`，再运行
  `/opt/local/bin/chezmoi init --apply`。
- 如需应用前查看差异，可先运行 `chezmoi init`，用 `chezmoi managed` 和 `chezmoi diff` 检查，
  然后执行 `chezmoi apply`。

恢复完成后，用 `exec /opt/local/bin/zsh -l` 进入新 Shell。

首次应用或安装脚本内容变化时，chezmoi 的 `run_onchange_before` 脚本通过 MacPorts
安装 Zsh、zsh-autosuggestions、zsh-completions 和 zsh-syntax-highlighting，
核心插件检查失败时保留原配置，修复后重跑 `chezmoi apply`。
chezmoi 会下载 Oh My Zsh，启用原来的 `robbyrussell` 主题和 `git` 插件。
Monterey 会保留 `~/.oh-my-zsh` 中未由发行包管理的本地文件，自动建议、高亮和额外补全由 MacPorts 提供。

应用 `~/.zshrc` 后，`run_onchange_after` 脚本逐个安装以下工具。

- Git 与编辑开发工具为 `git`、`gh`、`neovim`、`ripgrep`、`jq`。
- 终端日常工具为 `chezmoi`（初始化前安装）、`fzf`、`tmux`、`tree`、`htop`、`wget`。
- 其余开发工具为 `mise`、`zellij`、`zoxide`、`fd`。
- Monterey 上的 uv 需要 `realpath`，由 MacPorts 一并安装。

脚本跳过已启用的软件。单个安装失败后继续安装其余软件，最后汇总失败项。
MacPorts 用 `port -N install` 跳过常规安装确认。sudo 仍可能要求管理员密码，已有配置有冲突时由 chezmoi 提示。
处理安装报错后重跑 `chezmoi apply` 即可重试。

脚本遇到 `~/.zshrc` 符号链接或特殊文件时会停止。首次接管或更新内容不同的普通文件时，
原件先复制到终端显示的 `~/.zshrc-backup.XXXXXXXX/.zshrc`，再由 chezmoi 写入模板。
共用 Zsh 设置维护在 `dot_zshrc.tmpl`。模板按系统和版本选择路径与插件。
日常修改模板后执行 `chezmoi apply`。
使用 Git 远端时，`chezmoi update` 可拉取并应用已推送的配置。

在刚切换的窗口用 `ps -p $$ -o command=` 确认当前进程，输入 `port ` 后按 Tab 检查补全，
再输入历史命令的开头检查建议和高亮。装好 fzf 后可用 Ctrl-R 搜索历史。

`exec` 只切换当前窗口。需要永久使用时，确认 `/opt/local/bin/zsh` 可用后再手动执行

```sh
grep -Fxq /opt/local/bin/zsh /etc/shells || printf '%s\n' /opt/local/bin/zsh | sudo tee -a /etc/shells
chsh -s /opt/local/bin/zsh
```

如需卸载 MacPorts，先用 `chsh -s /bin/zsh` 切回系统 Zsh，并恢复原来的 `~/.zshrc`。

### Monterey 的 mise 配置

chezmoi 将 `.chezmoitemplates/mise-monterey.toml` 渲染为旧机的 `~/.config/mise/config.toml`。
同一次 `chezmoi apply` 会先安装 MacPorts 工具，再运行 `mise install --yes` 下载运行时和 npm 工具。
首次应用、清单变化或安装失败后的重试都会执行这一步。Zsh 启动时会激活 mise。

```sh
/opt/local/bin/mise ls --global --current
```

| 已配置 | 版本及依据 |
| --- | --- |
| Node.js | 22.x。Intel 发布包部署目标为 macOS 11，使用 22.x 最新补丁满足 npm 工具的版本要求。[Node 22 构建说明](https://raw.githubusercontent.com/nodejs/node/v22.x/BUILDING.md) |
| Go | 1.26.x。Go 1.27 起需要 macOS 13。[Go 系统要求](https://go.dev/wiki/MinimumRequirements) |
| Python 与 Rust | Python 3.13 采用预编译 CPython，Rust 使用 stable 通道。[CPython 构建目标](https://raw.githubusercontent.com/astral-sh/python-build-standalone/main/cpython-unix/targets.yml)、[Rust 平台支持](https://doc.rust-lang.org/rustc/platform-support/apple-darwin.html) |
| uv | 0.14.x。上游说明 Monterey 安装 `realpath` 后可运行。[uv 平台支持](https://docs.astral.sh/uv/reference/policies/platforms/#macos-versions) |
| npm 工具 | pnpm 10、tsx 4、npm-check-updates 23、skills 1、UI/UX Pro Max CLI 2、Vite 8。核对过包的 Node 版本要求，以及所查版本的 esbuild、Rolldown 和 Lightning CSS Intel 二进制部署目标。 |
| Codex CLI | 通过官方 npm 包安装，使用 `latest`。[Codex 安装说明](https://github.com/openai/codex#quickstart) |
| Claude Code | 固定为 2.1.258，该版修复了 Monterey 上的启动回归。允许官方 npm 包运行安装脚本以链接 Intel 二进制，并关闭后台自更新。[Claude Code 更新日志](https://code.claude.com/docs/en/changelog)、[Claude Code 安装说明](https://code.claude.com/docs/en/setup) |

Bun 和当前版 Claude Code 的官方系统要求为 macOS 13+。Oh My Pi 的运行时使用 Bun，Cloudflare 的 `cf` 依赖需要 macOS 13.5+ 的 workerd。
Ruby 的 Intel 版按项目需求安装，mise 可能需要通过 ruby-build 编译。
[Bun](https://bun.sh/docs/installation)、[Claude Code](https://code.claude.com/docs/en/setup)、[workerd](https://github.com/cloudflare/workerd)、[Ruby](https://mise.jdx.dev/lang/ruby.html)

## 新系统恢复顺序

1. 挂载 Vault，确认卷名及需要的数据目录正确，不要在未挂载时创建 `/Volumes/Vault`。
2. 使用保留的完整 dotfiles 仓库副本，或从 GitHub 克隆已推送版本。
   本地未提交修改不会出现在新克隆中。
3. 在仓库内运行 `bash scripts/restore-macos.sh`；需要全部应用时加 `--apps`。
4. 完成 GitHub、AI 工具、密码管理器等登录，以及必要的 macOS 自动化、辅助功能、
   屏幕录制等授权。仅向需要的工具授予权限。
5. 在首次启动相关工具前，逐项恢复外盘数据连接。安装工具可能已生成默认目录，
   此时先改名保留，不能直接覆盖或合并数据库。
6. 验证旧会话可打开、项目可构建、凭据可用。之后再清理旧副本。
7. 运行 `bash scripts/check-rebuild.sh`，处理报告并记录尚需手动恢复的项目。

恢复脚本会触发现有 chezmoi 安装脚本，包括 Homebrew、iTerm2 和 Oh My Zsh 外部资源。
它不会迁移数据，但会恢复已登记的链接；SSH 不在其管理范围内。未在全新 macOS 上完成恢复演练前，不声称一键恢复已验证。

## SSH

- `~/.ssh` 使用本地普通目录，由用户从可信备份手动复制恢复。
- chezmoi 忽略 `.ssh` 及其内容，不创建外盘链接，也不复制、覆盖或提交密钥、SSH 配置和 known_hosts。
- 不再要求 `/Volumes/Vault/mac-state/ssh` 或 `~/.ssh/agent` 指向特定位置；SSH 不依赖 Vault 挂载。
- SSH agent 按本机实际配置使用，不由恢复脚本创建或重定向运行目录。
- 恢复后自行确认目录权限为 700、私钥和配置权限为 600，并验证所需 SSH 连接。
- 旧外盘副本和本地备份保留，确认新目录及连接正常后再自行清理；仓库不自动迁移或删除这些数据。

## 键盘修饰键

- Intel Monterey 会识别内建 Apple 键盘的厂商和产品 ID，再写入这台机器的原生修饰键偏好。
  只替换 Caps Lock 的映射，保留其他修饰键和外接键盘的设置。若没有唯一匹配的内建键盘，脚本会报告并跳过。
  设置尚未生效时，先注销再登录。Monterey 的入口在「系统偏好设置 → 键盘 → 修饰键」。
- `run_onchange_after_80-keyboard-modifiers.sh.tmpl` 保存本机已有的原生设置：
  Caps Lock → 右 Control（USB HID `0x700000039` → `0x7000000e4`）。
- 通过 `defaults -currentHost` 写入目标 Mac 的偏好，不提交整个全局偏好或主机 UUID。
  首次恢复及脚本内容变化时由 chezmoi 应用，日常重复 apply 不强制覆盖手动修改。
- 脚本管理 `com.apple.keyboard.modifiermapping.alt_handler_id-49` 的完整映射数组，
  当前只有 Caps Lock 这一项。若要为这个键盘增加其他映射，需一起更新脚本。
  其他键盘可能使用不同偏好键，不保证这条记录适用于所有型号。
- 恢复后在「系统设置 → 键盘 → 键盘快捷键 → 修饰键」确认所选键盘的 Caps Lock 为 Control。
  若设置未立即反映到键盘，可重新连接键盘或注销后登录，再验证组合键。
- 不改变输入法列表或输入法快捷键，不安装 hidutil 后台任务。
  若仍遇到 Caps Lock 切换输入法，检查「键盘 → 文本输入 → 编辑」中的 Caps Lock 切换选项。

参考：[Apple：更改修饰键行为](https://support.apple.com/guide/mac-help/mchlp1011/mac)。

## Monterey 的 iTerm2 安装与偏好

已有兼容版本时沿用它。首次安装会下载官网的 iTerm2 3.6.11，验证校验和与开发者签名，
解压到 `~/Applications/iTerm.app`。该版本需要 macOS 12.4 或更高版本。[iTerm2 下载页](https://iterm2.com/downloads.html)

chezmoi 将仓库里的 iTerm2 偏好写到 `~/.config/iterm2/com.googlecode.iterm2.plist`，
恢复颜色、字体、Profile、按键设置和全局 Control + 反斜杠。Profile 的工作目录使用目标 Mac 的用户主目录。
首次切换配置来源时，已有偏好会先导出到 `~/Library/Application Support/chezmoi/iterm2-prefs.XXXXXXXX/`。
iTerm2 启动时加载文件，手动修改时使用「Save Now」才会写回。会话状态和 AppSupport 软链接不随 Monterey 恢复。
升级时会卸载之前替系统 Terminal 注册快捷键的助手，同一个用户级 LaunchAgent 改为在图形登录后启动 iTerm2。
如果 iTerm2 在应用配置前已运行，退出再打开一次即可读取新偏好。
启动错误记录在 `~/Library/Logs/chezmoi-terminal-hotkey.log`。

## Finder

- Intel Monterey 和完整恢复都应用这些偏好。
- `run_onchange_after_81-finder.sh.tmpl` 在首次恢复或脚本变化时设置：
  默认列表视图（`FXPreferredViewStyle=Nlsv`），显示状态栏（`ShowStatusBar=true`）。
- 只写入这两个偏好，不复制整个 Finder plist，不自动重启 Finder，以免打断文件操作。
  若窗口尚未反映设置，可重新打开窗口；仍未更新时，等文件操作结束后重新启动 Finder。
- 已有文件夹可以保存自己的视图，优先于默认值。脚本不会删除 `.DS_Store`；
  需要时在该文件夹按 `⌘2` 切到列表视图，用 `⌘J` 检查「始终以列表视图打开」。
- 状态栏可用 `⌘/` 手动切换。

参考：[Apple：Finder 文件夹视图](https://support.apple.com/guide/mac-help/mchldaafb302/mac)。

## Spotlight

- `~/.config/spotlight/volumes` 保存需要开启索引的卷 UUID，每行一个，`#` 开头为注释。
  已登记 vault；按 UUID 识别，不依赖 `/Volumes/vault` 的名字或 ` 1` 后缀。
  更换或重新格式化磁盘后，通过 `diskutil info /Volumes/<卷名>` 获取新 UUID 并更新配置。
- 每次 `chezmoi apply` 的 after 脚本检查已挂载的目标卷，仅在索引关闭时尝试开启。
  已开启时不写入；未连接时跳过，不创建挂载目录，也不挂载磁盘。
  无法查询磁盘时也会明确报告跳过，不代表验证成功。
- 自动执行使用 `sudo -n`，不等待密码；权限不足时打印提示，不阻断其余配置恢复。
  从本机终端执行 `~/.local/bin/spotlight-volumes --apply` 可按需输入管理员密码。
- 查看状态：`~/.local/bin/spotlight-volumes --status`。重新连接磁盘后可再次执行 `--apply`；
  没有安装后台任务。脚本不删除或重建索引，不注册/启动应用，也不修改隐私排除项。
- 删除 UUID 行只停止管理该卷，不会关闭它已有的索引。
- 搜索结果类别、应用是否显示及搜索隐私目录，在「系统设置 → Spotlight」中调整。
  不同步整个 `com.apple.Spotlight.plist`，其中包含本机运行状态且不同 macOS 版本结构不同。
  确保应用类别开启，外置盘及其 Applications 目录未被排除。
- 搜索结果异常时，可按 Apple 文档将相应目录加入搜索隐私，再移除以触发重建；
  不把重建索引设成日常恢复步骤。

参考：[Apple Spotlight 索引与设置](https://support.apple.com/en-us/102321)、本机 `man mdutil`。

## 持久数据迁移方式

每个工具单独执行：退出工具和后台进程 → 复制至外盘 → 比较副本 → 改名保留原目录 →
设置工具支持的路径或创建链接 → 启动并验证 → 最后清理旧副本。

Codex 的目标可采用 `~/.codex` → `/Volumes/Vault/mac-state/codex`，但本仓库当前没有创建这个链接。
先保留本次重装前的完整备份，迁移后验证聊天与附件。不要把它的认证文件或整个会话目录加入 Git。
其他 AI 工具遵循同样原则，工具升级后仍需检查是否产生了新的本地数据位置。

只在交互式 shell 设置环境变量，未必影响从 Finder 启动的桌面应用。应使用应用支持的设置，
或在应用支持且验证通过时使用目录链接。外盘未挂载时不启动依赖它的数据服务。

外盘上的唯一副本是工作数据，不是备份；重要持久数据还需要另一份可恢复副本。

## 日常工作规则

- 新建项目默认放在 `/Volumes/Vault/dev/pj`。临时实验可放 `/tmp`，要保留时及时迁出。
- 安装长期使用的工具时，同步更新 Brewfile 或 mise；机器相关临时工具不必永久纳入。
- 修改长期配置时，同步更新 chezmoi 并检查 diff；不要只改目标文件。
- 需要保留的项目更改及时提交、推送到正确的 GitHub 仓库。公开/私有属性按项目确定。
  推送前检查暂存内容，避免上传 `.env`、私人输入、数据库及认证材料。
- 不自动执行 `git add .`、自动公开仓库或无差别推送全部仓库。
- 只有 Git 跟踪并推送的内容才能从 GitHub 恢复。未提交文件、stash、未推送分支、忽略文件、
  Git LFS 对象和子模块都需单独检查。
- 对每个新增有状态工具，先决定配置和持久数据位置，再开始长期使用。
- 系统重装前：检查配置差异和项目 Git 状态，停止数据库写入，备份持久数据，实际恢复抽查。

## 已知缺口

- SSH 已手动复制到本地；仍需独立验证凭据、连接及备份。
- 当前仓库还没有接管所有个人配置，不能直接将全部 `~/.config` 加入 Git。
- macOS 登录、钥匙串、应用沙盒与系统授权不由 chezmoi 完整恢复。
- iTerm2 的 AppSupport 条目目前只链接到本机 Library，不代表其数据已备份。
- 其他工具的数据恢复状态需逐项确认；修改仓库不代表已应用、提交或推送。

参考：[chezmoi 脚本](https://www.chezmoi.io/user-guide/use-scripts-to-perform-actions/)、
[声明式安装软件](https://www.chezmoi.io/user-guide/advanced/install-packages-declaratively/)。
