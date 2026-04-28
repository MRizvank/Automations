import os
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options

from core.webdriver_utils import create_driver as create_driver_core

def create_driver(headless=True, download_dir=None):
    """Utility to create a selenium driver with standard settings."""
    return create_driver_core(headless=headless, download_dir=download_dir)
