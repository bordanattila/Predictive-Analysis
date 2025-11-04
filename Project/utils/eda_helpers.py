"""
eda_helpers.py - EDA Helper Functions

This module provides utility functions for exploratory data analysis,
specifically for calculating car age and mileage statistics.
"""

import numpy as np

current_year = 2020

def calculate_car_age(df, prod_year):
    """
    Calculate car age based on production year.
    
    Parameters
    ----------
    df : pandas.DataFrame
        The dataframe containing car data
    prod_year : str
        Column name for production year
        
    Returns
    -------
    None
        Modifies the dataframe in place by adding 'age' column
    """
    age = current_year - df[str(prod_year)]
    age = np.where(age == 0, age + 1, age)
    df['age'] = age


def calculate_km_per_year(df, mileage_in_km, age):
    """
    Calculate kilometers and miles per year based on mileage and age.
    
    Parameters
    ----------
    df : pandas.DataFrame
        The dataframe containing car data
    mileage_in_km : str
        Column name for mileage in kilometers
    age : str
        Column name for car age
        
    Returns
    -------
    None
        Modifies the dataframe in place by adding 'km_per_year' and 'mi_per_year' columns
    """
    df['km_per_year'] = (df[str(mileage_in_km)] // df[str(age)]).astype('Int64')
    df['mi_per_year'] = (df['km_per_year'] * 0.6213).round().astype('Int64')

