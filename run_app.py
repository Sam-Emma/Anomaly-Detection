#!/usr/bin/env python3
"""
Simple runner script for the Fraud Monitoring Application
This script handles setup and launches the Streamlit app
"""

import os
import sys
import subprocess
import time


def check_requirements():
    """Check if required files exist"""
    required_files = [
        'app.py',
        'fraud_predictor.py', 
        'log_processor.py',
        'utils.py',
        'requirements.txt'
    ]

    missing_files = []
    for file in required_files:
        if not os.path.exists(file):
            missing_files.append(file)

    if missing_files:
        print("Missing required files:")
        for file in missing_files:
            print(f"   - {file}")
        return False

    print("All required files found")
    return True


def check_models():
    """Check if models exist, create mock models if not"""
    model_dir = "fraud_models"
    model_files = [
        'scaler.pkl',
        'label_encoders.pkl', 
        'models.pkl',
        'thresholds.json',
        'user_stats.json',
        'metadata.json'
    ]

    if not os.path.exists(model_dir):
        print(f"Creating {model_dir} directory...")
        os.makedirs(model_dir)

    missing_models = []
    for file in model_files:
        if not os.path.exists(os.path.join(model_dir, file)):
            missing_models.append(file)

    if missing_models:
        print(" Missing model files, creating mock models...")
        try:
            import create_mock_models
            create_mock_models.create_mock_models()
            print("Mock models created successfully")
        except Exception as e:
            print(f"Failed to create mock models: {e}")
            return False
    else:
        print("All model files found")

    return True


def check_log_file():
    """Check if transaction log exists"""
    log_files = ['transaction.log', 'sample_transaction.log']

    for log_file in log_files:
        if os.path.exists(log_file):
            if log_file == 'sample_transaction.log' and not os.path.exists('transaction.log'):
                print(f"Copying {log_file} to transaction.log...")
                import shutil
                shutil.copy(log_file, 'transaction.log')
            print(f"Transaction log found: {log_file}")
            return True

    print("No transaction log found, creating sample log...")

    # Create a simple sample log
    sample_data = """2025-08-01 14:30:00,user1069,purchase,150.00,£,London,iPhone 13
2025-08-01 23:45:00,user9999,withdrawal,9999.99,$,Unknown,Unknown
2025-08-01 16:20:00,user1034,deposit,500.00,£,Birmingham,Pixel 6
2025-08-01 02:15:00,user1076,transfer,5000.00,€,Glasgow,Samsung Galaxy S10
2025-08-01 11:45:00,user1068,purchase,85.50,$,Leeds,iPhone 13"""

    with open('transaction.log', 'w') as f:
        f.write(sample_data)

    print("✅ Sample transaction log created")
    return True


def install_requirements():
    """Install required packages"""
    try:
        print("Installing requirements...")
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt', '--quiet'])
        print("Requirements installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"Failed to install requirements: {e}")
        return False


def launch_streamlit():
    """Launch the Streamlit application"""
    try:
        print("\nLaunching Fraud Monitoring Application...")
        print("The app will open in your browser automatically")
        print("If it doesn't open, visit: http://localhost:8501")
        print("\nPress Ctrl+C to stop the application\n")

        # Small delay to let user read the message
        time.sleep(2)

        # Launch Streamlit
        subprocess.run([
            sys.executable, '-m', 'streamlit', 'run', 'app.py',
            '--server.headless', 'false',
            '--server.port', '8501',
            '--browser.gatherUsageStats', 'false'
        ])

    except KeyboardInterrupt:
        print("\nApplication stopped by user")
    except Exception as e:
        print(f"ailed to launch Streamlit: {e}")
        return False

    return True


def main():
    """Main runner function"""
    print("🛡️  FRAUD MONITORING APPLICATION LAUNCHER")
    print("=" * 50)

    # Check system requirements
    if not check_requirements():
        print("\nSetup failed - missing required files")
        return False

    # Install requirements
    if not install_requirements():
        print("\nSetup failed - could not install requirements")
        return False

    # Check/create models
    if not check_models():
        print("\nSetup failed - could not setup models")
        return False

    # Check/create log file
    if not check_log_file():
        print("\nSetup failed - could not setup transaction log")
        return False

    print("\nSetup completed successfully!")
    print("Ready to launch application...")

    # Launch application
    return launch_streamlit()


if __name__ == "__main__":
    success = main()
    if not success:
        print("\n Try running the components manually:")
        print("   1. pip install -r requirements.txt")
        print("   2. python create_mock_models.py")
        print("   3. streamlit run app.py")
        sys.exit(1)
