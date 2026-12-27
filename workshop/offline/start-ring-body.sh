#!/bin/sh
cd "$(dirname "$0")"
exec python3 ring_body_demo.py "$@"
