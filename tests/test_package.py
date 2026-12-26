"""Проверка установленного пакета вне исходного дерева и Home Assistant."""

import subprocess
import sys


def test_standalone_import() -> None:
    script = """
import sys
from importlib.metadata import distribution
from importlib.resources import files

import salute_scenarios

assert distribution("salute-scenarios").metadata["Name"] == "salute-scenarios"
assert files(salute_scenarios).joinpath("py.typed").is_file()
assert "custom_components" not in sys.modules
assert "homeassistant" not in sys.modules
"""
    subprocess.run([sys.executable, "-I", "-c", script], check=True)
