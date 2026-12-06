# Configuration

`mise run setup` installs the versions in `config/mise/pawlette.toml` and links the mise fragment and supported tool configs into your XDG configuration directory. Setup preserves existing files and links. Edit the linked files in the checkout and rerun setup after pulling updates. Your global and project mise configs can select different tool versions.

## Zellij

Pawlette’s five-tab workspace uses Zellij’s tab bar at the top. Start it with `workspace` from your project directory.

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

Set `PAWLETTE_TOOLS_CONFIG` to the path of that TOML file when opening the workspace. Provider commands use the project directory and inherit the shell’s environment. Install any replacement executable and make it available on PATH. The four terminal panes use Zellij’s normal shell. An editor override can use `--listen "{nvim_socket}"` to opt into opening Yazi selections in that Neovim instance.

Sessions created by older Pawlette releases can contain commands that refer to the retired `ide` launcher. Use `zellij list-sessions` and `zellij attach <name>` to find and reattach to running sessions.

## Neovim

Run `NVIM_APPNAME=pawlette/nvim nvim` to open the bundled profile. Pawlette keeps undo history across sessions and checks for external edits when Neovim gains focus or you pause in a buffer. It preserves unsaved buffer edits.

- Use `Space f f` for files, `Space f g` to grep, `Space f b` for open buffers, and `Space f r` for recent files. Inside the picker, Ctrl+F, Ctrl+G, Ctrl+B, Ctrl+O, and Ctrl+H switch between files, grep, buffers, recent files, and help while keeping your query.
- In Git buffers, use `Space g p` to preview a hunk, `Space g s` to stage it, `Space g r` to reset it, and `Space g b` for line blame. Use `]h` and `[h` to move between hunks.
- With a Tree-sitter parser and text-object queries installed, use `]f` and `[f` to jump between functions or `]c` and `[c` for classes. Operators such as `yif` use the inner function as a text object.

`mise run parsers` installs the JavaScript, TypeScript, TSX, Rust, TOML, Dart, YAML, and Swift Tree-sitter parsers in this profile. Parser installation needs a C compiler and network access. The status line shows your mode, file, Git branch, error and warning counts, and cursor position. `[+]` marks a modified buffer. Narrow panes omit the branch and file type when space is limited.

Files format on save using Prettier for JavaScript, JSX, TypeScript, TSX, and YAML, Taplo for TOML, rustfmt for Rust, `dart format` for Dart, and the Swift toolchain’s formatter for Swift. Setup installs Prettier and Taplo. Rust, Dart, and Swift format through `mise x --` from the file’s directory, so make those toolchains available in your project. If Conform cannot find a configured formatter executable, it can fall back to an attached LSP that supports formatting. Run `:ConformInfo` to see the available formatters.

Neovim uses vtsls for TypeScript and JavaScript and prefers a workspace TypeScript SDK when available. For Rust, make `rust-analyzer` available in the project toolchain. For Swift, use a toolchain that provides `sourcekit-lsp` on PATH. Neovim resolves Dart through mise from the Dart project root.

## Yazi

The bundled Yazi config gives the current directory the full width of the file pane. Press Enter on a text or code file to open it in the workspace’s existing Neovim and focus that pane. Each workspace has its own socket. Outside the workspace, Yazi’s edit action uses `$EDITOR`.

Setup preserves any existing `yazi.toml`. If you maintain your own config, copy the bundled `[opener]` edit entry into it to use the workspace connection. Set `ratio = [0, 1, 0]` under `[mgr]` for the single column.

## Tool themes

Setup links the bundled themes for Lazygit, Lazydocker, Yazi, btop, and fish where their config paths are available. To apply the Lazygit theme over an existing configuration, run `lazygit` with `LG_CONFIG_FILE` set to a comma-separated list of your config and the checkout’s `config/lazygit/mocha.yml`.

Set `ATAC_THEME` to the absolute path of `config/atac/mocha.toml` to enable it in ATAC. Start sqlit with `sqlit --theme catppuccin-mocha` to select Mocha. To use the Ghostty theme, add `config-file = /path/to/pawlette/config/ghostty/mocha.conf` to your Ghostty config and reload it.

`mise run test` checks the installer in an isolated home directory. `mise run smoke` checks the Neovim profile and exercises the five-tab layout and provider launching in a Linux pseudoterminal. Set `IDE_SMOKE_EXTRAS=1` to include sqlit and ATAC.
