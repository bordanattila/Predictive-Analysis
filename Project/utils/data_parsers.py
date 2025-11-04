"""
data_parsers.py - Data Parsing Utilities

This module provides parsing functions for cleaning and normalizing
car data columns such as boolean values, engine volumes, and mileage.
"""

import re
import numpy as np


def parse_boolean(interior):
    """
    Parse boolean values from string representations.
    
    Args:
        interior: String value to parse (typically 'yes' or 'no')
    
    Returns:
        bool: True if 'yes', False otherwise
    """
    interior_value = str(interior).strip().lower()
    if interior_value == 'yes':
        return True
    return False


def parse_engine_volume(eng_vol):
    """
    Parse engine volume and turbo flag from string representation.
    
    Args:
        eng_vol: String containing engine volume (e.g., '3.0', '2.0 Turbo')
    
    Returns:
        tuple: (volume, turbo) where volume is float and turbo is bool
    """
    engine_vol = str(eng_vol).strip().lower()
    turbo = 'turbo' in engine_vol
    reg_match = re.search(r'(\d+(?:\.\d+)?)', engine_vol)
    volume = float(reg_match.group(1)) if reg_match else np.nan
    return volume, turbo


def parse_mileage(mi):
    """
    Extract numeric km value from mileage string.
    
    Args:
        mi: Mileage column value (string format like '192000 km')
    
    Returns:
        int: Numeric mileage value in kilometers
    """
    km_string = str(mi).strip().lower()
    reg_match = re.search(r'(\d+(?:\.\d+)?)', km_string)
    km_value = int(reg_match.group(1))
    return km_value

