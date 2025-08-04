import pandas as pd
import numpy as np
import joblib
import json
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')


class TransparentFraudPredictor:
    """
    A transparent fraud detection system that provides detailed explanations
    for why each transaction is flagged as anomalous or normal.
    """

    def __init__(self, model_path="fraud_models/"):
        """Initialize the predictor by loading trained models and thresholds"""
        self.model_path = model_path
        self.scaler = None
        self.label_encoders = {}
        self.models = {}
        self.thresholds = {}
        self.user_stats = {}
        self.metadata = {}

        self.load_models()

    def load_models(self):
        """Load all trained models, encoders, and thresholds"""
        try:
            print(f"Loading models from {self.model_path}...")
            # Load scaler
            with open(f"{self.model_path}scaler.joblib", 'rb') as f:
                self.scaler = joblib.load(f)
            # Load label encoders
            with open(f"{self.model_path}label_encoders.joblib", 'rb') as f:
                self.label_encoders = joblib.load(f)
            # Load models
            with open(f"{self.model_path}models.joblib", 'rb') as f:
                self.models = joblib.load(f)
            # Load thresholds
            with open(f"{self.model_path}thresholds.json", 'r') as f:
                self.thresholds = json.load(f)
            # Load user statistics
            with open(f"{self.model_path}user_stats.json", 'r') as f:
                self.user_stats = json.load(f)
            # Load metadata
            with open(f"{self.model_path}metadata.json", 'r') as f:
                self.metadata = json.load(f)

            print("All models loaded successfully!")

        except FileNotFoundError as e:
            print(f"Error loading models: {e}")
            raise

    def preprocess_single_transaction(self, transaction):
        """Preprocess a single transaction for prediction"""
        # Convert to DataFrame for consistent processing
        df = pd.DataFrame([transaction])

        # Parse date
        df['date'] = pd.to_datetime(df['date'])

        # Extract time-based features
        df['hour'] = df['date'].dt.hour
        df['day_of_week'] = df['date'].dt.dayofweek
        df['day_of_month'] = df['date'].dt.day
        df['month'] = df['date'].dt.month
        df['is_weekend'] = df['day_of_week'].isin([5, 6]).astype(int)
        df['is_night'] = ((df['hour'] >= 22) | (df['hour'] <= 6)).astype(int)

        # Handle missing values
        df['currency'] = df['currency'].fillna('Unknown')
        df['location'] = df['location'].fillna('Unknown')
        df['device'] = df['device'].fillna('Unknown')

        # Amount-based features
        df['amount_log'] = np.log1p(df['amount'])

        # User behavior features (from training data or defaults)
        user_id = df['user'].iloc[0]
        if user_id in self.user_stats:
            user_data = self.user_stats[user_id]
            df['user_avg_amount'] = user_data['avg_amount']
            df['user_amount_std'] = user_data['std_amount'] if user_data['std_amount'] > 0 else 1
            df['user_transaction_count'] = user_data['transaction_count']
            df['user_total_amount'] = user_data['total_amount']
            df['user_unique_actions'] = 1
        else:
            # New user - use global averages with higher risk
            df['user_avg_amount'] = self.thresholds['amount_mean']
            df['user_amount_std'] = self.thresholds['amount_std']
            df['user_transaction_count'] = 1
            df['user_total_amount'] = df['amount']
            df['user_unique_actions'] = 1

        # Amount deviation from user's normal behavior
        df['amount_deviation'] = np.abs(df['amount'] - df['user_avg_amount']) / (df['user_amount_std'] + 1)

        # Location and device frequency (from training data or default risk)
        df['location_frequency'] = 100
        df['device_frequency'] = 100

        # Action average amount
        df['action_avg_amount'] = self.thresholds['amount_mean']

        return df

    def encode_transaction_features(self, df):
        """Encode categorical features using trained encoders"""
        categorical_cols = ['user', 'action', 'currency', 'location', 'device']
        df_encoded = df.copy()

        for col in categorical_cols:
            if col in self.label_encoders:
                try:
                    known_categories = set(self.label_encoders[col].classes_)
                    df_col_values = df[col].astype(str)

                    # Replace unseen categories with most common category
                    unseen_mask = ~df_col_values.isin(known_categories)
                    if unseen_mask.any():
                        most_common_category = self.label_encoders[col].classes_[0]
                        df_col_values.loc[unseen_mask] = most_common_category

                    df_encoded[f'{col}_encoded'] = self.label_encoders[col].transform(df_col_values)
                except Exception as e:
                    df_encoded[f'{col}_encoded'] = 0
                    print(f"Error encoding {col}: {e}")
            else:
                df_encoded[f'{col}_encoded'] = 0

        return df_encoded

    def prepare_features_for_prediction(self, df):
        """Prepare features in the same format as training"""
        feature_cols = [
            'amount', 'amount_log', 'hour', 'day_of_week', 'day_of_month', 'month',
            'is_weekend', 'is_night', 'user_avg_amount', 'user_amount_std',
            'user_transaction_count', 'user_total_amount', 'user_unique_actions',
            'amount_deviation', 'location_frequency', 'device_frequency',
            'action_avg_amount', 'user_encoded', 'action_encoded',
            'currency_encoded', 'location_encoded', 'device_encoded'
        ]

        X = df[feature_cols].copy()
        X = X.fillna(X.median())

        return X

    def calculate_risk_factors(self, transaction, df_processed):
        """Calculate individual risk factors with explanations"""
        risk_factors = []
        risk_score = 0

        user_id = transaction['user']
        amount = transaction['amount']
        action = transaction['action']
        location = transaction['location']
        device = transaction['device']
        hour = df_processed['hour'].iloc[0]
        is_weekend = df_processed['is_weekend'].iloc[0]
        is_night = df_processed['is_night'].iloc[0]
        amount_deviation = df_processed['amount_deviation'].iloc[0]

        # 1. Amount-based risk
        if amount > self.thresholds['amount_mean'] + 3 * self.thresholds['amount_std']:
            risk_factors.append({
                'factor': 'High Amount',
                'risk_level': 'HIGH',
                'score': 0.3,
                'explanation': f"Amount ${amount:.2f} is {(amount/self.thresholds['amount_mean']):.1f}x higher than average (${self.thresholds['amount_mean']:.2f})"
            })
            risk_score += 0.3
        elif amount < self.thresholds['amount_mean'] - 2 * self.thresholds['amount_std']:
            risk_factors.append({
                'factor': 'Unusually Low Amount',
                'risk_level': 'MEDIUM',
                'score': 0.15,
                'explanation': f"Amount ${amount:.2f} is unusually low compared to average (${self.thresholds['amount_mean']:.2f})"
            })
            risk_score += 0.15

        # 2. Time-based risk
        if is_night:
            risk_factors.append({
                'factor': 'Night Time Transaction',
                'risk_level': 'MEDIUM',
                'score': 0.2,
                'explanation': f"Transaction at {hour}:00 during high-risk night hours (10PM-6AM)"
            })
            risk_score += 0.2

        if is_weekend:
            risk_factors.append({
                'factor': 'Weekend Transaction',
                'risk_level': 'MEDIUM',
                'score': 0.15,
                'explanation': f"Weekend transaction with higher risk than weekdays"
            })
            risk_score += 0.15

        # 3. User behavior risk
        if user_id not in self.user_stats:
            risk_factors.append({
                'factor': 'New User',
                'risk_level': 'HIGH',
                'score': 0.25,
                'explanation': "Unknown user - no historical behavior data available for comparison"
            })
            risk_score += 0.25
        elif amount_deviation > 3.0:
            risk_factors.append({
                'factor': 'Extreme Behavior Deviation',
                'risk_level': 'HIGH',
                'score': 0.3,
                'explanation': f"Amount deviates {amount_deviation:.1f}x from user's normal spending pattern"
            })
            risk_score += 0.3
        elif amount_deviation > 2.0:
            risk_factors.append({
                'factor': 'Behavior Deviation',
                'risk_level': 'MEDIUM',
                'score': 0.2,
                'explanation': f"Amount deviates {amount_deviation:.1f}x from user's typical spending"
            })
            risk_score += 0.2

        # 4. Location-based risk
        if location == 'Unknown' or location == '':
            risk_factors.append({
                'factor': 'Unknown Location',
                'risk_level': 'HIGH',
                'score': 0.2,
                'explanation': f"Location '{location}' not recognized or missing"
            })
            risk_score += 0.2

        # 5. Device-based risk
        if device == 'Unknown' or device == '':
            risk_factors.append({
                'factor': 'Unknown Device',
                'risk_level': 'HIGH',
                'score': 0.2,
                'explanation': f"Device '{device}' not recognized or missing"
            })
            risk_score += 0.2

        return risk_factors, min(risk_score, 1.0)

    def predict_transaction(self, transaction):
        """Predict if a transaction is fraudulent with detailed explanation"""

        # Preprocess transaction
        df_processed = self.preprocess_single_transaction(transaction)
        df_encoded = self.encode_transaction_features(df_processed)
        X = self.prepare_features_for_prediction(df_encoded)

        # Scale features
        X_scaled = self.scaler.transform(X)

        # Get model predictions
        predictions = {}

        # Isolation Forest prediction
        if 'isolation_forest' in self.models:
            iso_pred = self.models['isolation_forest'].predict(X_scaled)[0]
            iso_score = self.models['isolation_forest'].score_samples(X_scaled)[0]
            predictions['isolation_forest'] = {
                'prediction': 'ANOMALY' if iso_pred == -1 else 'NORMAL',
                'score': iso_score,
                'confidence': abs(iso_score)
            }

        # Calculate rule-based risk factors
        risk_factors, rule_based_score = self.calculate_risk_factors(transaction, df_processed)

        # Combine predictions for final decision
        final_prediction = 'NORMAL'
        confidence = 0.5

        # Decision logic
        ml_anomaly = predictions.get('isolation_forest', {}).get('prediction') == 'ANOMALY'
        high_rule_based_risk = rule_based_score > 0.4

        if ml_anomaly and high_rule_based_risk:
            final_prediction = 'HIGH RISK FRAUD'
            confidence = 0.9
        elif ml_anomaly or high_rule_based_risk:
            final_prediction = 'SUSPICIOUS'
            confidence = 0.7
        elif rule_based_score > 0.2:
            final_prediction = 'LOW RISK'
            confidence = 0.6
        else:
            final_prediction = 'NORMAL'
            confidence = 0.8

        # Generate recommendations
        recommendations = self.generate_recommendations(final_prediction, risk_factors, transaction)

        # Return structured result
        result = {
            'prediction': final_prediction,
            'confidence': confidence,
            'rule_based_score': rule_based_score,
            'ml_predictions': predictions,
            'risk_factors': risk_factors,
            'recommendations': recommendations,
            'transaction_details': transaction,
            'analysis_timestamp': datetime.now().isoformat()
        }

        return result

    def generate_recommendations(self, prediction, risk_factors, transaction):
        """Generate actionable recommendations based on the analysis"""
        recommendations = []

        if prediction == 'HIGH RISK FRAUD':
            recommendations.extend([
                "BLOCK TRANSACTION immediately - High fraud probability",
                "Contact user through verified communication channel",
                "Trigger comprehensive account review",
                "Document incident for pattern analysis"
            ])

        elif prediction == 'SUSPICIOUS':
            recommendations.extend([
                "OLD TRANSACTION for manual review",
                "Require additional authentication (2FA, SMS)",
                "Check recent transaction history for patterns",
                "Review within 1 hour during business hours"
            ])

        elif prediction == 'LOW RISK':
            recommendations.extend([
                "LOG for monitoring - proceed with caution",
                "Monitor account for similar transactions",
                "Set up alerts for this user if pattern continues"
            ])

        # Add specific recommendations based on risk factors
        for rf in risk_factors:
            if rf['factor'] == 'New User':
                recommendations.append("Implement enhanced due diligence for new user")
            elif 'Night Time' in rf['factor']:
                recommendations.append("Apply night-time transaction limits and controls")
            elif 'Weekend' in rf['factor']:
                recommendations.append("Enhanced weekend monitoring protocols")
            elif 'High Amount' in rf['factor']:
                recommendations.append("Verify large transaction through multiple channels")
            elif 'Unknown' in rf['factor']:
                recommendations.append("Flag for data enrichment and profile updating")

        return list(set(recommendations))
