"""
Utilities Package
Common utilities for configuration, logging, and metrics
"""

from .config import config, Config
from .logger import get_logger, setup_logger
from .metrics import metrics_calculator, MetricsCalculator

__all__ = [
    'config',
    'Config',
    'get_logger',
    'setup_logger',
    'metrics_calculator',
    'MetricsCalculator'
]
def something():
    print("This is working!")
