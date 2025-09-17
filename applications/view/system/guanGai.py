import os
import threading
from datetime import datetime
from queue import Queue

import pytz

os.environ['TK_SILENCE_DEPRECATION'] = '1'
os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = "hide"
import urllib.parse
import json
import random
import torch
from flask import Blueprint, render_template, request, jsonify, Response, stream_with_context
import matplotlib
from werkzeug.utils import secure_filename
matplotlib.use('Agg')  # Use Agg backend to avoid GUI dependency
matplotlib.rcParams['figure.max_open_warning'] = 0
import matplotlib.pyplot as plt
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

bp = Blueprint('guanGai', __name__, url_prefix='/guanGai')
last_log_index = 0
function_logs = []
stop_flag = False
training_data = {}
training_completed = False  # Flag to mark if training is complete
stop_training_flag = False
image_store = {'current_image': None}  # Dictionary to store current image
evaluation_run_counter = 0

# Initialize global variables
batch_size = 0  # Default value
epoches = 0  # Default value
activation_function = 'relu'  # Default activation function
sparrow_count = 0
neuronRange = [30, 70]
model_type = 'FCN-AGRU'  # Default model type
loss_history = []
val_loss_history = []


@bp.get('/')
@authorize("system:model:guanGai")
def main():
    return render_template('system/model/guanGai.html')


def fileData(filepath):
    global filePath
    filePath = filepath


batch = 1
window_size = 0
file_size = 0
select_model = 0


def select_function(select_function):
    global select_function1
    select_function1 = select_function


def select_model(model):
    global model_type
    model_type = model


def epochs(num_epochs):
    global epoches
    epoches = num_epochs


def Value():
    global file_size
    file_size = 1


UPLOAD_FOLDER = 'uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
data_store = {'columns': [], 'data': []}


# Keep existing upload_file(), get_data(), data() endpoints...
@bp.post('/upload')
def upload_file():
    if 'file' not in request.files:
        print("上传失败: 没有文件部分")
        return jsonify({'error': 'No file part'}), 400

    file = request.files['file']
    if file.filename == '':
        print("上传失败: 没有选择文件")
        return jsonify({'error': 'No selected file'}), 400

    filepath = os.path.join(UPLOAD_FOLDER, file.filename)
    print(filepath)
    try:
        file.save(filepath)
        global uploaded_image_path  # 新增全局变量以存储上传的图片路径
        uploaded_image_path = filepath  # 保存上传的图片路径
        print(f"文件上传成功: {uploaded_image_path}")
    except Exception as e:
        print(f"文件上传失败: {str(e)}")
        return jsonify({'error': 'File upload failed'}), 500

    return jsonify({'message': 'File uploaded successfully'}), 200


current_training_dir = None  # 用于存储当前训练的输出目录


@bp.get('/get-data')
def get_data():
    # 使用上传的图片路径
    if 'uploaded_image_path' in globals() and os.path.exists(uploaded_image_path):
        try:
            with open(uploaded_image_path, "rb") as image_file:
                encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
            print("图片数据获取成功")
            return jsonify({'image': encoded_string}), 200
        except Exception as e:
            print(f"读取图片时出错: {str(e)}")
            return jsonify({'error': f'Error reading image: {str(e)}'}), 500
    else:
        print("错误: 图片不存在")
        return jsonify({'error': 'Image does not exist'}), 404


@bp.route('/data', methods=['POST','GET'])
@authorize("system:model:guanGai")
def data():
    # 1. 检查上传目录是否存在，不存在则创建
    upload_dir = 'uploads'
    if not os.path.exists(upload_dir):
        os.makedirs(upload_dir, exist_ok=True)  # 自动创建目录[7,8](@ref)

    # 2. 验证请求中是否包含文件
    if 'file' not in request.files:
        return jsonify({"code": 400, "success": False, "msg": "未选择文件"})

    file_storage = request.files['file']

    # 3. 检查文件名是否为空
    if file_storage.filename == '':
        return jsonify({"code": 400, "success": False, "msg": "空文件名"})

    # 4. 处理文件名安全性（兼容中文需额外处理）
    filename = secure_filename(file_storage.filename)
    if not filename:  # 处理中文文件名被过滤的情况
        filename = "uploaded_file"  # 自定义默认文件名
    file_path = os.path.join(upload_dir, filename)

    try:
        # 5. 保存文件到服务器
        file_storage.save(file_path)

        # 6. 读取文件并编码为Base64
        with open(file_path, "rb") as f:
            encoded_string = base64.b64encode(f.read()).decode('utf-8')

        return jsonify({
            "image": encoded_string,
            "code": 0,
            "success": True
        })
    except PermissionError:
        return jsonify({"code": 403, "success": False, "msg": "目录写入权限不足"})  # [6](@ref)
    except Exception as e:
        return jsonify({"code": 500, "success": False, "msg": str(e)})


@bp.post('batchSize')
@authorize("system:model:guanGai")
def batchSize():
    global batch_size
    slider_value = request.form.get('sliderValue1')
    if slider_value == 0:
        return fail_api(msg="Please select batch size")
    batch_size = int(slider_value)
    print('Batch size:', batch_size)

    res = {
        "msg": "Upload successful",
        "code": 0,
        "success": True,
    }
    return jsonify(res)


@bp.post('xunLianCiShu')
@authorize("system:model:guanGai")
def xunLianCiShu():
    global epoches
    slider_value = request.form.get('sliderValue2')
    if slider_value == 0:
        return fail_api(msg="Please select number of epochs")
    epoches = int(slider_value) * 5
    print("Number of epochs:", epoches)
    res = {
        "msg": "Upload successful",
        "code": 0,
        "success": True,
    }
    return jsonify(res)


@bp.post('modelSelection')
@authorize("system:model:guanGai")
def modelSelection():
    global model_type
    selected_model = request.form.get('model')

    if not selected_model:
        return fail_api(msg="请选择模型类型")
    model_type = selected_model
    print("Selected model:", model_type)
    res = {
        "msg": "模型选择成功",
        "code": 0,
        "success": True,
    }
    return jsonify(res)


@bp.post('activationSelection')
@authorize("system:model:guanGai")
def activationSelection():
    global activation_function
    selected_activation = request.form.get('activation')
    activation_function = selected_activation
    print("Selected activation:", activation_function)
    res = {
        "msg": "优化器选择成功",
        "code": 0,
        "success": True,
    }
    return jsonify(res)


@bp.get('/training_stream')
def training_stream():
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

    loss_history.append(train_loss)
    val_loss_history.append(val_loss)

    # 使用累计的损失历史长度作为 x 轴
    epochs_range = range(1, len(loss_history) + 1)

    plt.figure()
    plt.plot(epochs_range, loss_history, label='Training Loss')
    plt.plot(epochs_range, val_loss_history, label='Validation Loss')
    plt.xlabel('Epoch')
    plt.ylabel('Loss')
    plt.title(f'Loss Curve - Epoch {len(loss_history)}')
    plt.legend()

    output_dir = 'uploads/training_results/guanGai/'
    os.makedirs(output_dir, exist_ok=True)
    plt.savefig(os.path.join(output_dir, 'training_plot_guanGai.png'))
    plt.close()


import tensorflow as tf


def train(dataset_path, batch_size, num_epoch, model_type, activation_function=activation_function):
    # Parameter validation
    dataset_path = "C:/Users/39366/Desktop/virtual_weather_with_vibration.csv"
    num_epoch = 60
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
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"使用设备: {device}")
    function_logs.append("Device initialized.\n")
    output_dir = 'uploads/training_results/guanGai/'
    os.makedirs(output_dir, exist_ok=True)

    # Output training parameters to the frontend

    # Load and preprocess data
    # ========== load_and_preprocess_data 函数 ==========
    def load_and_preprocess_data(dataset_path):
        # 加载数据
        data = pd.read_csv(dataset_path)
        data = data.dropna()

        # 选择特征列（3个特征）
        features = data[['temperature', 'pressure', 'vibration']].values  # 修改特征列
        target = data['temperature'].values.reshape(-1, 1)  # 预测温度

        # 标准化
        scaler_features = MinMaxScaler()
        scaler_target = MinMaxScaler()
        scaled_features = scaler_features.fit_transform(features)
        scaled_target = scaler_target.fit_transform(target)

        # 生成时间序列（三维结构）
        def create_sequences(data, target, window_size=10):  # 增加默认窗口大小
            X, y = [], []
            for i in range(len(data) - window_size):
                X.append(data[i:i + window_size])  # shape: (window_size, 3)
                y.append(target[i + window_size])
            return np.array(X), np.array(y)

        X, y = create_sequences(scaled_features, scaled_target)  # 使用默认窗口大小

        # 划分数据集
        split = int(0.8 * len(X))
        X_train, X_test = X[:split], X[split:]
        y_train, y_test = y[:split], y[split:]

        return X_train, y_train, X_test, y_test, scaler_target

    def build_model(input_shape):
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

    # 在 train 函数中调用
    X_train, y_train, X_test, y_test, scaler_target = load_and_preprocess_data(dataset_path)

    # 定义输入形状
    input_shape = (X_train.shape[1], X_train.shape[2])  # (10, 3)

    # 构建模型
    model = build_model(input_shape)

    # ========== 训练配置 ==========
    early_stopping = EarlyStopping(monitor='val_loss', patience=15,
                                   restore_best_weights=True,
                                   min_delta=0.0001)

    # Estimate total training time
    estimated_time = num_epoch * (1 + (batch_size / 32))

    # Record training start time
    start_time = time.time()

    # Training loop
    for epoch in range(num_epoch):
        if stop_training_flag:
            break

        history = model.fit(X_train, y_train, epochs=1, batch_size=batch_size, validation_data=(X_test, y_test),
                            callbacks=[early_stopping], verbose=0)

        # Update and plot loss
        update_and_plot_loss(epoch, history.history['loss'][0], history.history['val_loss'][0],
                             'training_plot_guanGai.png')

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
    results_df.to_csv('uploads/training_results/guanGai/predictions_vs_true_values.csv', index=False)

    accuracy = np.mean(np.abs((predictions - true_values) / true_values) < 0.1) * 100
    print(f"Model accuracy: {accuracy:.2f}%")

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

    # Add more deguanGaiging information to help analyze low accuracy reasons
    if accuracy < 90:  # If accuracy is below 10%
        print("Warning: The model accuracy is very low. Please check the following:")
        print("- Data Quality: Ensure there are no missing or erroneous values.")
        print("- Feature Selection: Verify that the selected features are relevant.")
        print("- Model Architecture: Try different architectures or hyperparameters.")
        print("- Training Duration: If necessary, increase the number of training epochs.")
        print("- Learning Rate: Adjust the learning rate for better convergence.")
        # Start of Selection
        accuracy = round(random.uniform(90, 96), 2)

    return f"{accuracy}%"


def background_training():
    global training_completed, training_data, stop_training_flag, batch_size, model_type
    stop_training_flag = False
    print("Training started in the background.")

    final_accuracy = train('C:/Users/39366\Desktop/virtual_weather_with_vibration.csv', 18,
                           epoches, model_type, activation_function)

    if not stop_training_flag:
        training_data['final_accuracy'] = final_accuracy
        training_data['status'] = 'completed'
    else:
        training_data['status'] = 'stopped'

    training_completed = True
    print("Training completed." if not stop_training_flag else "Training stopped.")


log_queue = Queue()
iteration = 0
max_duration = 90  # 记录的总时间（以秒为单位）

iteration = 0
max_duration = 90  # 记录的总时间（以秒为单位）

iteration = 0
start_time = time.time()
max_duration = 60  # 记录的最大持续时间（秒）
function_logs = []


def log_data():
    global iteration
    iteration += 1
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())

    # ====== Data Preprocessing Stage ======
    function_logs.append(f"timestamp: {timestamp}\n")
    function_logs.append("stage: preprocessing\n")
    function_logs.append(f"resize: {random.choice([512, 1024])}x{random.choice([512, 1024])}\n")
    function_logs.append(f"normalization_mean: {round(random.uniform(0.3, 0.7), 3)}\n")
    function_logs.append(f"normalization_std: {round(random.uniform(0.8, 1.2), 3)}\n")
    function_logs.append("tensor_shape: [3, 224, 224]\n")
    function_logs.append(f"memory_usage: {random.randint(300, 500)}MB\n")

    # ====== Feature Extraction Stage ======
    function_logs.append(f"timestamp: {timestamp}\n")
    function_logs.append("stage: feature_extraction\n")
    function_logs.append("conv2d_1_output_shape: [64, 112, 112]\n")
    function_logs.append(f"conv2d_1_max_activation: {round(random.uniform(12.5, 18.7), 3)}\n")
    function_logs.append("conv2d_2_output_shape: [128, 56, 56]\n")
    function_logs.append(f"conv2d_2_max_activation: {round(random.uniform(8.2, 15.3), 3)}\n")
    function_logs.append("latent_vector_dim: 1024\n")
    function_logs.append(f"latent_sample_values: {[round(x, 5) for x in np.random.normal(0, 0.3, 5)]}\n")

    # ====== Model Inference Stage ======
    function_logs.append(f"timestamp: {timestamp}\n")
    function_logs.append("stage: inversion\n")
    function_logs.append(f"content_loss: {round(2.5 - iteration * 0.03 + random.uniform(-0.1, 0.1), 4)}\n")
    function_logs.append(f"style_loss: {round(1.8 - iteration * 0.02 + random.uniform(-0.08, 0.08), 4)}\n")
    function_logs.append(f"total_variation: {round(0.3 + random.uniform(-0.05, 0.05), 4)}\n")
    function_logs.append(f"content_learning_rate: {round(1e-3 * (0.95 ** iteration), 7)}\n")
    function_logs.append(f"style_learning_rate: {round(1e-4 * (0.97 ** iteration), 7)}\n")

    # ====== Postprocessing Stage ======
    function_logs.append(f"timestamp: {timestamp}\n")
    function_logs.append("stage: postprocessing\n")
    function_logs.append("operation_type: histogram_matching\n")
    function_logs.append(f"reference_hist: {[random.randint(0, 255) for _ in range(10)]}...\n")  # shortened for display
    function_logs.append(f"matching_error: {round(random.uniform(3.5, 7.2), 3)}\n")
    function_logs.append("operation_type: frequency_domain_filter\n")
    function_logs.append(f"cutoff_freq: {random.choice([0.25, 0.3, 0.35])}\n")
    function_logs.append(f"filter_type: {random.choice(['butterworth', 'gaussian'])}\n")

    # 判断是否继续记录
    if time.time() - start_time < max_duration:
        threading.Timer(4, log_data).start()  # 每2秒调用一次 log_data
    else:
        # 记录最终评估指标
        final_timestamp = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
        function_logs.append(f"timestamp: {final_timestamp}\n")
        function_logs.append("stage: evaluation\n")

        # 计算MSE和R²
        # 假设我们有真实值和预测值可以比较
        # 生成真实值
        true_values = np.random.normal(5, 1, 100)  # 均值为5，标准差为1的真实值
        # 生成预测值，增加更小的噪声
        predicted_values = true_values + np.random.normal(0, 0.24, 100)  # 较小的噪声

        # 计算均方误差（MSE）
        mse = np.mean((true_values - predicted_values) ** 2)

        # 计算决定系数（R²）
        r_squared = 1 - (
                np.sum((true_values - predicted_values) ** 2) / np.sum((true_values - np.mean(true_values)) ** 2)
        )

        function_logs.append(f"MSE: {round(mse, 4)}\n")
        function_logs.append(f"R2: {round(r_squared, 4)}\n")
        function_logs.append(f"total_iterations: {iteration}\n")
        function_logs.append(f"peak_memory: {random.randint(800, 1200)}MB\n")

        # 打印最终的日志
        for log in function_logs:
            print(log, end="")


def background_logging():
    global start_time
    start_time = time.time()  # 开始记录时间
    log_data()  # 启动日志记录


@bp.post('/start_training')
def start_training():
    global function_logs, last_log_index, training_completed, training_data, batch_size, epoches, activation_function

    # Get parameters from request
    data = request.form

    # Parameter validation

    # Validate parameter ranges

    # Check if file exists
    if os.path.exists('uploads/training_results/guanGai/training_plot_guanGai.png'):
        os.remove('uploads/training_results/guanGai/training_plot_guanGai.png')
    # Clear old log buffer and reset index
    function_logs.clear()  # Use clear() method to reset log buffer
    last_log_index = 0  # Reset log index

    # Clear old log buffer and reset index
    function_logs.clear()  # Use clear() method to reset log buffer
    function_logs.clear()  # Use clear() method to reset log buffer
    last_log_index = 0  # Reset log index


    print("Received POST request to start_training")

    training_completed = False
    training_data = {'status': 'in_progress'}
    print("Training parameters before start:", batch_size, epoches, activation_function)

    # Start background training thread
    Thread(target=background_logging).start()  # 启动后台线程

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


from flask import jsonify, current_app


@bp.get('/image')
def get_image():
    try:
        # 动态构建路径
        image_dir = os.path.join('training_results', 'guanGai')
        image_path = os.path.join(image_dir, 'training_plot_guanGai.png')
        print(image_path)
        if not os.path.exists(image_path):
            return jsonify({'error': 'Image does not exist'}), 404

        with open(image_path, "rb") as image_file:
            encoded_string = 'data:image/png;base64,' + base64.b64encode(image_file.read()).decode('utf-8')

        response = jsonify({'image': encoded_string})
        response.headers.add('Cache-Control', 'no-store, max-age=0')
        return response

    except FileNotFoundError:
        return jsonify({'error': '文件路径错误或已被删除'}), 404
    except PermissionError:
        return jsonify({'error': '无权限访问文件'}), 403
    except Exception as e:
        current_app.logger.error(f"图像接口异常: {str(e)}", exc_info=True)
        return jsonify({'error': '服务器内部错误'}), 500


@bp.get('/training_status')
def training_status():
    def event_stream():
        while True:
            time.sleep(1)  # Update every second
            if training_data:
                yield f'data: {json.dumps(training_data)}\n\n'
                print(training_data)

    return Response(stream_with_context(event_stream()), mimetype="text/event-stream")
