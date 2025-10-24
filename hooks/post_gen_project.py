#!/bin/bash/env python

import subprocess


def main():
    cmd = 'uv init'
    subprocess.run(cmd.split())

    cmd = 'git init'
    subprocess.run(cmd.split())

    if '{{ cookiecutter.create_venv.lower() }}' == 'y':
        cmd = 'uv venv && source .venv/bin/activate'
        subprocess.run(cmd.split())


if __name__ == "__main__":
    main()
