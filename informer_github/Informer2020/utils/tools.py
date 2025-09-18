import numpy as np
import torch

def adjust_learning_rate(optimizer, epoch, args):
    # lr = args.learning_rate * (0.2 ** (epoch // 2))
    if args.lradj=='type1':
        #lr_adjust = {epoch: args.learning_rate * (0.5 ** ((epoch-1) // 1))}
        lr_adjust = {epoch: args.learning_rate * (1 ** ((epoch-1) // 10))}
    elif args.lradj=='type2':
        lr_adjust = {
            2: 5e-5, 4: 1e-5, 6: 5e-6, 8: 1e-6, 
            10: 5e-7, 15: 1e-7, 20: 5e-8
        }
    if epoch in lr_adjust.keys():
        lr = lr_adjust[epoch]
        for param_group in optimizer.param_groups:
            param_group['lr'] = lr
        print('Updating learning rate to {}'.format(lr))

class EarlyStopping:
    def __init__(self, patience=7, verbose=False, delta=0):
        self.patience = patience
        self.verbose = verbose
        self.counter = 0
        self.best_score = None
        self.early_stop = False
        self.val_loss_min = np.Inf
        self.delta = delta

    def __call__(self, val_loss, model, path):
        score = -val_loss
        if self.best_score is None:
            self.best_score = score
            self.save_checkpoint(val_loss, model, path)
        elif score < self.best_score + self.delta:
            self.counter += 1
            print(f'EarlyStopping counter: {self.counter} out of {self.patience}')
            if self.counter >= self.patience:
                self.early_stop = True
        else:
            self.best_score = score
            self.save_checkpoint(val_loss, model, path)
            self.counter = 0

    def save_checkpoint(self, val_loss, model, path):
        if self.verbose:
            print(f'Validation loss decreased ({self.val_loss_min:.6f} --> {val_loss:.6f}).  Saving model ...')
        torch.save(model.state_dict(), path+'/'+'checkpoint.pth')
        self.val_loss_min = val_loss

class dotdict(dict):
    """dot.notation access to dictionary attributes"""
    __getattr__ = dict.get
    __setattr__ = dict.__setitem__
    __delattr__ = dict.__delitem__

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
        data = data * (max2 - min2) + min2

        # Reverse first Min-Max scaling
        min1 = torch.from_numpy(self.min1_).type_as(data).to(data.device) if torch.is_tensor(data) else self.min1_
        max1 = torch.from_numpy(self.max1_).type_as(data).to(data.device) if torch.is_tensor(data) else self.max1_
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