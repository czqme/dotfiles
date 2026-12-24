"""Exercise chezmoi's target selection without invoking installers or the network."""
import hashlib
import io
import json
import os
from pathlib import Path
import plistlib
import shutil
import subprocess
import tarfile
import tempfile
import tomllib

repo = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix="chezmoi-monterey-") as tmp:
    home = Path(tmp)
    src = home / ".local/share/chezmoi"
    shutil.copytree(repo, src, ignore=shutil.ignore_patterns(".git"))
    selector = src / ".chezmoitemplates/is-macports-zsh"
    original = selector.read_text()
    external = src / ".chezmoiexternal.toml.tmpl"
    framework = home / "oh-my-zsh.tar.gz"
    theme = "themes/robbyrussell.zsh-theme"
    with tarfile.open(framework, "w:gz") as archive:
        for name, data in {"oh-my-zsh.sh": b"# test fixture\n", theme: b"PROMPT='test> '\n"}.items():
            member = tarfile.TarInfo(f"oh-my-zsh-master/{name}")
            member.size = len(data)
            archive.addfile(member, io.BytesIO(data))
    external.write_text(external.read_text().replace(
        "https://github.com/ohmyzsh/ohmyzsh/archive/master.tar.gz", framework.as_uri()
    ).replace("https://github.com/", "file:///unavailable/"))

    def chezmoi(*args, arch="amd64"):
        data = json.dumps({"chezmoi": {"os": "darwin", "arch": arch}})
        return subprocess.check_output(
            ["chezmoi", "--no-tty", "--no-pager", "--override-data", data, *args],
            cwd=home, env={"HOME": str(home), "PATH": os.environ["PATH"]}, text=True,
        )

    def simulate(version):
        selector.write_text(original.replace('output "/usr/bin/sw_vers" "-productVersion"', json.dumps(version)))

    simulate("12.7.6")
    chezmoi("init")
    targets = set(chezmoi("managed").splitlines())
    terminal_agent = "Library/LaunchAgents/com.czqme.terminal-hotkey.plist"
    iterm_prefs = ".config/iterm2/com.googlecode.iterm2.plist"
    sublime_user_dir = Path("Library/Application Support/Sublime Text/Packages/User")
    sublime_prefs = sublime_user_dir / "Preferences.sublime-settings"
    assert targets == {
        ".chezmoiscripts/81-finder.sh", ".chezmoiscripts/82-monterey-shortcuts.sh",
        ".zshrc", ".chezmoiscripts/macports-zsh.sh", ".chezmoiscripts/macports-tools.sh",
        ".config", ".config/mise", ".config/mise/config.toml",
        ".config/iterm2", iterm_prefs,
        ".oh-my-zsh", ".oh-my-zsh/oh-my-zsh.sh", ".oh-my-zsh/themes", f".oh-my-zsh/{theme}",
        "Library", "Library/LaunchAgents", terminal_agent,
        str(sublime_prefs), *(str(parent) for parent in sublime_user_dir.parents if parent != Path(".")),
        str(sublime_user_dir),
    }
    agent = plistlib.loads(chezmoi("cat", str(home / terminal_agent)).encode())
    assert agent["RunAtLoad"] and agent["LimitLoadToSessionType"] == "Aqua"
    assert agent["ProgramArguments"][:2] == ["/bin/sh", "-c"]
    assert "/usr/bin/open -g -b com.googlecode.iterm2" in agent["ProgramArguments"][2]
    rc = chezmoi("cat", str(home / ".zshrc"))
    assert "mise activate zsh" in rc and "zoxide init zsh" in rc
    assert "plugins=(git)" in rc and "/opt/local/share/zsh/site-functions" in rc
    assert "brew-restore" not in rc and "/opt/homebrew/" not in rc
    assert 'ZSH_THEME="robbyrussell"' in rc
    assert '"$HOME/Applications/Sublime Text.app/Contents/SharedSupport/bin"' in rc
    assert '"/Applications/Sublime Text.app/Contents/SharedSupport/bin"' in rc
    subprocess.run(["/bin/zsh", "-fn"], input=rc, text=True, check=True)
    iterm_config = plistlib.loads(chezmoi("cat", str(home / iterm_prefs)).encode())
    assert iterm_config["Hotkey"] and iterm_config["HotkeyCode"] == 42
    assert iterm_config["HotkeyModifiers"] == 270336
    default_profile = iterm_config["New Bookmarks"][0]
    assert default_profile["Working Directory"] == str(home)
    assert default_profile["Normal Font"] == "Monaco 20" and "Background Color" in default_profile
    mise_config = str(home / ".config/mise/config.toml")
    monterey_config = tomllib.loads(chezmoi("cat", mise_config))
    monterey_tools = monterey_config["tools"]
    assert monterey_tools["node"] == "22" and monterey_tools["go"] == "1.26"
    assert monterey_tools["uv"] == "0.14" and "bun" not in monterey_tools
    assert monterey_tools["npm:@openai/codex"] == "latest"
    claude = monterey_tools["npm:@anthropic-ai/claude-code"]
    assert claude["version"] == "2.1.258"
    assert claude["allow_builds"] == ["@anthropic-ai/claude-code"]
    assert monterey_config["env"]["DISABLE_AUTOUPDATER"] == "1"
    preview = chezmoi("apply", "--dry-run", "--verbose")
    assert "defaults write com.apple.finder FXPreferredViewStyle -string Nlsv" in preview
    assert "defaults write com.apple.finder ShowStatusBar -bool true" in preview
    assert 'monterey-keyboard.m" -o "$work_dir/keyboard"' in preview
    assert 'iTerm2-3_6_11.zip' in preview
    assert 'defaults write "$iterm_bundle" PrefsCustomFolder -string "$iterm_config_dir"' in preview
    assert 'defaults write "$iterm_bundle" LoadPrefsFromCustomFolder -bool true' in preview
    assert 'launchctl bootout "$gui_domain/$label"' in preview
    assert "for package in zsh zsh-autosuggestions zsh-completions zsh-syntax-highlighting" in preview
    assert 'port -N install "${missing_ports[@]}"' in preview and "brew" not in preview
    assert hashlib.sha256(rc.encode()).hexdigest() in preview
    assert 'port -N install "$package"' in preview
    assert "git gh neovim ripgrep jq" in preview
    assert "fzf tmux tree htop wget" in preview
    assert "mise zellij zoxide fd" in preview
    assert "realpath" in preview
    assert '/opt/local/bin/mise -C "$HOME" install --yes' in preview
    profile = src / ".chezmoitemplates/mise-monterey.toml"
    profile.write_text(profile.read_text().replace('node = "22"', 'node = "22.24"'))
    updated_preview = chezmoi("apply", "--dry-run", "--verbose")
    profile_checksum = lambda output: next(
        line for line in output.splitlines() if line.startswith("+# mise profile checksum:")
    )
    assert profile_checksum(preview) != profile_checksum(updated_preview)
    assert not (home / ".zshrc").exists()

    custom = home / ".oh-my-zsh/custom"
    custom.mkdir(parents=True)
    local_plugin = custom / "local.zsh"
    local_plugin.write_text("# keep my local config\n")
    local_keymap = home / sublime_user_dir / "Default (OSX).sublime-keymap"
    local_keymap.parent.mkdir(parents=True)
    local_keymap.write_text("[]\n")
    chezmoi("apply", "--exclude=scripts")
    assert (home / ".oh-my-zsh" / theme).is_file()
    assert plistlib.loads((home / iterm_prefs).read_bytes()) == iterm_config
    assert (home / sublime_prefs).read_text() == chezmoi("cat", str(home / sublime_prefs))
    assert '"font_size": 26' in (home / sublime_prefs).read_text()
    assert local_keymap.read_text() == "[]\n"
    assert local_plugin.read_text() == "# keep my local config\n"

    # Other machines retain the full profile. Omit the unrelated remote archives.
    external.write_text("")
    for arch, version in [("arm64", "12.7.6"), ("amd64", "13.0")]:
        simulate(version)
        targets = chezmoi("managed", arch=arch).splitlines()
        assert ".chezmoiscripts/setup.sh" in targets
        assert ".chezmoiscripts/macports-zsh.sh" not in targets
        assert ".chezmoiscripts/macports-tools.sh" not in targets
        assert ".chezmoiscripts/82-monterey-shortcuts.sh" not in targets and terminal_agent not in targets
        default_rc = chezmoi("cat", str(home / ".zshrc"), arch=arch)
        assert "mise activate zsh" in default_rc and "zoxide init zsh" in default_rc
        assert "plugins=(git zsh-autosuggestions zsh-syntax-highlighting fzf)" in default_rc
        assert "/opt/local/share/zsh/site-functions" not in default_rc
        assert default_rc.count('"/Applications/Sublime Text.app/Contents/SharedSupport/bin"') == 1
        subprocess.run(["/bin/zsh", "-fn"], input=default_rc, text=True, check=True)
        default_tools = tomllib.loads(chezmoi("cat", mise_config, arch=arch))["tools"]
        assert default_tools["node"] == "latest" and default_tools["bun"] == "latest"
    print("PASS Intel Monterey and default chezmoi profiles")
