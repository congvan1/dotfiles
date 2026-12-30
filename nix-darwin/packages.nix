{
  taps = [
    "nikitabobko/tap"
    "FelixKratz/formulae"
    "libracoder/kiri"
    "dmno-dev/tap"
    # "lbjlaq/antigravity-manager" # GitHub clone requires credentials; no packages below use this tap.
  ];

  brews = [
    "openbao"
    # Essential Nix Tools
    "pam-reattach"         # Fix TouchID in Tmux
    "direnv"               # Environment management
    "dmno-dev/tap/varlock"
    "starship"             # Prompt (via Homebrew)
    "zsh-autosuggestions"
    "zsh-syntax-highlighting"

    # Development Toolchains
    "rustup"
    "go"
    "gcc"
    "openjdk@21"
    "openjdk@25"
    "pkgconf"
    "tlrc"                # Maintains the tldr command; replaces disabled tldr formula
    "stow"
    "node"
    "wireshark"
    "speedtest-cli"

    # Terminal & Shell
    "tmux"
    "nushell"
    "carapace"
    "zsh-navigation-tools"
    # Sketchybar is declared with formula-specific trust in flake.nix.

    # File Management & Navigation
    "tree"
    "eza"               # Modern ls
    "bat"               # Modern cat
    "fd"                # Modern find
    "fzf"               # Fuzzy finder
    "zoxide"            # Smart cd
    "ranger"            # File manager
    "ripgrep"           # Fast grep
    "ncdu"              # Disk usage analyzer

    # Git & Version Control
    "git"
    "gh"                # GitHub CLI
    "glab"              # GitLab CLI
    "pcre2"             # Git dependency (regex library)
    "diff-so-fancy"
    "git-delta"         # Better git diff UI

    # Kubernetes Tools
    "kubernetes-cli"
    "kubectx"
    "kustomize"
    "helm@3"
    "kubeseal"
    "k9s"
    "linkerd"
    "argo"              # Argo Workflows CLI
    "argocd"            # Argo CD CLI

    # Container & VM Tools
    "docker"            
    "docker-buildx"
    "docker-compose"
    "colima"            # Docker runtime for comparison with Kiri
    "qemu"              # Emulator
    "dive"              # Exploring image, layers, size
    "tiger-vnc"          # Native VNC viewer

    # Audio/Video
    "ffmpeg"
    "neovim"

    # Network & Security Tools
    "openvpn"
    "openfortivpn"      # Fortinet SSL VPN (CLI; official FortiClient not on Homebrew)
    "nmap"
    "squid"             # Local forward proxy
    "xh"                # Modern HTTP client
    "ffuf"              # Web fuzzer
    "gobuster"          # Directory bruteforcer

    # System Monitoring
    "htop"
    "btop"

    # Network Tools
    "dnsmasq"           # DNS/DHCP server
    "wget"
    "curl"
    "iproute2mac"       # Adds 'ip' command on macOS

    # Data Processing
    "jq"                # JSON processor
    "yq"                # YAML processor
    "jwt-cli"           # Decode and inspect JWTs

    # Utilities
    "sshs"              # SSH manager
    "glow"              # Markdown renderer
    "atuin"             # Shell history
    "cmatrix"           # Matrix effect

    # AI Agents
    "aichat"            # All-in-one LLM CLI (GPT, Claude, Gemini)
    "cliproxyapi"
    "ollama"
    "ctx7"

    # DevOps & Infrastructure
    "tfenv"             # Terraform version manager
    "terragrunt"        # Terraform wrapper/orchestrator
    "ansible"
    "checkov"           # IaC security scanner
    "python@3.12"       # Python for Ansible
    "python@3.13"       # Python for Kubespray venv
    "sshpass"           # SSH password authentication
    "ruby"

    # Database Clients
    "duckdb"
    "libpq"             # PostgreSQL client only (psql)
    "mysql-client"      # MySQL client only
    "redis"             # Redis client
    "mongosh"           # MongoDB shell
    "postgresql@18"
    "cassandra"

    # Cloud Tools
    "minio-mc"          # MinIO client from Homebrew core (provides mc)
    "awscli"            # AWS CLI
    "cloudflared"       # Cloudflare Tunnel CLI
  ];

  casks = [
    "libracoder/kiri/kiri"
    "codex"
    "font-jetbrains-mono-nerd-font"
    "maccy"             # Clipboard manager
    "google-chrome"
    "microsoft-edge"
    "brave-browser"
    # "chromedriver"    # Disabled by Homebrew: fails macOS Gatekeeper checks
    "cloudflare-warp"
    "antigravity"
    "spotify"
    "telegram"
    "zalo"
    "openvpn-connect"
    "proxifier"
    "tailscale-app"     # Standalone macOS app for Headscale (hs.icenter.ai)
    "ghostty"           # Modern terminal emulator
    "yubico-authenticator"
    # "binary-ninja-free"
  ];
}
