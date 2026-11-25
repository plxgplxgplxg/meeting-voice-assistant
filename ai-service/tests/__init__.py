"""Test package.

A developer's ``.env`` may select production or mock engines. The environment is forced here,
before any ``app`` module reads its settings, so tests never inherit it.
"""

import os

os.environ["ENVIRONMENT"] = "test"
