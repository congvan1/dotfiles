{
  description = "My Darwin system flake";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixpkgs-unstable";
    nix-darwin.url = "github:nix-darwin/nix-darwin/master";
    nix-darwin.inputs.nixpkgs.follows = "nixpkgs";
    home-manager = {
      url = "github:nix-community/home-manager";
      inputs.nixpkgs.follows = "nixpkgs";
    };
  };

  outputs = inputs@{ self, nix-darwin, nixpkgs, home-manager }:
  let
    configuration = { pkgs, ... }: {
      # List packages installed in system profile. To search by name, run:
      # $ nix-env -qaP | grep wget
      environment.systemPackages = [];
      
      # Disable nix-darwin's Nix management (using Determinate Nix)
      nix.enable = false;

      # Make Homebrew-installed tools visible to non-interactive shells and services.
      environment.systemPath = [
        "/opt/homebrew/bin"
        "/opt/homebrew/sbin"
        "/opt/homebrew/opt/libpq/bin"
      ];
      
      nix.settings.experimental-features = "nix-command flakes";
      programs.zsh = {
        enable = true;
      };
      system.configurationRevision = self.rev or self.dirtyRev or null;
      system.stateVersion = 4;
      nixpkgs.hostPlatform = "aarch64-darwin";
      security.pam.services.sudo_local.touchIdAuth = true;
      security.pam.services.sudo_local.reattach = true; # Enable reattach for Tmux support
      system.primaryUser = "van";
      users.users.van.home = "/Users/van";
      home-manager.backupFileExtension = "backup";

      system.defaults = {
        # Dock settings
        dock.autohide = true;
        dock.autohide-delay = 0.0;
        dock.autohide-time-modifier = 0.2;
        dock.mru-spaces = false;
        dock.show-recents = false;
        dock.tilesize = 20;
        dock.orientation = "left";
        dock.minimize-to-application = true;
        
        # Finder settings
        finder.AppleShowAllExtensions = true;
        finder.AppleShowAllFiles = true;
        finder.FXPreferredViewStyle = "clmv"; # Column view
        finder.ShowPathbar = true;
        finder.ShowStatusBar = true;
        finder.FXEnableExtensionChangeWarning = false;
        finder.QuitMenuItem = true; # Allow quitting Finder
        
        # Login window
        loginwindow.LoginwindowText = "congvan";
        loginwindow.GuestEnabled = false;
        
        # Screenshots
        screencapture.location = "~/Pictures/screenshots";
        screencapture.type = "png";
        
        # Require a password immediately after the screensaver or display sleep.
        screensaver.askForPassword = true;
        screensaver.askForPasswordDelay = 0;
        
        # Global macOS settings
        NSGlobalDomain.AppleShowAllExtensions = true;
        NSGlobalDomain.InitialKeyRepeat = 10; # Fast key repeat
        NSGlobalDomain.KeyRepeat = 3; # Very fast key repeat
        NSGlobalDomain.ApplePressAndHoldEnabled = false; # Disable press-and-hold for keys
        NSGlobalDomain.NSAutomaticCapitalizationEnabled = false;
        NSGlobalDomain.NSAutomaticDashSubstitutionEnabled = false;
        NSGlobalDomain.NSAutomaticPeriodSubstitutionEnabled = false;
        NSGlobalDomain.NSAutomaticQuoteSubstitutionEnabled = false;
        NSGlobalDomain.NSAutomaticSpellingCorrectionEnabled = false;
        NSGlobalDomain.NSNavPanelExpandedStateForSaveMode = true;
        NSGlobalDomain.NSNavPanelExpandedStateForSaveMode2 = true;
        NSGlobalDomain."com.apple.swipescrolldirection" = false; # Traditional scrolling (reversed)
        NSGlobalDomain.AppleInterfaceStyle = "Dark"; # Dark Mode
        
        # Trackpad settings
        trackpad.Clicking = true; # Tap to click
        trackpad.TrackpadThreeFingerDrag = false; # Disable drag (prevents text selection on move)
        trackpad.TrackpadThreeFingerHorizSwipeGesture = 2; # Enable 3-finger swipe left/right for switching spaces
        
        # Menu bar
        menuExtraClock.ShowSeconds = false;
        menuExtraClock.ShowDate = 0;
        menuExtraClock.Show24Hour = true;

        CustomUserPreferences = {
          "com.apple.symbolichotkeys" = {
            AppleSymbolicHotKeys = {
              # Cmd+Space opens Spotlight Search on macOS.
              "64" = {
                enabled = true;
                value = {
                  type = "standard";
                  parameters = [
                    32
                    49
                    1048576
                  ];
                };
              };

              # Select the previous input source: Ctrl+Space.
              "60" = {
                enabled = true;
                value = {
                  type = "standard";
                  parameters = [
                    32
                    49
                    262144
                  ];
                };
              };

              # Copy picture of selected area to clipboard: Shift+Command+1.
              "31" = {
                enabled = true;
                value = {
                  type = "standard";
                  parameters = [
                    49
                    18
                    1179648
                  ];
                };
              };

              # Select next source in input menu. Disabled to avoid shortcut conflicts.
              "61" = {
                enabled = false;
                value = {
                  type = "standard";
                  parameters = [
                    32
                    49
                    786432
                  ];
                };
              };
            };
          };
        };
      };

      # Display idle timeout in minutes, on battery and power adapter.
      system.activationScripts.displaySleep.text = ''
        /usr/bin/pmset -b displaysleep 10
        /usr/bin/pmset -c displaysleep 10
        /usr/bin/pmset -b lessbright 1
        /usr/bin/pmset -c sleep 1
      '';

      # Wake for network access only while connected to the power adapter.
      system.activationScripts.networkWake.text = ''
        /usr/bin/pmset -b womp 0
        /usr/bin/pmset -c womp 1
      '';

      # Homebrew Integration
      homebrew.enable = true;
      homebrew.onActivation.cleanup = "none";  # Avoid Homebrew's non-interactive --cleanup confirmation requirement
      homebrew.onActivation.autoUpdate = false;
      homebrew.onActivation.upgrade = false;

      homebrew.taps = (import ./packages.nix).taps;
      homebrew.brews = (import ./packages.nix).brews;
      homebrew.casks = (import ./packages.nix).casks;
      # Trust only the third-party formulae we install, rather than entire taps.
      homebrew.extraConfig = ''
        # brew "felixkratz/formulae/sketchybar", trusted: true
      '';

      system.activationScripts.fixDeterminateNixWarnings.text = ''
        if [ -f /etc/nix/nix.conf ]; then
          /usr/bin/grep -qE '^(eval-cores|lazy-trees)\s*=' /etc/nix/nix.conf || exit 0

          echo "removing unsupported Determinate Nix settings from /etc/nix/nix.conf..."
          /usr/bin/sed -i.bak -E '/^(eval-cores|lazy-trees)\s*=/d' /etc/nix/nix.conf
        fi
      '';

      launchd.user.agents."swap-control-globe" = {
        serviceConfig = {
          Label = "com.user.swap-control-globe";
          ProgramArguments = [
            "/usr/bin/hidutil"
            "property"
            "--set"
            ''{"UserKeyMapping":[{"HIDKeyboardModifierMappingSrc":0x7000000E0,"HIDKeyboardModifierMappingDst":0xFF00000003},{"HIDKeyboardModifierMappingSrc":0xFF00000003,"HIDKeyboardModifierMappingDst":0x7000000E0}]}''
          ];
          RunAtLoad = true;
          StandardOutPath = "/Users/van/Library/Logs/swap-control-globe-launchd.log";
          StandardErrorPath = "/Users/van/Library/Logs/swap-control-globe-launchd.log";
        };
      };

      launchd.user.agents."colima" = {
        serviceConfig = {
          Label = "com.user.colima";
          ProgramArguments = [
            "/opt/homebrew/bin/colima"
            "start"
            "default"
            "--runtime"
            "docker"
            "--vm-type"
            "vz"
            "--mount-type"
            "virtiofs"
            "--arch"
            "aarch64"
            "--port-forwarder"
            "ssh"
            "--save-config"
            "--foreground"
          ];
          RunAtLoad = true;
          KeepAlive = true;
          StandardOutPath = "/Users/van/Library/Logs/colima-launchd.log";
          StandardErrorPath = "/Users/van/Library/Logs/colima-launchd.log";
          EnvironmentVariables = {
            HOME = "/Users/van";
            PATH = "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin";
          };
        };
      };

      launchd.user.agents."spotify" = {
        serviceConfig = {
          Label = "com.user.spotify";
          ProgramArguments = [
            "/usr/bin/open"
            "-gj"
            "-a"
            "Spotify"
          ];
          RunAtLoad = true;
          StandardOutPath = "/Users/van/Library/Logs/spotify-launchd.log";
          StandardErrorPath = "/Users/van/Library/Logs/spotify-launchd.log";
          EnvironmentVariables = {
            HOME = "/Users/van";
            PATH = "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin";
          };
        };
      };

      launchd.user.agents."maccy" = {
        serviceConfig = {
          Label = "com.user.maccy";
          ProgramArguments = [
            "/usr/bin/open"
            "-a"
            "Maccy"
          ];
          RunAtLoad = true;
          LimitLoadToSessionType = "Aqua";
          StandardOutPath = "/Users/van/Library/Logs/maccy-launchd.log";
          StandardErrorPath = "/Users/van/Library/Logs/maccy-launchd.log";
          EnvironmentVariables = {
            HOME = "/Users/van";
            PATH = "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin";
          };
        };
      };

      launchd.user.agents."openvpn" = {
        serviceConfig = {
          Label = "com.user.openvpn";
          ProgramArguments = [
            "/usr/bin/open"
            "-gj"
            "-a"
            "OpenVPN Connect"
          ];
          RunAtLoad = true;
          StandardOutPath = "/Users/van/Library/Logs/openvpn-launchd.log";
          StandardErrorPath = "/Users/van/Library/Logs/openvpn-launchd.log";
          EnvironmentVariables = {
            HOME = "/Users/van";
            PATH = "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin";
          };
        };
      };
    };
  in
  {
    darwinConfigurations."vans-MacBook-Air" = nix-darwin.lib.darwinSystem {
      system = "aarch64-darwin";
      modules = [ 
	configuration
        home-manager.darwinModules.home-manager {
          home-manager.useGlobalPkgs = true;
          home-manager.useUserPackages = true;
          home-manager.users.van = import ./home.nix;
        }
      ];
    };

    # Expose the package set, including overlays, for convenience.
    darwinPackages = self.darwinConfigurations."vans-MacBook-Air".pkgs;
  };
}
