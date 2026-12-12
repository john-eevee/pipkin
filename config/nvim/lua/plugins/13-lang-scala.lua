-- Scala language support through Metals.
return {
  {
    "nvim-treesitter/nvim-treesitter",
    opts = { parsers = { "scala" } },
  },

  {
    "scalameta/nvim-metals",
    ft = { "scala", "sbt" },
    dependencies = { "nvim-lua/plenary.nvim" },
    opts = function()
      local metals_config = require("metals").bare_config()
      metals_config.capabilities = require("blink.cmp").get_lsp_capabilities()
      return metals_config
    end,
    config = function(plugin, metals_config)
      vim.opt_global.shortmess:remove("F")
      local group = vim.api.nvim_create_augroup("nvim-metals", { clear = true })
      vim.api.nvim_create_autocmd("FileType", {
        pattern = plugin.ft,
        callback = function()
          require("metals").initialize_or_attach(metals_config)
        end,
        group = group,
      })
    end,
  },
}
