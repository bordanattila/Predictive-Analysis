# Streamlit App for Car Price Prediction - Summary

## 📦 What Was Created

### 1. Main Application (`model/app.py`)
A comprehensive Streamlit application with the following features:

#### Pages:
- **Model Info**: Dataset overview, visualizations, and model details
- **Predict Price**: Interactive form for price predictions
- **Feature Importance**: Visualizations and analysis
- **Model Performance**: Metrics and evaluation charts

#### Features:
- Automatic model training on first run
- Interactive data visualizations with Plotly
- Real-time price predictions
- Feature importance analysis
- Performance metrics and charts
- Error handling and validation

### 2. Supporting Files

#### Configuration Files:
- `requirements.txt` - Python package dependencies
- `model/README.md` - Documentation for the model app
- `QUICK_START.md` - Quick start guide for users
- `model/run_app.sh` - Convenient run script

## 🎯 Key Features

### 1. Interactive Predictions
Users can enter car specifications and get instant price predictions:
- 19 input features (numeric + categorical)
- Real-time predictions
- Input summary display

### 2. Data Visualizations
Beautiful interactive charts using Plotly:
- Price distribution histogram
- Production year distribution
- Category distribution bar chart
- Feature importance bar chart
- Actual vs Predicted scatter plot
- Residual plot
- Residual distribution histogram

### 3. Model Performance
Comprehensive performance metrics:
- Mean Absolute Error (MAE)
- Mean Absolute Percentage Error (MAPE)
- Mean Squared Error (MSE)
- R² Score
- Visual performance analysis

### 4. Feature Importance
- Interactive bar chart
- Top N features selector
- Importance percentages
- Detailed feature table

## 🚀 How to Run

### Quick Start:
```bash
# From Project directory
streamlit run model/app.py
```

### Using the Script:
```bash
bash model/run_app.sh
```

### Manual Steps:
```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the app
streamlit run model/app.py

# 3. Open browser at http://localhost:8501
```

## 📊 Model Details

### Architecture:
- **Algorithm**: Random Forest Regressor
- **Estimators**: 500
- **Max Depth**: None (unlimited)
- **Min Samples Leaf**: 1
- **Random State**: 25

### Features:
- **Numeric**: prod_year, engine_volume, cylinders, airbags, mileage_in_km, age, km_per_year, doors
- **Categorical**: manufacturer, model, category, leather_interior, fuel_type, gear_box_type, drive_wheels, wheel, color, turbo
- **Special**: mileage_unknown

### Performance:
Based on the notebook output:
- R² Score: ~0.79
- MAE: ~$3,116
- MAPE: ~29%

## 🎨 UI Features

### Design Elements:
- Modern, clean interface
- Sidebar navigation
- Responsive layout
- Interactive widgets
- Real-time updates
- Error handling

### User Experience:
- Intuitive navigation
- Clear instructions
- Visual feedback
- Loading indicators
- Success/error messages

## 📁 File Structure

```
Project/
├── model/
│   ├── app.py              # Streamlit application (main file)
│   ├── model.ipynb         # Jupyter notebook (existing)
│   ├── README.md           # Model documentation (new)
│   └── run_app.sh          # Run script (new, executable)
├── eda/
│   └── cars_price_limit.csv # Training data (existing)
├── utils/
│   ├── model_evaluation.py  # Model evaluation utilities
│   ├── eda_helpers.py      # EDA helper functions
│   └── ...                 # Other utility modules
├── requirements.txt        # Python dependencies (new)
├── QUICK_START.md          # Quick start guide (new)
└── STREAMLIT_APP_SUMMARY.md # This file (new)
```

## 🔧 Technical Details

### Technologies Used:
- **Streamlit**: Web app framework
- **Plotly**: Interactive visualizations
- **Scikit-learn**: Machine learning
- **Pandas**: Data manipulation
- **NumPy**: Numerical operations
- **Joblib**: Model persistence (if used)

### Key Functions:
- `load_data()`: Load and cache training data
- `add_base_mileage()`: Feature engineering
- `train_model()`: Train the model
- `get_feature_importance()`: Extract feature importance
- `main()`: Application logic

### Session State:
The app uses Streamlit session state to:
- Cache trained model
- Store datasets
- Persist metrics
- Avoid retraining on reruns

## 📝 Usage Examples

### Example 1: Get Price Prediction
1. Run the app
2. Navigate to "Predict Price"
3. Fill in car details
4. Click "Predict Price"
5. View predicted price

### Example 2: Explore Features
1. Go to "Feature Importance"
2. Adjust slider (5-50 features)
3. Analyze importance percentages
4. View detailed table

### Example 3: Evaluate Model
1. Visit "Model Performance"
2. Review performance metrics
3. Examine scatter plots
4. Analyze residuals

## 🎓 Notes

- The app automatically trains the model on first run
- Model is cached in session state
- Data preprocessing includes feature engineering
- All visualizations are interactive
- Responsive design works on mobile devices

## 🐛 Bug Fixes Applied

### From Notebook Issues:
1. Fixed `get_feature_names_out()` error by using preprocessor instead of pipeline
2. Fixed `feature_importance_` attribute name (added 's')
3. Fixed DataFrame sorting method (`sort_values` vs `sort_index`)
4. Fixed variable naming consistency

## ✨ Future Enhancements

Possible improvements:
- Save/load trained models
- Batch prediction
- Export predictions
- Model comparison
- Hyperparameter tuning UI
- Data upload capability
- Model retraining interface

## 🙏 Acknowledgments

Based on the car price prediction model from `model/model.ipynb`

