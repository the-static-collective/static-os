#!/bin/sh
cd "$(dirname "$0")"
exec python3 whole_body_demo.py "$@"
