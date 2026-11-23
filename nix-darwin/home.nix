# home.nix
# home-manager switch 

{ config, pkgs, lib, ... }:

{
  home.username = "van";
  home.homeDirectory = "/Users/van";
  home.stateVersion = "23.05"; # Please read the comment before changing.

# Makes sense for user specific applications that shouldn't be available system-wide
  home.packages = [
    pkgs.asm-lsp
    pkgs.nasm
    pkgs.openbao
    pkgs.gnupg
    pkgs.television

    # Merriam-Webster keys stay outside the Nix store and git.
    (pkgs.writeShellScriptBin "define" ''
      exec ${pkgs.python3}/bin/python3 - "$@" <<'PYTHON'
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
    print("Usage: define WORD [WORD ...]\n"
          "Keys: ~/.config/define/keys.json (learners, intermediate)\n"
          "Or: MW_LEARNERS_API_KEY / MW_COLLEGIATE_API_KEY")
    sys.exit(0 if len(sys.argv) > 1 else 2)

config = Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config"))) / "define/keys.json"
try:
    keys = json.loads(config.read_text()) if config.exists() else {}
    if not isinstance(keys, dict):
        raise ValueError("expected a JSON object")
except (OSError, ValueError):
    sys.exit("Cannot read dictionary keys: " + str(config))
providers = [(name, os.environ.get(env) or keys.get(name)) for name, env in (
    ("learners", "MW_LEARNERS_API_KEY"), ("intermediate", "MW_INTERMEDIATE_API_KEY"))]
providers = [(name, key) for name, key in providers if isinstance(key, str) and key.strip()]
if not providers:
    sys.exit("Set up a free API key at https://dictionaryapi.com/register/index\n"
             'Save {"learners":"YOUR_KEY","intermediate":"YOUR_OTHER_KEY"} in ' + str(config))

def clean(text):
    text = re.sub(r"\{(?:a_link|d_link|dxt|et_link|i_link|mat|sx)\|([^|}]*)(?:\|[^}]*)?\}", r"\1", str(text))
    text = text.replace("{bc}", ": ").replace("{ldquo}", '“').replace("{rdquo}", '”').replace("{p_br}", "\n")
    return re.sub(r"\{[^}]*\}", "", text).strip()

def details(node):
    if isinstance(node, dict):
        if "sn" in node:
            print("  Sense " + str(node["sn"]))
        for key, value in node.items():
            if key in ("sgram", "gram", "sphrasev", "phrasev", "vd") and isinstance(value, str):
                print("  " + clean(value))
            elif key in ("lbs", "sls") and isinstance(value, list):
                print("  [" + ", ".join(map(clean, value)) + "]")
            elif isinstance(value, (dict, list)):
                details(value)
    elif isinstance(node, list):
        if len(node) == 2 and node[0] in ("text", "t") and isinstance(node[1], str):
            print("    " + clean(node[1]))
        elif len(node) == 2 and node[0] == "vis" and isinstance(node[1], list):
            for example in node[1]:
                if isinstance(example, dict) and example.get("t"):
                    print("      Example: " + clean(example["t"]))
        else:
            for item in node:
                details(item)

status = 0
for word in sys.argv[1:]:
    found = False
    suggestions = []
    for provider, key in providers:
        url = "https://www.dictionaryapi.com/api/v3/references/" + ("sd3" if provider == "intermediate" else provider) + "/json/" + quote(word, safe="") + "?key=" + quote(key.strip(), safe="")
        # Pass the credential-bearing URL on stdin, away from process arguments.
        result = subprocess.run(["${pkgs.curl}/bin/curl", "--config", "-", "--silent", "--show-error", "--fail", "--connect-timeout", "10", "--max-time", "30"],
                                input="url = " + json.dumps(url) + "\n", capture_output=True, text=True)
        if result.returncode:
            print(provider + ": request failed (check connection and API key).", file=sys.stderr)
            continue
        try:
            data = json.loads(result.stdout)
        except ValueError:
            print(provider + ": invalid response (check the product-specific API key).", file=sys.stderr)
            continue
        if not isinstance(data, list):
            print(provider + ": unexpected API response.", file=sys.stderr)
            continue
        entries = [entry for entry in data if isinstance(entry, dict) and "meta" in entry]
        if not entries:
            suggestions.extend(item for item in data if isinstance(item, str))
            continue
        for entry in entries:
            head = entry.get("hwi", {})
            print(clean(head.get("hw", word)).replace("*", "") + " — Merriam-Webster " + provider.title())
            print("  " + entry.get("fl", ""))
            for pronunciation in head.get("prs", []):
                phonetic = pronunciation.get("ipa") or pronunciation.get("mw")
                if phonetic:
                    print("  Pronunciation: " + phonetic)
            if entry.get("def"):
                details(entry["def"])
            else:
                for definition in entry.get("shortdef", []):
                    print("    " + clean(definition))
            for section in ("dros", "uros", "usages"):
                if entry.get(section):
                    details(entry[section])
            print()
        found = True
        break
    if not found:
        print("No entry retrieved for " + repr(word) + ".", file=sys.stderr)
        if suggestions:
            print("Suggestions: " + ", ".join(dict.fromkeys(suggestions)), file=sys.stderr)
        status = 1
sys.exit(status)
PYTHON
    '')

    # Security and supply-chain scanning
    pkgs.gitleaks
    pkgs.gobuster
    pkgs.grype
    pkgs.hadolint
    pkgs.kube-linter
    pkgs.kube-score
    pkgs.metasploit
    pkgs.osv-scanner
    pkgs.pre-commit
    pkgs.semgrep
    pkgs.syft
    pkgs.trivy
    pkgs.trufflehog

    pkgs.playwright
    (pkgs.writeShellScriptBin "playwright" ''
      exec ${pkgs.playwright}/cli.js "$@"
    '')

    # Drop audio deps: pydub/speechrecognition pull ffmpeg-full→kvazaar (breaks Darwin builds).
    # Audio transcription stays optional; pdf/docx/pptx/xlsx still work.
    (pkgs.python3Packages.markitdown.overridePythonAttrs (old: {
      dependencies = lib.filter (
        d: !lib.elem (lib.getName d) [ "pydub" "speechrecognition" ]
      ) old.dependencies;
      # ponytail: skip tests that need full optional set / network
      doCheck = false;
    }))
  ];

  # Home Manager is pretty good at managing dotfiles. The primary way to manage
  # plain files is through 'home.file'.
  home.file = {
    ".config/btop/btop.conf".text = ''
      vim_keys = true
    '';
    ".zshrc".source = config.lib.file.mkOutOfStoreSymlink "${config.home.homeDirectory}/dotfiles/zshrc/.zshrc";
    ".config/wezterm".source = config.lib.file.mkOutOfStoreSymlink "${config.home.homeDirectory}/dotfiles/wezterm";
    ".config/skhd".source = config.lib.file.mkOutOfStoreSymlink "${config.home.homeDirectory}/dotfiles/skhd";
    ".config/starship".source = config.lib.file.mkOutOfStoreSymlink "${config.home.homeDirectory}/dotfiles/starship";
    ".config/zellij".source = config.lib.file.mkOutOfStoreSymlink "${config.home.homeDirectory}/dotfiles/zellij";
    ".config/nvim".source = config.lib.file.mkOutOfStoreSymlink "${config.home.homeDirectory}/dotfiles/nvim";
    ".config/nix".source = config.lib.file.mkOutOfStoreSymlink "${config.home.homeDirectory}/dotfiles/nix";
    ".config/nix-darwin".source = config.lib.file.mkOutOfStoreSymlink "${config.home.homeDirectory}/dotfiles/nix-darwin";
    ".config/karabiner".source = config.lib.file.mkOutOfStoreSymlink "${config.home.homeDirectory}/dotfiles/karabiner";
    ".config/tmux".source = config.lib.file.mkOutOfStoreSymlink "${config.home.homeDirectory}/dotfiles/tmux";
    ".config/atuin".source = config.lib.file.mkOutOfStoreSymlink "${config.home.homeDirectory}/dotfiles/atuin";
    ".docker/cli-plugins/docker-buildx".source =
      config.lib.file.mkOutOfStoreSymlink "/opt/homebrew/lib/docker/cli-plugins/docker-buildx";
    ".docker/cli-plugins/docker-compose".source =
      config.lib.file.mkOutOfStoreSymlink "/opt/homebrew/lib/docker/cli-plugins/docker-compose";
    ".config/ghostty".source = config.lib.file.mkOutOfStoreSymlink "${config.home.homeDirectory}/dotfiles/ghostty";
    ".config/aerospace".source = config.lib.file.mkOutOfStoreSymlink "${config.home.homeDirectory}/dotfiles/aerospace";
    ".config/sketchybar".source = config.lib.file.mkOutOfStoreSymlink "${config.home.homeDirectory}/dotfiles/sketchybar";
    ".config/nushell".source = config.lib.file.mkOutOfStoreSymlink "${config.home.homeDirectory}/dotfiles/nushell";
  };

  home.sessionVariables = {
  };

  home.sessionPath = [
    "/run/current-system/sw/bin"
      "$HOME/.nix-profile/bin"
  ];
  programs.home-manager.enable = true;
  # programs.zsh = {
  #   enable = true;
  #   initContent = ''
  #     # Fix Neovim terminal staircasing
  #     stty onlcr
  #
  #     # Add any additional configurations here
  #     export PATH=/run/current-system/sw/bin:$HOME/.nix-profile/bin:$PATH
  #     if [ -e '/nix/var/nix/profiles/default/etc/profile.d/nix-daemon.sh' ]; then
  #       . '/nix/var/nix/profiles/default/etc/profile.d/nix-daemon.sh'
  #     fi
  #     
  #     # Initialize Atuin (Enhanced Shell History)
  #     eval "$(atuin init zsh)"
  #   '';
  # };
}
