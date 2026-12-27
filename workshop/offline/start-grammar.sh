#!/bin/sh
cd "$(dirname "$0")"
exec python3 grammar.py demo --seeds 20
