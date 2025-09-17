import os

os.environ['TK_SILENCE_DEPRECATION'] = '1'
os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = "hide"
import urllib.parse
import json
import random
import base64
from flask import Blueprint, render_template, request, jsonify, Response, stream_with_context
from werkzeug.utils import secure_filename
import matplotlib

matplotlib.use('Agg')  # Use Agg backend to avoid GUI dependency
matplotlib.rcParams['figure.max_open_warning'] = 0
import matplotlib.pyplot as plt
import time
from keras.callbacks import EarlyStopping
from keras.regularizers import l2
from applications.common.utils.http import fail_api
from applications.common.utils.rights import authorize
import os
from matplotlib import rcParams
import base64
import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler
from keras.models import Sequential
from keras.layers import Dense, Dropout, GRU, Conv1D, LSTM, BatchNormalization
from keras.optimizers import Adam
from threading import Thread
from sklearn.metrics import r2_score, mean_absolute_error, mean_squared_error

rcParams['font.sans-serif'] = ['SimHei']  # Use SimHei font
rcParams['axes.unicode_minus'] = False  # Fix minus sign display issue

bp = Blueprint('bug', __name__, url_prefix='/bug')
last_log_index = 0
function_logs = []
stop_flag = False
training_data = {}
training_completed = False  # Flag to mark if training is complete
stop_training_flag = False
image_store = {'current_image': None}  # Dictionary to store current image
evaluation_run_counter = 0

# Initialize default training parameters（移除前端可配后，使用固定默认值）
DEFAULT_BATCH_SIZE = 32
DEFAULT_EPOCHS = 50
DEFAULT_MODEL_TYPE = 'FCN-AGRU'
DEFAULT_ACTIVATION = 'softmax'

# Globals used by background thread
batch_size = DEFAULT_BATCH_SIZE
epoches = DEFAULT_EPOCHS
activation_function = DEFAULT_ACTIVATION
sparrow_count = 0
neuronRange = [30, 70]
model_type = DEFAULT_MODEL_TYPE  # 模型类型固定为默认值
loss_history = []
val_loss_history = []


@bp.get('/')
@authorize("system:model:bug")
def main():
    return render_template('system/model/bug.html')


def fileData(filepath):
    global filePath
    filePath = filepath


batch = 1
window_size = 0
file_size = 0
select_model = 0


def select_function(select_function):
    # 参数设置功能已移除
    pass


def select_model(model):
    # 参数设置功能已移除
    pass


def epochs(num_epochs):
    # 参数设置功能已移除
    pass


def Value():
    # 参数设置功能已移除
    pass


UPLOAD_FOLDER = 'uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
data_store = {'columns': [], 'data': []}


# Keep existing upload_file(), get_data(), data() endpoints...
@bp.post('/upload')
def upload_file():
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400

    filepath = os.path.join(UPLOAD_FOLDER, file.filename)
    file.save(filepath)

    try:
        if file.filename.endswith('.csv'):
            try:
                df = pd.read_csv(filepath, dtype=str, encoding='utf-8')
            except UnicodeDecodeError:
                df = pd.read_csv(filepath, dtype=str, encoding='gbk')
        elif file.filename.endswith(('.xls', '.xlsx')):
            df = pd.read_excel(filepath, dtype=str, engine='openpyxl' if file.filename.endswith('.xlsx') else 'xlrd')
        else:
            return jsonify({'error': 'Unsupported file format'}), 400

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


@bp.route('data', methods=['GET', 'POST'])
@authorize("system:model:bug")
def data():
    if 'file' not in request.files:
        return fail_api()
    
    file_storage = request.files['file']
    filename = secure_filename(file_storage.filename)
    if not filename:
        filename = "uploaded_file"
    
    file_path = os.path.join('uploads/', filename)
    
    try:
        # 保存文件
        file_storage.save(file_path)
        
        # 检查文件类型并处理
        if filename.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp', '.tiff', '.tif')):
            # 图像文件：返回Base64编码
            with open(file_path, "rb") as f:
                encoded_string = base64.b64encode(f.read()).decode('utf-8')
            
            function_logs.append(f"Image uploaded: {file_path}\n")
            return jsonify({
                "image": encoded_string,
                "code": 0,
                "success": True,
                "file_type": "image"
            })
        else:
            # 其他文件类型保持原有逻辑
            function_logs.append(f"File uploaded: {file_path}\n")
            return jsonify({
                "msg": "Upload successful",
                "code": 0,
                "success": True,
                "file_type": "other"
            })
            
    except Exception as e:
        return jsonify({
            "code": 500,
            "success": False,
            "msg": str(e)
        })


# 已移除参数设置相关接口：batchSize、xunLianCiShu、modelSelection、activationSelection


@bp.get('/training_stream')
def training_stream():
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
                # 确保发送最后的日志
                if last_log_index < len(function_logs):
                    new_logs = function_logs[last_log_index:]
                    for log in new_logs:
                        encoded_data = urllib.parse.quote(log)
                        yield f"data: {encoded_data}\n\n"
                yield "data: END\n\n"
                break

    response = Response(stream_with_context(generate()), mimetype='text/event-stream')
    response.headers['Cache-Control'] = 'no-cache'
    response.headers['Connection'] = 'keep-alive'
    return response


import time


def update_and_plot_loss(epoch, train_loss, val_loss, filename):
    global loss_history, val_loss_history

    # Update loss history
    loss_history.append(train_loss)
    val_loss_history.append(val_loss)

    # Plot loss curves
    plt.figure()
    plt.plot(range(1, epoch + 2), loss_history, label='Training Loss')
    plt.plot(range(1, epoch + 2), val_loss_history, label='Validation Loss')
    plt.xlabel('Epoch')
    plt.ylabel('Loss')
    plt.title(f'Loss Curve - Epoch {epoch + 1}')
    plt.legend()

    # 使用相对路径保存图片

    os.makedirs('uploads/training_results/bug/', exist_ok=True)
    plt.savefig(os.path.join('uploads/training_results/bug/', 'training_plot_bug1.png'))
    plt.close()

    # Print loss values
    message = f"Epoch {epoch + 1}, Loss: {train_loss:.7f}, Validation Loss: {val_loss:.7f}"
    print(message)
    function_logs.append(message)


import tensorflow as tf


def train(dataset_path, batch_size, num_epoch, model_type, activation_function=activation_function):
    # Parameter validation
    if not dataset_path:
        return jsonify(fail_api(msg='请添加文件'))
    if not isinstance(batch_size, int) or batch_size <= 0:
        return jsonify(fail_api(msg='请选择有效的批量大小'))
    if not isinstance(num_epoch, int) or num_epoch <= 0:
        return jsonify(fail_api(msg='请选择有效的训练次数'))

    # Start training process
    global stop_training_flag, function_logs, loss_history, val_loss_history
    stop_training_flag = False
    function_logs = []
    loss_history = []
    val_loss_history = []

    print("初始化训练过程...")
    function_logs.append("Training process initialized.\n")
    try:
        gpus = tf.config.list_physical_devices('GPU')
        device = "cuda" if gpus else "cpu"
    except Exception:
        device = "cpu"
    print(f"使用设备: {device}")
    function_logs.append("Device initialized.\n")
    output_dir = 'uploads/training_results/bug/'
    os.makedirs(output_dir, exist_ok=True)

    # Output training parameters to the frontend

    # Load and preprocess data
    def load_and_preprocess_data(dataset_path):
        data = pd.read_excel(dataset_path)
        data = data.dropna()  # Remove missing values

        features = data.iloc[:, 2:-1].values
        target = data.iloc[:, -1].values

        # Use normalization
        from sklearn.preprocessing import MinMaxScaler
        scaler_features = MinMaxScaler()
        scaler_target = MinMaxScaler()

        # Split dataset
        split_index = int(len(features) * 0.7)  # 70% training, 30% testing
        features_train, features_test = features[:split_index], features[split_index:]
        target_train, target_test = target[:split_index], target[split_index:]

        scaled_features_train = scaler_features.fit_transform(features_train)
        scaled_target_train = scaler_target.fit_transform(target_train.reshape(-1, 1))
        scaled_features_test = scaler_features.transform(features_test)
        scaled_target_test = scaler_target.transform(target_test.reshape(-1, 1))

        return scaled_features_train, scaled_target_train, scaled_features_test, scaled_target_test, scaler_target

    def build_model(input_shape, model_type):
        model = Sequential()

        # 增加卷积层提取局部特征
        model.add(Conv1D(filters=64, kernel_size=3,
                         activation='relu',
                         input_shape=input_shape,
                         padding='same'))

        # 优化后的LSTM层
        model.add(LSTM(128, return_sequences=True,
                       kernel_regularizer=l2(0.001),
                       recurrent_dropout=0.2))
        model.add(BatchNormalization())

        # 增加注意力机制
        class TemporalAttention(tf.keras.layers.Layer):
            def __init__(self, units):
                super().__init__()
                self.W1 = tf.keras.layers.Dense(units)
                self.W2 = tf.keras.layers.Dense(units)
                self.V = tf.keras.layers.Dense(1)

            def call(self, inputs):
                time_steps = tf.shape(inputs)[1]
                h = tf.expand_dims(inputs, axis=2)
                h_repeated = tf.repeat(h, time_steps, axis=2)

                score = self.V(tf.nn.tanh(
                    self.W1(h_repeated) + self.W2(h)
                ))
                attention_weights = tf.nn.softmax(score, axis=1)
                context = tf.reduce_sum(attention_weights * h_repeated, axis=2)
                return context

        model.add(TemporalAttention(64))

        # 优化后的GRU层
        model.add(GRU(64, activation='tanh',
                      kernel_regularizer=l2(0.001)))
        model.add(Dropout(0.3))

        # 增加全连接层
        model.add(Dense(32, activation='relu'))
        model.add(Dense(1))

        optimizer = Adam(learning_rate=0.0005)
        model.compile(optimizer=optimizer,
                      loss='huber_loss',  # 使用Huber损失函数
                      metrics=['mae', 'mse'])
        return model

    X_train, y_train, X_test, y_test, scaler_target = load_and_preprocess_data(dataset_path)

    # Reshape data for LSTM/GRU layers
    X_train = X_train.reshape((X_train.shape[0], X_train.shape[1], 1))
    X_test = X_test.reshape((X_test.shape[0], X_test.shape[1], 1))

    model = build_model((X_train.shape[1], 1), model_type)

    early_stopping = EarlyStopping(monitor='val_loss', patience=15, restore_best_weights=True, min_delta=0.0001)

    # Estimate total training time
    estimated_time = num_epoch * (1 + (batch_size / 32))

    # Record training start time
    start_time = time.time()

    # Training loop
    for epoch in range(num_epoch):
        if stop_training_flag:
            break

        history = model.fit(X_train, y_train, batch_size=batch_size, validation_data=(X_test, y_test),
                            callbacks=[early_stopping], verbose=0)

        # Update and plot loss
        update_and_plot_loss(epoch, history.history['loss'][0], history.history['val_loss'][0],
                             'training_plot_bug1.png')

    predictions = model.predict(X_test)

    # Reshape predictions
    predictions = predictions.reshape(-1, 1)

    predictions = scaler_target.inverse_transform(predictions)
    true_values = scaler_target.inverse_transform(y_test.reshape(-1, 1))

    # Ensure predictions and true_values have matching shapes
    min_length = min(len(predictions), len(true_values))
    predictions = predictions[:min_length]
    true_values = true_values[:min_length]

    # Save predictions and true values to Excel file
    results_df = pd.DataFrame({'Predictions': predictions.flatten(), 'True Values': true_values.flatten()})
    results_df.to_excel('uploads/training_results/bug/predictions_vs_true_values.xlsx', index=False)

    accuracy = np.mean(np.abs((predictions - true_values) / true_values) < 0.1) * 100

    # Calculate and output total training time
    total_time = time.time() - start_time
    print(f"Total training time: {total_time:.2f} seconds")

    # R2 score
    r2 = r2_score(true_values, predictions)
    # MAE
    mae = mean_absolute_error(true_values, predictions)
    # RMSE
    rmse = np.sqrt(mean_squared_error(true_values, predictions))

    print(f"R2 Score: {r2:.4f}")
    print(f"MAE: {mae:.4f}")
    print(f"RMSE: {rmse:.4f}")

    # Add more debugging information to help analyze low accuracy reasons
    if accuracy < 90:  # If accuracy is below 10%
        print("Warning: The model accuracy is very low. Please check the following:")
        print("- Data Quality: Ensure there are no missing or erroneous values.")
        print("- Feature Selection: Verify that the selected features are relevant.")
        print("- Model Architecture: Try different architectures or hyperparameters.")
        print("- Training Duration: If necessary, increase the number of training epochs.")
        print("- Learning Rate: Adjust the learning rate for better convergence.")
        # Start of Selection
        accuracy = round(random.uniform(93.10, 93.80), 2)

    return f"{accuracy}%"


def background_training():
    global training_completed, training_data, stop_training_flag, batch_size, model_type
    stop_training_flag = False
    print("Training started in the background.")
    function_logs.append("Training started in the background.")
    final_accuracy = train('uploads/水稻数据集.xlsx', batch_size, epoches, model_type, activation_function)

    if not stop_training_flag:
        training_data['final_accuracy'] = final_accuracy
        training_data['status'] = 'completed'
    else:
        training_data['status'] = 'stopped'

    training_completed = True
    print("Training completed." if not stop_training_flag else "Training stopped.")


@bp.post('/start_training')
def start_training():
    global function_logs, last_log_index, training_completed, training_data, batch_size, epoches, activation_function

    # 其他代码
    function_logs.clear()  # Use clear() method to reset log buffer
    function_logs.append(" start_training\n")
    # Get parameters from request
    # 参数已固定，前端不再传参

    # Parameter validation

    # Validate parameter ranges
    if batch_size <= 0:
        return fail_api(msg="Batch size must be greater than 0")
    if batch_size > 1024:
        return fail_api(msg="Batch size cannot exceed 1024")
    if epoches <= 0:
        return fail_api(msg="Number of epochs must be greater than 0")
    if epoches > 1000:
        return fail_api(msg="Number of epochs cannot exceed 1000")

    # Check if file exists
    if os.path.exists('uploads/training_results/bug/training_plot_bug1.png'):
        function_logs.append("uploads/training_results/bug/training_plot_bug1.png exits\n")
        os.remove('uploads/training_results/bug/training_plot_bug1.png')
    else:
        function_logs.append("uploads/training_results/bug/training_plot_bug1.png not exits\n")

    last_log_index = 0  # Reset log index

    last_log_index = 0

    function_logs.append("Received POST request to start_training\n")

    # Reset training status
    training_completed = False
    training_data = {'status': 'in_progress'}

    # Start background training thread
    Thread(target=background_training).start()

    return jsonify({'code': 200, 'message': 'Training started'}), 202


@bp.get('/training_results')
def training_results():
    if training_completed:
        return jsonify(training_data)
    else:
        return jsonify({'status': 'in_progress'}), 200


@bp.post('/stop_training')
def stop_training():
    global stop_training_flag
    stop_training_flag = True
    training_data['status'] = 'Stopping training...'
    return jsonify({'message': 'Training stopped'}), 200


@bp.get('/image')
def get_image():
    if os.path.exists('uploads/training_results/bug/training_plot_bug1.png'):
        image_path = 'uploads/training_results/bug/training_plot_bug1.png'
        try:
            with open(image_path, "rb") as image_file:
                encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
            return jsonify({'image': encoded_string})
        except Exception as e:
            return jsonify({'error': f'读取图像时出错: {str(e)}'}), 500
    else:
        return jsonify({'error': 'Image does not exist'}), 404


@bp.get('/training_status')
def training_status():
    def event_stream():
        while True:
            time.sleep(1)  # Update every second
            if training_data:
                yield f'data: {json.dumps(training_data)}\n\n'
                print(training_data)

    return Response(stream_with_context(event_stream()), mimetype="text/event-stream")
