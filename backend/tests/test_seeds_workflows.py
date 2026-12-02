"""Legacy SQL workflow tests deferred until a MongoDB test database is configured."""

import pytest

pytest.skip("MongoDB test database is not configured", allow_module_level=True)
