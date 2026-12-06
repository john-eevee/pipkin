"""Exercise the pinned tools in a real Linux pseudoterminal."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import pty
import sqlite3
import struct
import subprocess
import tempfile
import termios
import fcntl
import threading
import tomllib
import time

ROOT = Path(__file__).resolve().parents[1]


def wait_for(probe, label):
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        result = probe()
        if result:
            return result
        time.sleep(0.15)
    raise AssertionError(f"Timed out waiting for {label}")


def check_extra_clients(env, tools, base):
    sqlit = tools["sqlit"]
    db = base / "example.sqlite"
    with sqlite3.connect(db) as connection:
        connection.execute("CREATE TABLE example(value)")
        connection.execute("INSERT INTO example VALUES (42)")
    subprocess.run([*sqlit, "connections", "add", "sqlite", "--name", "Example",
                    "--file-path", db], cwd=base, env=env, check=True, timeout=15)
    response = subprocess.check_output([*sqlit, "query", "-c", "Example", "-q",
                    "SELECT value FROM example", "--format", "json"], cwd=base, env=env, timeout=15)
    assert json.loads(response) == [{"value": 42}]

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"pawlette-response")

        def log_message(self, *_args):
            pass

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            response = subprocess.check_output([*tools["atac"], "try", "--url",
                        f"http://127.0.0.1:{server.server_port}/"], cwd=base, env=env, timeout=15)
            assert b"pawlette-response" in response
        finally:
            server.shutdown()
            thread.join()


def main():
    with tempfile.TemporaryDirectory(prefix=".ide-smoke-", dir=ROOT) as directory:
        base = Path(directory)
        home = base / "home"
        home.mkdir()
        env = dict(os.environ, HOME=str(home), SHELL="/bin/bash", TERM="xterm-256color",
                   XDG_CONFIG_HOME=str(base / "config"), XDG_STATE_HOME=str(base / "state"),
                   XDG_CACHE_HOME=str(base / "cache"), XDG_DATA_HOME=str(base / "data"),
                   MISE_CONFIG_DIR=str(base / "config/mise"),
                   MISE_DATA_DIR=os.environ.get("MISE_DATA_DIR", str(Path.home() / ".local/share/mise")),
                   ZELLIJ_SOCKET_DIR=str(base / "socket"), MISE_CEILING_PATHS=str(base))
        for key in ("ZELLIJ", "ZELLIJ_SESSION_NAME", "ZELLIJ_CONFIG_FILE", "ZELLIJ_CONFIG_DIR", "TMUX"):
            env.pop(key, None)
        subprocess.run([ROOT / "bin/setup"], env=env, check=True, timeout=60)
        mise = ["mise", "exec", "--"]
        check_editor = base / "check-editor.lua"
        check_editor.write_text("""
local root = vim.uv.cwd() .. "/nested Dart project"
local ok, err = pcall(function()
    for _, mode in ipairs({ "n", "i", "x", "c", "t" }) do
        assert(vim.fn.maparg("<M-z>", mode) == "", "Alt+Z is mapped in Neovim mode " .. mode)
    end
    assert(vim.o.autoread and vim.o.undofile, "Reload and persistent undo must be enabled")
    assert(vim.fn.maparg(" ff", "n") ~= "", "Missing file picker")
    assert(vim.fn.maparg("if", "o") ~= "", "Missing function text object")
    local formatters = require("conform").formatters_by_ft
    for _, ft in ipairs({ "javascript", "javascriptreact", "typescript", "typescriptreact",
                          "rust", "toml", "dart", "yaml", "swift" }) do
        assert(formatters[ft] and #formatters[ft] > 0, "Missing formatter for " .. ft)
    end
    local function status(width)
        return vim.api.nvim_eval_statusline(vim.o.statusline, { maxwidth = width or 120 }).str
    end
    vim.bo.modified = false
    assert(not status():find("%[%+%]"), "Clean file must not show the modified indicator")
    vim.bo.modified = true
    assert(status():find("%[%+%]"), "Modified file must show [+] in the status line")
    vim.bo.modified = false
    vim.api.nvim_buf_set_lines(0, 0, -1, false, { "sample" })
    vim.bo.modified = false
    vim.b.gitsigns_head = "feat/status%line"
    local namespace = vim.api.nvim_create_namespace("pawlette-statusline-test")
    vim.diagnostic.set(namespace, 0, {
        { lnum = 0, col = 0, message = "error", severity = vim.diagnostic.severity.ERROR },
        { lnum = 0, col = 0, message = "warning", severity = vim.diagnostic.severity.WARN },
    })
    local line = status()
    assert(line:find("feat/status%line", 1, true), "Show the Git branch literally")
    assert(line:find("E:1", 1, true) and line:find("W:1", 1, true), "Show diagnostic counts")
    local columns = vim.o.columns
    vim.o.columns = 30
    local narrow = status(30)
    vim.o.columns = columns
    assert(narrow:find("1:1", 1, true) and narrow:find("E:1", 1, true),
           "Retain cursor location and errors in a narrow status line")
    assert(not narrow:find("feat/status", 1, true), "Hide the branch in a narrow status line")
    vim.b.gitsigns_head = nil
    vim.diagnostic.reset(namespace, 0)
    assert(vim.lsp.is_enabled("dartls"), "Dart LSP should be enabled when mise is available")
    assert(vim.lsp.is_enabled("sourcekit"), "Swift LSP should be enabled when SourceKit-LSP is available")
    assert(vim.deep_equal(vim.lsp.config.sourcekit.filetypes, { "swift" }),
           "SourceKit-LSP must be limited to Swift files")
    local swift_highlighting = false
    for _, autocmd in ipairs(vim.api.nvim_get_autocmds({ event = "FileType", pattern = "swift" })) do
        if autocmd.callback then swift_highlighting = true end
    end
    assert(swift_highlighting, "Swift files must enable Tree-sitter highlighting")
    local treesitter = require("nvim-treesitter")
    local install, get_parser = treesitter.install, vim.treesitter.get_string_parser
    local swift_parser = false
    treesitter.install = function(parsers)
        swift_parser = vim.tbl_contains(parsers, "swift")
        return { wait = function() end }
    end
    vim.treesitter.get_string_parser = function() return { parse = function() end } end
    vim.cmd.PawletteInstallParsers()
    treesitter.install, vim.treesitter.get_string_parser = install, get_parser
    assert(swift_parser, "Swift parser must be included in parser installation")
    local original = vim.lsp.rpc.start
    local started
    vim.lsp.rpc.start = function(cmd, _, opts)
        started = vim.deep_equal(cmd, {
            "mise", "x", "-C", root, "--", "dart", "language-server", "--protocol=lsp",
        }) and opts.cwd == root
    end
    vim.lsp.config.dartls.cmd({}, { root_dir = root })
    vim.lsp.rpc.start = original
    assert(started, "Dart LSP must resolve the SDK at its project root")

    vim.cmd.edit("format.ts")
    vim.api.nvim_buf_set_lines(0, 0, -1, false, { "const answer={value:42}" })
    vim.cmd.write()
    assert(vim.fn.readfile("format.ts")[1] == "const answer = { value: 42 };",
           "Prettier must format TypeScript before saving")
    assert(vim.wait(3000, function() return vim.fn.maparg(" gp", "n") ~= "" end),
           "Missing Git preview mapping in a tracked buffer")

    vim.cmd.edit("format.toml")
    vim.api.nvim_buf_set_lines(0, 0, -1, false, { "value=42" })
    vim.cmd.write()
    assert(vim.fn.readfile("format.toml")[1] == "value = 42", "Taplo must format TOML before saving")

    local conform = require("conform")
    local nested = vim.fn.getcwd() .. "/nested project"
    vim.fn.mkdir(nested, "p")
    for tool, formatter in pairs({ rustfmt = "rustfmt", dart = "dart_format", swift = "swift" }) do
        local config = conform.get_formatter_config(formatter)
        local context = { dirname = nested, filename = nested .. "/sample" }
        local args = type(config.args) == "function" and config:args(context) or config.args
        assert(config.command == "mise" and vim.deep_equal(vim.list_slice(args, 1, 3), { "x", "--", tool }),
               "Formatter must run through mise x -- " .. tool)
        assert(config:cwd(context) == nested, "Formatter must use the file directory")
    end

    local pick = require("mini.pick")
    local observed_query
    vim.api.nvim_create_autocmd("User", {
        pattern = "MiniPickStart",
        once = true,
        callback = function()
            vim.api.nvim_create_autocmd("User", {
                pattern = "MiniPickStart",
                once = true,
                callback = function()
                    vim.schedule(function()
                        observed_query = table.concat(pick.get_picker_query())
                        vim.api.nvim_input("<Esc>")
                    end)
                end,
            })
            vim.api.nvim_input("answer<C-g>")
        end,
    })
    vim.fn.maparg(" ff", "n", false, true).callback()
    assert(observed_query == "answer", "The picker must carry the query from files to grep")

end)
if not ok then
    print(err)
    vim.cmd.cquit()
end
""")
        subprocess.run(["git", "init", "--quiet", base], check=True)
        (base / "format.ts").write_text("const answer = 42;\n")
        subprocess.run(["git", "-C", base, "add", "format.ts"], check=True)
        tools_dir = base / "bin"
        tools_dir.mkdir()
        sourcekit = tools_dir / "sourcekit-lsp"
        sourcekit.write_text("#!/bin/sh\nexit 0\n")
        sourcekit.chmod(0o755)
        editor_env = dict(env, NVIM_APPNAME="pawlette/nvim", PATH=f"{tools_dir}:{env['PATH']}",
                          RUSTUP_HOME=os.environ.get("RUSTUP_HOME", str(Path.home() / ".rustup")))
        subprocess.run([*mise, "nvim", "--headless", "-c", f"luafile {check_editor}", "-c", "qa!"],
                       cwd=base, env=editor_env, check=True, timeout=60)
        if os.environ.get("IDE_SMOKE_EXTRAS") == "1":
            check_extra_clients(env, {name: [*mise, name] for name in ("atac", "sqlit")}, base)
        check_zellij(env, base)
        check_zellij(env, base, workspace=True)


def check_zellij(env, base, *, workspace=False):
    zellij = subprocess.check_output(["mise", "which", "zellij"], cwd=base, env=env, text=True).strip()

    def cli(*args, check=True):
        return subprocess.run([zellij, *args], cwd=base, env=env, text=True,
                              capture_output=True, check=check, timeout=10)

    config = ROOT / "config/zellij/config.kdl"
    cli("--config", str(config), "setup", "--check")
    session = None if workspace else "pawlette-smoke"
    executable = zellij
    if workspace:
        roles = tomllib.loads((ROOT / "config/tools.toml").read_text())["tools"]
        overrides = base / "providers.toml"
        # Keep detached panes observable without requiring an authenticated agent.
        overrides.write_text("[tools]\n" + "".join(
            f'{role} = {json.dumps(["/bin/sh", "-c", 'pwd > "$1"; exec sleep 120', "pane", str(base / role)])}\n'
            for role in roles
        ))
        env = dict(env, PAWLETTE_TOOLS_CONFIG=str(overrides),
                   PATH=f"{Path(zellij).parent}:{env['PATH']}",
                   ZELLIJ_SOCKET_DIR=str(base / "workspace-sock"),
                   XDG_CACHE_HOME=str(base / "workspace-cache"))
        executable = ROOT / "bin/workspace"

    def panes():
        nonlocal session
        if session is None:
            result = cli("list-sessions", "--short", check=False)
            names = result.stdout.splitlines() if result.returncode == 0 else []
            if not names:
                return []
            session = names[0]
        result = cli("--session", session, "action", "list-panes", "--all", "--json", check=False)
        return json.loads(result.stdout) if result.returncode == 0 else []

    master, slave = pty.openpty()
    fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 36, 120, 0, 0))
    try:
        args = [] if workspace else ["--config", str(config), "--session", session]
        client = subprocess.Popen(["setsid", "--ctty", executable, *args], cwd=base,
                                  env=env, stdin=slave, stdout=slave, stderr=slave)
    finally:
        os.close(slave)

    output = bytearray()

    def drain():
        try:
            while data := os.read(master, 65536):
                output.extend(data)
        except OSError:
            pass

    reader = threading.Thread(target=drain, daemon=True)
    reader.start()
    try:
        wait_for(panes, "first Zellij tab")
        if workspace:
            for role in roles:
                marker = base / role
                wait_for(lambda: marker.is_file() and marker.read_text().strip() == str(base),
                         f"{role} starting in the project directory")
            check_workspace_panes(panes())
            print("Five-tab workspace, pane geometry, and provider startup checks passed.")
            return
        check_key_passthrough(master, base)
        send_chord(master, b"tn")  # tab, new
        def two_tabs():
            current = panes()
            return current if {p["tab_position"] for p in current} == {0, 1} else None

        tabs = wait_for(two_tabs, "second tab")
        for position in (0, 1):
            tab = [p for p in tabs if p["tab_position"] == position]
            top = [p for p in tab if p["pane_y"] == 0]
            assert len(top) == 1 and top[0]["is_plugin"] and "tab-bar" in top[0]["title"], tab
            assert all(p["pane_y"] > 0 for p in tab if not p["is_plugin"]), tab
        send_chord(master, b"pv")  # pane, vertical divider
        wait_for(lambda: sum(p["tab_position"] == 1 and not p["is_plugin"] for p in panes()) == 2,
                 "pane split chord")
        print("Zellij tab bar and mnemonic chords passed. Neovim profile checks passed.")
    except Exception:
        print(repr(bytes(output[-1500:])))
        raise
    finally:
        if session is not None:
            cli("kill-session", session, check=False)
        client.terminate()
        client.wait(timeout=5)
        os.close(master)
        reader.join(timeout=5)


def send_chord(master, keys):
    os.write(master, b"\x1bz")  # Alt+Z in xterm
    for key in keys:
        time.sleep(0.1)
        os.write(master, bytes([key]))


def check_key_passthrough(master, base):
    capture = (
        'import os, tty; from pathlib import Path; '
        'tty.setraw(0); Path("input-ready").touch(); '
        'Path("input-keys").write_bytes(b"".join(os.read(0, 1) for _ in range(3)))'
    )
    os.write(master, f"python3 -c '{capture}'; stty sane\r".encode())
    wait_for((base / "input-ready").is_file, "raw input capture")
    keys = b"\x10\x17 "  # Ctrl+P, Ctrl+W, Space
    os.write(master, keys)
    result = base / "input-keys"
    wait_for(lambda: result.is_file() and result.stat().st_size == len(keys),
             "application receiving unprefixed keys")
    assert result.read_bytes() == keys


def check_workspace_panes(panes):
    expected = {"Editor": 3, "Terminals": 4, "Git": 1, "Sqlit": 1, "HTTP": 1}
    for position, (name, count) in enumerate(expected.items()):
        tab = [p for p in panes if p["tab_position"] == position]
        assert tab and {p["tab_name"] for p in tab} == {name}, tab
        top = [p for p in tab if p["pane_y"] == 0]
        assert len(top) == 1 and top[0]["is_plugin"] and "tab-bar" in top[0]["title"], tab
        tiles = [p for p in tab if not p["is_plugin"]]
        assert len(tiles) == count and all(not p["exited"] for p in tiles), tiles
        if name == "Editor":
            assert sorted(p["pane_x"] for p in tiles) == [0, 24, 96], tiles
            assert len({p["pane_y"] for p in tiles}) == 1, tiles
            assert any(p["title"] == "Editor" and p["is_focused"] for p in tiles), tiles
        elif name == "Terminals":
            assert {p["pane_x"] for p in tiles} == {0, 60}, tiles
            assert len({(p["pane_x"], p["pane_y"]) for p in tiles}) == 4, tiles
            assert len({p["pane_y"] for p in tiles}) == 2, tiles


if __name__ == "__main__":
    main()
