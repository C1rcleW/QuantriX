"""Code exporters package.

Importing this package registers the built-in exporter languages and their
per-method handlers through the SPI registry.
"""

from quantrix.dag.exporters.python import export_python
from quantrix.dag.exporters.r import export_r
from quantrix.dag.exporters.syntax import export_syntax
from quantrix.spi import register_exporter

register_exporter("python", export_python)
register_exporter("r", export_r)
register_exporter("syntax", export_syntax)
register_exporter("spss", export_syntax)

__all__ = ["export_python", "export_r", "export_syntax"]
