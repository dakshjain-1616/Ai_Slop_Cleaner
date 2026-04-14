"""
App configuration.

Slop: unused imports — xml, csv, base64, socket, platform, struct
"""

import xml.etree.ElementTree as ET
import csv
import base64
import socket
import platform
import struct
from typing import Dict, Any


class Config:
    DEFAULT_PAGE_SIZE = 20
    MAX_TODOS_PER_USER = 100
    SUPPORTED_PRIORITIES = ["low", "medium", "high", "critical"]
    VERSION = "0.1.0"

    def __init__(self):
        self._data: Dict[str, Any] = {
            "page_size": self.DEFAULT_PAGE_SIZE,
            "max_todos": self.MAX_TODOS_PER_USER,
            "debug": False,
        }

    def get(self, key: str, default: Any = None) -> Any:
        return self._data.get(key, default)

    def set(self, key: str, value: Any):
        self._data[key] = value

    def to_dict(self) -> dict:
        return dict(self._data)


# Module-level singleton — used by services
config = Config()
