# Configuration

`mise run setup` installs the versions in `config/mise/pawlette.toml` and links the mise fragment and supported tool configs into your XDG configuration directory. Setup preserves existing files and links. Edit the linked files in the checkout and rerun setup after pulling updates. Your global and project mise configs can select different tool versions.

## Zellij

Pawlette’s five-tab workspace uses Zellij’s tab bar at the top. Start it with `bin/workspace` from your project directory, using the path to the launcher in your Pawlette checkout.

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

A fresh session started by `bin/workspace` loads these bindings. If you add the layout to another Zellij session, it uses that session’s bindings.

### Workspace providers

The layout looks up roles in `config/tools.toml`: `files`, `editor`, `agent`, `git`, `database`, and `http`. Each value is an array containing the executable and its arguments. A personal override can replace just the roles you want to change. For example:

```toml
[tools]
files = ["lf"]
editor = ["hx"]
agent = ["codex", "resume", "--last"]
```

Set `PAWLETTE_TOOLS_CONFIG` to the path of that TOML file when opening the workspace. Provider commands use the project directory and inherit the shell’s environment. Install any replacement executable and make it available on PATH. The four terminal panes use Zellij’s normal shell. The file browser and editor run as separate panes.

Sessions created by older Pawlette releases can contain commands that refer to the retired `ide` launcher. Use `zellij list-sessions` and `zellij attach <name>` to find and reattach to running sessions.

## Neovim

Run `NVIM_APPNAME=pawlette/nvim nvim` to open the bundled profile. Use `:Pick files` and `:Pick grep_live` for file and text search. Gitsigns provides its own commands.

`mise run parsers` installs the JavaScript, TypeScript, TSX, Rust, TOML, Dart, YAML, and Swift Tree-sitter parsers in this profile. Parser installation needs a C compiler and network access. The status line shows `[+]` for a modified buffer.

Neovim uses vtsls for TypeScript and JavaScript and prefers a workspace TypeScript SDK when available. For Rust, make `rust-analyzer` available in the project toolchain. For Swift, use a toolchain that provides `sourcekit-lsp` on PATH. Neovim resolves Dart through mise from the Dart project root.

## Tool themes

Setup links the bundled themes for Lazygit, Lazydocker, Yazi, btop, and fish where their config paths are available. To apply the Lazygit theme over an existing configuration, run `lazygit` with `LG_CONFIG_FILE` set to a comma-separated list of your config and the checkout’s `config/lazygit/mocha.yml`.

Set `ATAC_THEME` to the absolute path of `config/atac/mocha.toml` to enable it in ATAC. Start sqlit with `sqlit --theme catppuccin-mocha` to select Mocha. To use the Ghostty theme, add `config-file = /path/to/pawlette/config/ghostty/mocha.conf` to your Ghostty config and reload it.

`mise run test` checks the installer in an isolated home directory. `mise run smoke` checks the Neovim profile and exercises the five-tab layout and provider launching in a Linux pseudoterminal. Set `IDE_SMOKE_EXTRAS=1` to include sqlit and ATAC.
