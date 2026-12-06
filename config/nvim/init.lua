vim.opt.number = true
vim.opt.signcolumn = "yes"
vim.opt.laststatus = 3
vim.opt.statusline = "%f %m%r%= %l,%c %P"
vim.opt.ignorecase = true
vim.opt.smartcase = true
vim.opt.autocomplete = true

vim.opt.termguicolors = true

vim.pack.add({
    { src = "https://github.com/catppuccin/nvim", name = "catppuccin", version = "cb5665990a797b102715188e73c44c3931b3b42e" },
    { src = "https://github.com/nvim-mini/mini.pick", version = "da1e0a2ffc88e25a69261624668f11b48268146b" },
    { src = "https://github.com/nvim-mini/mini.extra", version = "4384356a18a230de6f4c930a8fc720085c3fa0df" },
    { src = "https://github.com/lewis6991/gitsigns.nvim", version = "68ba77c0a12f4b9527fa74fb6be9a34358a88bf3" },
    { src = "https://github.com/neovim/nvim-lspconfig", version = "06aa01dd2fbc5ae0b0da17789c04d1a2c793e731" },
    { src = "https://github.com/nvim-treesitter/nvim-treesitter", version = "d3b72927d068ca6d30a7e2abf2eea660a14414a9" },
}, { confirm = false })

vim.cmd.colorscheme("catppuccin-mocha")

require("mini.pick").setup()
require("mini.extra").setup()
require("gitsigns").setup()

local parsers = { "javascript", "typescript", "tsx", "rust", "toml", "dart", "yaml", "swift" }
vim.api.nvim_create_user_command("PawletteInstallParsers", function()
    require("nvim-treesitter").install(parsers):wait(300000)
    for _, parser in ipairs(parsers) do
        vim.treesitter.get_string_parser("", parser):parse()
    end
end, { desc = "Install Pawlette's language parsers" })
vim.api.nvim_create_autocmd("FileType", {
    pattern = { "javascript", "javascriptreact", "typescript", "typescriptreact", "rust", "toml", "dart", "yaml", "swift" },
    callback = function(event)
        local lang = vim.treesitter.language.get_lang(vim.bo[event.buf].filetype)
        if lang and #vim.api.nvim_get_runtime_file("parser/" .. lang .. ".*", false) > 0 then
            vim.treesitter.start(event.buf, lang)
        end
    end,
})

vim.lsp.config("vtsls", {
    settings = { vtsls = { autoUseWorkspaceTsdk = true } },
})
vim.lsp.config("sourcekit", { filetypes = { "swift" } })
vim.lsp.config("dartls", {
    cmd = function(dispatchers, config)
        local root = config.root_dir or vim.uv.cwd()
        return vim.lsp.rpc.start({
            "mise", "x", "-C", root, "--", "dart", "language-server", "--protocol=lsp",
        }, dispatchers, { cwd = root, env = config.cmd_env, detached = config.detached })
    end,
})
for server, executable in pairs({ vtsls = "vtsls", rust_analyzer = "rust-analyzer", dartls = "mise", sourcekit = "sourcekit-lsp" }) do
    if vim.fn.executable(executable) == 1 then
        vim.lsp.enable(server)
    end
end

vim.api.nvim_create_autocmd("LspAttach", {
    callback = function(event)
        local client = vim.lsp.get_client_by_id(event.data.client_id)
        if client and client:supports_method("textDocument/completion", event.buf) then
            vim.lsp.completion.enable(true, client.id, event.buf, { autotrigger = true })
        end
    end,
})

vim.api.nvim_set_hl(0, "StatusLine", { fg = "#f4eaf8", bg = "#3d3049" })
vim.api.nvim_set_hl(0, "Visual", { fg = "#fff5ff", bg = "#584365" })
