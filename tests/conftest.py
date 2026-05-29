import pytest
import os
import sys
import gc
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))


@pytest.fixture
def db():
    from app.database import DatabaseHelper
    helper = DatabaseHelper(":memory:")
    helper.initialize()
    yield helper
    gc.collect()
