"""
Advanced Machine Learning Techniques for Bank Term Deposit Prediction

This script demonstrates:
1. Cross-validation for robust model evaluation
2. Hyperparameter tuning using GridSearchCV
3. Feature selection using multiple methods
4. Model persistence for deployment

Author: Data Science Team
Date: December 2025
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split, cross_val_score, GridSearchCV, StratifiedKFold
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.feature_selection import SelectKBest, f_classif, RFE, SelectFromModel
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, classification_report
import joblib
import warnings
warnings.filterwarnings('ignore')

print("="*70)
print("ADVANCED MACHINE LEARNING TECHNIQUES")
print("Bank Term Deposit Prediction")
print("="*70)

# ============================================================================
# 1. LOAD AND PREPROCESS DATA
# ============================================================================
print("\n[Step 1] Loading and preprocessing data...")

df = pd.read_csv('bank-additional-full.csv', sep=';')
print(f"Dataset loaded: {df.shape[0]} records, {df.shape[1]} features")

# Encode target variable
df['y'] = df['y'].map({'no': 0, 'yes': 1})

# One-hot encode categorical features
categorical_features = df.select_dtypes(include='object').columns.tolist()
df_encoded = pd.get_dummies(df, columns=categorical_features, drop_first=True)

# Separate features and target
X = df_encoded.drop('y', axis=1)
y = df_encoded['y']

print(f"Features shape: {X.shape}")
print(f"Target distribution: {y.value_counts().to_dict()}")

# Split data
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

# Scale numerical features
numerical_features = ['age', 'duration', 'campaign', 'pdays', 'previous',
                     'emp.var.rate', 'cons.price.idx', 'cons.conf.idx',
                     'euribor3m', 'nr.employed']

scaler = StandardScaler()
X_train_scaled = X_train.copy()
X_train_scaled[numerical_features] = scaler.fit_transform(X_train[numerical_features])

X_test_scaled = X_test.copy()
X_test_scaled[numerical_features] = scaler.transform(X_test[numerical_features])

print("✅ Data preprocessing complete!")

# ============================================================================
# 2. CROSS-VALIDATION
# ============================================================================
print("\n" + "="*70)
print("[Step 2] Cross-Validation Analysis")
print("="*70)

# Define models
models = {
    'Logistic Regression': LogisticRegression(random_state=42, max_iter=1000),
    'Random Forest': RandomForestClassifier(random_state=42, n_estimators=100),
    'Gradient Boosting': GradientBoostingClassifier(random_state=42, n_estimators=100)
}

# Perform 5-fold cross-validation
cv_results = {}
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

for name, model in models.items():
    print(f"\n{name}:")
    
    # Cross-validation scores
    cv_scores = cross_val_score(model, X_train_scaled, y_train, cv=cv, 
                                scoring='roc_auc', n_jobs=-1)
    
    cv_results[name] = {
        'mean': cv_scores.mean(),
        'std': cv_scores.std(),
        'scores': cv_scores
    }
    
    print(f"  ROC-AUC: {cv_scores.mean():.4f} (+/- {cv_scores.std():.4f})")
    print(f"  Individual folds: {[f'{s:.4f}' for s in cv_scores]}")

print("\n✅ Cross-validation complete!")

# ============================================================================
# 3. HYPERPARAMETER TUNING
# ============================================================================
print("\n" + "="*70)
print("[Step 3] Hyperparameter Tuning with GridSearchCV")
print("="*70)

# Define parameter grids
param_grids = {
    'Random Forest': {
        'n_estimators': [50, 100, 200],
        'max_depth': [10, 20, 30, None],
        'min_samples_split': [2, 5, 10],
        'min_samples_leaf': [1, 2, 4]
    },
    'Gradient Boosting': {
        'n_estimators': [50, 100, 200],
        'learning_rate': [0.01, 0.1, 0.2],
        'max_depth': [3, 5, 7],
        'subsample': [0.8, 1.0]
    }
}

best_models = {}

# Random Forest tuning
print("\nTuning Random Forest...")
rf_grid = GridSearchCV(
    RandomForestClassifier(random_state=42),
    param_grids['Random Forest'],
    cv=3,
    scoring='roc_auc',
    n_jobs=-1,
    verbose=1
)
rf_grid.fit(X_train_scaled, y_train)

print(f"Best parameters: {rf_grid.best_params_}")
print(f"Best CV score: {rf_grid.best_score_:.4f}")
best_models['Random Forest'] = rf_grid.best_estimator_

# Gradient Boosting tuning
print("\nTuning Gradient Boosting...")
gb_grid = GridSearchCV(
    GradientBoostingClassifier(random_state=42),
    param_grids['Gradient Boosting'],
    cv=3,
    scoring='roc_auc',
    n_jobs=-1,
    verbose=1
)
gb_grid.fit(X_train_scaled, y_train)

print(f"Best parameters: {gb_grid.best_params_}")
print(f"Best CV score: {gb_grid.best_score_:.4f}")
best_models['Gradient Boosting'] = gb_grid.best_estimator_

print("\n✅ Hyperparameter tuning complete!")

# ============================================================================
# 4. FEATURE SELECTION
# ============================================================================
print("\n" + "="*70)
print("[Step 4] Feature Selection")
print("="*70)

# Method 1: SelectKBest (ANOVA F-statistic)
print("\nMethod 1: SelectKBest (ANOVA F-statistic)")
selector_kbest = SelectKBest(f_classif, k=20)
X_train_kbest = selector_kbest.fit_transform(X_train_scaled, y_train)
selected_features_kbest = X_train.columns[selector_kbest.get_support()].tolist()
print(f"Selected {len(selected_features_kbest)} features")
print(f"Top 10: {selected_features_kbest[:10]}")

# Method 2: Recursive Feature Elimination (RFE)
print("\nMethod 2: Recursive Feature Elimination (RFE)")
estimator = LogisticRegression(random_state=42, max_iter=1000)
selector_rfe = RFE(estimator, n_features_to_select=20, step=1)
selector_rfe.fit(X_train_scaled, y_train)
selected_features_rfe = X_train.columns[selector_rfe.get_support()].tolist()
print(f"Selected {len(selected_features_rfe)} features")
print(f"Top 10: {selected_features_rfe[:10]}")

# Method 3: Feature Importance from Random Forest
print("\nMethod 3: Feature Importance (Random Forest)")
rf_model = RandomForestClassifier(random_state=42, n_estimators=100)
rf_model.fit(X_train_scaled, y_train)
selector_model = SelectFromModel(rf_model, threshold='median', prefit=True)
selected_features_importance = X_train.columns[selector_model.get_support()].tolist()
print(f"Selected {len(selected_features_importance)} features")
print(f"Top 10: {selected_features_importance[:10]}")

# Get feature importance scores
feature_importance = pd.DataFrame({
    'feature': X_train.columns,
    'importance': rf_model.feature_importances_
}).sort_values('importance', ascending=False)

print("\nTop 15 Most Important Features:")
print(feature_importance.head(15).to_string(index=False))

print("\n✅ Feature selection complete!")

# ============================================================================
# 5. TRAIN FINAL MODEL WITH BEST CONFIGURATION
# ============================================================================
print("\n" + "="*70)
print("[Step 5] Training Final Model")
print("="*70)

# Use the best Gradient Boosting model
final_model = best_models['Gradient Boosting']

# Train on full training set
final_model.fit(X_train_scaled, y_train)

# Evaluate on test set
y_pred = final_model.predict(X_test_scaled)
y_pred_proba = final_model.predict_proba(X_test_scaled)[:, 1]

# Calculate metrics
accuracy = accuracy_score(y_test, y_pred)
precision = precision_score(y_test, y_pred)
recall = recall_score(y_test, y_pred)
f1 = f1_score(y_test, y_pred)
roc_auc = roc_auc_score(y_test, y_pred_proba)

print("\nFinal Model Performance:")
print(f"  Accuracy:  {accuracy:.4f}")
print(f"  Precision: {precision:.4f}")
print(f"  Recall:    {recall:.4f}")
print(f"  F1-Score:  {f1:.4f}")
print(f"  ROC-AUC:   {roc_auc:.4f}")

print("\nClassification Report:")
print(classification_report(y_test, y_pred, target_names=['No', 'Yes']))

print("\n✅ Final model training complete!")

# ============================================================================
# 6. SAVE MODEL AND ARTIFACTS
# ============================================================================
print("\n" + "="*70)
print("[Step 6] Saving Model and Artifacts")
print("="*70)

# Save the final model
joblib.dump(final_model, 'model_final.pkl')
print("✅ Model saved: model_final.pkl")

# Save the scaler
joblib.dump(scaler, 'scaler.pkl')
print("✅ Scaler saved: scaler.pkl")

# Save feature names
joblib.dump(X_train.columns.tolist(), 'feature_names.pkl')
print("✅ Feature names saved: feature_names.pkl")

# Save feature importance
feature_importance.to_csv('feature_importance.csv', index=False)
print("✅ Feature importance saved: feature_importance.csv")

# Save model metadata
metadata = {
    'model_type': 'GradientBoostingClassifier',
    'best_params': gb_grid.best_params_,
    'cv_score': gb_grid.best_score_,
    'test_accuracy': accuracy,
    'test_precision': precision,
    'test_recall': recall,
    'test_f1': f1,
    'test_roc_auc': roc_auc,
    'n_features': X_train.shape[1],
    'training_samples': X_train.shape[0],
    'test_samples': X_test.shape[0]
}

import json
with open('model_metadata.json', 'w') as f:
    json.dump(metadata, f, indent=4)
print("✅ Metadata saved: model_metadata.json")

# ============================================================================
# 7. VISUALIZATIONS
# ============================================================================
print("\n" + "="*70)
print("[Step 7] Creating Visualizations")
print("="*70)

# Create visualizations directory
import os
os.makedirs('visualizations', exist_ok=True)

# 1. Cross-validation results
fig, ax = plt.subplots(figsize=(10, 6))
cv_data = pd.DataFrame({
    'Model': list(cv_results.keys()),
    'Mean ROC-AUC': [cv_results[m]['mean'] for m in cv_results.keys()],
    'Std': [cv_results[m]['std'] for m in cv_results.keys()]
})
ax.barh(cv_data['Model'], cv_data['Mean ROC-AUC'], xerr=cv_data['Std'], 
        color='steelblue', alpha=0.7)
ax.set_xlabel('ROC-AUC Score', fontsize=12)
ax.set_title('Cross-Validation Results (5-Fold)', fontsize=14, fontweight='bold')
ax.grid(axis='x', alpha=0.3)
plt.tight_layout()
plt.savefig('visualizations/cross_validation_results.png', dpi=300, bbox_inches='tight')
print("✅ Saved: visualizations/cross_validation_results.png")
plt.close()

# 2. Feature importance
fig, ax = plt.subplots(figsize=(12, 8))
top_features = feature_importance.head(15)
ax.barh(range(len(top_features)), top_features['importance'], color='coral')
ax.set_yticks(range(len(top_features)))
ax.set_yticklabels(top_features['feature'])
ax.set_xlabel('Importance Score', fontsize=12)
ax.set_title('Top 15 Feature Importances', fontsize=14, fontweight='bold')
ax.invert_yaxis()
ax.grid(axis='x', alpha=0.3)
plt.tight_layout()
plt.savefig('visualizations/feature_importance.png', dpi=300, bbox_inches='tight')
print("✅ Saved: visualizations/feature_importance.png")
plt.close()

print("\n" + "="*70)
print("✅ ADVANCED MODELING COMPLETE!")
print("="*70)
print("\nGenerated Files:")
print("  - model_final.pkl (trained model)")
print("  - scaler.pkl (feature scaler)")
print("  - feature_names.pkl (feature list)")
print("  - feature_importance.csv (feature rankings)")
print("  - model_metadata.json (model info)")
print("  - visualizations/ (charts)")
print("\nNext step: Run the Streamlit app!")
print("  Command: streamlit run app.py")
print("="*70)
