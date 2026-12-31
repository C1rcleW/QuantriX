"""Built-in file readers registered through the SPI registry."""

from __future__ import annotations

from quantrix.data.readers.csv import CsvReader
from quantrix.data.readers.sav import SpssReader
from quantrix.spi import register_reader


def register_builtin_readers() -> None:
    register_reader([".sav", ".zsav"], SpssReader())
    register_reader([".csv", ".tsv", ".txt"], CsvReader())


__all__ = ["register_builtin_readers"]
