# -*- coding: utf-8 -*-
"""Добавляет configs/xvm/python в sys.path (для своих модулей; без обязательного import)."""
from __future__ import print_function

import os
import sys

_py = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'python'))
if _py not in sys.path:
    sys.path.insert(0, _py)
