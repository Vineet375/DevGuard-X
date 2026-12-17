"""Profile selection is deterministic, independent of repository configuration."""

from pathlib import PurePosixPath
from typing import Literal

Profile = Literal["full", "application", "tests", "fixtures"]
CONFIG = "python-v2"


def group(path):
    file = PurePosixPath(path.lower())
    if file.parts[0] == "demo":
        return "fixtures"
    if (
        {"test", "tests"} & set(file.parts[:-1])
        or file.name.startswith(("test_", "tests_"))
        or file.name.endswith("_test.py")
        or file.name in {"conftest.py", "tests.py", "test.py"}
    ):
        return "tests"
    return "application"


def selected(path, profile):
    return profile == "full" or group(path) == profile
