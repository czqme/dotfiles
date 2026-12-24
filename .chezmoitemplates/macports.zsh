# Intel Mac running Monterey. Use Oh My Zsh and load third-party plugins from MacPorts.
typeset -U path fpath
path=(/opt/local/bin /opt/local/sbin $path)
fpath=(/opt/local/share/zsh/site-functions $fpath)

# Sublime Text ships its own subl executable inside the application bundle.
path+=(
  "$HOME/Applications/Sublime Text.app/Contents/SharedSupport/bin"
  "/Applications/Sublime Text.app/Contents/SharedSupport/bin"
)

if [[ -r "$HOME/.oh-my-zsh/oh-my-zsh.sh" ]]; then
  export ZSH="$HOME/.oh-my-zsh"
  zstyle ':omz:update' mode disabled
  ZSH_THEME=robbyrussell
  plugins=(git)
  source "$ZSH/oh-my-zsh.sh"
else
  HISTFILE="$HOME/.zsh_history"
  HISTSIZE=10000
  SAVEHIST=10000
  setopt append_history hist_ignore_dups
  autoload -Uz compinit
  compinit
fi

if [[ -x /opt/local/bin/mise ]]; then
  eval "$(/opt/local/bin/mise activate zsh)"
fi

if [[ -t 0 && -x /opt/local/bin/fzf && -r /opt/local/share/fzf/shell/completion.zsh &&
      -r /opt/local/share/fzf/shell/key-bindings.zsh ]]; then
  source /opt/local/share/fzf/shell/completion.zsh
  source /opt/local/share/fzf/shell/key-bindings.zsh
fi
source /opt/local/share/zsh-autosuggestions/zsh-autosuggestions.zsh
# Load after all other ZLE widgets.
source /opt/local/share/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh
