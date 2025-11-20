"""
Pacote principal da automação BuscaJobs para LinkedIn.
"""

from .config import BotConfig, SearchCriteria, load_config
from .bot import LinkedInJobBot

__all__ = [
    "BotConfig",
    "LinkedInJobBot",
    "SearchCriteria",
    "load_config",
]

__version__ = "0.1.0"
