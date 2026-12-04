# Undervisited Radar Entry

This is a ranking program for the "Undervisited Radar" make.fun bounty.

## Algorithm

The program analyzes game snapshots to identify undervisited games with breakout potential. It computes a platform-level median ratio of recent vs early daily visits, then ranks eligible games (under 25,000 visits) by a composite key combining growth momentum, recent visit volume, and session length.

## Usage

The program reads a single `*.in` JSON snapshot file from `/input` (or `MAKEFUN_INPUT_DIR`, or current directory) and writes a `{"ranked": [...]} ` JSON answer to `/output/<basename>.out` (or `MAKEFUN_OUTPUT_DIR`, or current directory).

For testing, set `RADAR_IN` and `RADAR_OUT` environment variables to override input/output directories.