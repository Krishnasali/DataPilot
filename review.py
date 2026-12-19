"""Command-line adapter for GitHub Actions annotations."""
import argparse
from pathlib import Path
import sys

from engine import inspect_sources, decode


def escape(value):
    return str(value).replace('%','%25').replace('\r','%0D').replace('\n','%0A').replace(',','%2C').replace(':','%3A')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('paths',nargs='+',type=Path)
    parser.add_argument('--fail-on-findings',action='store_true')
    args=parser.parse_args()
    sources=[(str(p),decode(p.read_bytes())) for p in args.paths]
    issues,functions=inspect_sources(sources)
    for name,line,rule,message in issues:
        print(f'::warning file={escape(name)},line={line},title={rule}::{escape(message)}')
    print(f'{len(functions)} functions, {len(issues)} findings')
    return int(bool(issues) and args.fail_on_findings)


if __name__=='__main__':
    sys.exit(main())
