#!/bin/bash
# Obsidian Sync headless CLI (`ob`), pinned, into ~/.local/bin. Needs the node module.
set -e

NODE_BIN="$(brew --prefix node@22)/bin"
export PATH="$NODE_BIN:$PATH"
npm install -g --prefix "$HOME/.local" obsidian-headless@0.0.14
