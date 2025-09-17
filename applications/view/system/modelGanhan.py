import json
import urllib.parse

from flask import Blueprint, render_template, request, jsonify, Response,stream_with_context,current_app,send_file

import matplotlib.pyplot as plt
import time

from torch_geometric.data import Data

import concurrent.futures

from applications.common.utils.http import fail_api
from applications.common.utils.rights import authorize

import os
import base64

import torch
import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler
from torch.utils.data import Dataset, DataLoader
from torch import nn
from torch.nn import functional as F
from sklearn.model_selection import train_test_split
from torch_geometric.nn import GCNConv, GATv2Conv, ChebConv, SAGEConv


plt.ion()

bp = Blueprint('modelGanhan', __name__, url_prefix='/modelGanhan')
last_log_index = 0
function_logs = []
stop_flag = False
training_data={}
training_completed = False  # 用于标记训练是否结束
UPLOAD_FOLDER = 'uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
data_store = {'columns': [], 'data': []}

def train_jzl(dataset_path, window_size, prediction_horizon, batch_size, num_epoch,update_callback=None):
    data = pd.read_csv(dataset_path)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(device)
    update_callback = update_callback
    # Define the Earth's radius in kilometers
    EARTH_RADIUS = 6371.0
    # Monitoring points coordinates
    points_coordinates = {
        'xinyang': (32.08, 114.03),
        'fuyang': (32.52, 115.44),
        'huoqiu': (32.33, 116.47),
        'gushi': (32.10, 115.37),
        'dingyuan': (32.32, 117.40),
    }
    # Define the haversine distance function
    def haversine_distance(lat1, lon1, lat2, lon2):
        # Convert latitude and longitude from degrees to radians
        lat1, lon1, lat2, lon2 = map(np.radians, [lat1, lon1, lat2, lon2])
        # Haversine formula
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = np.sin(dlat / 2.0)**2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2.0)**2
        c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1 - a))
        distance = EARTH_RADIUS * c
        return 1/distance
    # Calculate pairwise distances
    edges = []
    edge_weights = []  # To store the distances as weights

    # Get the list of monitoring points
    points = list(points_coordinates.keys())

    # Calculate the distance between each pair of points
    for i in range(len(points)):
        for j in range(i + 1, len(points)):  # Only consider each pair once
            lat1, lon1 = points_coordinates[points[i]]
            lat2, lon2 = points_coordinates[points[j]]
            distance = haversine_distance(lat1, lon1, lat2, lon2)
            edges.append((i, j))
            edge_weights.append(distance)
    edge_index_tensor = torch.tensor(edges, dtype=torch.long).t().contiguous()
    edge_weight_tensor = torch.tensor(edge_weights, dtype=torch.float)
    # Create a PyTorch Geometric Data object (if using PyTorch Geometric)
    graph_data = Data(edge_index=edge_index_tensor, edge_attr=edge_weight_tensor)
    graph_data.edge_index = graph_data.edge_index.to(device)
    graph_data.edge_attr = graph_data.edge_attr.to(device)
    # Convert the '时间' column to datetime and sort the DataFrame
    data['date'] = pd.to_datetime(data['date'], format='%Y/%m/%d %H:%M:%S')
    data.sort_values('date', inplace=True)

    # Function to create a 3D array for LSTM input with lookback for each window
    def create_dataset_with_target(dataset, window_size=1, prediction_horizon=1, target_index=0):
        dataX, dataY = [], []
        for i in range(len(dataset) - window_size - prediction_horizon):
            a = dataset[i:(i + window_size), :]
            dataX.append(a)
            dataY.append(dataset[i + window_size + prediction_horizon - 1, target_index])
        return np.array(dataX), np.array(dataY)
    def reshape_to_4d(df, window_size, prediction_horizon, target_col):
        # Get the number of features excluding '时间' and '县'
        num_features = df.shape[1] - 2  # subtract time and county columns
        num_counties = df['site'].nunique()  # number of unique counties
        target_index = df.columns.get_loc(target_col) - 2  # adjust index for dropped columns

        # Create a dictionary to store each county's data
        county_data_dict = {county: [] for county in df['site'].unique()}

        # Fill the dictionary with each county's data
        for county, group in df.groupby('site'):
            county_data = group.sort_values('date').drop(['date', 'site'], axis=1).values
            X, y = create_dataset_with_target(county_data, window_size, prediction_horizon, target_index)
            county_data_dict[county] = (X, y)

        # Initialize the 4D arrays for inputs and targets
        dataX_4d = np.zeros((len(X), window_size, num_counties, num_features))
        dataY_4d = np.zeros((len(y), num_counties))

        # Fill the 4D arrays with the data from each county
        for idx, county in enumerate(df['site'].unique()):
            dataX_4d[:, :, idx, :] = county_data_dict[county][0]
            dataY_4d[:, idx] = county_data_dict[county][1]

        return dataX_4d, dataY_4d
    class CustomDataset(Dataset):
        def __init__(self, data, labels, indices):
            self.data = data
            self.labels = labels
            self.indices = indices

        def __len__(self):
            return len(self.data)

        def __getitem__(self, idx):
            data = self.data[idx]
            label = self.labels[idx]
            index = self.indices[idx]
            return data, label, index  # 返回数据、标签和索引

    # Reshape the data into the desired 4D format
    X_4d, y_4d = reshape_to_4d(data, window_size, prediction_horizon, 'ssmi')
    indices = np.arange(len(X_4d))

    # 使用train_test_split随机切分数据集，test_size表示测试集占总数据的比例
    X_train_4d, X_test_4d, y_train_4d, y_test_4d, train_indices, test_indices = train_test_split(
        X_4d, y_4d, indices, test_size=0.1, random_state=42)  # random_state确保可重现的切分

    # Optionally, standardize the features
    scaler = StandardScaler()
    X_train_4d = scaler.fit_transform(X_train_4d.reshape(-1, X_train_4d.shape[-1])).reshape(X_train_4d.shape)
    X_test_4d = scaler.transform(X_test_4d.reshape(-1, X_test_4d.shape[-1])).reshape(X_test_4d.shape)

    # Define a batch size
    X_train_tensor = torch.tensor(X_train_4d, dtype=torch.float32)
    y_train_tensor = torch.tensor(y_train_4d, dtype=torch.float32)
    X_train_tensor = X_train_tensor.to(device)
    y_train_tensor = y_train_tensor.to(device)

    train_dataset = CustomDataset(X_train_tensor, y_train_tensor, train_indices)
    train_loader = DataLoader(dataset=train_dataset, batch_size=batch_size, shuffle=False)

    # Similarly, for the test set (if you have X_test_4d and y_test_4d ready)
    X_test_tensor = torch.tensor(X_test_4d, dtype=torch.float32)
    y_test_tensor = torch.tensor(y_test_4d, dtype=torch.float32)
    X_test_tensor = X_test_tensor.to(device)
    y_test_tensor = y_test_tensor.to(device)
    test_dataset = CustomDataset(X_test_tensor, y_test_tensor, test_indices)
    test_loader = DataLoader(dataset=test_dataset, batch_size=batch_size, shuffle=False)

    class GCNLSTM(nn.Module):
        def __init__(self, gcn_in_features, gcn_hidden_features, lstm_out_size, lstm_hidden_size, num_stations):
            super(GCNLSTM, self).__init__()
            self.gcn1 = GCNConv(gcn_in_features, gcn_hidden_features)
            self.dropout = nn.Dropout(0.2)
            self.lstm = nn.LSTM(gcn_hidden_features * num_stations, lstm_hidden_size, batch_first=True)
            self.lstm1 = nn.LSTM(lstm_hidden_size, lstm_out_size, batch_first=True)
            self.mul_attn = nn.MultiheadAttention(lstm_out_size, num_heads=4, batch_first=True)
            self.linear = nn.Linear(lstm_out_size, num_stations)

        def forward(self, x, graph_data1):
            batch_size, sequence_length, num_stations, num_features = x.size()
            gcn_outputs = []
            for time_step in range(sequence_length):
                gcn_input = torch.squeeze(x[:, time_step, :, :])
                gcn_out = F.relu(self.gcn1(gcn_input, graph_data1.edge_index, edge_weight=graph_data1.edge_attr))
                gcn_out = self.dropout(gcn_out)
                gcn_outputs.append(gcn_out)
            gcn_outputs = torch.stack(gcn_outputs, dim=1).reshape(batch_size, sequence_length, -1)
            lstm_out, (hidden, cell) = self.lstm(gcn_outputs)
            lstm_out, (hidden, cell) = self.lstm1(lstm_out)
            lstm_out = self.dropout(lstm_out)
            lstm_out, _ = self.mul_attn(lstm_out, lstm_out, lstm_out)
            lstm_out = lstm_out[:, -1, :]
            out = self.linear(lstm_out)
            return out

    class GCNBiLSTM(nn.Module):
        def __init__(self, gcn_in_features, gcn_hidden_features, lstm_out_size, lstm_hidden_size, num_stations):
            super(GCNBiLSTM, self).__init__()
            self.gcn1 = GCNConv(gcn_in_features, gcn_hidden_features)
            self.dropout = nn.Dropout(0.2)
            self.bilstm = nn.LSTM(gcn_hidden_features * num_stations, lstm_hidden_size, batch_first=True, bidirectional=True)
            self.bilstm1 = nn.LSTM(lstm_hidden_size*2, lstm_out_size, batch_first=True, bidirectional=True)
            self.mul_attn = nn.MultiheadAttention(lstm_out_size*2, num_heads=4, batch_first=True)
            self.linear = nn.Linear(lstm_out_size*2, num_stations)

        def forward(self, x, graph_data1):
            batch_size, sequence_length, num_stations, num_features = x.size()
            gcn_outputs = []
            for time_step in range(sequence_length):
                gcn_input = torch.squeeze(x[:, time_step, :, :])
                gcn_out = F.relu(self.gcn1(gcn_input, graph_data1.edge_index, edge_weight=graph_data1.edge_attr))
                gcn_out = self.dropout(gcn_out)
                gcn_outputs.append(gcn_out)
            gcn_outputs = torch.stack(gcn_outputs, dim=1).reshape(batch_size, sequence_length, -1)
            lstm_out, (hidden, cell) = self.bilstm(gcn_outputs)
            lstm_out, (hidden, cell) = self.bilstm1(lstm_out)
            lstm_out = self.dropout(lstm_out)
            lstm_out, _ = self.mul_attn(lstm_out, lstm_out, lstm_out)
            lstm_out = lstm_out[:, -1, :]
            out = self.linear(lstm_out)
            return out

    class G2ATBiLSTM(nn.Module):
        def __init__(self, gcn_in_features, gcn_hidden_features, lstm_out_size, lstm_hidden_size, num_stations):
            super(G2ATBiLSTM, self).__init__()
            self.G2AT = GATv2Conv(gcn_in_features, gcn_hidden_features)
            self.dropout = nn.Dropout(0.2)
            self.lstm = nn.LSTM(gcn_hidden_features * num_stations, lstm_hidden_size, batch_first=True)
            self.lstm1 = nn.LSTM(lstm_hidden_size, lstm_out_size, batch_first=True)
            self.bilstm = nn.LSTM(gcn_hidden_features * num_stations, lstm_hidden_size, batch_first=True, bidirectional=True)
            self.bilstm1 = nn.LSTM(lstm_hidden_size*2, lstm_out_size, batch_first=True, bidirectional=True)
            self.mul_attn = nn.MultiheadAttention(lstm_out_size*2, num_heads=4, batch_first=True)
            self.linear = nn.Linear(lstm_out_size*2, num_stations)

        def forward(self, x, graph_data1):
            batch_size, sequence_length, num_stations, num_features = x.size()
            gcn_outputs = []
            for time_step in range(sequence_length):
                gcn_input = torch.squeeze(x[:, time_step, :, :])
                gcn_out = F.relu(self.G2AT(gcn_input, graph_data1.edge_index))
                gcn_out = self.dropout(gcn_out)
                gcn_outputs.append(gcn_out)
            gcn_outputs = torch.stack(gcn_outputs, dim=2).reshape(batch_size, sequence_length, -1)
            lstm_out, (hidden, cell) = self.bilstm(gcn_outputs)
            lstm_out, (hidden, cell) = self.bilstm1(lstm_out)
            lstm_out = self.dropout(lstm_out)
            lstm_out, _ = self.mul_attn(lstm_out, lstm_out, lstm_out)
            lstm_out = lstm_out[:, -1, :]
            out = self.linear(lstm_out)
            return out

    class ChebBiLSTM(nn.Module):
        def __init__(self, gcn_in_features, gcn_hidden_features, lstm_out_size, lstm_hidden_size, num_stations):
            super(ChebBiLSTM, self).__init__()
            self.cheb = ChebConv(gcn_in_features, gcn_hidden_features)
            self.dropout = nn.Dropout(0.2)
            self.lstm = nn.LSTM(gcn_hidden_features * num_stations, lstm_hidden_size, batch_first=True)
            self.lstm1 = nn.LSTM(lstm_hidden_size, lstm_out_size, batch_first=True)
            self.bilstm = nn.LSTM(gcn_hidden_features * num_stations, lstm_hidden_size, batch_first=True, bidirectional=True)
            self.bilstm1 = nn.LSTM(lstm_hidden_size*2, lstm_out_size, batch_first=True, bidirectional=True)
            self.mul_attn = nn.MultiheadAttention(lstm_out_size*2, num_heads=4, batch_first=True)
            self.linear = nn.Linear(lstm_out_size*2, num_stations)

        def forward(self, x, graph_data1):
            batch_size, sequence_length, num_stations, num_features = x.size()
            gcn_outputs = []
            for time_step in range(sequence_length):
                gcn_input = torch.squeeze(x[:, time_step, :, :])
                gcn_out = F.relu(self.cheb(gcn_input, graph_data1.edge_index))
                gcn_out = self.dropout(gcn_out)
                gcn_outputs.append(gcn_out)
            gcn_outputs = torch.stack(gcn_outputs, dim=2).reshape(batch_size, sequence_length, -1)
            lstm_out, (hidden, cell) = self.bilstm(gcn_outputs)
            lstm_out, (hidden, cell) = self.bilstm1(lstm_out)
            lstm_out = self.dropout(lstm_out)
            lstm_out, _ = self.mul_attn(lstm_out, lstm_out, lstm_out)
            lstm_out = lstm_out[:, -1, :]
            out = self.linear(lstm_out)
            return out

    class SAGEBiLSTM(nn.Module):
        def __init__(self, gcn_in_features, gcn_hidden_features, lstm_out_size, lstm_hidden_size, num_stations):
            super(SAGEBiLSTM, self).__init__()
            self.sage = SAGEConv(gcn_in_features, gcn_hidden_features, aggr="max", bias=True, project=True)
            self.dropout = nn.Dropout(0.2)
            self.bilstm = nn.LSTM(gcn_hidden_features * num_stations, lstm_hidden_size, batch_first=True,
                                  bidirectional=True)
            self.bilstm1 = nn.LSTM(lstm_hidden_size * 2, lstm_out_size, batch_first=True, bidirectional=True)
            self.mul_attn = nn.MultiheadAttention(lstm_out_size * 2, num_heads=4, batch_first=True)
            self.linear = nn.Linear(lstm_out_size * 2, num_stations)

        def forward(self, x, graph_data1):
            batch_size, sequence_length, num_stations, num_features = x.size()
            gcn_outputs = []
            for time_step in range(sequence_length):
                gcn_input = torch.squeeze(x[:, time_step, :, :])
                gcn_out = F.relu(self.sage(gcn_input, graph_data1.edge_index))
                gcn_out = self.dropout(gcn_out)
                gcn_outputs.append(gcn_out)
            gcn_outputs = torch.stack(gcn_outputs, dim=1).reshape(batch_size, sequence_length, -1)
            lstm_out, (hidden, cell) = self.bilstm(gcn_outputs)
            lstm_out, (hidden, cell) = self.bilstm1(lstm_out)
            lstm_out = self.dropout(lstm_out)
            lstm_out, _ = self.mul_attn(lstm_out, lstm_out, lstm_out)
            lstm_out = lstm_out[:, -1, :]
            out = self.linear(lstm_out)
            return out


    # 实例化模型
    gcn_in_features = 11
    gcn_hidden_features = 32
    lstm_out_size = 16
    lstm_hidden_size = 512
    num_stations = 5
    model = SAGEBiLSTM(gcn_in_features, gcn_hidden_features, lstm_out_size, lstm_hidden_size, num_stations).to(device)



    optimizer = torch.optim.Adam(model.parameters(), lr=0.00001, weight_decay=1e-2)
    loss_func = nn.MSELoss()

    plt.legend()
    plt.xlabel("Epoch number", size=13)
    plt.ylabel("Acc value", size=13)
    plt.savefig(f'uploads/training_plot.png')
    plt.close()
    p = ['dingyuan', 'gushi', 'huoqiu', 'fuyang', 'xinyang']

    print("结束啦")

@bp.post('/upload-file')
def upload_file():
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400

    filepath = os.path.join(UPLOAD_FOLDER, file.filename)
    file.save(filepath)

    try:
        # 通过文件扩展名确定文件类型
        if file.filename.endswith('.csv'):
            # 尝试打开 CSV 文件，首先尝试使用 UTF-8 编码，然后尝试 GBK 编码
            try:
                df = pd.read_csv(filepath, dtype=str, encoding='utf-8')
            except UnicodeDecodeError:
                df = pd.read_csv(filepath, dtype=str, encoding='gbk')
        elif file.filename.endswith(('.xls', '.xlsx')):
            df = pd.read_excel(filepath, dtype=str, engine='openpyxl' if file.filename.endswith('.xlsx') else 'xlrd')
        else:
            return jsonify({'error': 'Unsupported file format'}), 400

        # 将NaN替换为None
        df = df.replace({np.nan: None})
        global data_store
        data_store['columns'] = df.columns.tolist()
        data_store['data'] = df.values.tolist()

    except Exception as e:
        return jsonify({'error': str(e)}), 400

    return jsonify({'message': 'File uploaded successfully'}), 200


@bp.get('/get-data')
def get_data():
    page = int(request.args.get('page', 0))
    page_size = int(request.args.get('pageSize', 100))

    global data_store
    total_rows = len(data_store['data'])
    start = page * page_size
    end = start + page_size

    page_data = data_store['data'][start:end]
    has_more = end < total_rows

    return jsonify({'columns': data_store['columns'], 'data': page_data, 'has_more': has_more}), 200
@bp.get('/')
@authorize("system:model:ganHan")
def main():
    return render_template('system/model/ganHan.html')

def fileData(filepath):
    global filePath
    filePath = filepath

slider1 = ''
slider2 = ''
batch = 1
window_size = 0
file_size = 0
epochs=1
def batch_size(batch_sz):
    global batch
    batch = batch_sz
def epochs(num_epochs):
    global epochs
    epochs = num_epochs
def Value():
    global file_size
    file_size = 1

@bp.route('data', methods=['GET', 'POST'])
@authorize("system:model:ganHan")
def data():
    if 'file' not in request.files:
        return fail_api()
    file_storage = request.files['file']
    filePath = os.path.join('uploads/', file_storage.filename)
    file_storage.save(filePath)
    fileData(filePath)
    Value()
    res = {
        "msg": "上传成功",
        "code": 0,
        "success": True,
    }
    return jsonify(res)

@bp.post('data1')
@authorize("system:model:ganHan")
def data1():
    if 'sliderValue1' == None:
        return fail_api()
    slider1 = request.form.get('sliderValue1')
    epochs(int(slider1))
    res = {
        "msg": "上传成功",
        "code": 0,
        "success": True,
    }
    return jsonify(res)

@bp.post('data2')
@authorize("system:model:ganHan")
def data2():
    if 'sliderValue2' == None:
        return fail_api()
    slider2 = request.form.get('sliderValue2')
    batch_size(int(slider2))
    res = {
        "msg": "上传成功",
        "code": 0,
        "success": True,
    }
    return jsonify(res)

@bp.post('data3')
@authorize("system:model:ganHan")
def data3():
    if 'dropdownValue1' == None:
        return fail_api()
    dropdown_value1 = request.form.get('dropdownValue1')
    res = {
        "msg": "上传成功",
        "code": 0,
        "success": True,
    }
    return jsonify(res)

@bp.post('data4')
@authorize("system:model:ganHan")
def data4():
    if 'dropdownValue2' == None:
        return fail_api()
    value4 = request.form.get('dropdownValue2')
    res = {
        "msg": "上传成功",
        "code": 0,
        "success": True,
    }
    return jsonify(res)

@bp.get('/stream_logs')
def stream_logs():
    print("Handling /stream_logs request")
    def generate():
        global last_log_index
        while True:
            if len(function_logs) > last_log_index:
                new_logs = function_logs[last_log_index:]
                for log in new_logs:
                    encoded_data = urllib.parse.quote(log)
                    yield f"data: {encoded_data}\n\n"
                last_log_index = len(function_logs)
            time.sleep(1)
            if training_completed:
                yield "data: END\n\n"
                break
    response = Response(stream_with_context(generate()), mimetype='text/event-stream')
    response.headers['Cache-Control'] = 'no-cache'
    response.headers['Connection'] = 'keep-alive'
    return response


@bp.post('/start_training')
def start_training():
    print("Received POST request to start_training")
    image_path = 'uploads/training_plot.png'
    if os.path.exists(image_path):
            os.remove(image_path)
            print(f"{image_path} has been successfully deleted.")
    if file_size == 0:
        return fail_api()
    def run_training():
        global stop_flag, function_logs, training_data,training_completed
        _, train_data_dict, _, _ = train_jzl(filePath, window_size=30, prediction_horizon=7, batch_size=batch,
                                             num_epoch=epochs,update_callback=None)
        training_data = train_data_dict
        stop_flag = False
        print(training_data)
    executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
    executor.submit(run_training)
    training_completed=True;
    return jsonify({"message": "Training started"}), 200

@bp.get('/image')
def get_image():
    # 图片路径
    image_path = 'uploads/training_plot.png'
    # 删除旧图片

    # 读取图片并进行Base64编码
    with open(image_path, "rb") as image_file:
        encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
    # 返回JSON格式数据
    return jsonify({'image': encoded_string})
@bp.get('/training_status')
def training_status():
    def event_stream():
        while True:
            time.sleep(1)  # 每秒更新一次
            if training_data:
                yield f'data: {json.dumps(training_data)}\n\n'
                print(training_data)
    return Response(stream_with_context(event_stream()), mimetype="text/event-stream")
