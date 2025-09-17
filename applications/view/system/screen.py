from flask import Blueprint, render_template, jsonify, send_file
import os
import pandas as pd
import numpy as np

from applications.common.utils.rights import authorize

bp = Blueprint('screen', __name__, url_prefix='/screen')


@bp.get('/')
@authorize("system:model:screen")
def main():
    return render_template('system/model/screen.html')


@bp.get('/get-soil-moisture-data')
@authorize("system:model:screen")
def get_soil_moisture_data():
    """获取土壤湿度数据"""
    try:
        # 文件路径
        file_path = os.path.join('uploads', '处理后的土壤湿度数据.xlsx')
        
        if not os.path.exists(file_path):
            return jsonify({'error': '土壤湿度数据文件不存在'}), 404
            
        # 读取Excel文件
        df = pd.read_excel(file_path, engine='openpyxl')
        
        # 处理NaN值
        df = df.replace({np.nan: None})
        
        # 转换为JSON格式
        data = {
            'columns': df.columns.tolist(),
            'data': df.values.tolist()
        }
        
        return jsonify(data)
        
    except Exception as e:
        return jsonify({'error': f'读取数据文件失败: {str(e)}'}), 500


@bp.get('/download-soil-moisture-file')
@authorize("system:model:screen") 
def download_soil_moisture_file():
    """下载土壤湿度Excel文件"""
    try:
        file_path = os.path.join('uploads', '处理后的土壤湿度数据.xlsx')
        
        if not os.path.exists(file_path):
            return jsonify({'error': '文件不存在'}), 404
            
        return send_file(file_path, as_attachment=False, download_name='处理后的土壤湿度数据.xlsx')
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500
