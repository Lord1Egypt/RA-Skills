# 电影下载配置文件

# 下载目录配置
NAS_MOUNT_PATH = "/mnt/nas/movies/"
TEMP_DOWNLOAD_PATH = "/tmp/115_downloads/"

# 115 API配置
API_BASE_URL = "https://webapi.115.com/files"
DOWNLOAD_TIMEOUT = 3600  # 下载超时时间（秒）

# 日志配置
LOG_PATH = "/var/log/movie_pipeline/"
LOG_LEVEL = "DEBUG"

# Telegram通知配置
TELEGRAM_BOT_TOKEN = "your_bot_token"
TELEGRAM_CHAT_ID = "your_chat_id"

# 重命名规则
FILENAME_TEMPLATE = "{title}_{year}_{resolution}.{ext"
SUPPORTED_EXTENSIONS = ["mkv", "mp4", "avi"]

# Cookie配置
COOKIES = "updated_valid_cookie_20260401"