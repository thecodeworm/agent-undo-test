#!/bin/bash
set -eu
cd "$(dirname "$0")"
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_TERMINAL_PROMPT=0

while read -r tool url commit; do
    [[ -n "$tool" ]] || continue
    if [[ -e "$tool" || -L "$tool" ]]; then
        if [[ "$(git -C "$tool" rev-parse HEAD 2>/dev/null)" != "$commit" ]] \
            || [[ -n "$(git -C "$tool" status --porcelain --untracked-files=all)" ]]; then
            echo "$tool already exists and is not a clean checkout of $commit" >&2
            exit 1
        fi
        continue
    fi
    checkout=$(mktemp -d "./.fetch-$tool.XXXXXX")
    trap 'rm -rf -- "$checkout"' EXIT
    git -C "$checkout" init -q
    git -C "$checkout" remote add origin "$url"
    git -C "$checkout" fetch -q --depth=1 origin "$commit"
    git -C "$checkout" -c core.hooksPath=/dev/null checkout -q --detach FETCH_HEAD
    [[ "$(git -C "$checkout" rev-parse HEAD)" == "$commit" ]]
    mv "$checkout" "$tool"
    trap - EXIT
    echo "$tool $commit"
done < tool-versions.txt
