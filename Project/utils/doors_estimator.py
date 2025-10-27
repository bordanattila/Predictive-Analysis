"""
helper.py - Used Car Data Processing Utilities

This module provides helper functions for cleaning and estimating missing
data in used car datasets, with support for global brands.
"""

import pandas as pd
import numpy as np
import re


def estimate_doors(df, door_col='doors', category_col='category', 
                   make_col='manufacturer', model_col='model',
                   output_col=None, inplace=False):
    """
    Parse and estimate door counts for used car data.
    
    Handles unusual formats like '04-May', '02-Mar', '>5' and estimates
    missing values based on category, make, and model. Supports global
    brands including European, Japanese, Russian, and American manufacturers.
    
    Parameters:
    -----------
    df : pandas.DataFrame
        The dataframe containing car data
    door_col : str, default 'doors'
        Name of the doors column to process
    category_col : str, default 'Category'
        Name of the category/body style column
    make_col : str, default 'Manufacturer'
        Name of the manufacturer/make column
    model_col : str, default 'Model'
        Name of the model column
    output_col : str, optional
        Name for the output column. If None, replaces the original door_col.
        Set to a different name (e.g., 'doors_clean') to preserve original.
    inplace : bool, default False
        If True, modify df in place. If False, return a copy.
    
    Returns:
    --------
    pandas.DataFrame
        DataFrame with cleaned door counts as integers
        
    Examples:
    ---------
    >>> # Replace the doors column
    >>> df = estimate_doors(df)
    
    >>> # Create a new column, keep original
    >>> df = estimate_doors(df, output_col='doors_clean')
    
    >>> # Custom column names
    >>> df = estimate_doors(df, door_col='Doors', category_col='Body_Type',
    ...                    make_col='Make', model_col='Model_Name')
    """
    if not inplace:
        df = df.copy()
    
    # Determine output column name
    if output_col is None:
        output_col = door_col
        preserve_original = False
    else:
        preserve_original = True
    
    # Parse existing door values
    df['_doors_parsed'] = df[door_col].apply(_parse_door_value)
    
    # Identify rows that need estimation
    missing_mask = df['_doors_parsed'].isna()
    n_missing = missing_mask.sum()
    
    if n_missing > 0:
        print(f"Estimating {n_missing} missing door counts...")
        
        # Estimate based on category
        df.loc[missing_mask, '_doors_estimated'] = df.loc[missing_mask, category_col].apply(
            _estimate_doors_by_category
        )
        
        # Refine estimates using make/model
        for idx in df[missing_mask].index:
            make = df.loc[idx, make_col] if make_col in df.columns else None
            model = df.loc[idx, model_col] if model_col in df.columns else None
            category = df.loc[idx, category_col]
            base_estimate = df.loc[idx, '_doors_estimated']
            
            refined = _refine_door_estimate(make, model, category, base_estimate)
            df.loc[idx, '_doors_estimated'] = refined
        
        # Combine parsed and estimated
        df[output_col] = df['_doors_parsed'].fillna(df['_doors_estimated'])
        df.drop(['_doors_parsed', '_doors_estimated'], axis=1, inplace=True)
    else:
        print("No missing door counts found.")
        df[output_col] = df['_doors_parsed']
        df.drop('_doors_parsed', axis=1, inplace=True)
    
    print(f"✓ Door estimation complete. Distribution:")
    print(df[output_col].value_counts().sort_index().to_string())
    
    return df


# ============================================================================
# PRIVATE HELPER FUNCTIONS
# ============================================================================

def _parse_door_value(door_str):
    """Parse unusual door formats to integer."""
    if pd.isna(door_str) or door_str == '':
        return np.nan
    
    door_str = str(door_str).strip()
    
    # Handle >5 format
    if '>' in door_str:
        match = re.search(r'>(\d+)', door_str)
        if match:
            return int(match.group(1))
    
    # Handle XX-Month format (e.g., 04-May, 02-Mar)
    match = re.search(r'(\d+)', door_str)
    if match:
        return int(match.group(1))
    
    return np.nan


def _estimate_doors_by_category(category):
    """Estimate door count based on vehicle category."""
    category_door_map = {
        'Coupe': 2,
        'Cabriolet': 2,
        'Pickup': 2,
        'Hatchback': 4,
        'Sedan': 4,
        'Limousine': 4,
        'Universal': 4,
        'Jeep': 4,
        'Minivan': 4,
        'Microbus': 4,
        'Goods wagon': 2,
    }
    return category_door_map.get(category, 4)


def _refine_door_estimate(make, model, category, base_estimate):
    """
    Refine door estimate using make/model knowledge.
    Covers global brands: European, Japanese, Russian, and American.
    """
    if pd.isna(make) or pd.isna(model):
        return base_estimate
    
    make = str(make).lower()
    model = str(model).lower()
    
    # ========== 2-DOOR MODELS ==========
    
    # Sports Cars & Coupes
    two_door_sports = [
        'corvette', 'camaro', 'mustang', 'challenger',
        '911', 'boxster', 'cayman', 'z4', 'slk', 'slc', 'tt', 'r8',
        'gt-r', 'gtr', '370z', '350z', 'mx-5', 'miata', 'rx-7', 'rx-8',
        'giulietta', 'brera', 'spider', '458', '488', 'f430', 'california',
        'gallardo', 'huracan', 'aventador',
        'elise', 'exige', 'evora', 'db9', 'db11', 'vantage',
        'm2', 'm4', 'i8', 'sls', 'amg gt', 'brz',
    ]
    
    # Small/City Cars
    two_door_small = [
        'mini', 'cooper', 'fiat 500', '500', 'smart', 'fortwo',
        'up!', 'up', 'aygo', 'c1', '107', '108', 'ka',
    ]
    
    # Classic 2-doors
    two_door_classic = [
        'lada 2101', 'lada 2102', 'moskvich 412', 'moskvich 408',
        'beetle', 'käfer', 'golf mk1', 'polo mk1'
    ]
    
    # 2-door SUVs
    two_door_suvs = ['wrangler', 'jimny', 'samurai']
    
    all_two_door = two_door_sports + two_door_small + two_door_classic + two_door_suvs
    
    for keyword in all_two_door:
        if keyword in model:
            if 'wrangler' in model and 'unlimited' in model:
                return 4
            return 2
    
    # ========== 4-DOOR MODELS ==========
    
    # 4-door Pickups
    four_door_pickups = [
        'f-150', 'f-250', 'f-350', 'silverado', 'sierra', 'ram 1500',
        'ram 2500', 'tundra', 'titan', 'ranger', 'colorado', 'tacoma',
        'gladiator', 'hilux', 'navara', 'd-max', 'l200', 'triton',
        'ridgeline', 'amarok', 'x-class'
    ]
    
    # Russian vehicles
    russian_four_door = [
        'lada 2107', 'lada 2105', 'lada 2106', 'lada samara', 'lada priora',
        'lada granta', 'lada vesta', 'lada kalina',
        'vaz 2101', 'vaz 2103', 'vaz 2105', 'vaz 2106', 'vaz 2107',
        'moskvich 2140', 'moskvich 2141', 'moskvich aleko',
        'uaz patriot', 'uaz hunter', '469', 'volga'
    ]
    
    # Japanese sedans/wagons
    japanese_four_door = [
        'camry', 'corolla', 'accord', 'civic', 'mazda3', 'mazda6',
        'impreza', 'legacy', 'outback', 'forester', 'rav4', 'cr-v',
        'altima', 'maxima', 'sentra', 'versa'
    ]
    
    # European sedans/wagons
    european_four_door = [
        '3 series', '5 series', '7 series', 'a3', 'a4', 'a6', 'a8',
        'c-class', 'e-class', 's-class', 'passat', 'jetta', 'golf',
        'octavia', 'superb', 'insignia', 'mondeo', 'focus', 'vectra',
        'astra', 'corsa', '308', '508', 'megane', 'laguna', 'clio',
        'giulia', '159', '156', '155', '164', '166'
    ]
    
    all_four_door = four_door_pickups + russian_four_door + japanese_four_door + european_four_door
    
    for keyword in all_four_door:
        if keyword in model:
            return 4
    
    # ========== SPECIAL CASES ==========
    
    # Pickup crew cab detection
    if category == 'Pickup':
        if any(x in model for x in ['crew', 'quad', 'double', 'supercrew', 'extended', 'king cab']):
            return 4
        if make in ['uaz', 'vaz']:
            return 2
    
    # Russian makes
    if make in ['lada', 'vaz', 'moskvich', 'gaz', 'uaz']:
        if category in ['Sedan', 'Universal', 'Jeep']:
            return 4
        elif category in ['Pickup', 'Goods wagon']:
            return 2
    
    # BMW coupe detection
    if make == 'bmw':
        if any(x in model for x in ['coupe', 'cabrio', 'convertible']):
            return 2
        elif any(x in model for x in ['3 series', '5 series', '7 series', 'sedan', 'touring']):
            return 4
    
    # Alfa Romeo
    if make in ['alfa romeo', 'alfa']:
        if any(x in model for x in ['gtv', 'gt', 'spider', 'brera']):
            return 2
    
    # Opel
    if make == 'opel':
        if any(x in model for x in ['astra', 'insignia', 'vectra', 'omega', 'kadett', 'corsa']):
            return 4
    
    # Isuzu
    if make == 'isuzu':
        if 'trooper' in model or 'd-max' in model:
            return 4
    
    # Subaru
    if make == 'subaru':
        if 'brz' in model:
            return 2
        else:
            return 4
    
    return base_estimate