# Pipkin

A pinned terminal tool bundle with Catppuccin Mocha configuration for Zellij, Neovim, and other command-line tools.

## Setup

Use Python 3.11+, Git, and mise 2026.11.0 or newer. [Install mise](https://mise.jdx.dev/installing-mise.html)

```sh
git clone https://github.com/john-eevee/pawlette.git
cd pawlette
mise run setup
```

If mise asks you to trust the checkout, review `mise.toml`, run `mise trust`, and retry. Activate mise in your shell or add its shims to `PATH`. Keep the checkout at a stable path because the installed configuration links point into it.

## Open a project

From the project directory, launch the workspace with:

```sh
pipkin
```

Use `pipkin --list` (`-l`) to list sessions and `pipkin --resume NAME`
(`-r NAME`) to reattach or switch from inside Zellij. Omit NAME to search sessions by name or available pane directory with fzf. Without fzf, choose from a numbered menu. To name a new session,
run `pipkin --name NAME` (`-n NAME`) outside Zellij.

Setup links `pipkin` into `~/.local/bin`. Add that directory to your PATH or set `IDE_BIN_DIR` when running setup to choose another location. Use a shell with mise activated so the bundled commands are on PATH. The layout opens five tabs with the tab bar at the top:

1. **Editor** with Neovim at 75% and Codex at 25%.
2. **Terminals** with four shells in a 2×2 grid.
3. **Git** with Lazygit.
4. **Sqlit** with the database client.
5. **HTTP** with ATAC.

All panes start in the project directory. The Codex pane uses your normal Codex login. Change provider commands in [`config/tools.toml`](config/tools.toml) or point `PAWLETTE_TOOLS_CONFIG` to a personal override.

Press **Alt+Z** for Zellij chords, such as **Alt+Z**, **t**, **3** for Git. See the [full chord list](docs/configuration.md#zellij-key-chords). A fresh workspace loads Pipkin’s bindings. Running the command inside Zellij adds tabs to the current session and uses its bindings.

Run `NVIM_APPNAME=pawlette/nvim nvim` for the bundled Neovim profile. Launch `lazygit`, `yazi`, `atac`, `sqlit`, `lazydocker`, and `btop` directly from the shell. Run project tasks with `mise run` from the project directory.

See the [configuration guide](docs/configuration.md) and [tool list](docs/tool-choices.md).
