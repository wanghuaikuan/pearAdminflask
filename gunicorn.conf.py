# 示例优化配置（根据 2GB 内存服务器调整）
workers = 1                  # 推荐值：(2*CPU核心数)+1
threads = 3                 # 每个 worker 的线程数
timeout = 30                 # 超时时间（秒）
keepalive = 2               # 长连接保持时间
worker_class = "gevent"      # 使用异步 worker（需安装 gevent）
max_requests = 1000         # 防止内存泄漏
max_requests_jitter = 50    # 随机抖动防止同时重启

bind = "0.0.0.0:5000"