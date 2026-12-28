#!/bin/sh
cd "$(dirname "$0")" || exit
exec python3 apphouse.py
