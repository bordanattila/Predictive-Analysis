import numpy as np

current_year = 2020

def calculate_car_age(df, prod_year):
    age = current_year - df[str(prod_year)]
    age = np.where(age == 0, age + 1, age)
    df['age'] = age


def calculate_km_per_year(df, mileage_in_km, age):
    df['km_per_year'] = (df[str(mileage_in_km)] // df[str(age)]).astype('Int64')
    df['mi_per_year'] = (df['km_per_year'] * 0.6213).round().astype('Int64')