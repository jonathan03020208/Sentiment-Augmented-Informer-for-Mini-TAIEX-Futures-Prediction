import numpy as np
import pandas as pd
from utils.tools import MinMaxScaler

def calculate_metrics(predictions, ground_truth):
    """
    Calculate MSE, RMSE, MAE, MAPE, and Directional Accuracy (Hit Rate).

    Parameters:
    - predictions (np.array): Predicted values.
    - ground_truth (np.array): Actual values.

    Returns:
    - dict: Dictionary containing the calculated metrics.
    """
    #scaler = MinMaxScaler()
    #scaler.load_params('financial_data_daily_close_dayOnly_scaler_params_minmax.npz')
    #predictions  = scaler.inverse_transform(predictions)
    #ground_truth  = scaler.inverse_transform(ground_truth)
    
    # Ensure inputs are numpy arrays
    predictions = np.array(predictions)
    ground_truth = np.array(ground_truth)
    
    nan_indices = np.where(np.isnan(ground_truth))[0]
    for idx in nan_indices:
        if idx > 0:
            ground_truth[idx] = ground_truth[idx - 1]
            

    # Calculate MSE
    mse = np.mean((predictions - ground_truth) ** 2)

    # Calculate RMSE
    rmse = np.sqrt(mse)

    # Calculate MAE
    mae = np.mean(np.abs(predictions - ground_truth))

    # Calculate MAPE (avoid division by zero)
    #mape = np.mean(np.abs((predictions - ground_truth) / ground_truth)) * 100 if np.all(ground_truth != 0) else np.inf
    non_zero_mask = np.abs(ground_truth) > 1e-8
    if np.any(non_zero_mask):
        mape = np.mean(np.abs((predictions[non_zero_mask] - ground_truth[non_zero_mask]) / ground_truth[non_zero_mask])) * 100
    else:
        mape = np.inf
    
    # Calculate Directional Accuracy (Hit Rate)
    sign_pred = np.sign(np.diff(predictions))
    sign_actual = np.sign(np.diff(ground_truth))
    directional_accuracy = np.mean(sign_pred == sign_actual)

    return {
        'MSE': mse,
        'RMSE': rmse,
        'MAE': mae,
        'MAPE': mape,
        'Directional Accuracy': directional_accuracy
    }

# Example usage
#predictions = np.load('real_prediction_37.npy').flatten()
#predictions = np.load('real_prediction_numbers.npy').flatten()
#predictions = np.load('real_prediction_44.npy').flatten()
#predictions = np.load('real_prediction_53_future.npy').flatten()
predictions = np.load('C:/Users/dcslab/Desktop/financeNewsTest/backtest/Test 55 With New News Data Cont/real_prediction_unstandardized.npy').flatten()


#ground_truth = np.load('trueClose.npy').flatten()
ground_truth = np.load('C:/Users/dcslab/Desktop/financeNewsTest/backtest/Test 55 With New News Data Cont/real_true_unstandardized.npy').flatten()

metrics = calculate_metrics(predictions, ground_truth)

# Convert metrics to DataFrame for better readability
metrics_df = pd.DataFrame(list(metrics.items()), columns=['Metric', 'Value'])

# Save metrics to CSV
metrics_df.to_csv('evaluation_metrics.csv', index=False)

print(metrics_df)