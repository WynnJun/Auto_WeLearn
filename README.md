# Auto_WeLearn 增强版

![Python](https://img.shields.io/badge/Python-3.13%2B-blue)
![PyQt5](https://img.shields.io/badge/PyQt5-5.15%2B-green)
![Platform](https://img.shields.io/badge/Platform-Windows-0078D4)

一个面向 Windows 的 WeLearn 桌面辅助工具，使用 Python 和 PyQt5 开发。

本仓库是 [jhl337/Auto_WeLearn](https://github.com/jhl337/Auto_WeLearn) 的独立增强版，重点改进了账号持久化、运行日志、异常处理、课程完成检查、任务进度反馈和界面布局。

> 请遵守原项目授权、学校规定和平台使用规则。不要将本项目用于代刷牟利或其他违规用途。

## 界面预览

### 账号详情主窗口

主窗口压缩了课程和单元选择区域，并将日志、课程列表、任务设置做成可拖动分隔布局。

![账号详情主窗口](docs/images/main-window.png)

### 独立专项完成窗口

未完成课程使用独立窗口显示，可单独移动、缩放、最小化和关闭。关闭窗口只会隐藏界面，不会中断正在执行的任务。

![独立专项完成窗口](docs/images/targeted-window.png)

### 状态区分

未完成、进行中、平台确认完成和失败状态使用不同底色。

![专项完成状态](docs/images/targeted-status.png)

## 主要功能

### 多账号管理

- 支持添加、删除多个 WeLearn 账号
- 支持导入和导出 CSV、TXT 账号文件
- 账号自动保存到本地，程序重启后不会丢失
- 每个账号拥有独立的课程详情窗口和网络会话

### 刷作业模式

- 按单元处理课程任务
- 支持固定正确率和随机正确率区间
- 显示任务进度和结果统计

### 刷时长模式

- 支持固定学习时长和随机浮动范围
- 支持多课程并发处理
- 发送学习开始、心跳和完成提交请求

### 专项完成模式

- 自动检查所选单元中的课程
- 读取课程完成状态和已学时长
- 读取平台要求时长，并计算剩余需要完成的秒数
- 支持逐门勾选要完成的课程
- 支持手动调整每门课程的计划完成时长
- 支持设置同时完成的课程数量
- 默认只显示未完成课程
- 平台返回成功后才显示“平台确认完成”
- 关闭独立窗口后任务仍可继续
- 已完成课程会自动隐藏或使用绿色背景显示

## 环境要求

- Windows 10 或 Windows 11
- Python 3.13 或更高版本
- 可访问 WeLearn 平台的网络环境

当前项目已在 Windows 和 Python 3.14 环境下完成运行测试。

## 快速启动

### 方式一：双击启动脚本

双击项目根目录中的：

```text
Start_Auto_WeLearn.bat
```

脚本会自动完成以下操作：

1. 切换到项目目录
2. 检查虚拟环境
3. 缺少虚拟环境时自动创建 `.venv`
4. 检查并安装项目依赖
5. 启动图形界面
6. 保留命令行窗口，输入 `exit` 可关闭窗口

### 方式二：手动安装

```powershell
git clone https://github.com/WynnJun/Auto_WeLearn.git
cd Auto_WeLearn

python -m venv .venv
.\.venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt
python main.py
```

也可以使用 `pyproject.toml`：

```powershell
python -m pip install -e .
python main.py
```

## 使用流程

1. 启动程序
2. 点击“添加账号”，或从文件菜单导入账号
3. 双击账号打开详情窗口
4. 点击“登录”
5. 刷新课程列表并选择目标课程
6. 勾选要处理或检查的单元
7. 选择任务模式并设置参数
8. 点击开始按钮
9. 通过右侧运行日志和进度条查看结果

## 专项完成使用说明

1. 登录账号并选择课程
2. 勾选需要检查的单元
3. 模式选择“专项完成”
4. 程序自动打开独立专项完成窗口
5. 自动读取每门课程的完成状态、已学时长、要求时长和剩余时长
6. 默认只显示未完成课程，可关闭“只显示未完成”查看全部课程
7. 勾选要完成的课程，必要时修改每门课程的计划时长
8. 设置同时完成课程数
9. 点击“开始专项完成”
10. 主窗口日志显示平台确认结果，独立窗口显示实际完成进度

专项完成会检查平台返回的 `ret` 字段。只有平台明确接受记录时，课程才会被标记为“平台确认完成”。

## 本地数据位置

程序数据保存在当前 Windows 用户目录下：

```text
%APPDATA%\Auto_WeLearn\accounts.json
%APPDATA%\Auto_WeLearn\logs\Auto_WeLearn.log
```

说明：

- `accounts.json` 保存账号、昵称和运行状态
- `Auto_WeLearn.log` 使用 UTF-8 编码，并按文件大小自动滚动
- 日志包含网络错误、线程异常和平台请求结果，不包含账号密码
- 账号文件目前为本地明文 JSON，请勿上传、分享或提交到 Git

## 账号导入格式

### CSV

```csv
用户名,密码,昵称
student1,password1,张三
student2,password2,李四
```

### TXT

```text
student1,password1,昵称1
student2,password2
# 以 # 开头的行会被忽略
```

## 界面布局

- 主窗口左侧功能区和右侧日志支持拖动调整比例
- 日志可一键收起和恢复
- 课程列表与任务设置之间支持上下拖动
- 窗口大小、分隔条位置和日志收起状态会自动保存
- 专项完成窗口拥有独立的大小和位置记忆
- 详情窗口使用中文字体并强制 UTF-8 编码

## 项目结构

```text
Auto_WeLearn/
├── main.py
├── Start_Auto_WeLearn.bat
├── WeLearn.py
├── pyproject.toml
├── requirements.txt
├── uv.lock
├── docs/
│   └── images/
├── core/
│   ├── account_manager.py
│   ├── api.py
│   ├── app_paths.py
│   ├── batch_manager.py
│   ├── course_tools.py
│   ├── crypto.py
│   ├── logging_config.py
│   └── messages.py
├── ui/
│   ├── account_detail.py
│   ├── account_view.py
│   ├── main_window.py
│   ├── targeted_completion.py
│   └── workers.py
└── tests/
```

核心文件说明：

| 文件 | 作用 |
| --- | --- |
| `core/api.py` | 登录、课程、单元、课程详情和学习提交接口 |
| `core/account_manager.py` | 账号加载、保存、导入和导出 |
| `core/course_tools.py` | 完成状态、课程时长和时长格式处理 |
| `core/logging_config.py` | UTF-8 滚动文件日志 |
| `ui/targeted_completion.py` | 独立专项完成窗口和课程筛选 |
| `ui/workers.py` | 登录、检查、刷作业、刷时长和专项完成后台线程 |

## 运行测试

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
python -m unittest discover -s tests -v
```

当前包含 37 个自动化测试，覆盖：

- 账号持久化
- 中文日志和 UTF-8 编码
- 课程完成状态与时长解析
- 专项完成筛选和状态颜色
- 平台响应成功与失败判定
- 后台并发执行
- 线程安全停止
- 窗口布局和日志收起

## 常见问题

### 双击脚本后提示找不到 Python

安装 Python 3.13 或更高版本，并确保安装时勾选：

```text
Add Python to PATH
```

### 程序异常退出

先查看：

```text
%APPDATA%\Auto_WeLearn\logs\Auto_WeLearn.log
```

如果日志中没有记录，可打开 Windows“事件查看器”，检查：

```text
Windows 日志 -> 应用程序
```

### 账号没有保存

检查当前用户是否拥有以下目录的写入权限：

```text
%APPDATA%\Auto_WeLearn
```

### 专项完成显示失败

常见原因包括：

- 登录状态已经失效
- 平台接口发生变化
- 网络请求超时
- 平台返回的 `ret` 不为 `0`
- 课程处于复习模式，平台不记录学习时长

具体错误信息会同时显示在运行日志和文件日志中。

## 已知限制

- 当前主要针对 Windows 环境开发和测试
- WeLearn 页面或接口更新后，部分请求可能需要同步调整
- 账号文件为本地明文 JSON，没有使用系统密钥库加密
- 平台是否记录进度最终以 WeLearn 服务器返回结果为准

## 原项目与维护

- 原项目：[jhl337/Auto_WeLearn](https://github.com/jhl337/Auto_WeLearn)
- 当前增强版仓库：[WynnJun/Auto_WeLearn](https://github.com/WynnJun/Auto_WeLearn)
- 当前本地分支：`master`
- 原项目远端：`upstream`
- 当前仓库远端：`origin`

本项目保留原项目出处，并对账号持久化、日志、异常处理、专项完成和界面交互进行了独立增强。

## 课件自动化开发规范

浏览器课件自动化、答案包格式、任务类型识别和验收要求记录在：

- [WeLearn Course Automation Skill](.cursor/skills/welearn-course-automation/SKILL.md)
- [答案包格式](.cursor/skills/welearn-course-automation/ANSWER_SCHEMA.md)
- [已观察到的课件任务模式](.cursor/skills/welearn-course-automation/TASK_PATTERNS.md)
