#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# Copyright (c) 2018 The ungoogled-chromium Authors. All rights reserved.
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.
"""
ungoogled-chromium packaging script for Microsoft Windows
"""

import sys
if sys.version_info.major < 3:
    raise RuntimeError('Python 3 is required for this script.')

import argparse
import os
import platform
import re
from pathlib import Path
import shutil

sys.path.insert(0, str(Path(__file__).resolve().parent / 'ungoogled-chromium' / 'utils'))
import filescfg
from _common import ENCODING, get_chromium_version
sys.path.pop(0)

def _get_release_revision():
    revision_path = Path(__file__).resolve().parent / 'ungoogled-chromium' / 'revision.txt'
    return revision_path.read_text(encoding=ENCODING).strip()

def _get_packaging_revision():
    revision_path = Path(__file__).resolve().parent / 'revision.txt'
    return revision_path.read_text(encoding=ENCODING).strip()

_cached_target_cpu = None

def _get_target_cpu(build_outputs):
    global _cached_target_cpu
    if not _cached_target_cpu:
        with open(build_outputs / 'args.gn', 'r') as f:
            args_gn_text = f.read()
            for cpu in ('x64', 'x86', 'arm64'):
                if f'target_cpu="{cpu}"' in args_gn_text:
                    _cached_target_cpu = cpu
                    break
    assert _cached_target_cpu
    return _cached_target_cpu

_cached_cpu_target = None

def _get_cpu_target(build_outputs):
    global _cached_cpu_target
    if _cached_cpu_target is None:
        _cached_cpu_target = ''
        with open(build_outputs / 'args.gn', 'r', encoding=ENCODING) as f:
            for line in f:
                match = re.match(r'\s*chrome_cpu_target\s*=\s*"([^"]*)"', line)
                if match:
                    _cached_cpu_target = match.group(1)
                    break
    return _cached_cpu_target

_cached_cpu_tune = None

def _get_cpu_tune(build_outputs):
    global _cached_cpu_tune
    if _cached_cpu_tune is None:
        _cached_cpu_tune = ''
        with open(build_outputs / 'args.gn', 'r', encoding=ENCODING) as f:
            for line in f:
                match = re.match(r'\s*chrome_cpu_tune\s*=\s*"([^"]*)"', line)
                if match:
                    _cached_cpu_tune = match.group(1)
                    break
    return _cached_cpu_tune

def _get_arch_tag(build_outputs):
    arch = _get_target_cpu(build_outputs)
    cpu_target = _get_cpu_target(build_outputs)
    if cpu_target:
        cpu_target = re.sub(r'[^A-Za-z0-9._-]+', '_', cpu_target)
        arch = '{}_{}'.format(arch, cpu_target)
    else:
        cpu_tune = _get_cpu_tune(build_outputs)
        if cpu_tune:
            cpu_tune = re.sub(r'[^A-Za-z0-9._-]+', '_', cpu_tune)
            arch = '{}_{}_mtune'.format(arch, cpu_tune)
    return arch

def main():
    """Entrypoint"""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        '--cpu-arch',
        metavar='ARCH',
        default=platform.architecture()[0],
        choices=('64bit', '32bit', 'arm'),
        help=('Filter build outputs by a target CPU. '
              'This is the same as the "arch" key in FILES.cfg. '
              'Default (from platform.architecture()): %(default)s'))
    args = parser.parse_args()

    build_outputs = Path('build/src/out/Default')

    arch_tag = _get_arch_tag(build_outputs)

    shutil.copyfile('build/src/out/Default/mini_installer.exe',
        'build/ungoogled-chromium_{}-{}.{}_installer_{}.exe'.format(
            get_chromium_version(), _get_release_revision(),
            _get_packaging_revision(), arch_tag))

    timestamp = None
    try:
        with open('build/src/build/util/LASTCHANGE.committime', 'r') as ct:
            timestamp = int(ct.read())
    except FileNotFoundError:
        pass

    output = Path('build/ungoogled-chromium_{}-{}.{}_windows_{}.zip'.format(
        get_chromium_version(), _get_release_revision(),
        _get_packaging_revision(), arch_tag))

    excluded_files = set([
        Path('mini_installer.exe'),
        Path('mini_installer_exe_version.rc'),
        Path('setup.exe'),
        Path('chrome.packed.7z'),
    ])
    files_generator = filescfg.filescfg_generator(
        Path('build/src/chrome/tools/build/win/FILES.cfg'),
        build_outputs, args.cpu_arch, excluded_files)
    filescfg.create_archive(
        files_generator, tuple(), build_outputs, output, timestamp)

if __name__ == '__main__':
    main()
