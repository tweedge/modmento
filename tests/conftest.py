"""Test configuration: put the flat src/ directory on the import path so tests
can import config, utilities, and daemon as top-level modules."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
