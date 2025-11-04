# Quick Start Guide - Car Price Prediction App

## 🚀 Getting Started

### 1. Install Dependencies

Make sure you have the required packages installed:

```bash
pip install -r requirements.txt
```

Or install directly:

```bash
pip install streamlit pandas numpy scikit-learn plotly joblib
```

### 2. Run the App

From the Project directory:

```bash
streamlit run model/app.py
```

Or use the convenient script:

```bash
cd model
./run_app.sh
```

Or simply:

```bash
bash model/run_app.sh
```

### 3. Access the App

The app will automatically open in your browser at:

**http://localhost:8501**

## 📖 Features

### Navigation Pages

1. **Model Info**
   - View model architecture and parameters
   - See dataset overview and statistics
   - Explore data visualizations (price distribution, production year, categories)

2. **Predict Price** 🔮
   - Enter car specifications
   - Get instant price predictions
   - See detailed input summary

3. **Feature Importance** 📊
   - Visualize which features are most important
   - Interactive bar chart with top features
   - Detailed importance percentages

4. **Model Performance** 📈
   - View performance metrics (MAE, MAPE, MSE, R²)
   - See actual vs predicted scatter plot
   - Analyze residual distributions

## 🎯 Example Usage

### Predicting Car Price

1. Navigate to "Predict Price" page
2. Fill in car details:
   - Numeric values: Production year, engine volume, cylinders, etc.
   - Categorical: Manufacturer, model, category, fuel type, etc.
3. Click "Predict Price"
4. View the predicted price in USD

### Exploring Features

1. Go to "Feature Importance" page
2. Adjust the slider to see top N features
3. Analyze which characteristics most affect price

### Evaluating Performance

1. Visit "Model Performance" page
2. Check metrics:
   - MAE: Mean Absolute Error
   - MAPE: Mean Absolute Percentage Error
   - R²: Coefficient of determination
3. Examine scatter plots and residual distributions

## 🔧 Troubleshooting

### Data File Not Found

If you get an error about missing data file:

```bash
# Check if data file exists
ls eda/cars_price_limit.csv

# The file should be in the eda directory
```

### Port Already in Use

If port 8501 is already in use:

```bash
streamlit run model/app.py --server.port 8502
```

### Module Not Found

Make sure you're using a Python environment with required packages:

```bash
# Create virtual environment
python -m venv venv

# Activate it
source venv/bin/activate  # Linux/Mac
# or
venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt
```

## 📁 Project Structure

```
Project/
├── model/
│   ├── app.py              # Streamlit application
│   ├── model.ipynb         # Jupyter notebook
│   ├── README.md           # Model documentation
│   └── run_app.sh          # Run script
├── eda/
│   └── cars_price_limit.csv # Training data
├── utils/
│   ├── model_evaluation.py  # Model evaluation utilities
│   ├── eda_helpers.py      # EDA helper functions
│   ├── data_parsers.py     # Data parsing utilities
│   └── ...                 # Other utility modules
├── requirements.txt         # Python dependencies
└── QUICK_START.md          # This file
```

## 🎨 App Features

- **Interactive UI**: Modern, user-friendly interface
- **Real-time Predictions**: Instant price estimates
- **Data Visualizations**: Beautiful Plotly charts
- **Responsive Design**: Works on desktop and mobile
- **Performance Metrics**: Comprehensive model evaluation

## 📝 Notes

- The model is trained automatically when you first run the app
- Training may take a few seconds to complete
- The app uses caching to improve performance
- Predictions are based on a Random Forest model

## 🐛 Issues?

If you encounter any issues:

1. Check the terminal for error messages
2. Verify all dependencies are installed
3. Ensure the data file exists
4. Check Python version (3.8+ recommended)

Happy predicting! 🚗💰

