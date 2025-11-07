"""Scraper module for the Recruitment Assistant application."""

from .factory import ScraperFactory
from .base import BaseScraper
from .telegram import TelegramScraper

__all__ = ["ScraperFactory", "BaseScraper", "TelegramScraper"]
