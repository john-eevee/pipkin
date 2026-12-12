# Configuration

`mise run setup` installs the versions in `config/mise/pawlette.toml` and links the mise fragment and supported tool configs into your XDG configuration directory. Setup preserves existing files and links. Edit the linked files in the checkout and rerun setup after pulling updates. Your global and project mise configs can select different tool versions.

## Zellij

Pipkin’s five-tab workspace uses Zellij’s tab bar at the top. Start it with `pipkin` from your project directory.

### Zellij key chords

Press and release **Alt+Z**, then type the keys in sequence. Zellij passes other keys straight to the active pane, including Space and Neovim’s Ctrl combinations. Press **Esc** or **Alt+Z** to cancel a chord.

| After Alt+Z | Action |
| --- | --- |
| `p v` / `p h` | Divide a pane vertically (new pane on the right) or horizontally (new pane below) |
| `p n` / `p x` / `p f` | New pane, close pane, or toggle fullscreen |
| `p` then an arrow | Focus the pane in that direction |
| `t 1` through `t 5` | Jump to a workspace tab |
| `t ←` / `t →` | Previous or next tab |
| `t n` / `t r` / `t x` | New tab, rename tab, or close tab |
| `r` then arrows | Resize the focused pane. Enter finishes resizing. |
| `s` | Scroll back with arrows or Page Up and Page Down. Press `s` again to search, then `n` or `p` to jump between matches. |
| `d` | Detach and keep the session running |
| `?` | Open the [workspace help guide](help.txt) |

A fresh session started by `bin/pipkin` loads these bindings. If you add the layout to another Zellij session, it uses that session’s bindings.

### Workspace providers

The layout looks up roles in `config/tools.toml`: `editor`, `agent`, `git`, `database`, and `http`. Each value is an array containing the executable and its arguments. A personal override can replace just the roles you want to change. For example:

```toml
[tools]
editor = ["hx"]
agent = ["codex", "resume", "--last"]
```

Set `PAWLETTE_TOOLS_CONFIG` to the path of that TOML file when opening the workspace. Provider commands use the project directory and inherit the shell’s environment. Install any replacement executable and make it available on PATH. The four terminal panes use Zellij’s normal shell.

Sessions created by older Pawlette releases can contain commands that refer to the retired `ide` launcher. Use `zellij list-sessions` and `zellij attach <name>` to find and reattach to running sessions.

## Neovim

Run `NVIM_APPNAME=pawlette/nvim nvim` to open the bundled profile. It uses lazy.nvim, Telescope, Oil, Blink, Conform, and the keymaps from the copied Neovim config. The first launch installs plugins. Tree-sitter installs missing parsers when you open a file and needs a C compiler and network access.

For Swift, activate a toolchain that provides `sourcekit-lsp` on PATH and `swift format` through mise. Pipkin enables SourceKit-LSP for Swift files, installs the Swift Tree-sitter parser, and formats Swift on save through `mise x -- swift format`.

## Scala

The bundled profile starts Metals for Scala and sbt files through `nvim-metals`. Setup installs Coursier. Make a Java 11 or 17 JDK available, then open a Scala project; `nvim-metals` will prompt to install the Metals server when needed. Use `:MetalsInstall` to install it manually. The Scala Tree-sitter parser is installed with the profile.

## Yazi

Launch `yazi` directly from a shell when you want a file browser. The bundled config gives the current directory the full width of the file pane, enters directories in Yazi, and opens files with `$EDITOR`.

Setup preserves any existing `yazi.toml`. If you maintain your own config, set `ratio = [0, 1, 0]` under `[mgr]` for the single column.

## Tool themes

Setup links the bundled themes for Lazygit, Lazydocker, Yazi, btop, and fish where their config paths are available. To apply the Lazygit theme over an existing configuration, run `lazygit` with `LG_CONFIG_FILE` set to a comma-separated list of your config and the checkout’s `config/lazygit/mocha.yml`.

Set `ATAC_THEME` to the absolute path of `config/atac/mocha.toml` to enable it in ATAC. Start sqlit with `sqlit --theme catppuccin-mocha` to select Mocha. To use the Ghostty theme, add `config-file = /path/to/pawlette/config/ghostty/mocha.conf` to your Ghostty config and reload it.

`mise run test` checks the installer in an isolated home directory. `mise run smoke` checks the Neovim profile and exercises the five-tab layout and provider launching in a Linux pseudoterminal. Set `IDE_SMOKE_EXTRAS=1` to include sqlit and ATAC.
