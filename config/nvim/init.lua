vim.g.mapleader = " "

vim.opt.number = true
vim.opt.signcolumn = "yes"
vim.opt.laststatus = 3
vim.opt.ignorecase = true
vim.opt.smartcase = true
vim.opt.autocomplete = true
vim.opt.autoread = true
vim.opt.undofile = true

vim.api.nvim_create_autocmd({ "FocusGained", "CursorHold", "CursorHoldI" }, {
    callback = function()
        if vim.fn.getcmdwintype() == "" and vim.fn.getcmdtype() == "" then
            vim.cmd.checktime()
        end
    end,
})

vim.opt.termguicolors = true

vim.pack.add({
    { src = "https://github.com/catppuccin/nvim", name = "catppuccin", version = "cb5665990a797b102715188e73c44c3931b3b42e" },
    { src = "https://github.com/nvim-mini/mini.pick", version = "da1e0a2ffc88e25a69261624668f11b48268146b" },
    { src = "https://github.com/nvim-mini/mini.extra", version = "4384356a18a230de6f4c930a8fc720085c3fa0df" },
    { src = "https://github.com/lewis6991/gitsigns.nvim", version = "68ba77c0a12f4b9527fa74fb6be9a34358a88bf3" },
    { src = "https://github.com/neovim/nvim-lspconfig", version = "06aa01dd2fbc5ae0b0da17789c04d1a2c793e731" },
    { src = "https://github.com/nvim-treesitter/nvim-treesitter", version = "d3b72927d068ca6d30a7e2abf2eea660a14414a9" },
    { src = "https://github.com/nvim-treesitter/nvim-treesitter-textobjects", version = "5c7b0263797dfd1bd6202f2b219f3b53a80b2187" },
    { src = "https://github.com/stevearc/conform.nvim", version = "016802de402556da54c36bd7359b441266b01cdd" },
}, { confirm = false })

vim.cmd.colorscheme("catppuccin-mocha")

local pick = require("mini.pick")
local extra = require("mini.extra")
pick.setup()
extra.setup()

local pickers = {
    files = pick.builtin.files,
    grep = pick.builtin.grep_live,
    buffers = pick.builtin.buffers,
    recent = extra.pickers.oldfiles,
    help = pick.builtin.help,
}

-- Reopen on the selected source, carrying over the query and original project.
local function find_anything(source)
    local query
    local cwd = vim.fn.getcwd()
    local mappings = {
        scroll_down = "<PageDown>",
        scroll_up = "<PageUp>",
        move_start = "",
        scroll_left = "",
    }
    for key, target in pairs({
        ["<C-f>"] = "files", ["<C-g>"] = "grep", ["<C-b>"] = "buffers",
        ["<C-o>"] = "recent", ["<C-h>"] = "help",
    }) do
        mappings[target] = {
            char = key,
            func = function()
                source, query = target, pick.get_picker_query()
                return true
            end,
        }
    end
    while source do
        local current = source
        source = nil
        if query then
            local previous = query
            vim.api.nvim_create_autocmd("User", {
                pattern = "MiniPickStart",
                once = true,
                callback = function() pick.set_picker_query(previous) end,
            })
        end
        pickers[current](nil, { mappings = mappings, source = { cwd = cwd } })
    end
end

for suffix, source in pairs({ f = "files", g = "grep", b = "buffers", r = "recent" }) do
    vim.keymap.set("n", "<leader>f" .. suffix, function() find_anything(source) end,
        { desc = "Find " .. source })
end

local gitsigns = require("gitsigns")
gitsigns.setup({
    on_attach = function(buffer)
        for suffix, action in pairs({
            s = "stage_hunk", r = "reset_hunk", b = "blame_line", p = "preview_hunk",
        }) do
            vim.keymap.set("n", "<leader>g" .. suffix, gitsigns[action],
                { buffer = buffer, desc = "Git " .. action:gsub("_", " ") })
        end
        vim.keymap.set("n", "]h", function() gitsigns.nav_hunk("next") end,
            { buffer = buffer, desc = "Next Git hunk" })
        vim.keymap.set("n", "[h", function() gitsigns.nav_hunk("prev") end,
            { buffer = buffer, desc = "Previous Git hunk" })
    end,
})

require("nvim-treesitter-textobjects").setup({ move = { set_jumps = true } })
local select_object = require("nvim-treesitter-textobjects.select").select_textobject
local move_object = require("nvim-treesitter-textobjects.move")
for key, object in pairs({ f = "function", c = "class" }) do
    for prefix, scope in pairs({ a = "outer", i = "inner" }) do
        vim.keymap.set({ "x", "o" }, prefix .. key, function()
            select_object("@" .. object .. "." .. scope, "textobjects")
        end, { desc = object .. " (" .. scope .. ")" })
    end
    vim.keymap.set({ "n", "x", "o" }, "]" .. key, function()
        move_object.goto_next_start("@" .. object .. ".outer", "textobjects")
    end, { desc = "Next " .. object })
    vim.keymap.set({ "n", "x", "o" }, "[" .. key, function()
        move_object.goto_previous_start("@" .. object .. ".outer", "textobjects")
    end, { desc = "Previous " .. object })
end

local formatters = {
    javascript = { "prettier" },
    javascriptreact = { "prettier" },
    typescript = { "prettier" },
    typescriptreact = { "prettier" },
    yaml = { "prettier" },
    toml = { "taplo" },
    rust = { "rustfmt" },
    dart = { "dart_format" },
    swift = { "swift" },
}
local function via_mise(command)
    return {
        command = "mise",
        prepend_args = { "x", "--", command },
        cwd = function(_, ctx) return ctx.dirname end,
    }
end

require("conform").setup({
    formatters_by_ft = formatters,
    formatters = {
        rustfmt = via_mise("rustfmt"),
        dart_format = via_mise("dart"),
        swift = via_mise("swift"),
    },
    format_on_save = function(buf)
        if vim.bo[buf].buftype == "" and formatters[vim.bo[buf].filetype] then
            return { timeout_ms = 3000, lsp_format = "fallback" }
        end
    end,
})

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

local palette = require("catppuccin.palettes").get_palette("mocha")
vim.api.nvim_set_hl(0, "StatusLine", { fg = palette.text, bg = palette.surface0 })
vim.api.nvim_set_hl(0, "PawletteStatusMode", { fg = palette.base, bg = palette.mauve, bold = true })
vim.api.nvim_set_hl(0, "PawletteStatusBranch", { fg = palette.blue, bg = palette.surface0 })
vim.api.nvim_set_hl(0, "PawletteStatusError", { fg = palette.red, bg = palette.surface0 })
vim.api.nvim_set_hl(0, "PawletteStatusWarn", { fg = palette.yellow, bg = palette.surface0 })
vim.api.nvim_set_hl(0, "PawletteStatusPosition", { fg = palette.base, bg = palette.blue, bold = true })

local mode_names = {
    n = "NORMAL", i = "INSERT", v = "VISUAL", V = "V-LINE", ["\22"] = "V-BLOCK",
    s = "SELECT", S = "SELECT", ["\19"] = "SELECT", R = "REPLACE",
    c = "COMMAND", t = "TERMINAL", r = "PROMPT", ["!"] = "SHELL",
}

function _G.PawletteStatusline()
    local win = vim.g.statusline_winid or 0
    local buf = vim.api.nvim_win_get_buf(win)
    local width = vim.o.columns
    local mode = mode_names[vim.api.nvim_get_mode().mode:sub(1, 1)] or "NORMAL"
    local left = { "%#PawletteStatusMode# " .. mode .. " %* %(%m%r%h%w %)%<" }

    local branch = vim.b[buf].gitsigns_head
    if width >= 50 and branch and branch ~= "" then
        local label = vim.fn.strcharpart(branch, 0, 22)
        if label ~= branch then
            label = label .. "…"
        end
        left[#left + 1] = "%#PawletteStatusBranch#" .. label:gsub("%%", "%%%%") .. "%*  "
    end
    left[#left + 1] = "%f"

    local right = {}
    local counts = vim.diagnostic.count(buf)
    local errors = counts[vim.diagnostic.severity.ERROR] or 0
    local warnings = counts[vim.diagnostic.severity.WARN] or 0
    if errors > 0 then
        right[#right + 1] = "%#PawletteStatusError#E:" .. errors .. "%*"
    end
    if warnings > 0 then
        right[#right + 1] = "%#PawletteStatusWarn#W:" .. warnings .. "%*"
    end
    if width >= 60 then
        right[#right + 1] = "%y %P"
    end
    right[#right + 1] = "%#PawletteStatusPosition# %l:%v %*"
    return table.concat(left) .. " %=" .. table.concat(right, " ")
end

vim.opt.statusline = "%!v:lua.PawletteStatusline()"
vim.api.nvim_set_hl(0, "Visual", { fg = "#fff5ff", bg = "#584365" })
