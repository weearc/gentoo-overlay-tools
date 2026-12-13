# Native Fish completion for GTO; paths use Fish's normal file completion.
function __gto_candidates
    set -l tokens (commandline -opc)
    set -e tokens[1]
    set -l current (commandline -ct)
    if not set -q current[1]
        set current ""
    end
    command gto _complete -- $tokens "$current" 2>/dev/null
end
complete -c gto -a '(__gto_candidates)'
