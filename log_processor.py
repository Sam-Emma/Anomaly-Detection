import re
import pandas as pd
from datetime import datetime

class LogProcessor:
    """
    Processes transaction log files and extracts structured data
    """

    def __init__(self):
        self.date_patterns = [
            r'\b\d{2}/\d{2}/\d{4} \d{2}:\d{2}:\d{2}\b',
            r'\b\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\b',
            r'\b\d{2}/\d{2}/\d{4}\b',
            r'\b\d{4}-\d{2}-\d{2}\b'
        ]

        self.action_pattern = r'\b(withdrawal|deposit|transfer|top[- ]?up|cashout|refund|purchase|debit)\b'
        self.amount_pattern = r'([€£$])\s?([\d,]+\.\d+)|([\d,]+\.\d+)\s?([€£$])'
        self.amount_fallback_pattern = r'\b(\d+\.\d+)\b'

        self.location_patterns = [
            r'\|\s*[€£$]?\d{1,3}(?:,\d{3})*(?:\.\d+)?\|([A-Za-z ]+)\|',
            r'@\s*([A-Za-z ]+)',
            r'from\s*([A-Za-z ]+)',
            r'ATM:\s*([A-Za-z ]+)',
            r'::\s*([A-Za-z ]+)\s*::',
            r'\b([A-Z][a-z]{2,})\b'
        ]

        self.device_patterns = [
            r'<([^>]+)>',
            r'device[:=]\s*([A-Za-z0-9 ]+)',
            r'dev[:=]\s*([A-Za-z0-9 ]+)',
            r'\|\s*([A-Za-z0-9 ]+)\s*$'
        ]

    def extract_date(self, line):
        """Extract date from log line"""
        for pattern in self.date_patterns:
            match = re.search(pattern, line)
            if match:
                return match.group(0)
        return None

    def extract_user(self, line):
        """Extract user ID from log line"""
        match = re.search(r'(?:usr:)?(user\d+)', line)
        return match.group(1) if match else None

    def extract_action(self, line):
        """Extract transaction action from log line"""
        match = re.search(self.action_pattern, line, re.IGNORECASE)
        if not match:
            return None

        action = match.group(1).lower()
        # Unify "top up" variants
        if action.replace('-', '').replace(' ', '') == 'topup':
            return 'top-up'
        return action

    def extract_amount(self, line):
        """Extract amount and currency from log line"""
        match = re.search(self.amount_pattern, line)
        if match:
            if match.group(1):  # Currency before amount
                return match.group(2), match.group(1)
            else:  # Currency after amount
                return match.group(3), match.group(4)

        # Fallback to amount without currency
        match = re.search(self.amount_fallback_pattern, line)
        return (match.group(1), None) if match else (None, None)

    def extract_location(self, line):
        """Extract location from log line"""
        for pattern in self.location_patterns:
            match = re.search(pattern, line)
            if match:
                city = match.group(1).strip()
                if city.lower() not in {'atm', 'txn', 'user', 'none'}:
                    return city
        return None

    def extract_device(self, line):
        """Extract device information from log line"""
        for pattern in self.device_patterns:
            match = re.search(pattern, line)
            if match:
                return match.group(1).strip()
        return None

    def parse_space_separated_format(self, line):
        """Parse space-separated format logs"""
        parts = line.split()
        if (len(parts) >= 6 and
            re.match(r'^user\d+$', parts[0]) and
            re.match(r'^\d{4}-\d{2}-\d{2}$', parts[1]) and 
                re.match(r'^\d{2}:\d{2}:\d{2}$', parts[2])):

            user = parts[0]
            date = f"{parts[1]} {parts[2]}"
            action = parts[3].lower()
            amount = parts[4]
            currency = None
            loc_raw = parts[5]
            location = None if loc_raw.lower() == 'none' else loc_raw
            device = " ".join(parts[6:]) if len(parts) > 6 else None

            return {
                'date': date,
                'user': user,
                'action': action,
                'amount': amount,
                'currency': currency,
                'location': location,
                'device': device
            }
        return None
    
    def parse_double_colon_format(self, line):
        """Parse double colon separated format logs"""
        if '::user' in line and ':::' not in line and line.count('::') >= 5:
            segments = [p.strip() for p in line.split('::')]
            date = segments[0]
            user = self.extract_user(segments[1])
            action = segments[2].lower()
            amount, currency = self.extract_amount(segments[3])
            location = segments[4] or None
            device = segments[5] or None
            
            return {
                'date': date,
                'user': user,
                'action': action,
                'amount': amount,
                'currency': currency,
                'location': location,
                'device': device
            }
        return None
    
    def parse_line_with_regex(self, line):
        """Parse line using regex fallback"""
        return {
            'date': self.extract_date(line),
            'user': self.extract_user(line),
            'action': self.extract_action(line),
            'amount': self.extract_amount(line)[0],
            'currency': self.extract_amount(line)[1],
            'location': self.extract_location(line),
            'device': self.extract_device(line)
        }
    
    def clean_and_validate_record(self, record):
        """Clean and validate a single record"""
        # Clean None values and empty strings
        for key, value in record.items():
            if value is None or value == 'None' or value == '':
                record[key] = None
        
        # Validate required fields
        if not record['user'] or not record['action']:
            return None
        
        # Clean amount
        if record['amount']:
            try:
                # Remove commas and convert to float
                amount_str = str(record['amount']).replace(',', '')
                record['amount'] = float(amount_str)
            except (ValueError, TypeError):
                record['amount'] = None

        # Standardize date format
        if record['date']:
            try:
                # Try to parse and standardize date
                if '/' in record['date']:
                    # Handle DD/MM/YYYY format
                    if record['date'].count('/') == 2:
                        date_part = record['date'].split()[0]
                        time_part = record['date'].split()[1] if ' ' in record['date'] else '00:00:00'
                        day, month, year = date_part.split('/')
                        record['date'] = f"{year}-{month.zfill(2)}-{day.zfill(2)} {time_part}"

                # Validate date format
                datetime.strptime(record['date'].split()[0], '%Y-%m-%d')
            except (ValueError, IndexError, AttributeError):
                # If date parsing fails, keep original or set to None
                pass

        return record

    def process_log_file(self, file_path):
        """
        Process the entire log file and return cleaned DataFrame

        Args:
            file_path (str): Path to the transaction log file

        Returns:
            pd.DataFrame: Cleaned transaction data
        """
        try:
            with open(file_path, 'r') as f:
                lines = [line.strip() for line in f if line.strip() and 'MALFORMED' not in line]
        except FileNotFoundError:
            raise FileNotFoundError(f"Log file not found: {file_path}")

        records = []

        for line in lines:
            record = None

            # Try different parsing strategies
            # 1. Space-separated format
            record = self.parse_space_separated_format(line)

            # 2. Double colon format
            if not record:
                record = self.parse_double_colon_format(line)

            # 3. Regex fallback
            if not record:
                record = self.parse_line_with_regex(line)

            # Clean and validate
            if record:
                cleaned_record = self.clean_and_validate_record(record)
                if cleaned_record:
                    records.append(cleaned_record)

        # Create DataFrame
        df = pd.DataFrame(records)

        return df

    def get_processing_stats(self, df):
        """Get statistics about the processed data"""
        if df.empty:
            return {"error": "No valid records processed"}

        stats = {
            "total_records": len(df),
            "unique_users": df['user'].nunique(),
            "unique_actions": df['action'].nunique(),
            "date_range": {
                "start": df['date'].min() if 'date' in df.columns and not df['date'].isna().all() else None,
                "end": df['date'].max() if 'date' in df.columns and not df['date'].isna().all() else None
            },
            "missing_data": {
                "currency": df['currency'].isna().sum(),
                "location": df['location'].isna().sum(),
                "device": df['device'].isna().sum(),
                "amount": df['amount'].isna().sum()
            },
            "action_distribution": df['action'].value_counts().to_dict(),
            "currency_distribution": df['currency'].value_counts().to_dict() if 'currency' in df.columns else {},
            "location_distribution": df['location'].value_counts().head(10).to_dict() if 'location' in df.columns else {}
        }

        return stats
