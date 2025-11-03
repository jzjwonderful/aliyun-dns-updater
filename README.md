# Aliyun DNS Dynamic Updater

自动检测公网IP地址并更新阿里云DNS解析记录的Python工具。

## 功能特性

- 🌐 多服务源IP检测，自动故障转移
- 🔄 自动更新DNS A记录
- 🎯 支持同时更新多个子域名
- 🔒 安全的凭证管理（使用环境变量）
- 📝 详细的日志记录
- 🎨 彩色日志输出
- 🧪 模拟运行模式（dry-run）
- ⚡ 支持命令行参数和环境配置

## 安装

### 1. 克隆项目

```bash
git clone <repository-url>
cd aliyun-domain
```

### 2. 创建虚拟环境

```bash
# Windows
python -m venv venv
.\venv\Scripts\activate

# Linux/Mac
python -m venv venv
source venv/bin/activate
```

### 3. 安装依赖

```bash
pip install -r requirements.txt
```

### 4. 配置环境变量

复制环境变量示例文件并编辑：

```bash
cp env.example .env
```

编辑 `.env` 文件，填入您的阿里云凭证：

```ini
# Aliyun AccessKey credentials
ALIYUN_ACCESS_KEY_ID=your_access_key_id_here
ALIYUN_ACCESS_KEY_SECRET=your_access_key_secret_here

# Domain configuration
DOMAIN_NAME=example.com

# Multiple subdomains support:
# Option 1: Comma-separated list
SUBDOMAIN=subdomain1,subdomain2,subdomain3

# Option 2: Individual entries (can be used together with Option 1)
# SUBDOMAIN_1=subdomain4
# SUBDOMAIN_2=subdomain5

# Optional: Record TTL (default: 600)
RECORD_TTL=600
```

## 使用方法

### 基本使用

```bash
# 使用默认配置运行
python src/main.py

# 指定环境文件
python src/main.py --env-file user.env

# 模拟运行（不实际修改DNS）
python src/main.py --dry-run

# 启用调试日志
python src/main.py --log-level DEBUG

# 禁用彩色输出
python src/main.py --no-color
```

### 命令行参数

```
usage: main.py [-h] [--env-file ENV_FILE] [--dry-run] 
               [--log-level {DEBUG,INFO,WARNING,ERROR}] [--no-color]

Update Aliyun DNS records with current public IP

optional arguments:
  -h, --help            show this help message and exit
  --env-file ENV_FILE   Path to environment file (default: .env)
  --dry-run             Simulate update without making actual changes
  --log-level {DEBUG,INFO,WARNING,ERROR}
                        Set logging level (default: INFO)
  --no-color            Disable colored output

Examples:
  main.py                     # Run with default settings from .env
  main.py --dry-run           # Simulate update without making changes
  main.py --env-file prod.env # Use custom environment file
  main.py --log-level DEBUG   # Enable debug logging
```

## 定时执行

### Linux 一键部署（推荐）

使用提供的部署脚本可以自动完成所有配置：

```bash
# 首次部署
chmod +x deploy.sh
./deploy.sh

# 更新部署
chmod +x redeploy.sh
./redeploy.sh
```

部署脚本将自动：
- 创建虚拟环境并安装依赖
- 配置环境变量
- 设置定时任务（cron或systemd）
- 创建日志目录
- 测试配置

部署后可用的命令：
- `./run.sh` - 手动运行一次
- `./run.sh --dry-run` - 测试运行
- `./view-logs.sh` - 查看实时日志
- `./update.sh` - 更新应用

### Windows 任务计划程序

1. 创建批处理文件 `update_dns.bat`：

```batch
@echo off
cd /d D:\my\tools\aliyun-domain
.\venv\Scripts\python.exe src\main.py --env-file user.env
```

2. 使用任务计划程序创建定时任务：
   - 打开"任务计划程序"
   - 创建基本任务
   - 设置触发器（如每小时）
   - 操作选择"启动程序"，选择上面的批处理文件

### 手动配置 Linux/Mac Cron

1. 创建脚本文件 `update_dns.sh`：

```bash
#!/bin/bash
cd /path/to/aliyun-domain
./venv/bin/python src/main.py
```

2. 添加到crontab：

```bash
# 编辑crontab
crontab -e

# 添加定时任务（每小时执行）
0 * * * * /path/to/update_dns.sh >> /var/log/aliyun-dns-update.log 2>&1
```

## 项目结构

```
aliyun-domain/
├── .env                    # 环境变量配置（不要提交到Git）
├── .gitignore             # Git忽略文件
├── requirements.txt       # Python依赖
├── README.md              # 项目文档
├── config/
│   ├── __init__.py
│   └── settings.py        # 配置管理
├── src/
│   ├── __init__.py
│   ├── ip_detector.py     # IP检测模块
│   ├── dns_updater.py     # DNS更新模块
│   └── main.py           # 主程序入口
└── tests/
    └── __init__.py
```

## 环境变量说明

| 变量名 | 说明 | 必需 | 默认值 |
|--------|------|------|--------|
| ALIYUN_ACCESS_KEY_ID | 阿里云AccessKey ID | 是 | - |
| ALIYUN_ACCESS_KEY_SECRET | 阿里云AccessKey Secret | 是 | - |
| DOMAIN_NAME | 主域名 | 是 | example.com |
| SUBDOMAIN | 子域名（支持逗号分隔的多个子域名） | 是 | subdomain |
| SUBDOMAIN_N | 额外的子域名（N为数字1,2,3...） | 否 | - |
| RECORD_TTL | DNS记录TTL（秒） | 否 | 600 |
| RECORD_TYPE | 记录类型 | 否 | A |
| ALIYUN_REGION | 阿里云区域 | 否 | cn-hangzhou |
| LOG_LEVEL | 日志级别 | 否 | INFO |
| DRY_RUN | 模拟运行 | 否 | false |

### 多子域名配置示例

配置多个子域名有两种方式，可以单独使用或组合使用：

**方式一：逗号分隔列表**
```ini
SUBDOMAIN=www,api,blog,admin
```

**方式二：独立配置项**
```ini
SUBDOMAIN_1=www
SUBDOMAIN_2=api
SUBDOMAIN_3=blog
SUBDOMAIN_4=admin
```

**组合使用（所有子域名会合并处理）**
```ini
SUBDOMAIN=www,api
SUBDOMAIN_1=blog
SUBDOMAIN_2=admin
```

程序会自动去重并批量更新所有配置的子域名。

## IP检测服务

程序使用以下服务检测公网IP（按优先级排序）：

1. ipify.org
2. icanhazip.com
3. checkip.amazonaws.com
4. ipinfo.io
5. myip.dnsomatic.com

如果某个服务失败，会自动尝试下一个服务。

## 安全建议

1. **不要将 `.env` 文件提交到版本控制系统**
2. 使用最小权限的阿里云RAM用户
3. 定期轮换AccessKey
4. 在生产环境中使用环境变量而不是文件存储凭证

## 故障排除

### 常见问题

1. **无法检测到公网IP**
   - 检查网络连接
   - 确认防火墙允许访问IP检测服务

2. **DNS更新失败**
   - 验证AccessKey是否正确
   - 确认AccessKey有DNS管理权限
   - 检查域名是否在阿里云DNS托管

3. **模块导入错误**
   - 确保在虚拟环境中运行
   - 重新安装依赖：`pip install -r requirements.txt`

### 调试

启用调试日志查看详细信息：

```bash
python src/main.py --log-level DEBUG
```

## 许可证

本项目采用MIT许可证。

## 贡献

欢迎提交Issue和Pull Request！

## 更新日志

### v1.0.0 (2024-11-03)
- 初始版本发布
- 支持自动IP检测
- 支持阿里云DNS更新
- 完整的错误处理和日志记录
