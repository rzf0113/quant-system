"""Indicator registry - import all indicators to register them."""
from . import ma
from . import macd
from . import rsi
from . import bollinger
from . import kdj

from .base import list_indicators, get_indicator
