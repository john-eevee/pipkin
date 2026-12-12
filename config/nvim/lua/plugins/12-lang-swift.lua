return {
  {
    "nvim-treesitter/nvim-treesitter",
    opts = { parsers = { "swift" } },
  },
  {
    "stevearc/conform.nvim",
    opts = {
      formatters_by_ft = { swift = { "swift" } },
      formatters = {
        swift = {
          command = "mise",
          prepend_args = { "x", "--", "swift" },
          cwd = function(_, ctx) return ctx.dirname end,
        },
      },
    },
  },
}
