"""Makes the package and tests/ importable for the tests."""
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.append(ROOT)
