"""
AWS SageMaker Deployment Script for Bank Term Deposit Prediction Model

This script demonstrates how to deploy the trained model to AWS SageMaker
for production use. It includes:
1. Model training on SageMaker
2. Endpoint deployment
3. Lambda function for API
4. Model monitoring setup

Prerequisites:
- AWS account with SageMaker access
- AWS CLI configured with credentials
- boto3 and sagemaker Python packages installed
"""

import boto3
import sagemaker
from sagemaker.sklearn import SKLearn
from sagemaker.model_monitor import DefaultModelMonitor
import json

# Configuration
REGION = 'us-east-1'
BUCKET_NAME = 'bank-ml-bucket'  # Change to your S3 bucket
ROLE_ARN = 'arn:aws:iam::YOUR_ACCOUNT_ID:role/SageMakerRole'  # Change to your IAM role

# Initialize SageMaker session
sagemaker_session = sagemaker.Session(boto_session=boto3.Session(region_name=REGION))
role = ROLE_ARN


def upload_data_to_s3():
    """Upload training data to S3"""
    s3_client = boto3.client('s3', region_name=REGION)
    
    # Upload raw data
    s3_client.upload_file(
        'bank-additional-full.csv',
        BUCKET_NAME,
        'data/raw/bank-additional-full.csv'
    )
    
    print(f"✅ Data uploaded to s3://{BUCKET_NAME}/data/raw/")


def create_training_script():
    """Create the training script for SageMaker"""
    training_script = """
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import GradientBoostingClassifier
import joblib
import argparse
import os

def preprocess_data(df):
    '''Preprocess the bank marketing data'''
    # Encode target variable
    df['y'] = df['y'].map({'no': 0, 'yes': 1})
    
    # One-hot encode categorical features
    categorical_features = df.select_dtypes(include='object').columns.tolist()
    df_encoded = pd.get_dummies(df, columns=categorical_features, drop_first=True)
    
    return df_encoded

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    
    # Hyperparameters
    parser.add_argument('--n_estimators', type=int, default=100)
    parser.add_argument('--max_depth', type=int, default=10)
    parser.add_argument('--learning_rate', type=float, default=0.1)
    
    # SageMaker specific arguments
    parser.add_argument('--model-dir', type=str, default=os.environ.get('SM_MODEL_DIR'))
    parser.add_argument('--train', type=str, default=os.environ.get('SM_CHANNEL_TRAIN'))
    
    args = parser.parse_args()
    
    # Load data
    train_data = pd.read_csv(os.path.join(args.train, 'bank-additional-full.csv'), sep=';')
    
    # Preprocess
    df_processed = preprocess_data(train_data)
    
    # Split features and target
    X = df_processed.drop('y', axis=1)
    y = df_processed['y']
    
    # Split data
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    # Scale numerical features
    numerical_features = ['age', 'duration', 'campaign', 'pdays', 'previous',
                         'emp.var.rate', 'cons.price.idx', 'cons.conf.idx',
                         'euribor3m', 'nr.employed']
    
    scaler = StandardScaler()
    X_train[numerical_features] = scaler.fit_transform(X_train[numerical_features])
    X_test[numerical_features] = scaler.transform(X_test[numerical_features])
    
    # Train model
    model = GradientBoostingClassifier(
        n_estimators=args.n_estimators,
        max_depth=args.max_depth,
        learning_rate=args.learning_rate,
        random_state=42
    )
    
    model.fit(X_train, y_train)
    
    # Evaluate
    train_score = model.score(X_train, y_train)
    test_score = model.score(X_test, y_test)
    
    print(f'Training accuracy: {train_score:.4f}')
    print(f'Test accuracy: {test_score:.4f}')
    
    # Save model and scaler
    joblib.dump(model, os.path.join(args.model_dir, 'model.joblib'))
    joblib.dump(scaler, os.path.join(args.model_dir, 'scaler.joblib'))
    joblib.dump(X.columns.tolist(), os.path.join(args.model_dir, 'feature_names.joblib'))
"""
    
    with open('train.py', 'w') as f:
        f.write(training_script)
    
    print("✅ Training script created: train.py")


def train_model():
    """Train model on SageMaker"""
    sklearn_estimator = SKLearn(
        entry_point='train.py',
        role=role,
        instance_type='ml.m5.xlarge',
        framework_version='1.0-1',
        py_version='py3',
        hyperparameters={
            'n_estimators': 100,
            'max_depth': 10,
            'learning_rate': 0.1
        },
        sagemaker_session=sagemaker_session
    )
    
    # Start training
    sklearn_estimator.fit({'train': f's3://{BUCKET_NAME}/data/raw/'})
    
    print("✅ Model training completed!")
    return sklearn_estimator


def deploy_endpoint(estimator):
    """Deploy model to SageMaker endpoint"""
    predictor = estimator.deploy(
        instance_type='ml.t2.medium',
        initial_instance_count=1,
        endpoint_name='bank-deposit-predictor'
    )
    
    print("✅ Model deployed to endpoint: bank-deposit-predictor")
    return predictor


def create_lambda_function():
    """Create Lambda function code for API"""
    lambda_code = """
import json
import boto3

def lambda_handler(event, context):
    '''
    Lambda function to invoke SageMaker endpoint for predictions
    
    Expected input:
    {
        "customer_data": {
            "age": 30,
            "job": "technician",
            "marital": "married",
            ...
        }
    }
    '''
    
    # Initialize SageMaker runtime client
    runtime = boto3.client('sagemaker-runtime')
    
    try:
        # Extract customer data from event
        customer_data = event.get('body', {})
        if isinstance(customer_data, str):
            customer_data = json.loads(customer_data)
        
        # Invoke SageMaker endpoint
        response = runtime.invoke_endpoint(
            EndpointName='bank-deposit-predictor',
            ContentType='application/json',
            Body=json.dumps(customer_data)
        )
        
        # Parse response
        result = json.loads(response['Body'].read().decode())
        
        # Format response
        prediction = result[0]
        probability = result[1] if len(result) > 1 else None
        
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'prediction': 'yes' if prediction == 1 else 'no',
                'probability': probability,
                'message': 'Prediction successful'
            })
        }
        
    except Exception as e:
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'error': str(e),
                'message': 'Prediction failed'
            })
        }
"""
    
    with open('lambda_function.py', 'w') as f:
        f.write(lambda_code)
    
    print("✅ Lambda function code created: lambda_function.py")
    print("   Deploy this to AWS Lambda and connect to API Gateway")


def setup_model_monitoring(endpoint_name):
    """Set up model monitoring for drift detection"""
    monitor = DefaultModelMonitor(
        role=role,
        instance_count=1,
        instance_type='ml.m5.xlarge',
        sagemaker_session=sagemaker_session
    )
    
    # Create monitoring schedule
    monitor.create_monitoring_schedule(
        endpoint_input=endpoint_name,
        output_s3_uri=f's3://{BUCKET_NAME}/monitoring/',
        schedule_cron_expression='cron(0 * * * ? *)',  # Hourly
        statistics=f's3://{BUCKET_NAME}/monitoring/statistics.json',
        constraints=f's3://{BUCKET_NAME}/monitoring/constraints.json'
    )
    
    print("✅ Model monitoring configured (hourly checks)")


def create_inference_script():
    """Create inference script for the endpoint"""
    inference_script = """
import joblib
import pandas as pd
import numpy as np

def model_fn(model_dir):
    '''Load model from model directory'''
    model = joblib.load(f'{model_dir}/model.joblib')
    scaler = joblib.load(f'{model_dir}/scaler.joblib')
    feature_names = joblib.load(f'{model_dir}/feature_names.joblib')
    
    return {
        'model': model,
        'scaler': scaler,
        'feature_names': feature_names
    }

def input_fn(request_body, content_type='application/json'):
    '''Parse input data'''
    if content_type == 'application/json':
        data = json.loads(request_body)
        return pd.DataFrame([data])
    else:
        raise ValueError(f'Unsupported content type: {content_type}')

def predict_fn(input_data, model_dict):
    '''Make predictions'''
    model = model_dict['model']
    scaler = model_dict['scaler']
    feature_names = model_dict['feature_names']
    
    # Preprocess input (same as training)
    # ... (add preprocessing logic)
    
    # Make prediction
    prediction = model.predict(input_data)
    probability = model.predict_proba(input_data)[:, 1]
    
    return {
        'prediction': int(prediction[0]),
        'probability': float(probability[0])
    }

def output_fn(prediction, accept='application/json'):
    '''Format output'''
    if accept == 'application/json':
        return json.dumps(prediction), accept
    else:
        raise ValueError(f'Unsupported accept type: {accept}')
"""
    
    with open('inference.py', 'w') as f:
        f.write(inference_script)
    
    print("✅ Inference script created: inference.py")


def main():
    """Main deployment workflow"""
    print("=" * 60)
    print("AWS SageMaker Deployment for Bank Term Deposit Prediction")
    print("=" * 60)
    
    # Step 1: Upload data
    print("\n[Step 1] Uploading data to S3...")
    upload_data_to_s3()
    
    # Step 2: Create training script
    print("\n[Step 2] Creating training script...")
    create_training_script()
    
    # Step 3: Create inference script
    print("\n[Step 3] Creating inference script...")
    create_inference_script()
    
    # Step 4: Train model (commented out - requires AWS credentials)
    print("\n[Step 4] Training model on SageMaker...")
    print("   ⚠️  Uncomment the following lines to actually train:")
    print("   estimator = train_model()")
    # estimator = train_model()
    
    # Step 5: Deploy endpoint (commented out)
    print("\n[Step 5] Deploying model endpoint...")
    print("   ⚠️  Uncomment the following lines to actually deploy:")
    print("   predictor = deploy_endpoint(estimator)")
    # predictor = deploy_endpoint(estimator)
    
    # Step 6: Create Lambda function
    print("\n[Step 6] Creating Lambda function...")
    create_lambda_function()
    
    # Step 7: Setup monitoring (commented out)
    print("\n[Step 7] Setting up model monitoring...")
    print("   ⚠️  Uncomment the following lines to setup monitoring:")
    print("   setup_model_monitoring('bank-deposit-predictor')")
    # setup_model_monitoring('bank-deposit-predictor')
    
    print("\n" + "=" * 60)
    print("✅ Deployment scripts created successfully!")
    print("=" * 60)
    print("\nNext steps:")
    print("1. Configure AWS credentials (aws configure)")
    print("2. Update BUCKET_NAME and ROLE_ARN in this script")
    print("3. Uncomment the actual deployment lines")
    print("4. Run: python deploy_aws.py")
    print("5. Create API Gateway and connect to Lambda function")
    print("6. Test the endpoint with sample data")
    print("\nEstimated monthly cost: ~$66.40")
    print("=" * 60)


if __name__ == '__main__':
    main()
