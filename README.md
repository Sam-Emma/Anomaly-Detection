# Real-Time Fraud Monitoring System

A Streamlit application for real-time fraud detection and monitoring using machine learning models.

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Setup Mock Models (for testing)

If you don't have trained models, create mock models:

```bash
python create_mock_models.py
```

### 3. Prepare Transaction Log

- Place your `transaction.log` file in the project directory
- Or use the provided `sample_transaction.log` (rename it to `transaction.log`)

### 4. Run the Application

```bash
streamlit run app.py
```

## Project Structure

```
fraud-monitoring/
├── app.py                     # Main Streamlit application
├── fraud_predictor.py         # Fraud prediction module
├── log_processor.py           # Log processing utilities
├── utils.py                   # Helper functions
├── create_mock_models.py      # Mock model creator for testing
├── requirements.txt           # Python dependencies
├── transaction.log            # Transaction log file
├── sample_transaction.log     # Sample log for testing
├── fraud_models/              # Directory for trained models
│   ├── scaler.pkl
│   ├── label_encoders.pkl
│   ├── models.pkl
│   ├── thresholds.json
│   ├── user_stats.json
│   └── metadata.json
└── README.md                  # This file
```

## Configuration

### Transaction Log Format

The application supports multiple log formats:

1. **CSV Format:**
```
date,user,action,amount,currency,location,device
2025-07-05 19:18:10,user1069,withdrawal,2995.12,,London,iPhone 13
```

2. **Space-separated Format:**
```
user1069 2025-07-05 19:18:10 withdrawal 2995.12 London iPhone 13
```

3. **Double-colon Format:**
```
2025-07-05 19:18:10::user1069::withdrawal::2995.12::London::iPhone 13
```

### Model Requirements

If using real trained models, ensure you have:
- `scaler.pkl` - Feature scaler
- `label_encoders.pkl` - Categorical encoders
- `models.pkl` - Trained ML models
- `thresholds.json` - Risk thresholds
- `user_stats.json` - User behavior statistics
- `metadata.json` - Model metadata

## Features

### Real-time Monitoring
- Live transaction processing with 5-second intervals
- Automatic risk assessment and scoring
- Color-coded risk visualization

### Dashboard Metrics
- Total transactions processed
- Risk distribution (High Risk, Suspicious, Normal)
- Block and alert statistics
- Interactive charts and graphs


## Usage

1. **Start Monitoring:** Click "Start Monitoring" to begin processing transactions
2. **Pause/Resume:** Use the pause button to control processing
3. **Reset Stats:** Clear all statistics and start fresh
4. **View Details:** Check recent transactions table for detailed analysis

## Performance Notes

- Processing speed: ~5 seconds per transaction (configurable)
- Memory usage: Optimized for continuous operation
- Real-time updates: Dashboard refreshes automatically


## Customization

### Adjust Processing Speed
Modify the `time.sleep(5)` value in `app.py` to change processing interval.

### Risk Thresholds
Edit `thresholds.json` to adjust risk scoring parameters.

### Alert Sensitivity
Modify risk factor calculations in `fraud_predictor.py`.

## roubleshooting

### Common Issues

1. **Models not found:**
   ```bash
   python create_mock_models.py
   ```

2. **Log file not found:**
   - Ensure `transaction.log` exists in project directory
   - Use sample log for testing

3. **Import errors:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Streamlit issues:**
   ```bash
   streamlit --version
   streamlit run app.py --server.port 8501
   ```

### Performance Optimization

- Use `@st.cache_resource` for model loading
- Use `@st.cache_data` for data processing
- Limit transaction history in memory
- Configure appropriate sleep intervals

## 🔍 Monitoring Features

### Real-time Dashboard
- **Live Metrics:** Transaction counts, risk distribution, processing speed
- **Visual Analytics:** Interactive charts showing risk trends over time
- **Alert System:** Immediate notifications for high-risk transactions

### Risk Assessment
- **Multi-layer Detection:** Combines ML models with rule-based scoring
- **Explainable AI:** Detailed risk factor explanations
- **User Behavior Analysis:** Deviation from normal spending patterns
- **Contextual Factors:** Time, location, device, and amount analysis

### Transaction Analysis
- **Individual Assessment:** Detailed analysis for each transaction
- **Pattern Recognition:** Identifies suspicious behavioral patterns
- **Risk Scoring:** Numerical risk assessment (0.0 - 1.0 scale)
- **Confidence Metrics:** Model confidence in predictions

## Analytics and Reporting

### Built-in Visualizations
- **Risk Distribution Pie Chart:** Shows proportion of different risk levels
- **Transaction Timeline:** Scatter plot of transactions over time
- **Risk Score Trends:** Historical risk patterns
- **User Activity Heatmaps:** Transaction frequency by time/location

### Export Capabilities
- Transaction logs can be exported for further analysis
- Risk assessments include detailed JSON reports
- Statistics available for business intelligence integration
