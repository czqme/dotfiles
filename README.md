# 可重建的 Mac 开发环境

用 [chezmoi](https://www.chezmoi.io/) 保存可公开的配置，用 Homebrew 和 mise 重建工具。
长期数据放在外部磁盘 Vault，源码提交到对应的 GitHub 仓库；系统盘可以重新安装。

## 2016 款 MacBook（Intel，macOS 12 Monterey）

先按 [MacPorts 官方说明](https://www.macports.org/install.php) 装好 Monterey 对应的 MacPorts。
首次恢复时，以普通用户运行这一条命令。它会安装 chezmoi、从 GitHub 下载配置并应用。

```sh
sudo /opt/local/bin/port -N install chezmoi && /opt/local/bin/chezmoi init --apply https://github.com/czqme/dotfiles.git
```

chezmoi 自动识别 Intel 版 macOS 12，通过 MacPorts 恢复 Zsh、插件和命令行工具。无需挂载 Vault。
同一次 `chezmoi apply` 会安装旧机 mise 清单里的运行时和 npm 工具。
常规软件安装无需逐项按 Y。系统仍可能要求输入管理员密码，已有配置有冲突时由 chezmoi 提示。
已有从 GitHub 初始化的源目录时，执行 `/opt/local/bin/chezmoi update` 拉取并应用。
从本地副本恢复和设置默认 Shell 的方法见[恢复手册](docs/rebuild-macos.md#macports-zsh)。

## 其他机器一条命令应用 dotfiles

```sh
sh -c "$(curl -fsSL https://get.chezmoi.io)" -- init --apply https://github.com/czqme/dotfiles.git
```

这条命令安装 chezmoi 并应用仓库配置。需要恢复 Vault 相关设置、Brewfile 软件和 mise 工具时，使用下方的完整恢复脚本。

## 完整恢复

先挂载 Vault，再从可信副本取得这个仓库。在仓库目录执行：

```sh
bash scripts/restore-macos.sh
```

默认恢复配置、基础命令行工具和 mise 工具。需要同时安装完整应用清单时：

```sh
bash scripts/restore-macos.sh --apps
```

脚本会安装软件、应用配置并恢复已登记的链接，但不会搬迁数据、推送代码或抹盘。
SSH 由用户手动恢复到本地 `~/.ssh` 目录；chezmoi 不管理或覆盖该目录，也不要求 SSH 软链接。
已有系统上运行前，先用 `chezmoi diff` 检查本机配置与仓库的差异。

## 平时检查

```sh
bash scripts/check-rebuild.sh
```

这是只读检查，不是抹盘许可，也不能验证完整备份或 GitHub 上的最新状态。

详细约定、外盘目录安排和重装步骤见 [恢复手册](docs/rebuild-macos.md)。
