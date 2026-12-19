# -*- coding: utf-8 -*-
"""配置：Client ID 及运行参数。"""

import os
import sys

# 程序所在目录（打包成 exe 后 = exe 所在目录）
BASE_DIR = os.path.dirname(sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__))

# Discord 开发者后台 -> 你的应用 -> 通用信息 -> 应用程序 ID(客户端 ID)
# 出于隐私，源码里不内置真实 ID。请在本文件同目录放一个 client_id.txt（只写 ID），
# 或直接把下面的占位符替换成你自己的 ID。client_id.txt 已在 .gitignore 中，不会上传。
CLIENT_ID = "YOUR_CLIENT_ID_HERE"
_id_file = os.path.join(BASE_DIR, "client_id.txt")
if os.path.exists(_id_file):
    try:
        with open(_id_file, "r", encoding="utf-8") as f:
            _v = f.read().strip()
        if _v:
            CLIENT_ID = _v
    except Exception:
        pass

# Discord 状态里显示的应用名（侧边栏 "正在收听 xxx"）
# 默认内置；也可在 exe 同目录放 app_name.txt（只写名字）覆盖，改名字无需重新打包
APP_NAME = "波点音乐"
_name_file = os.path.join(BASE_DIR, "app_name.txt")
if os.path.exists(_name_file):
    try:
        with open(_name_file, "r", encoding="utf-8") as f:
            _n = f.read().strip()
        if _n:
            APP_NAME = _n
    except Exception:
        pass

# 轮询间隔（秒）
POLL_INTERVAL = 3

# 波点音乐数据库路径（默认自动定位，一般不用改）
# DB_PATH = r"C:\Users\<你>\AppData\Local\cn.wenyu.bodian\bodian_pc\database\songDB.db"
DB_PATH = None

# 暂停时是否保留 Discord 状态（False = 暂停时清空状态）
KEEP_STATE_ON_PAUSE = True

# 状态文字模板，可用变量: {title} {artist} {album}
# 行首小图标用 Unicode emoji（Discord 原生渲染），可自行替换
# 注意：Discord RPC 不支持 \n 换行，details/state 各只能显示一行。
# 专辑另放在封面悬停提示 large_text 里（鼠标移到封面可见）。
# Discord 会自动在听歌状态前加绿色音符，这里不用再加 🎵
DETAILS_TEMPLATE = "{title}"
STATE_TEMPLATE = "🎤 {artist}"

# 封面右下角的小角标：波点音乐官方 logo
# 默认用外链（无需上传）；若想更稳定，可把它上传到 Discord 应用后台
# 的 Rich Presence → Art Assets（比如命名 bodian），然后改成 SMALL_IMAGE = "bodian"
SMALL_IMAGE = "https://is1-ssl.mzstatic.com/image/thumb/Purple221/v4/58/cd/fe/58cdfe43-c885-0164-e56a-186b923f6efa/AppIcon-0-0-1x_U007epad-0-11-0-85-220.png/512x512bb.jpg"
SMALL_TEXT = "波点音乐"
