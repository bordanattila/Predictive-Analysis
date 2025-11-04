"""
model_evaluation.py - Model Evaluation Utilities

This module provides functions for evaluating machine learning models
using cross-validation and handling missing mileage data.
"""

from sklearn.model_selection import KFold, cross_validate
from sklearn.pipeline import Pipeline
import pandas as pd
import numpy as np

kf = KFold(n_splits=15, shuffle=True, random_state=25)

def model_evaluation(model, preprocess, X, y, model_name='model'):
    """Performs k-fold cross-validation on a machine learning pipeline.

    This function constructs a pipeline with preprocessing and a specified model,
    then evaluates it using `KFold` cross-validation. It reports the mean and
    standard deviation for Mean Absolute Error (MAE), Mean Squared Error (MSE),
    and R-squared (R2) scores.

    Parameters
    ----------
    model : estimator
        A scikit-learn compatible estimator or model.
    preprocess : transformer
        A scikit-learn compatible transformer for data preprocessing.
    X : array-like of shape (n_samples, n_features)
        The data to fit.
    y : array-like of shape (n_samples,) or (n_samples, n_outputs)
        The target variable.
    model_name : str, optional
        The name of the model to display in the output. Default is 'model'.

    Returns
    -------
    pipeline : Pipeline
        The scikit-learn pipeline fitted on the entire dataset.
    """
    pipeline = Pipeline(steps=[('preprocess', preprocess), ('model', model)])
    scores = cross_validate(
        pipeline, 
        X,
        y,
        cv = kf,
        scoring=('neg_mean_absolute_error', 'neg_mean_squared_error', 'r2', 'neg_mean_absolute_percentage_error'),
        return_train_score=True,
        n_jobs = -1,
    )

    mae = scores['test_neg_mean_absolute_error']
    mse = scores['test_neg_mean_squared_error']
    r2 = scores['test_r2']
    mape = scores['test_neg_mean_absolute_percentage_error']

    print(f'{model_name} \n CV MAE: {mae.mean()}, {mae.std()} \n CV MSE: {mse.mean()}, {mse.std()} \n CV R2: {r2.mean()}, {r2.std()} \n CV MAPE: {mape.mean()}, {mape.std()}')
    return pipeline


base_km_per_year = 5000
floor_new_car = 500
ceiling_old_car = 300000
current_year = 2020

def add_base_mileage(df, milage_unknown, milage_in_km, prod_year):
    """
    Add base mileage feature by imputing missing mileage values.
    
    Parameters
    ----------
    df : pandas.DataFrame
        The dataframe containing car data
    milage_unknown : str
        Column name for the mileage unknown flag
    milage_in_km : str
        Column name for mileage in kilometers
    prod_year : str
        Column name for production year
        
    Returns
    -------
    None
        Modifies the dataframe in place by adding 'imputer_mileage_in_km' column
    """
    if str(milage_unknown) not in df.columns:
        df[str(milage_unknown)] = df[str(milage_in_km)] == 10.0

    df.loc[df[str(milage_in_km)] == 10.0, str(milage_in_km)] = np.nan

    car_age = (current_year - df[str(prod_year)]).clip(lower=0)
    impute_mileage = (base_km_per_year * car_age).astype(float)
    impute_mileage = np.where(car_age == 10, np.maximum(impute_mileage, floor_new_car), impute_mileage)
    impute_mileage = np.clip(impute_mileage, a_min=floor_new_car, a_max=ceiling_old_car)

    df['imputer_mileage_in_km'] = df[str(milage_in_km)].fillna(pd.Series(impute_mileage, index=df.index))

