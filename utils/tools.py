import numpy as np
import torch


class StandardScaler():
    def __init__(self):
        self.mean = 0.
        self.std = 1.
    
    def fit(self, data):
        self.mean = data.mean(0)
        self.std = data.std(0)
        print()

    def transform(self, data):
        mean = torch.from_numpy(self.mean).type_as(data).to(data.device) if torch.is_tensor(data) else self.mean
        std = torch.from_numpy(self.std).type_as(data).to(data.device) if torch.is_tensor(data) else self.std
        return (data - mean) / std

    def inverse_transform(self, data):
        mean = torch.from_numpy(self.mean).type_as(data).to(data.device) if torch.is_tensor(data) else self.mean
        std = torch.from_numpy(self.std).type_as(data).to(data.device) if torch.is_tensor(data) else self.std
        if data.shape[-1] != mean.shape[-1]:
            mean = mean[-1:]
            std = std[-1:]
        return (data * std) + mean

    def save_params(self, path):
        """Save scaling parameters to a file"""
        # Save as numpy arrays
        np.savez(path, mean=self.mean, std=self.std)
        # Also save as text file for easy reading
        txt_path = path.replace('.npz', '.txt')
        with open(txt_path, 'w') as f:
            f.write(f"Mean values: {self.mean}\n")
            f.write(f"Std values: {self.std}\n")
            f.write(f"Feature names: {['Open', 'High', 'Low', 'Close', 'Volume', 'Target']}\n")
        
    def load_params(self, path):
        """Load scaling parameters from a file"""
        params = np.load(path)
        self.mean = params['mean']
        self.std = params['std']
        return self

class MinMaxScaler:
    def __init__(self):
        self.min_ = None
        self.max_ = None
        
    def fit(self, data):
        self.min_ = np.min(data, axis=0)
        self.max_ = np.max(data, axis=0)
        return self
        
    def transform(self, data):
        min_ = torch.from_numpy(self.min_).type_as(data).to(data.device) if torch.is_tensor(data) else self.min_
        max_ = torch.from_numpy(self.max_).type_as(data).to(data.device) if torch.is_tensor(data) else self.max_
        return (data - min_) / (max_ - min_)
        
    def inverse_transform(self, data):
        min_ = torch.from_numpy(self.min_).type_as(data).to(data.device) if torch.is_tensor(data) else self.min_
        max_ = torch.from_numpy(self.max_).type_as(data).to(data.device) if torch.is_tensor(data) else self.max_
        if data.shape[-1] != min_.shape[-1]:
            min_ = min_[-1:]
            max_ = max_[-1:]
        return data * (max_ - min_) + min_

    def save_params(self, path):
        """Save scaling parameters to a file"""
        # Save as numpy arrays
        np.savez(path, min_=self.min_, max_=self.max_)
        # Also save as text file for easy reading
        txt_path = path.replace('.npz', '.txt')
        with open(txt_path, 'w') as f:
            f.write(f"Min values: {self.min_}\n")
            f.write(f"Max values: {self.max_}\n")
            f.write(f"Feature names: {['Open', 'High', 'Low', 'Close', 'Volume', 'Target']}\n")
        
    def load_params(self, path):
        """Load scaling parameters from a file"""
        params = np.load(path)
        self.min_ = params['min_']
        self.max_ = params['max_']
        return self
class DoubleMinMaxScaler:
    def __init__(self):
        self.min1_ = None
        self.max1_ = None
        self.min2_ = None
        self.max2_ = None

    def fit(self, data):
        # First Min-Max scaling
        min1 = np.min(data, axis=0)
        max1 = np.max(data, axis=0)
        scaled_data = (data - min1) / (max1 - min1)

        # Second Min-Max scaling
        min2 = np.min(scaled_data, axis=0)
        max2 = np.max(scaled_data, axis=0)

        self.min1_ = min1
        self.max1_ = max1
        self.min2_ = min2
        self.max2_ = max2

        return self

    def transform(self, data):
        # First Min-Max scaling
        min1 = torch.from_numpy(self.min1_).type_as(data).to(data.device) if torch.is_tensor(data) else self.min1_
        max1 = torch.from_numpy(self.max1_).type_as(data).to(data.device) if torch.is_tensor(data) else self.max1_
        scaled_data = (data - min1) / (max1 - min1)

        # Second Min-Max scaling
        min2 = torch.from_numpy(self.min2_).type_as(data).to(data.device) if torch.is_tensor(data) else self.min2_
        max2 = torch.from_numpy(self.max2_).type_as(data).to(data.device) if torch.is_tensor(data) else self.max2_
        return (scaled_data - min2) / (max2 - min2)

    def inverse_transform(self, data):
        # Reverse second Min-Max scaling
        min2 = torch.from_numpy(self.min2_).type_as(data).to(data.device) if torch.is_tensor(data) else self.min2_
        max2 = torch.from_numpy(self.max2_).type_as(data).to(data.device) if torch.is_tensor(data) else self.max2_
        if data.shape[-1] != min2.shape[-1]:
            min2 = min2[-1:]
            max2 = max2[-1:]
        data = data * (max2 - min2) + min2

        # Reverse first Min-Max scaling
        min1 = torch.from_numpy(self.min1_).type_as(data).to(data.device) if torch.is_tensor(data) else self.min1_
        max1 = torch.from_numpy(self.max1_).type_as(data).to(data.device) if torch.is_tensor(data) else self.max1_
        if data.shape[-1] != min1.shape[-1]:
            min1 = min1[-1:]
            max1 = max1[-1:]
        return data * (max1 - min1) + min1

    def save_params(self, path):
        """Save scaling parameters to a file"""
        # Save as numpy arrays
        np.savez(path, min1=self.min1_, max1=self.max1_, min2=self.min2_, max2=self.max2_)

        # Save as a human-readable text file
        txt_path = path.replace('.npz', '.txt')
        with open(txt_path, 'w') as f:
            f.write("Double Min-Max Scaler Parameters\n")
            f.write("=" * 30 + "\n")
            f.write(f"First Scaling:\n")
            f.write(f"  Min: {self.min1_}\n")
            f.write(f"  Max: {self.max1_}\n")
            f.write(f"Second Scaling:\n")
            f.write(f"  Min: {self.min2_}\n")
            f.write(f"  Max: {self.max2_}\n")
            f.write("=" * 30 + "\n")

    def load_params(self, path):
        """Load scaling parameters from a file"""
        # Load from numpy file
        params = np.load(path )
        self.min1_ = params['min1']
        self.max1_ = params['max1']
        self.min2_ = params['min2']
        self.max2_ = params['max2']

        return self