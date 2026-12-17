#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 -B -X utf8 probe.py diagnose --example
python3 -B -X utf8 probe.py check templates/report.json
python3 -B -X utf8 probe.py grade templates/boundary.json templates/answers.json
echo 'OFFLINE DEMO OK'
