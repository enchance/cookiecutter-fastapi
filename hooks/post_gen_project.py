#!/bin/bash/env python

import subprocess, sys


def main():
    cmd = 'git init'
    subprocess.run(cmd.split())

    cmd = 'uv init'
    subprocess.run(cmd.split())
    cmd = 'uv venv'
    subprocess.run(cmd.split())


if __name__ == "__main__":
    main()
    sys.exit(0)
