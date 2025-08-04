from datetime import datetime


def format_currency(amount, currency):
    """Format amount with currency symbol"""
    if currency and currency != 'Unknown':
        return f"{currency}{amount:.2f}"
    else:
        return f"${amount:.2f}"


def get_risk_color(prediction):
    """Get color code based on risk level"""
    color_map = {
        'HIGH RISK FRAUD': '#ff4444',
        'SUSPICIOUS': '#ffaa00',
        'LOW RISK': '#ffdd44',
        'NORMAL': '#44ff44'
    }
    return color_map.get(prediction, '#888888')


def get_risk_emoji(prediction):
    """Get emoji based on risk level"""
    emoji_map = {
        'HIGH RISK FRAUD': '🚨',
        'SUSPICIOUS': '⚠️',
        'LOW RISK': '⚡',
        'NORMAL': '✅'
    }
    return emoji_map.get(prediction, '❓')


def create_alert_message(log_entry):
    """Create formatted alert message for high-risk transactions"""
    emoji = get_risk_emoji(log_entry['prediction'])

    message = f"""
    {emoji} **{log_entry['prediction']} DETECTED**

    **Transaction Details:**
    - User: {log_entry['user']}
    - Action: {log_entry['action']}
    - Amount: {format_currency(log_entry['amount'], log_entry['currency'])}
    - Location: {log_entry['location']}
    - Device: {log_entry['device']}

    **Risk Assessment:**
    - Risk Score: {log_entry['risk_score']:.2f}
    - Confidence: {log_entry['confidence']:.1%}
    - Key Risk Factors: {', '.join(log_entry['risk_factors'][:3])}

    **Recommended Actions:**
    {chr(10).join([f"• {rec}" for rec in log_entry['recommendations'][:3]])}
    """
    return message


def format_timestamp(timestamp):
    """Format timestamp for display"""
    if isinstance(timestamp, str):
        timestamp = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
    return timestamp.strftime("%Y-%m-%d %H:%M:%S")


def calculate_risk_percentage(risk_score):
    """Convert risk score to percentage"""
    return min(100, risk_score * 100)


def get_status_icon(prediction):
    """Get status icon for prediction"""
    icon_map = {
        'HIGH RISK FRAUD': '🛑',
        'SUSPICIOUS': '⚠️',
        'LOW RISK': '⚡',
        'NORMAL': '✅'
    }
    return icon_map.get(prediction, '❓')


def create_transaction_summary(transaction_data):
    """Create a summary string for a transaction"""
    return f"{transaction_data['user']} - {transaction_data['action']} - {format_currency(transaction_data['amount'], transaction_data['currency'])}"


def validate_transaction_data(transaction):
    """Validate transaction data before processing"""
    required_fields = ['user', 'action', 'amount']

    for field in required_fields:
        if field not in transaction or transaction[field] is None:
            return False, f"Missing required field: {field}"

    try:
        float(transaction['amount'])
    except (ValueError, TypeError):
        return False, "Invalid amount value"

    return True, "Valid"


def create_risk_gauge(risk_score):
    """Create a risk gauge visualization"""
    risk_percentage = calculate_risk_percentage(risk_score)

    if risk_percentage >= 80:
        color = "#ff4444"
        status = "CRITICAL"
    elif risk_percentage >= 60:
        color = "#ffaa00"
        status = "HIGH"
    elif risk_percentage >= 40:
        color = "#ffdd44"
        status = "MEDIUM"
    else:
        color = "#44ff44"
        status = "LOW"

    return {
        'percentage': risk_percentage,
        'color': color,
        'status': status
    }


def format_risk_factors(risk_factors):
    """Format risk factors for display"""
    if not risk_factors:
        return "No significant risk factors detected"

    formatted = []
    for factor in risk_factors:
        level_emoji = "🚨" if factor['risk_level'] == 'HIGH' else "⚠️"
        formatted.append(f"{level_emoji} {factor['factor']}")

    return "\n".join(formatted)


def get_recommendation_priority(recommendation):
    """Get priority level for recommendations"""
    high_priority_keywords = ['BLOCK', 'IMMEDIATE', 'URGENT']
    medium_priority_keywords = ['HOLD', 'REVIEW', 'CHECK']

    rec_upper = recommendation.upper()

    if any(keyword in rec_upper for keyword in high_priority_keywords):
        return 'HIGH'
    elif any(keyword in rec_upper for keyword in medium_priority_keywords):
        return 'MEDIUM'
    else:
        return 'LOW'


def create_stats_summary(stats):
    """Create a formatted summary of statistics"""
    total = stats['total_transactions']
    if total == 0:
        return "No transactions processed yet."

    risk_rate = ((stats['high_risk'] + stats['suspicious']) / total) * 100
    block_rate = (stats['blocked'] / total) * 100

    summary = f"""
    **Transaction Summary:**
    - Total Processed: {total}
    - Risk Detection Rate: {risk_rate:.1f}%
    - Block Rate: {block_rate:.1f}%
    - Normal Transactions: {stats['normal']} ({(stats['normal']/total*100):.1f}%)
    """

    return summary
