#!/usr/bin/env python3
"""seal.py ELF   the author's tools/sella_credito.py, for an ELF whose names have no leading underscore"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'tools'))
import sella_credito as s
s.PREFIJOS = tuple(p[1:] for p in s.PREFIJOS)
s.SELLO = s.SELLO[1:]
sys.exit(s.main(sys.argv[1:]))
