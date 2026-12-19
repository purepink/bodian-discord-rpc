# -*- coding: utf-8 -*-
"""
波点音乐 -> Discord Rich Presence
原理：
  1. 从波点音乐本地 SQLite 数据库(hist_song 表)读取最近播放记录
  2. 用 pycaw 检测波点音乐进程是否有活跃音频会话，判断播放/暂停
  3. 通过 pypresence 把当前歌曲写进 Discord 状态（封面/进度条/歌手等）

运行：python main.py
"""

import json
import os
import sqlite3
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

import config

# 全局：托盘退出标志 + 当前歌曲（供托盘菜单显示）
_stop_event = threading.Event()
_current_song_text = ["未播放"]

# 打包成无窗口 exe 后没有控制台，把输出重定向到同目录日志文件便于排错
if getattr(sys, "frozen", False):
    try:
        _log = open(os.path.join(config.BASE_DIR, "run.log"), "a", encoding="utf-8", buffering=1)
        sys.stdout = _log
        sys.stderr = _log
    except Exception:
        pass

DEFAULT_DB = Path(os.environ.get("LOCALAPPDATA", "")) / "cn.wenyu.bodian" / "bodian_pc" / "database" / "songDB.db"


def find_db_path() -> Path:
    if config.DB_PATH:
        return Path(config.DB_PATH)
    if DEFAULT_DB.exists():
        return DEFAULT_DB
    # 兜底：在 LOCALAPPDATA 下搜索
    root = Path(os.environ.get("LOCALAPPDATA", ""))
    for p in root.glob("**/cn.wenyu.bodian/**/songDB.db"):
        return p
    raise FileNotFoundError("找不到波点音乐数据库 songDB.db，请在 config.py 里手动指定 DB_PATH")


def read_current_song(db_path: Path):
    """读取最新一条播放记录，返回 dict 或 None。"""
    try:
        con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=2)
        row = con.execute(
            "SELECT json, time FROM hist_song ORDER BY ord DESC LIMIT 1"
        ).fetchone()
        con.close()
    except Exception as e:
        print(f"[DB] 读取失败: {e}")
        return None
    if not row:
        return None
    try:
        info = json.loads(row[0])
    except Exception:
        return None
    return {
        "title": info.get("name", "未知歌曲"),
        "artist": info.get("artist") or (info.get("artists") or [{}])[0].get("name", "未知歌手"),
        "album": info.get("album", "未知专辑"),
        "duration": info.get("duration", 0),
        "album_pic": info.get("albumPic") or info.get("albumPic120") or "",
        "played_at": row[1],
    }


def bodian_is_playing() -> bool:
    """通过 WASAPI 音频会话判断波点音乐是否正在发声（播放中）。"""
    try:
        from pycaw.pycaw import AudioUtilities
        sessions = AudioUtilities.GetAllSessions()
        for s in sessions:
            proc = getattr(s, "Process", None)
            if not proc:
                continue
            name = (proc.name() or "").lower()
            if name.startswith("bodian"):
                # State: 0=Inactive, 1=Active, 2=Expired
                if getattr(s, "State", 0) == 1:
                    return True
        return False
    except Exception as e:
        print(f"[Audio] 检测失败: {e}，回退为进程检测")
        try:
            import subprocess
            out = subprocess.check_output(
                ["tasklist", "/FI", "IMAGENAME eq bodian_pc.exe"],
                creationflags=0x08000000,
            ).decode("utf-8", "ignore")
            return "bodian_pc.exe" in out
        except Exception:
            return False


def to_discord_cover(url: str) -> str:
    """webp -> jpg，Discord 对 webp 支持不佳。"""
    if not url:
        return ""
    return url[:-5] + ".jpg" if url.lower().endswith(".webp") else url


def fmt(template: str, song: dict) -> str:
    try:
        text = template.format(**song).strip()[:128]
    except Exception:
        text = ""
    # Discord 要求 details/state 至少 2 个字符，单字歌名(如《她》)会触发错误导致状态卡住
    if len(text) < 2:
        text = f"{song.get('title', '')} - {song.get('artist', '')}".strip()
    return text[:128] if len(text) >= 2 else text + " "


def resource_path(name: str) -> str:
    """打包后从 _MEIPASS 读资源，源码运行时从脚本目录读。"""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


def start_tray():
    """启动系统托盘图标：右下角小图标，右键菜单可查看当前歌曲 / 退出。"""
    try:
        import pystray
        from PIL import Image
        from pystray import MenuItem as Item

        try:
            icon_img = Image.open(resource_path("bodian_logo.jpg"))
        except Exception:
            icon_img = Image.new("RGB", (64, 64), (5, 237, 168))  # 兜底纯色图标

        def on_exit(icon, item):
            print("[托盘] 用户点击退出")
            _stop_event.set()
            icon.stop()

        def show_song(icon, item):
            # 托盘气泡提示当前歌曲
            try:
                icon.notify(_current_song_text[0], config.APP_NAME)
            except Exception:
                pass

        menu = pystray.Menu(
            Item("正在播放", show_song, default=True),
            Item("退出", on_exit),
        )
        icon = pystray.Icon("bodian_rpc", icon_img, config.APP_NAME, menu)
        icon.run()
    except Exception as e:
        print(f"[托盘] 启动失败: {e}（不影响状态同步）")


def main():
    client_id = str(config.CLIENT_ID).strip()
    if not client_id.isdigit() or len(client_id) < 15:
        print("=" * 60)
        print("请先打开 config.py，把 CLIENT_ID 换成你自己的 Discord 应用 ID（一串数字）")
        print("获取地址: https://discord.com/developers/applications")
        print("=" * 60)
        sys.exit(1)

    from pypresence import Presence
    from pypresence.types import ActivityType, StatusDisplayType

    db_path = find_db_path()
    print(f"[DB] 使用数据库: {db_path}")

    rpc = Presence(client_id)
    connected = False
    last_fingerprint = None
    last_playing = None
    song_start_ts = None      # 当前这首歌的播放起点（Unix 秒）
    paused_elapsed = None     # 暂停时已播放的秒数，用于冻结进度条
    last_played_at = None

    def connect():
        nonlocal connected
        try:
            rpc.connect()
            connected = True
            print("[RPC] 已连接 Discord")
        except Exception as e:
            print(f"[RPC] 连接失败({type(e).__name__}): {e}")
            connected = False

    connect()

    # 启动托盘线程
    threading.Thread(target=start_tray, daemon=True).start()

    try:
        while not _stop_event.is_set():
            try:
                if not connected:
                    time.sleep(5)
                    connect()
                    continue

                song = read_current_song(db_path)
                playing = bodian_is_playing()

                if not song:
                    if last_fingerprint is not None:
                        rpc.clear()
                        last_fingerprint = None
                    time.sleep(config.POLL_INTERVAL)
                    continue

                # 换歌：重置进度起点
                fp = (song["title"], song["artist"], song["played_at"])
                now = int(time.time())
                if fp != last_fingerprint:
                    song_start_ts = now
                    paused_elapsed = None
                    last_played_at = song["played_at"]
                    last_fingerprint = fp
                    _current_song_text[0] = f"{song['title']} - {song['artist']}"
                    print(f"[歌曲] {song['title']} - {song['artist']} ({'播放中' if playing else '暂停'})")

                # 播放 -> 暂停：记下已播放秒数
                if (not playing) and last_playing is not False and song_start_ts:
                    paused_elapsed = max(0, now - song_start_ts)
                # 暂停 -> 播放：把起点往后挪，接着暂停处继续
                if playing and last_playing is False and paused_elapsed is not None:
                    song_start_ts = now - paused_elapsed
                    paused_elapsed = None

                if not playing and not config.KEEP_STATE_ON_PAUSE:
                    rpc.clear()
                    last_fingerprint = None
                    last_playing = playing
                    time.sleep(config.POLL_INTERVAL)
                    continue

                kwargs = dict(
                    activity_type=ActivityType.LISTENING,          # 关键：听歌类型才会显示进度条
                    status_display_type=StatusDisplayType.DETAILS,  # 名字下方直接显示 details（🎵 歌名），对标 NetEase 那种效果
                    name=config.APP_NAME,
                    details=fmt(config.DETAILS_TEMPLATE, song),
                    state=fmt(config.STATE_TEMPLATE, song),
                    large_image=to_discord_cover(song["album_pic"]),
                    large_text="💿 " + song["album"],
                    small_image=config.SMALL_IMAGE,
                    small_text=config.SMALL_TEXT,
                )
                # 进度条：start + end 同时存在，且类型为 LISTENING 时 Discord 显示为进度条
                if song.get("duration") and song_start_ts:
                    # 暂停时冻结：把起点平移到 "now - 已播放秒数"，进度条停住不走
                    start = (now - paused_elapsed) if paused_elapsed is not None else song_start_ts
                    kwargs["start"] = start
                    kwargs["end"] = start + int(song["duration"])
                elif song_start_ts:
                    kwargs["start"] = song_start_ts

                # 暂停时给状态加个标记
                if not playing:
                    kwargs["state"] = (kwargs["state"] + " · 暂停")[:128]

                # 去掉 None 值
                kwargs = {k: v for k, v in kwargs.items() if v is not None}

                rpc.update(**kwargs)
                last_playing = playing
                time.sleep(config.POLL_INTERVAL)

            except Exception as e:
                # 管道断开/Discord 重启 -> 标记断线，下一轮重连
                print(f"[RPC] 更新异常: {type(e).__name__}: {e}")
                connected = False
                last_fingerprint = None
                time.sleep(3)
    except KeyboardInterrupt:
        print("\n[退出] KeyboardInterrupt")
    finally:
        print("[退出] 清理 Discord 状态")
        try:
            rpc.clear()
            rpc.close()
        except Exception:
            pass


if __name__ == "__main__":
    main()
