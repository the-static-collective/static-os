# STATIC OS

A project-owned, Linux-based computational habitat for the Static Collective.

**Status:** GENESIS 001 / bootstrap under review. This repository does not yet contain a verified bootable ISO or installed OS.

The distribution integrates independently governed organs without absorbing their identity or authority. Debian supplies the kernel, boot, packages, and hardware support; STATIC OS owns its image composition, HOUSE session entry, provenance manifest, test gates, and operator documentation.

**Non-collapses:** installed != ready; discovered != authorized; build receipt != boot proof; image != installed persistence; candidate != admitted; source SHA != reproducible package closure.

See the GENESIS-001 proposal branch and PR for the executable first slice. Until its image and boot gates are run, claims of a working STATIC OS are premature.

## Make an offline tool

[Open CarpCrater 002](carpcrater/CarpCrater-002.html) and choose **Download raw file**. Open that file in a browser. No ZIP, accounts, server or package install are needed for the workshop. Teach it a text operation with examples, keep a matching tool, then combine it with other operations. The [walkthrough](docs/CarpCrater-002.md) covers saving the workshop and building a local Python app through Living Ark.

## Rebuild the workshop in a Linux guest

[Resurrection 003](docs/Resurrection-003.md) adds a Static OS tab to the portable workshop. Use a prepared local seed to build an x86-64 Linux startup image, boot it with no guest network or attached drive, and recover a second image made by the guest. The test switches between Humkin and Library and checks every output byte. This experimental console uses a supplied Linux kernel. It is separate from the Genesis desktop and installer work.

## Build Linux and musl, then fork a recipe

[MoonKarp 004](docs/Resurrection-004.md) builds a small x86-64 kernel and C runtime from pinned local source. The booted console can inspect its hardware, compose a native tool and export a descendant. Follow the guide to reproduce the four boots or carry a build receipt between prepared workshops.
