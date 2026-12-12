import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]


class SetupTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix=".pawlette-test-", dir=ROOT)
        self.addCleanup(directory.cleanup)
        self.home = Path(directory.name)
        self.config = self.home / "config"
        self.bin = self.home / "bin"
        self.bin.mkdir()
        self.log = self.home / "calls"
        mise = self.bin / "mise"
        mise.write_text("""#!/usr/bin/env python3
import json, os, sys
with open(os.environ["CALLS"], "a") as log:
    print(json.dumps(sys.argv[1:]), file=log)
""")
        mise.chmod(0o755)
        self.env = dict(os.environ, HOME=str(self.home), XDG_CONFIG_HOME=str(self.config),
                        XDG_STATE_HOME=str(self.home / "state"), IDE_BIN_DIR=str(self.bin),
                        PATH=f"{self.bin}:{os.environ['PATH']}", CALLS=str(self.log),
                        MISE_CONFIG_DIR=str(self.config / "mise"))

    def setup_tools(self):
        subprocess.run([ROOT / "bin/setup"], cwd=self.home, env=self.env, check=True,
                       capture_output=True, text=True)

    def test_setup_installs_every_tool_from_the_global_fragment(self):
        self.setup_tools()
        fragment = self.config / "mise/conf.d/pawlette.toml"
        tools = tomllib.loads(fragment.read_text())["tools"]
        self.assertEqual(fragment.resolve(), ROOT / "config/mise/pawlette.toml")
        calls = [json.loads(line) for line in self.log.read_text().splitlines()]
        installed = {spec for call in calls for spec in call[call.index("install") + 1:]}
        self.assertEqual(installed, {f"{name}@{version}" for name, version in tools.items()})

    def test_setup_links_native_tool_configs_and_workspace_command(self):
        self.setup_tools()
        self.setup_tools()
        for destination, source in {
            "zellij/config.kdl": "zellij/config.kdl",
            "pawlette/nvim/init.lua": "nvim/init.lua",
            "pawlette/nvim/lua/config/lazy.lua": "nvim/lua/config/lazy.lua",
            "pawlette/nvim/lua/plugins/12-lang-swift.lua": "nvim/lua/plugins/12-lang-swift.lua",
            "pawlette/nvim/bin/tinymist-preview-shim": "nvim/bin/tinymist-preview-shim",
            "lazygit/config.yml": "lazygit/mocha.yml",
            "lazydocker/config.yml": "lazydocker/config.yml",
            "yazi/theme.toml": "yazi/theme.toml",
            "yazi/yazi.toml": "yazi/yazi.toml",
            "btop/btop.conf": "btop/btop.conf",
            "btop/themes/catppuccin_mocha.theme": "btop/catppuccin_mocha.theme",
            "fish/themes/catppuccin-mocha.theme": "fish/catppuccin-mocha.theme",
        }.items():
            target = self.config / destination
            self.assertTrue(target.is_symlink(), target)
            self.assertEqual(target.resolve(), ROOT / "config" / source)
        lock = self.config / "pawlette/nvim/lazy-lock.json"
        self.assertFalse(lock.is_symlink())
        self.assertEqual(lock.read_bytes(), (ROOT / "config/nvim/lazy-lock.json").read_bytes())
        executable = shutil.which("pipkin", path=self.env["PATH"])
        self.assertEqual(executable, str(self.bin / "pipkin"))
        self.assertEqual(Path(executable).resolve(), ROOT / "bin/pipkin")
        self.assertFalse((self.bin / "ide").exists())
        self.assertFalse((self.home / "state/pawlette/tools.json").exists())

    def test_setup_links_workspace_in_local_bin_by_default(self):
        self.env.pop("IDE_BIN_DIR")
        self.setup_tools()
        target = self.home / ".local/bin/pipkin"
        self.assertTrue(target.is_symlink())
        self.assertEqual(target.resolve(), ROOT / "bin/pipkin")

    def test_setup_preserves_existing_config_and_launcher(self):
        files = (self.config / "zellij/config.kdl", self.config / "mise/conf.d/pawlette.toml",
                 self.bin / "pipkin")
        for path in files:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("existing")
        self.setup_tools()
        for path in files:
            self.assertEqual(path.read_text(), "existing")


class WorkspaceTests(unittest.TestCase):
    def read_layout(self, project, env):
        zellij = project / "zellij"
        zellij.write_text(f"#!{os.sys.executable}\nimport json, os, sys\n"
                          "print(json.dumps([os.getcwd(), *sys.argv[1:]]))\n")
        zellij.chmod(0o755)
        env = dict(env, PATH=f"{project}:{os.environ['PATH']}")
        result = subprocess.run([os.sys.executable, ROOT / "bin/pipkin"], cwd=project,
                                env=env, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        cwd, *args = json.loads(result.stdout)
        self.assertEqual(cwd, str(project))
        return args[args.index("--layout-string") + 1]

    def test_workspace_session_commands(self):
        with tempfile.TemporaryDirectory(prefix=".pipkin-session-", dir=ROOT) as directory:
            project = Path(directory)
            zellij = project / "zellij"
            zellij.write_text("#!/bin/sh\nif [ \"$2\" = --short ]; then echo 'my project'; exit; fi\nprintf '%s\\n' \"$@\"\n")
            zellij.chmod(0o755)
            env = dict(os.environ, PATH=f"{project}:{os.environ['PATH']}")
            env.pop("ZELLIJ_SESSION_NAME", None)
            for flags, expected in (
                (["--list"], ["list-sessions"]),
                (["--resume", "my project"], ["attach", "my project"]),
            ):
                result = subprocess.check_output([ROOT / "bin/pipkin", *flags],
                                                 cwd=project, env=env, text=True)
                self.assertEqual(result.splitlines(), expected)

    def test_workspace_passes_provider_arguments_without_shell_interpretation(self):
        with tempfile.TemporaryDirectory(prefix=".pawlette-layout-", dir=ROOT) as directory:
            project = Path(directory)
            overrides = project / "providers.toml"
            editor = ['/opt/My Editor/edit', 'a "quoted" file', '$(false)']
            overrides.write_text("[tools]\neditor = " + json.dumps(editor) + "\n")
            layout = self.read_layout(project, dict(os.environ, PAWLETTE_TOOLS_CONFIG=str(overrides)))
            self.assertIn('command="/opt/My Editor/edit"', layout)
            self.assertIn("args " + " ".join(map(json.dumps, editor[1:])), layout)
            self.assertIn('command="lazygit"', layout)
            self.assertNotIn("PAWLETTE_NVIM_SOCKET=", layout)

    def test_workspace_editor_tab_has_no_yazi_side_panel(self):
        with tempfile.TemporaryDirectory(prefix=".pawlette-layout-", dir=ROOT) as directory:
            project = Path(directory)
            env = dict(os.environ)
            env.pop("PAWLETTE_TOOLS_CONFIG", None)
            layout = self.read_layout(project, env)
            editor_tab = layout.split('tab name="Editor"', 1)[1].split('tab name="Terminals"', 1)[0]
            self.assertNotIn('command="yazi"', editor_tab)
            self.assertIn('name="Editor" size="75%" focus=true', editor_tab)
            self.assertIn('name="Agent" size="25%"', editor_tab)

    def test_workspace_rejects_empty_provider_commands(self):
        with tempfile.TemporaryDirectory(prefix=".pawlette-layout-", dir=ROOT) as directory:
            overrides = Path(directory) / "providers.toml"
            overrides.write_text("[tools]\neditor = []\n")
            result = subprocess.run([os.sys.executable, ROOT / "bin/pipkin"],
                                    env=dict(os.environ, PAWLETTE_TOOLS_CONFIG=str(overrides)),
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn("tools.editor", result.stderr)


class YaziOpenerTests(unittest.TestCase):
    def test_workspace_opener_navigates_directories_and_sends_only_files(self):
        with tempfile.TemporaryDirectory(prefix=".pawlette-yazi-", dir=ROOT) as directory:
            project = Path(directory)
            folder = project / "folder with spaces"
            folder.mkdir()
            file = project / "file's name.txt"
            file.touch()
            for command in ("nvim", "ya"):
                stub = project / command
                stub.write_text(f"#!{os.sys.executable}\nimport json, sys\nprint(json.dumps(sys.argv[1:]))\n")
                stub.chmod(0o755)
            config = tomllib.loads((ROOT / "config/yazi/yazi.toml").read_text())
            opener = config["opener"]["edit"][0]["run"]
            env = dict(os.environ, PATH=f"{project}:{os.environ['PATH']}", PAWLETTE_NVIM_SOCKET="test.sock")

            for selection, expected in (
                ([folder], ["emit", "enter"]),
                ([folder, file], ["--server", "test.sock", "--remote", str(file)]),
            ):
                with self.subTest(selection=selection):
                    command = opener.replace("%s", shlex.join(map(str, selection)))
                    result = subprocess.run(["sh", "-c", command], env=env, check=True,
                                            text=True, capture_output=True)
                    self.assertEqual(json.loads(result.stdout), expected)
