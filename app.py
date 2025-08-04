import streamlit as st
import pandas as pd
import time
import plotly.express as px


# Import our modules
from log_processor import LogProcessor
from fraud_predictor import TransparentFraudPredictor
from utils import format_currency, get_risk_color, create_alert_message

# Configure Streamlit page
st.set_page_config(
    page_title="Real-Time Fraud Monitoring",
    page_icon="🛡️",
    layout="wide"
)

# Initialize session state
if 'transactions_log' not in st.session_state:
    st.session_state.transactions_log = []
if 'monitoring_active' not in st.session_state:
    st.session_state.monitoring_active = False
if 'current_index' not in st.session_state:
    st.session_state.current_index = 0
if 'stats' not in st.session_state:
    st.session_state.stats = {
        'total_transactions': 0,
        'high_risk': 0,
        'suspicious': 0,
        'normal': 0,
        'blocked': 0
    }


@st.cache_resource
def load_fraud_predictor():
    """Load fraud predictor (cached to avoid reloading)"""
    try:
        predictor = TransparentFraudPredictor("fraud_models/")
        return predictor, None
    except Exception as e:
        return None, str(e)


@st.cache_data
def load_transaction_data():
    """Load and process transaction log data"""
    try:
        processor = LogProcessor()
        df = processor.process_log_file('transaction.logs.txt')
        return df, None
    except Exception as e:
        return None, str(e)


def update_stats(prediction_result):
    """Update running statistics"""
    st.session_state.stats['total_transactions'] += 1

    prediction = prediction_result['prediction']
    if prediction == 'HIGH RISK FRAUD':
        st.session_state.stats['high_risk'] += 1
        st.session_state.stats['blocked'] += 1
    elif prediction == 'SUSPICIOUS':
        st.session_state.stats['suspicious'] += 1
    else:
        st.session_state.stats['normal'] += 1


def create_dashboard_metrics():
    """Create metrics dashboard"""
    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        st.metric(
            "Total Transactions", 
            st.session_state.stats['total_transactions']
        )

    with col2:
        st.metric(
            "High Risk",
            st.session_state.stats['high_risk'],
            delta=None if st.session_state.stats['high_risk'] == 0 else "🚨"
        )

    with col3:
        st.metric(
            "Suspicious",
            st.session_state.stats['suspicious'],
            delta=None if st.session_state.stats['suspicious'] == 0 else "⚠️"
        )

    with col4:
        st.metric(
            "Normal",
            st.session_state.stats['normal']
        )

    with col5:
        st.metric(
            "Blocked",
            st.session_state.stats['blocked'],
            delta=None if st.session_state.stats['blocked'] == 0 else "🛑"
        )


def create_risk_distribution_chart():
    """Create risk distribution pie chart"""
    if st.session_state.stats['total_transactions'] == 0:
        return None

    labels = ['High Risk', 'Suspicious', 'Normal']
    values = [
        st.session_state.stats['high_risk'],
        st.session_state.stats['suspicious'],
        st.session_state.stats['normal']
    ]
    colors = ['#44ff44', '#ff4444', '#ffaa00']

    fig = px.pie(
        values=values, 
        names=labels, 
        title="Risk Distribution",
        color_discrete_sequence=colors
    )
    fig.update_layout(height=300)
    return fig


def create_timeline_chart():
    """Create timeline chart of transactions"""
    if not st.session_state.transactions_log:
        return None

    df = pd.DataFrame(st.session_state.transactions_log)
    df['timestamp'] = pd.to_datetime(df['timestamp'])

    # Create scatter plot colored by risk level
    color_map = {
        'HIGH RISK FRAUD': '#ff4444',
        'SUSPICIOUS': '#ffaa00',
        'LOW RISK': '#ffdd44',
        'NORMAL': '#44ff44'
    }

    fig = px.scatter(
        df,
        x='timestamp',
        y='amount',
        color='prediction',
        color_discrete_map=color_map,
        title="Transaction Timeline",
        hover_data=['user', 'action', 'location']
    )
    fig.update_layout(height=400)
    return fig


def display_recent_transactions():
    """Display recent transactions table"""
    if not st.session_state.transactions_log:
        st.info("No transactions processed yet.")
        return

    # Show last 10 transactions
    recent_df = pd.DataFrame(st.session_state.transactions_log[-10:])

    # Style the dataframe based on risk level
    def style_risk(val):
        color = get_risk_color(val)
        return f'background-color: {color}; color: white; font-weight: bold'

    styled_df = recent_df.style.applymap(
        style_risk,
        subset=['prediction']
    )

    st.dataframe(styled_df, use_container_width=True)


def process_single_transaction(transaction_data, predictor):
    """Process a single transaction and return results"""
    # Convert pandas row to dictionary format expected by predictor
    transaction = {
        'date': str(transaction_data['date']),
        'user': str(transaction_data['user']),
        'action': str(transaction_data['action']),
        'amount': float(transaction_data['amount']) if pd.notna(transaction_data['amount']) else 0.0,
        'currency': str(transaction_data['currency']) if pd.notna(transaction_data['currency']) else '',
        'location': str(transaction_data['location']) if pd.notna(transaction_data['location']) else '',
        'device': str(transaction_data['device']) if pd.notna(transaction_data['device']) else ''
    }

    # Get prediction
    result = predictor.predict_transaction(transaction)

    # Add to session state log
    log_entry = {
        'timestamp': transaction['date'],
        'user': transaction['user'],
        'action': transaction['action'],
        'amount': transaction['amount'],
        'currency': transaction['currency'],
        'location': transaction['location'],
        'device': transaction['device'],
        'prediction': result['prediction'],
        'confidence': result['confidence'],
        'risk_score': result['rule_based_score'],
        'risk_factors': [rf['factor'] for rf in result['risk_factors']],
        'recommendations': result['recommendations']
    }

    st.session_state.transactions_log.append(log_entry)
    update_stats(result)

    return log_entry, result


def main():
    st.title("🛡️ Real-Time Fraud Monitoring System")
    st.markdown("---")

    # Load predictor and data
    predictor, predictor_error = load_fraud_predictor()
    transaction_df, data_error = load_transaction_data()

    # Handle errors
    if predictor_error:
        st.error(f"Failed to load fraud predictor: {predictor_error}")
        st.info("Please ensure the fraud models are available in the 'fraud_models/' directory.")
        return

    if data_error:
        st.error(f"Failed to load transaction data: {data_error}")
        st.info("Please ensure 'transaction.log' file exists in the current directory.")
        return

    st.success("Fraud predictor and transaction data loaded successfully!")

    # Control panel
    col1, col2, col3 = st.columns([2, 1, 1])

    with col1:
        st.subheader("Real-Time Dashboard")

    with col2:
        if st.button("Start Monitoring" if not st.session_state.monitoring_active else "⏸️ Pause Monitoring"):
            st.session_state.monitoring_active = not st.session_state.monitoring_active

    with col3:
        if st.button("🔄 Reset Stats"):
            st.session_state.transactions_log = []
            st.session_state.current_index = 0
            st.session_state.stats = {
                'total_transactions': 0,
                'high_risk': 0,
                'suspicious': 0,
                'normal': 0,
                'blocked': 0
            }
            st.rerun()

    # Dashboard metrics
    create_dashboard_metrics()

    # Charts row
    col1, col2 = st.columns(2)

    with col1:
        risk_chart = create_risk_distribution_chart()
        if risk_chart:
            st.plotly_chart(risk_chart, use_container_width=True)
        else:
            st.info("Risk distribution will appear after processing transactions.")

    with col2:
        timeline_chart = create_timeline_chart()
        if timeline_chart:
            st.plotly_chart(timeline_chart, use_container_width=True)
        else:
            st.info("Transaction timeline will appear after processing transactions.")

    # Live transaction processing
    st.subheader("Live Transaction Processing")

    # Create placeholders for live updates
    status_placeholder = st.empty()
    transaction_placeholder = st.empty()
    alert_placeholder = st.empty()
    
    # Recent transactions table
    st.subheader("Recent Transactions")
    transactions_placeholder = st.empty()

    # Auto-refresh logic
    if st.session_state.monitoring_active:
        if st.session_state.current_index < len(transaction_df):
            # Get next transaction
            current_transaction = transaction_df.iloc[st.session_state.current_index]

            with status_placeholder.container():
                st.info(f"🔍 Processing transaction {st.session_state.current_index + 1} of {len(transaction_df)}")

            # Process transaction
            log_entry, result = process_single_transaction(current_transaction, predictor)

            # Display current transaction details
            with transaction_placeholder.container():
                col1, col2, col3 = st.columns(3)

                with col1:
                    st.write("**Transaction Details:**")
                    st.write(f"User: {log_entry['user']}")
                    st.write(f"Action: {log_entry['action']}")
                    st.write(f"Amount: {format_currency(log_entry['amount'], log_entry['currency'])}")

                with col2:
                    st.write(f"Location: {log_entry['location']}")
                    st.write(f"Device: {log_entry['device']}")
                    st.write(f"Risk Score: {log_entry['risk_score']:.2f}")

                with col3:
                    risk_color = get_risk_color(log_entry['prediction'])
                    st.markdown(
                        f"**Prediction:** <span style='color: {risk_color}; font-weight: bold;'>{log_entry['prediction']}</span>",
                        unsafe_allow_html=True
                    )
                    st.write(f"Confidence: {log_entry['confidence']:.1%}")

            # Show alerts for high-risk transactions
            if log_entry['prediction'] in ['HIGH RISK FRAUD', 'SUSPICIOUS']:
                with alert_placeholder.container():
                    alert_message = create_alert_message(log_entry)
                    if log_entry['prediction'] == 'HIGH RISK FRAUD':
                        st.error(alert_message)
                    else:
                        st.warning(alert_message)
            else:
                alert_placeholder.empty()

            # Update transactions table
            with transactions_placeholder.container():
                display_recent_transactions()

            # Move to next transaction
            st.session_state.current_index += 1

            # Auto-refresh after 5 seconds
            time.sleep(5)
            st.rerun()

        else:
            with status_placeholder.container():
                st.success("All transactions processed!")
            st.session_state.monitoring_active = False

    else:
        with status_placeholder.container():
            if st.session_state.current_index == 0:
                st.info("👆 Click 'Start Monitoring' to begin processing transactions")
            else:
                st.info("⏸️ Monitoring paused. Click 'Start Monitoring' to continue.")

        with transactions_placeholder.container():
            display_recent_transactions()


if __name__ == "__main__":
    main()

# streamlit run app.py --server.port 8501
