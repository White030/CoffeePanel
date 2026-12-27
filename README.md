# CoffeePanel 1.17

如果你也在电脑旁边手冲，还想记录，这个工具可能会很方便。

用 Rainmeter 在 Windows 上连接 FELICITA 蓝牙秤。桌面显示重量、估算流速和计时，可以归零、控制计时、记录粉量，按日期复盘每段注水与停水。无需账户或服务器。

![Rainmeter · 模拟读数 / Synthetic readings](preview.png)

## 安装和使用

需要 Windows 11、BLE、Rainmeter 4.5（含 RunCommand）和 64 位 Python 3.12。建议安装 Inter 字体，中文使用微软雅黑。仓库不分发字体或 Rainmeter。把源码解压到有写权限的固定目录，打开 PowerShell 运行下方命令。目录请避开井号。只在新副本中生成 INI。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B -m unittest discover
.\.venv\Scripts\python.exe build.py (Get-Location).Path
```

1. 将生成的整个 `CoffeePanel` 子目录复制到 Rainmeter 的 Skins 下。若已有同名皮肤，请先卸载并备份，避免覆盖。保留源码目录与虚拟环境，移动后须重新生成。
2. 在 Rainmeter 管理器刷新并加载 CoffeePanel.ini。只打开一台兼容秤，先断开其他应用。点击「断开」停止搜秤。卸载皮肤后桥接程序会随心跳超时退出。
3. 秤稳定归零后放 12–20 g 粉，或点四格 → 粉量。确认并归零后等待首注，必要时手动开始。暂停看复盘，重置准备下一杯。离线可从四格预览进入历史。每杯存于源码目录的 `records/`，自行备份。

## English

Local Rainmeter controls for a compatible FELICITA scale. Monitor weight, estimated flow and time, tare the scale, confirm a dose, and review recorded pours by date.

On Windows 11 with BLE, Rainmeter 4.5 including RunCommand and 64-bit Python 3.12, unpack into a writable permanent folder and run the PowerShell block above. Inter is optional. Copy the generated CoffeePanel subfolder to Rainmeter's Skins folder without replacing an existing skin. Keep the source and virtual environment in place. Refresh Rainmeter and load CoffeePanel.ini. The controls are in Chinese.

Disconnect other clients. Use one scale at a time. Confirm a stable 12–20 g dose after zeroing or open the four-square menu. Confirming sends tare. Pause to review, reset for the next cup. CSV files stay in `records/`. Disconnect to stop scanning, unload the skin to stop the bridge.

## 多屏定位 / Multiple displays

直接拖动主面板到任意屏幕。Rainmeter 保存主面板左上角，管理器根据所在屏幕的工作区向左或向右展开。两侧都放不下时改为纵向排列。下方不足且上方空间更大时，附属卡片向上展开。皮肤自动关闭本配置的「保持在屏幕内」，请保留拖动和保存位置。只有标题栏完全离开可用工作区时，加载或显示器布局变化才会将它移回。极窄工作区可能无法显示全部内容。

Drag the panel between displays. Rainmeter saves the top-left corner of the main panel. The manager opens on the roomier side or stacks vertically. Cards can move above the panel near the bottom edge. Keep dragging and position saving enabled. This skin turns off Keep on screen so the changing window bounds do not shift the panel. If the entire header becomes inaccessible, loading the skin or changing the display layout brings it back. Very small work areas may clip content.

## 限制 / Limits

只针对广播 FELICITA 与 FFE0、使用匹配 FFE1 数据帧的设备。电量、计时与分段为估算，移动器具会影响读数。以实秤为准。独立项目，与厂商无隶属关系。软件按现状提供。

Firmware compatibility varies. Battery, timing and segmentation are estimates. Verify readings on the scale. This independent project is provided as is. No warranty or support commitment. Bleak is installed separately under MIT. Run `check.py` and `check_dose_flow.py` with the virtual environment for simulated BLE tests.

## MIT · 免费使用 / Free to use

无广告，不主动收集用户数据。赞助完全自愿，不影响功能或支持。No ads or telemetry. Optional support never unlocks features or priority service.

<!-- [自愿赞助 / Sponsor](https://github.com/sponsors/White030) -->
