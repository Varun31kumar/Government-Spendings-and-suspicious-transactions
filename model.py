import pandas as pd
from sklearn.ensemble import IsolationForest

def detect_fraud(file_path):
    data = pd.read_csv(file_path)

    # 👉 Use only amount for analysis (new dataset)
    X = data[['amount']]

    # Train model
    model = IsolationForest(contamination=0.2)
    data['anomaly'] = model.fit_predict(X)

    # Convert to Yes/No
    data['fraud'] = data['anomaly'].apply(lambda x: "Yes" if x == -1 else "No")

    # 🔥 Explanation logic (UPDATED)
    def explain(row):
        reasons = []

        if row['amount'] > 1000000:
            reasons.append("Very high government spending")

        if row['status'] == "Pending":
            reasons.append("Pending approval")

        return ", ".join(reasons)

    data['reason'] = data.apply(explain, axis=1)

    return data