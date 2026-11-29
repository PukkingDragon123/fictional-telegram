#!/bin/sh
# The Bear Must Eat: Linux launcher (the Steam launch option points here).
# Chromium's setuid sandbox helper can't work from a Steam depot, so start without it.
DIR="$(cd "$(dirname "$0")" && pwd)"
exec "$DIR/TheBearMustEat" --no-sandbox "$@"
