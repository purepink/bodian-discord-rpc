# 波点音乐 → Discord 听歌动态

把 [波点音乐](http://bodian.kuwo.cn/) 正在播放的歌曲，显示成你的 Discord 状态（Rich Presence）。

别人点开你的头像/资料就能看到带图标的状态卡片：

- 侧边栏：正在收听 波点音乐
- 第一行：🎵 歌名
- 第二行：🎤 歌手
- 专辑名：鼠标悬停在封面上显示（💿 专辑）
- 封面右下角：波点音乐 logo 角标
- 底部：播放进度条（暂停时冻结并标注「暂停」）

**它只显示状态**：不会在 Discord 播放任何声音，不连语音频道，不占用 Discord 的播放功能。

> 说明：Discord 官方限制 Rich Presence 的文字字段**不支持换行**，卡片最多只能显示两行文字（details + state），所以没法把歌名/歌手/专辑做成三行独立文字。专辑信息放在了封面悬停提示里。

## 工作原理

- 从波点音乐本地数据库读取当前歌曲信息（歌名/歌手/专辑/封面/时长）
- 检测波点音乐是否正在发声，判断播放 / 暂停
- 通过 Discord Rich Presence 把这些信息写进你的个人状态（activity 类型为 `listening`，start+end 时间戳 → 进度条）

波点音乐 PC 端是 Flutter 应用，官方未接入 Windows SMTC，标准媒体接口拿不到播放信息。本项目直接读取它本地的 SQLite 数据库 `songDB.db`（`hist_song` 表）来获取当前歌曲，无需修改客户端或安装插件。

## 快速开始

### 1. 创建 Discord 应用（只需一次）

1. 打开 https://discord.com/developers/applications 并登录
2. 点 **New Application**，起个名字（比如「我的听歌状态」），创建
3. 进入应用 → **通用信息 (General Information)** → 复制 **应用程序 ID**（一串数字）
4. 应用名会显示为侧边栏「正在收听 xxx」的 xxx

### 2. 配置并运行

```bash
pip install -r requirements.txt
```

填入你的应用 ID（二选一）：
- 在 `config.py` 里把 `CLIENT_ID = "YOUR_CLIENT_ID_HERE"` 改成你的 ID
- 或在该目录新建一个 `client_id.txt`，只写 ID（此文件已在 `.gitignore` 中，不会被上传）

然后运行：

```bash
python main.py
```

保持窗口开着，播放波点音乐时 Discord 就会显示当前歌曲。

### 3. 打包成 exe（可选）

```bash
pip install pyinstaller
pyinstaller --onefile --noconsole --clean --icon=bodian.ico --add-data "bodian_logo.jpg;." --name "波点听歌状态" --hidden-import=pycaw --hidden-import=comtypes --hidden-import=pystray --hidden-import=PIL main.py
```

产物在 `dist/`。单文件、无窗口、后台运行，右下角托盘图标可一键退出。

## 配置说明（`config.py`）

| 配置项 | 说明 |
| --- | --- |
| `CLIENT_ID` | Discord 应用 ID（必填）。也可在 exe 同目录放 `client_id.txt` 覆盖，改 ID 无需重新打包 |
| `APP_NAME` | 侧边栏显示名。也可用 `app_name.txt` 覆盖 |
| `POLL_INTERVAL` | 轮询间隔（秒），默认 3 |
| `DETAILS_TEMPLATE` / `STATE_TEMPLATE` | 两行文字模板，可用变量 `{title}` `{artist}` `{album}`，emoji 可随意换 |
| `SMALL_IMAGE` / `SMALL_TEXT` | 封面右下角角标。默认用波点 logo 外链；也可上传图片到 Discord 应用后台 `Rich Presence → Art Assets`，然后填 asset key |
| `DB_PATH` | 数据库路径，默认自动定位，找不到才需手动填 |

## 常见问题

- **状态不显示**：确认 Discord 桌面客户端正在运行（网页版不行）；确认 `CLIENT_ID` 正确。
- **只显示倒计时不显示进度条**：activity 类型必须是 `listening`（本程序已设置）。
- **封面/角标不显示**：Discord 偶尔对外部图片 URL 加载慢，切一次歌通常就好了；若角标始终不显示，改用上传到 Art Assets 的 asset key。
- **切歌后状态没变**：程序每 3 秒刷新一次，稍等即可。
- **提示找不到数据库**：程序会自动在 `%LOCALAPPDATA%` 下搜索 `songDB.db`，找不到才需手动填 `DB_PATH`。
- **想改 exe 图标**：替换 `bodian.ico`（需含 16~256px 多尺寸），重新打包。Windows 会缓存图标，换后若资源管理器显示旧的，改个文件名或注销重登。

## 文件说明

- `main.py` —— 主程序源码（含系统托盘）
- `config.py` —— 配置
- `bodian.ico` / `bodian_logo.jpg` —— exe 图标 / 托盘图标素材
- `requirements.txt` —— Python 依赖
- `波点听歌状态.spec` —— PyInstaller 打包配置（可选，命令行打包不需要）

## 许可

仅供个人学习与使用。波点音乐、酷我相关商标与图标版权归原权利方所有。
