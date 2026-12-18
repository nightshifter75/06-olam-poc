syntax on
filetype plugin indent on
autocmd FileType yaml,yml setlocal ai ts=2 sw=2 et
set number
set cursorcolumn
set ruler
set expandtab
set tabstop=2
set shiftwidth=2
set incsearch
set hlsearch
highlight ExtraWhitespace ctermbg=red guibg=red
match ExtraWhitespace /\s\+$/
