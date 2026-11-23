# Workspace and secrets

Keep working material in `~/workspace`, machine configuration in `~/dotfiles`,
and credentials in their designated local storage or vault. The workspace itself
is not a Git repository; individual project repositories have their own history.

## Directory layout

Group work by owner first, then by project:

```text
~/workspace/
├── personal/
│   ├── projects/
│   │   └── project-name/
│   │       ├── repo/
│   │       ├── notes/
│   │       └── assets/
│   └── lab/
├── companies/
│   └── company-name/
│       ├── projects/
│       └── notes/
├── clients/
│   └── client-name/
│       ├── projects/
│       └── notes/
├── reference/
└── archive/
```

- `personal/projects`: projects you own and maintain.
- `personal/lab`: experiments, tutorials, and prototypes. Move a project into
  `projects` when you commit to maintaining it.
- `companies`: employer-owned work, subject to the company's storage policies.
- `clients`: client work, grouped by client and project.
- `reference`: repositories and material used for reading and research.
- `archive`: inactive work, preserving its owner and project names, for example
  `archive/clients/orbit/project-name`.

Use lowercase names with hyphens, and use the same owner and project names in
workspace paths, SSH configuration, and vault entries. Create folders as needed.

For a small project, `project-name/` can be the repository itself. Use the outer
project folder with `repo/`, `notes/`, and `assets/` when you have material that
belongs outside Git, or multiple repositories such as `frontend/` and `backend/`.
Keep setup instructions, architecture decisions, scripts, and infrastructure
definitions in the relevant repository when they should travel with the code.

## Other working material

| Material | Location |
| --- | --- |
| Project notes and designs | Project folder; commit shareable documentation in its repo |
| Contracts, invoices, and briefs | `~/Documents/clients/<client>/`, or the owner's designated document storage |
| Large datasets, model weights, and database dumps | `~/datasets/<owner>/<project>/`, subject to the owner's policies |
| Disposable files | `~/scratch/` |
| Machine configuration and safe setup templates | `~/dotfiles/` |

Keep one primary checkout per project unless additional worktrees serve a clear
purpose. Avoid accumulating copies in Desktop and Downloads. Keep generated
builds and large data out of source control unless the project explicitly manages
them there.

An archive is not a backup. Maintain separate backups of work and recovery
material, with access and retention appropriate to its owner.

## Secrets and identities

Keep secrets outside the dotfiles repository. Mirror ownership in credential
storage so each company's, client's, and personal credentials are easy to identify.

| Material | Storage |
| --- | --- |
| SSH private keys | `~/.ssh/keys/`, grouped by owner |
| Passwords, API tokens, and recovery codes | Vault, grouped by owner, project, and environment |
| Local environment values | Ignored `.env` file in the project repo when needed |
| Required environment variable names | Committed `.env.example` with dummy values |
| Company-managed credentials | The company's designated credential storage |
| Cloud profiles and certificates | Tool-specific local storage, with owner-specific names |

Use separate credentials for separate owners and purposes. Keep development,
staging, and production secrets distinct. A local `.env` file is a working copy;
the vault or designated secret service is the source of truth. Add `.env` to the
repository's ignore rules before creating it. Ignore rules do not protect a file
that is already tracked.

### SSH layout

```text
~/.ssh/
├── config
├── config.d/
│   ├── personal.conf
│   ├── company-acme.conf
│   └── client-orbit.conf
└── keys/
    ├── personal/
    │   ├── github_ed25519
    │   └── github_ed25519.pub
    ├── companies/
    │   └── acme/
    │       ├── github_ed25519
    │       └── github_ed25519.pub
    └── clients/
        └── orbit/
            ├── production_ed25519
            └── production_ed25519.pub
```

Include the owner-specific configurations near the beginning of `~/.ssh/config`,
before broad defaults such as `Host *`:

```sshconfig
Include ~/.ssh/config.d/*.conf
```

For example, `~/.ssh/config.d/company-acme.conf`:

```sshconfig
Host github-acme
    HostName github.com
    User git
    IdentityFile ~/.ssh/keys/companies/acme/github_ed25519
    IdentitiesOnly yes
```

Use the alias in the repository's Git remote to select that identity:

```text
git@github-acme:acme/project.git
```

Passphrase-protect private keys. SSH directories should have permissions `700`;
private keys and configuration files should have permissions `600`. Public keys
can have permissions `644`. Follow the owner's key issuance and recovery policies.

When an engagement ends, revoke or return credentials according to the owner's
policy, remove unneeded local copies, and archive or delete working material as
required. Moving a project to `archive/` does not revoke its credentials.

## What belongs in dotfiles

Store this guide, safe configuration templates, and any future workspace setup
script in `~/dotfiles`. Actual project contents stay in `~/workspace`; actual SSH
private keys stay in `~/.ssh`; other secrets stay in the vault or designated
credential storage. Review templates for private hostnames and account details
before committing them.

This document describes the convention. It does not create directories, move
projects, or change existing SSH configuration.
