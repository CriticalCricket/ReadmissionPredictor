# ml-scripts/generate_and_insert_data.py

import pandas as pd
import numpy as np
import psycopg2
from psycopg2 import sql
import random
import time
import matplotlib.pyplot as plt # Ensure this is imported
import seaborn as sns # Ensure this is imported
from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix, roc_curve
import joblib # For saving the model

# --- Configuration for Database Connection ---
DB_NAME = "readmission_db_dev"
DB_USER = "user"
DB_PASSWORD = "password"
DB_HOST = "localhost"
DB_PORT = "5432"

# --- 1. Data Generation (Simulating Data Acquisition from PostgreSQL) ---
print("Generating synthetic patient data...")

np.random.seed(42) # for reproducibility

num_patients = 5000
data = {
    'age': np.random.randint(20, 90, num_patients),
    'gender': np.random.choice(['Male', 'Female', 'Other'], num_patients, p=[0.49, 0.49, 0.02]),
    'diagnosis': np.random.choice([
        'Heart Failure', 'Diabetes', 'COPD', 'Pneumonia', 'Stroke',
        'Hypertension', 'Asthma', 'Kidney Disease', 'Cancer', 'Fracture'
    ], num_patients),
    'length_of_stay': np.random.randint(1, 30, num_patients),
    'num_previous_admissions': np.random.randint(0, 7, num_patients),
    'medication_count': np.random.randint(1, 15, num_patients),
    'insurance_type': np.random.choice(['Medicare', 'Private', 'Medicaid', 'Uninsured'], num_patients, p=[0.35, 0.45, 0.15, 0.05]),
    'comorbidities': np.random.randint(0, 6, num_patients),
    'discharge_disposition': np.random.choice([
        'Home', 'Rehab', 'Skilled Nursing Facility', 'Hospice', 'Other'
    ], num_patients),
}

readmitted_status = []
for i in range(num_patients):
    age = data['age'][i]
    diag = data['diagnosis'][i]
    comorb = data['comorbidities'][i]
    los = data['length_of_stay'][i]

    is_readmitted = 0
    if (age > 70 and random.random() < 0.4) or \
       (diag in ['Heart Failure', 'COPD', 'Stroke'] and random.random() < 0.3) or \
       (comorb > 2 and random.random() < 0.25) or \
       (los > 10 and random.random() < 0.2):
        is_readmitted = 1

    if random.random() < 0.85 and is_readmitted == 0:
        pass
    elif random.random() < 0.15 and is_readmitted == 1:
        pass
    else:
        is_readmitted = np.random.choice([0, 1], p=[0.85, 0.15])

    readmitted_status.append(is_readmitted)

data['readmitted_30_days'] = readmitted_status

df = pd.DataFrame(data)

# Convert the 'readmitted_30_days' column to boolean type for PostgreSQL
df['readmitted_30_days'] = df['readmitted_30_days'].astype(bool)

# Introduce some missing values for demonstration of preprocessing later
df.loc[np.random.choice(df.index, int(num_patients * 0.02), replace=False), 'medication_count'] = np.nan
df.loc[np.random.choice(df.index, int(num_patients * 0.01), replace=False), 'gender'] = np.nan
df.loc[np.random.choice(df.index, int(num_patients * 0.005), replace=False), 'insurance_type'] = np.nan

print(f"Generated {num_patients} patient records.")
print("Sample data head:")
print(df.head())
print("\nMissing values introduced:")
print(df.isnull().sum())

# --- 2. Connect to PostgreSQL and Insert Data ---
print("\nConnecting to PostgreSQL and inserting data...")

conn = None
try:
    time.sleep(5) # Keep this delay
    conn = psycopg2.connect(
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT
    )
    cur = conn.cursor()

    columns = [
        'age', 'gender', 'diagnosis', 'length_of_stay', 'num_previous_admissions',
        'medication_count', 'insurance_type', 'comorbidities',
        'discharge_disposition', 'readmitted_30_days'
    ]
    insert_statement = sql.SQL(
        "INSERT INTO patients ({}) VALUES ({})"
    ).format(
        sql.SQL(', ').join(map(sql.Identifier, columns)),
        sql.SQL(', ').join(sql.Placeholder() * len(columns))
    )

    records_to_insert = []
    for index, row in df.iterrows():
        record = tuple(None if pd.isna(x) else x for x in row[columns])
        records_to_insert.append(record)

    cur.executemany(insert_statement, records_to_insert)
    conn.commit()

    print(f"Successfully inserted {len(records_to_insert)} records into the 'patients' table.")

    cur.execute("SELECT COUNT(*) FROM patients;")
    count = cur.fetchone()[0]
    print(f"Total records in 'patients' table after insertion: {count}")

except psycopg2.Error as e:
    print(f"Database error: {e}")
    if conn:
        conn.rollback()
except Exception as e:
    print(f"An unexpected error occurred: {e}")
finally:
    if conn:
        cur.close()
        conn.close()
        print("Database connection closed.")

# --- 3. Data Preprocessing & Feature Engineering (for ML) ---
print("\n--- Starting Data Preprocessing & Feature Engineering for ML ---")

# Handle Missing Values (again, as a separate step for clarity for ML pipeline)
df['medication_count'].fillna(df['medication_count'].median(), inplace=True)
df['gender'].fillna(df['gender'].mode()[0], inplace=True)
df['insurance_type'].fillna(df['insurance_type'].mode()[0], inplace=True)

print("\nMissing Values After Imputation (for ML):")
print(df.isnull().sum())

# Create New Features:
df['age_group'] = pd.cut(df['age'],
                         bins=[0, 30, 50, 70, 100],
                         labels=['<30', '30-50', '51-70', '71+'],
                         right=False).astype(str) # Convert to string for consistent one-hot encoding

df['is_severe_diagnosis'] = df['diagnosis'].apply(lambda x: 1 if x in ['Heart Failure', 'Stroke', 'COPD'] else 0)

print("\nDataFrame Head after Feature Engineering (for ML):")
print(df.head())

# Transform Categorical Variables (One-Hot Encoding):
categorical_cols_for_ml = ['gender', 'diagnosis', 'insurance_type', 'age_group', 'discharge_disposition']
df_encoded_ml = pd.get_dummies(df, columns=categorical_cols_for_ml, drop_first=True, dtype=int)

print("\nDataFrame Head after One-Hot Encoding (for ML):")
print(df_encoded_ml.head())
print(f"\nDataFrame shape after encoding (for ML): {df_encoded_ml.shape}")

# Separate features (X) and target (y)
X = df_encoded_ml.drop('readmitted_30_days', axis=1)
y = df_encoded_ml['readmitted_30_days']

# Split data into training and testing sets
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

print(f"\nTraining set shape: {X_train.shape}")
print(f"Testing set shape: {X_test.shape}")
print(f"Readmission distribution in training set:\n{y_train.value_counts(normalize=True)}")
print(f"Readmission distribution in testing set:\n{y_test.value_counts(normalize=True)}")

# --- 4. Model Selection & Training ---
print("\n--- Training Model ---")
model = LogisticRegression(random_state=42, solver='liblinear', class_weight='balanced')
model.fit(X_train, y_train)
print("Model training complete.")

# --- 5. Model Evaluation & Refinement ---
print("\n--- Evaluating Model ---")

y_pred = model.predict(X_test)
y_pred_proba = model.predict_proba(X_test)[:, 1]

accuracy = accuracy_score(y_test, y_pred)
precision = precision_score(y_test, y_pred)
recall = recall_score(y_test, y_pred)
f1 = f1_score(y_test, y_pred)
roc_auc = roc_auc_score(y_test, y_pred_proba)

print(f"Accuracy: {accuracy:.4f}")
print(f"Precision: {precision:.4f}")
print(f"Recall: {recall:.4f}")
print(f"F1-Score: {f1:.4f}")
print(f"AUC-ROC: {roc_auc:.4f}")

# Confusion Matrix Plot
cm = confusion_matrix(y_test, y_pred)
plt.figure(figsize=(6, 5))
sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
            xticklabels=['Predicted Not Readmitted', 'Predicted Readmitted'],
            yticklabels=['Actual Not Readmitted', 'Actual Readmitted'])
plt.title('Confusion Matrix')
plt.ylabel('Actual Label')
plt.xlabel('Predicted Label')
plt.savefig('confusion_matrix.png') # Save as PNG
plt.close() # Close the plot to free memory
print("Confusion Matrix saved to confusion_matrix.png")


# ROC Curve Plot
fpr, tpr, thresholds = roc_curve(y_test, y_pred_proba)
plt.figure(figsize=(8, 6))
plt.plot(fpr, tpr, color='blue', lw=2, label=f'ROC curve (area = {roc_auc:.2f})')
plt.plot([0, 1], [0, 1], color='gray', linestyle='--')
plt.xlim([0.0, 1.0])
plt.ylim([0.0, 1.05])
plt.xlabel('False Positive Rate')
plt.ylabel('True Positive Rate')
plt.title('Receiver Operating Characteristic (ROC) Curve')
plt.legend(loc="lower right")
plt.savefig('roc_curve.png') # Save as PNG
plt.close() # Close the plot to free memory
print("ROC Curve saved to roc_curve.png")


# --- 6. Model Persistence (Saving the Trained Model) ---
print("\n--- Hyperparameter Tuning (GridSearchCV) ---")
param_grid = {
    'C': [0.001, 0.01, 0.1, 1, 10, 100],
    'solver': ['liblinear', 'lbfgs']
}

grid_search = GridSearchCV(LogisticRegression(random_state=42, class_weight='balanced'), param_grid, cv=5, scoring='roc_auc', n_jobs=-1, verbose=1)
grid_search.fit(X_train, y_train)

print(f"\nBest hyperparameters found: {grid_search.best_params_}")
print(f"Best cross-validation AUC-ROC score: {grid_search.best_score_:.4f}")

best_model = grid_search.best_estimator_
y_pred_best = best_model.predict(X_test)
y_pred_proba_best = best_model.predict_proba(X_test)[:, 1]
roc_auc_best = roc_auc_score(y_test, y_pred_proba_best)

print(f"Test AUC-ROC with best model: {roc_auc_best:.4f}")

model_filename = 'readmission_risk_model.joblib'
joblib.dump(best_model, model_filename)
print(f"\nBest model saved to {model_filename}")