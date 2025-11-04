import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score, mean_absolute_percentage_error
import joblib
from pathlib import Path

# Page config
st.set_page_config(
    page_title="Car Price Predictor",
    page_icon="🚗",
    layout="wide"
)

# Initialize session state
if 'model_trained' not in st.session_state:
    st.session_state.model_trained = False
if 'fit_pipe' not in st.session_state:
    st.session_state.fit_pipe = None

@st.cache_data
def load_data():
    """Load the car data"""
    data_path = Path(__file__).parent.parent / 'eda' / 'cars_price_limit.csv'
    try:
        df = pd.read_csv(data_path)
        return df
    except FileNotFoundError:
        st.error(f"Data file not found at: {data_path}")
        st.stop()
    except Exception as e:
        st.error(f"Error loading data: {e}")
        st.stop()

def add_base_mileage(df, milage_unknown, milage_in_km, prod_year):
    """Add base mileage feature"""
    current_year = 2020
    base_km_per_year = 5000
    floor_new_car = 500
    ceiling_old_car = 300000
    
    if str(milage_unknown) not in df.columns:
        df[str(milage_unknown)] = df[str(milage_in_km)] == 10.0
    
    df.loc[df[str(milage_in_km)] == 10.0, str(milage_in_km)] = np.nan
    
    car_age = (current_year - df[str(prod_year)]).clip(lower=0)
    impute_mileage = (base_km_per_year * car_age).astype(float)
    impute_mileage = np.where(car_age == 10, np.maximum(impute_mileage, floor_new_car), impute_mileage)
    impute_mileage = np.clip(impute_mileage, a_min=floor_new_car, a_max=ceiling_old_car)
    
    df['imputer_mileage_in_km'] = df[str(milage_in_km)].fillna(pd.Series(impute_mileage, index=df.index))
    df['mileage_in_km'] = df['imputer_mileage_in_km']
    
    # Add age and km_per_year
    df['age'] = current_year - df[str(prod_year)]
    # Handle division by zero - replace zero ages with 1
    df['km_per_year'] = (df['mileage_in_km'] // df['age'].replace(0, 1)).astype('Int64')

def train_model(df):
    """Train the model"""
    target = 'price'
    
    numeric_features = ['prod_year', 'engine_volume', 'cylinders', 'airbags', 'mileage_in_km', 'age', 'km_per_year', 'doors']
    categorical_features = ['manufacturer', 'model', 'category', 'leather_interior', 'fuel_type', 'gear_box_type', 'drive_wheels', 'wheel', 'color', 'turbo']
    special_feature = ['mileage_unknown']
    
    features = numeric_features + categorical_features + special_feature
    
    X = df[features]
    y = df[target]
    
    # Preprocessing
    numeric_transformer = Pipeline(steps=[
        ('imputer', SimpleImputer(strategy='median')),
        ('scalar', StandardScaler())
    ])
    
    categorical_transformer = Pipeline(steps=[
        ('imputer', SimpleImputer(strategy='most_frequent')),
        ('onehot', OneHotEncoder(handle_unknown='ignore', sparse_output=False))
    ])
    
    preprocess = ColumnTransformer(transformers=[
        ('num', numeric_transformer, numeric_features),
        ('cat', categorical_transformer, categorical_features),
        ('spe', 'passthrough', special_feature)
    ], remainder='drop')
    
    # Train/test split
    X_train, X_test, y_train, y_test = train_test_split(X, y, train_size=.8, test_size=.2, random_state=1)
    
    # Train model
    chosen_model = RandomForestRegressor(
        max_depth=None, 
        min_samples_leaf=1,
        n_estimators=500,
        random_state=25,
        n_jobs=-1
    )
    
    fit_pipe = Pipeline(steps=[('preprocess', preprocess), ('model', chosen_model)])
    fit_pipe.fit(X_train, y_train)
    
    # Get metrics
    prediction_test = fit_pipe.predict(X_test)
    mae = mean_absolute_error(y_test, prediction_test)
    mape = mean_absolute_percentage_error(y_test, prediction_test)
    mse = mean_squared_error(y_test, prediction_test)
    r2 = r2_score(y_test, prediction_test)
    
    return fit_pipe, X_train, y_train, X_test, y_test, prediction_test, {'mae': mae, 'mape': mape, 'mse': mse, 'r2': r2}

def get_feature_importance(fit_pipe):
    """Extract feature importance from the model"""
    pre = fit_pipe.named_steps['preprocess']
    mdl = fit_pipe.named_steps['model']
    
    names = pre.get_feature_names_out()
    
    if hasattr(mdl, 'feature_importances_'):
        values = mdl.feature_importances_
        imp_df = pd.DataFrame({'feature': names, 'importance': values})
        imp_df = imp_df.sort_values('importance', ascending=False)
        imp_df['importance_pct'] = 100 * imp_df['importance'] / imp_df['importance'].sum()
        return imp_df
    else:
        return None

def main():
    # Title
    st.title("🚗 Car Price Prediction Model")
    st.markdown("---")
    
    # Load data
    with st.spinner("Loading data..."):
        df = load_data()
    
    # Data preprocessing
    with st.spinner("Preprocessing data..."):
        add_base_mileage(df, 'mileage_unknown', 'mileage_in_km', 'prod_year')
    
    # Sidebar for navigation
    st.sidebar.title("Navigation")
    page = st.sidebar.radio("Select Page", ["Model Info", "Predict Price", "Feature Importance", "Model Performance"])
    
    # Train model if not already trained
    if not st.session_state.model_trained or st.session_state.fit_pipe is None:
        with st.spinner("Training model..."):
            fit_pipe, X_train, y_train, X_test, y_test, predictions, metrics = train_model(df)
            st.session_state.fit_pipe = fit_pipe
            st.session_state.X_train = X_train
            st.session_state.y_train = y_train
            st.session_state.X_test = X_test
            st.session_state.y_test = y_test
            st.session_state.predictions = predictions
            st.session_state.metrics = metrics
            st.session_state.model_trained = True
    
    # Model Info Page
    if page == "Model Info":
        st.header("Model Information")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Model Type")
            st.info("**Random Forest Regressor**")
            
            st.subheader("Model Parameters")
            st.code(f"""
                - Estimators: 500
                - Max Depth: None (unlimited)
                - Min Samples Leaf: 1
                - Random State: 25
            """)
        
        with col2:
            st.subheader("Dataset Overview")
            st.write(f"**Total Records**: {len(df):,}")
            st.write(f"**Features**: {len(df.columns)}")
            st.write(f"**Training Set**: {st.session_state.get('X_train', pd.DataFrame()).shape[0]:,} samples")
            st.write(f"**Test Set**: {st.session_state.get('X_test', pd.DataFrame()).shape[0]:,} samples")
        
        st.markdown("---")
        
        col3, col4 = st.columns(2)
        
        with col3:
            st.subheader("Numeric Features")
            numeric_features = ['prod_year', 'engine_volume', 'cylinders', 'airbags', 'mileage_in_km', 'age', 'km_per_year', 'doors']
            for feature in numeric_features:
                st.write(f"- {feature}")
        
        with col4:
            st.subheader("Categorical Features")
            categorical_features = ['manufacturer', 'model', 'category', 'leather_interior', 'fuel_type', 'gear_box_type', 'drive_wheels', 'wheel', 'color', 'turbo']
            special_feature = ['mileage_unknown']
            for feature in categorical_features + special_feature:
                st.write(f"- {feature}")
        
        st.markdown("---")
        
        # Dataset visualizations
        st.subheader("Dataset Visualizations")
        
        col5, col6 = st.columns(2)
        
        with col5:
            # Price distribution
            fig_price = px.histogram(
                df, 
                x='price', 
                nbins=50,
                labels={'price': 'Price ($)', 'count': 'Frequency'},
                title='Price Distribution'
            )
            fig_price.update_layout(height=400)
            st.plotly_chart(fig_price, use_container_width=True)
        
        with col6:
            # Production year distribution
            fig_year = px.histogram(
                df, 
                x='prod_year', 
                nbins=30,
                labels={'prod_year': 'Production Year', 'count': 'Frequency'},
                title='Production Year Distribution'
            )
            fig_year.update_layout(height=400)
            st.plotly_chart(fig_year, use_container_width=True)
        
        # Category distribution
        fig_category = px.bar(
            df['category'].value_counts().reset_index(),
            x='category',
            y='count',
            labels={'category': 'Category', 'count': 'Count'},
            title='Cars by Category'
        )
        fig_category.update_layout(height=400, xaxis={'categoryorder': 'total descending'})
        fig_category.update_xaxes(tickangle=45)
        st.plotly_chart(fig_category, use_container_width=True)
        
        st.subheader("Dataset Statistics")
        st.dataframe(df.describe())
    
    # Predict Price Page
    elif page == "Predict Price":
        st.header("Predict Car Price")
        st.markdown("Enter car details to get price prediction")
        
        # Get unique values for categorical features
        manufacturers = sorted(df['manufacturer'].dropna().unique().tolist())
        models = sorted(df['model'].dropna().unique().tolist())
        categories = sorted(df['category'].dropna().unique().tolist())
        fuel_types = sorted(df['fuel_type'].dropna().unique().tolist())
        gear_box_types = sorted(df['gear_box_type'].dropna().unique().tolist())
        drive_wheels = sorted(df['drive_wheels'].dropna().unique().tolist())
        wheels = sorted(df['wheel'].dropna().unique().tolist())
        colors = sorted(df['color'].dropna().unique().tolist())
        
        # Create input form
        col1, col2 = st.columns(2)
        
        with col1:
            prod_year = st.number_input("Production Year", min_value=1990, max_value=2024, value=2015, step=1)
            engine_volume = st.number_input("Engine Volume (L)", min_value=0.1, max_value=10.0, value=2.0, step=0.1)
            cylinders = st.number_input("Cylinders", min_value=1, max_value=12, value=4, step=1)
            airbags = st.number_input("Airbags", min_value=0, max_value=20, value=2, step=1)
            mileage_in_km = st.number_input("Mileage (km)", min_value=0, max_value=1000000, value=100000, step=1000)
            doors = st.number_input("Doors", min_value=2, max_value=8, value=4, step=1)
            mileage_unknown = st.checkbox("Mileage Unknown")
        
        with col2:
            manufacturer = st.selectbox("Manufacturer", manufacturers)
            model = st.selectbox("Model", models)
            category = st.selectbox("Category", categories)
            fuel_type = st.selectbox("Fuel Type", fuel_types)
            gear_box_type = st.selectbox("Gear Box Type", gear_box_types)
            drive_wheels = st.selectbox("Drive Wheels", drive_wheels)
            wheel = st.selectbox("Wheel", wheels)
            color = st.selectbox("Color", colors)
            leather_interior = st.checkbox("Leather Interior")
            turbo = st.checkbox("Turbo")
        
        st.markdown("---")
        
        # Predict button
        if st.button("Predict Price", type="primary"):
            if not st.session_state.model_trained:
                st.error("Model not trained!")
            else:
                # Create input dataframe
                age = 2024 - prod_year
                km_per_year = mileage_in_km // age if age > 0 else 0
                
                input_data = pd.DataFrame({
                    'prod_year': [prod_year],
                    'engine_volume': [engine_volume],
                    'cylinders': [cylinders],
                    'airbags': [airbags],
                    'mileage_in_km': [mileage_in_km],
                    'age': [age],
                    'km_per_year': [km_per_year],
                    'doors': [doors],
                    'manufacturer': [manufacturer],
                    'model': [model],
                    'category': [category],
                    'leather_interior': [leather_interior],
                    'fuel_type': [fuel_type],
                    'gear_box_type': [gear_box_type],
                    'drive_wheels': [drive_wheels],
                    'wheel': [wheel],
                    'color': [color],
                    'turbo': [turbo],
                    'mileage_unknown': [mileage_unknown]
                })
                
                # Predict
                prediction = st.session_state.fit_pipe.predict(input_data)[0]
                
                # Display result
                st.success(f"### Predicted Price: ${prediction:,.2f}")
                
                # Show input summary
                with st.expander("View Input Summary"):
                    st.write(input_data.T)
    
    # Feature Importance Page
    elif page == "Feature Importance":
        st.header("Feature Importance Analysis")
        
        # Get feature importance
        imp_df = get_feature_importance(st.session_state.fit_pipe)
        
        # Top 20 features bar chart
        top_n = st.slider("Number of Features to Display", min_value=5, max_value=50, value=20)
        top_features = imp_df.head(top_n)
        
        fig = px.bar(
            top_features,
            x='importance_pct',
            y='feature',
            orientation='h',
            labels={'importance_pct': 'Importance (%)', 'feature': 'Feature'},
            title=f'Top {top_n} Feature Importance',
            color='importance_pct',
            color_continuous_scale='Viridis'
        )
        fig.update_layout(height=600, yaxis={'categoryorder': 'total ascending'})
        st.plotly_chart(fig, use_container_width=True)
        
        # Feature importance table
        st.subheader(f"Top {top_n} Features")
        st.dataframe(top_features[['feature', 'importance', 'importance_pct']].style.format({'importance_pct': '{:.2f}%', 'importance': '{:.6f}'}))
    
    # Model Performance Page
    elif page == "Model Performance":
        st.header("Model Performance Metrics")
        
        col1, col2, col3, col4 = st.columns(4)
        
        metrics = st.session_state.metrics
        
        with col1:
            st.metric("Mean Absolute Error (MAE)", f"${metrics['mae']:,.2f}")
        
        with col2:
            st.metric("Mean Absolute Percentage Error (MAPE)", f"{metrics['mape']:.2%}")
        
        with col3:
            st.metric("Mean Squared Error (MSE)", f"{metrics['mse']:,.2f}")
        
        with col4:
            st.metric("R² Score", f"{metrics['r2']:.4f}")
        
        st.markdown("---")
        
        # Actual vs Predicted plot
        y_test = st.session_state.y_test
        predictions = st.session_state.predictions
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=y_test,
            y=predictions,
            mode='markers',
            marker=dict(color='lightblue', size=5, opacity=0.5),
            name='Predictions'
        ))
        
        # Add perfect prediction line
        min_val = min(y_test.min(), predictions.min())
        max_val = max(y_test.max(), predictions.max())
        fig.add_trace(go.Scatter(
            x=[min_val, max_val],
            y=[min_val, max_val],
            mode='lines',
            line=dict(color='red', dash='dash'),
            name='Perfect Prediction'
        ))
        
        fig.update_layout(
            title='Actual vs Predicted Prices',
            xaxis_title='Actual Price ($)',
            yaxis_title='Predicted Price ($)',
            height=600
        )
        
        st.plotly_chart(fig, use_container_width=True)
        
        # Residuals plot
        residuals = y_test - predictions
        
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(
            x=predictions,
            y=residuals,
            mode='markers',
            marker=dict(color='orange', size=5, opacity=0.5),
            name='Residuals'
        ))
        fig2.add_hline(y=0, line_dash="dash", line_color="red")
        
        fig2.update_layout(
            title='Residual Plot',
            xaxis_title='Predicted Price ($)',
            yaxis_title='Residuals ($)',
            height=400
        )
        
        st.plotly_chart(fig2, use_container_width=True)
        
        # Error distribution
        fig3 = px.histogram(
            x=residuals,
            nbins=50,
            labels={'x': 'Residuals ($)', 'y': 'Frequency'},
            title='Distribution of Residuals'
        )
        fig3.update_layout(height=400)
        st.plotly_chart(fig3, use_container_width=True)

if __name__ == "__main__":
    main()