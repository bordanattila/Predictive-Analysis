# Car Price Prediction Model - Streamlit App

This Streamlit application provides an interactive UI for the car price prediction model.

## Features

- **Model Info**: View model architecture and features
- **Predict Price**: Interactive form to predict car prices
- **Feature Importance**: Visualize which features are most important
- **Model Performance**: View performance metrics and visualizations

## Installation

1. Install required packages:
```bash
pip install -r ../requirements.txt
```

## Running the App

From the Project directory, run:

```bash
streamlit run model/app.py
```

Or from the model directory:

```bash
cd model
streamlit run app.py
```

The app will open in your default web browser at `http://localhost:8501`

## Usage

1. **Model Training**: The model is automatically trained when you first run the app
2. **Price Prediction**: Use the "Predict Price" page to enter car details and get price predictions
3. **Analysis**: Explore feature importance and model performance using the respective pages

## Model Details

- **Algorithm**: Random Forest Regressor
- **Parameters**:
  - n_estimators: 500
  - max_depth: None (unlimited)
  - min_samples_leaf: 1
  - random_state: 25

## Features Used

**Numeric Features**: prod_year, engine_volume, cylinders, airbags, mileage_in_km, age, km_per_year, doors

**Categorical Features**: manufacturer, model, category, leather_interior, fuel_type, gear_box_type, drive_wheels, wheel, color, turbo

**Special Features**: mileage_unknown

