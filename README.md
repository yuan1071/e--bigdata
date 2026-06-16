# 大数据分析平台 - 轻量级高性能数据栈 + 大语言模型

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-green.svg)](https://fastapi.tiangolo.com/)
[![Polars](https://img.shields.io/badge/Polars-1.39+-orange.svg)](https://pola.rs/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> **高校课程实验交付项目** | 基于"轻量级高性能数据栈 + 大语言模型 API"的端到端数据分析平台

---

## 📋 快速导航

- [✨ 核心特性](#-核心特性)
- [🏗️ 系统架构](#-系统架构)
- [🚀 快速开始](#-快速开始)
- [⚙️ 配置说明](#-配置说明)
- [📁 项目结构](#-项目结构)
- [📄 详细文档](#-详细文档)

---

## ✨ 核心特性

### 🎯 项目定位

本项目是一款面向**千万级电商用户行为数据**的分析平台，集成了**批处理 ETL**、**实时流处理**、**LLM 增强特征**和**动态可视化看板**四大核心能力。

### 🔥 技术亮点

| 特性 | 说明 | 性能指标 |
|------|------|----------|
| **🚀 千万级脱敏日志极速 ETL** | 基于 Polars Lazy 执行引擎，支持 1 亿 + 行数据的清洗、去重、漏斗分析 | 3.4GB CSV → 1.7GB Parquet，内存占用 <2GB |
| **⚡ 流式背压管道与 ML/LLM 实时特征预测** | Producer-Consumer 架构，集成 RandomForest 和 LLM API 双模式推理 | 100+ QPS 稳定吞吐，<50ms 延迟 |
| **🛡️ 高并发大模型调用容错设计** | 异步 HTTP 客户端 + 信号量并发控制 + 重试机制 + 死信降级 | 支持 20 并发，错误率 <0.1% |
| **📊 前后端解耦的动态可视化看板** | FastAPI REST API + ECharts 前端，支持品类↔情感双向联动和正则检索 | 4 接口并行，<200ms 响应 |

---

## 🏗️ 系统架构

### 端到端数据流拓扑

```mermaid
flowchart TB
    subgraph DataSources["📤 数据源层"]
        A1["📄 streaming_logs.jsonl<br/>实时日志"]
        A2["📊 user_behavior_100M.csv<br/>离线数据"]
        A3["🎲 streaming_producer.py<br/>模拟器"]
    end

    subgraph Streaming["⚡ 流处理引擎 (M2)"]
        B1["Producer<br/>数据生成"]
        B2["Queue<br/>背压控制"]
        B3["Consumer<br/>安全处理"]
        B4["Model Inference<br/>ML/LLM 预测"]
    end

    subgraph Storage["💾 存储层"]
        C1["processed_logs.jsonl<br/>正常数据"]
        C2["dead_letter.log<br/>死信数据"]
        C3["scored_events.csv<br/>预测结果"]
        C4["batch_1000_features.csv<br/>LLM 增强宽表"]
    end

    subgraph API["🔌 API 服务层"]
        D1["FastAPI Server<br/>dashboard/server.py"]
        D2["GET /api/category-distribution"]
        D3["GET /api/sentiment-overview"]
        D4["GET /api/reviews<br/>支持正则检索"]
        D5["GET /api/wordcloud<br/>2-3 字高频词"]
    end

    subgraph Frontend["📊 前端可视化"]
        E1["dashboard/frontend/index.html<br/>ECharts 5.0"]
        E2["品类分布柱状图"]
        E3["情感分布堆叠图"]
        E4["词云图 (点击联动)"]
        E5["评论列表 (正则高亮)"]
    end

    A1 & A2 & A3 --> B1
    B1 -->|"QPS 控制"| B2
    B2 -->|"背压检测"| B3
    B3 -->|"特征提取"| B4
    B4 --> C1 & C3
    C3 --> C4

    C4 --> D1
    D1 --> D2 & D3 & D4 & D5
    D1 --> E1
    E1 --> E2 & E3 & E4 & E5

    style DataSources fill:#e3f2fd
    style Streaming fill:#fff3e0
    style Storage fill:#f3e5f5
    style API fill:#e8f5e9
    style Frontend fill:#ffebee
```

### 核心组件说明

| 组件 | 文件 | 功能描述 |
|------|------|----------|
| **数据模拟器** | `streaming_producer.py` | 每秒生成 10-50 条电商行为日志，支持会话超时和条件概率 |
| **流式消费者** | `streaming_consumer.py` | 类似 `tail -f` 监听日志，滑动窗口统计 |
| **增强消费者** | `enhanced_consumer.py` | 多线程处理 + 死信降级 + 异常分类 |
| **模型推理** | `model_inference_consumer.py` | 加载 RandomForest 模型进行购买概率预测 |
| **LLM 特征提取** | `llm_feature_extractor.py` | 异步调用 Qwen3.5 API 生成情感/关键词特征 |
| **API 服务** | `dashboard/server.py` | FastAPI 后端，提供 4 个 REST 接口 |
| **前端看板** | `dashboard/frontend/index.html` | ECharts 可视化，支持双向联动和防抖搜索 |
| **一键启动** | `run_app.py` | 环境自检 + 进程管理 + 浏览器唤起 |

---

## 🚀 快速开始

### 1. 克隆/下载项目

```bash
# 方式 1: Git 克隆
git clone <repository-url> bigdata
cd bigdata

# 方式 2: 直接下载 ZIP 解压
# 确保所有文件位于 E:\bigdata 目录
```

### 2. 创建虚拟环境

```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# Linux / macOS
python3 -m venv .venv
source .venv/bin/activate
```

### 3. 安装依赖

```bash
# 安装精简后的核心依赖（20 个包）
pip install -r requirements.txt

# 可选：启用 SHAP 模型解释功能
# pip install shap>=0.42.0
```

### 4. 准备数据文件

确保以下数据文件存在于项目根目录：

| 文件 | 用途 | 获取方式 |
|------|------|----------|
| `batch_1000_features.csv` | LLM 增强宽表（优先加载） | 运行 `llm_feature_extractor.py` 生成 |
| `data/online_shopping_10_cats.csv` | 原始电商数据（回退模式） | 课程提供或自行采集 |
| `streaming_logs.jsonl` | 实时日志（可选） | 运行 `streaming_producer.py` 生成 |

### 5. 一键启动系统

```bash
# ========== 推荐：完整模式 ==========
# 启动后端 API + 自动打开浏览器
python run_app.py --open-browser

# ========== 开发模式 ==========
# 同时启动模拟器 + 消费者 + 后端 + 浏览器
python run_app.py --all

# ========== 自定义组合 ==========
python run_app.py --with-producer --with-consumer --open-browser

# ========== 仅后端 API（手动访问 http://127.0.0.1:8000）==========
python run_app.py
```

### 6. 验证系统运行

启动成功后，浏览器应自动打开 `http://127.0.0.1:8000`，显示：
- ✅ 品类分布柱状图
- ✅ 情感分布堆叠图
- ✅ 高频词云图（可点击联动）
- ✅ 评论列表（支持正则检索）

**测试 API 接口：**

```bash
# 健康检查
curl http://127.0.0.1:8000/api/health

# 获取品类分布
curl http://127.0.0.1:8000/api/category-distribution

# 获取情感分布
curl http://127.0.0.1:8000/api/sentiment-overview

# 获取评论（支持正则）
curl "http://127.0.0.1:8000/api/reviews?query=^苹果|iphone&limit=10"

# 获取词云数据
curl "http://127.0.0.1:8000/api/wordcloud?top_k=50"
```

---

## ⚙️ 配置说明

### 环境变量配置

#### LLM API 配置（可选）

如需启用 LLM 特征提取功能，需配置 SiliconFlow API：

**方式 1: `.env` 文件（推荐）**

在项目根目录创建 `.env` 文件：

```bash
# .env
SILICONFLOW_API_KEY=your_api_key_here
SILICONFLOW_BASE_URL=https://api.siliconflow.cn/v1
SILICONFLOW_MODEL=Qwen/Qwen3.5-4B
```

**方式 2: 系统环境变量**

```bash
# Windows (PowerShell)
$env:SILICONFLOW_API_KEY="your_api_key_here"

# Linux / macOS
export SILICONFLOW_API_KEY="your_api_key_here"
```

> ⚠️ **重要**：`Qwen/Qwen3.5-4B` 是免费模型，使用其他模型可能产生费用。

### 网络端口配置

| 服务 | 默认端口 | 修改方式 |
|------|----------|----------|
| **FastAPI** | `8000` | `run_app.py` 中修改 `API_PORT` 变量 |
| **前端静态文件** | 同 API 端口 | 由 FastAPI 统一挂载 |

**修改 API 端口示例：**

```python
# run_app.py 第 50 行附近
API_PORT = 8000  # 修改为 8080 或其他可用端口
```

### 模拟器配置

```python
# streaming_producer.py 配置区
USER_POOL_SIZE = 100_000       # 用户池大小
ITEM_POOL_SIZE = 500_000       # 商品池大小
LOGS_PER_SECOND_MIN = 10       # 每秒最小生成数
LOGS_PER_SECOND_MAX = 50       # 每秒最大生成数
OUTPUT_FILE = r"E:\bigdata\streaming_logs.jsonl"  # 输出路径
```

### 消费者配置

```python
# enhanced_consumer.py 配置区
WORKER_COUNT = 4              # 工作线程数
QUEUE_MAX_SIZE = 1000         # 队列最大容量
BATCH_SIZE = 100              # 批处理大小
DEAD_LETTER_FILE = r"E:\bigdata\dead_letter.log"  # 死信路径
```

---

## 📁 项目结构

```
E:\bigdata/
│
├── 📄 核心文档
│   ├── README.md                  # 本文档（项目入口）
│   ├── README_M2.md               # M2 流处理引擎详细文档
│   ├── ARCHITECTURE.md            # 系统架构图解
│   └── requirements.txt           # Python 依赖列表（精简版）
│
├── 🚀 一键启动
│   └── run_app.py                 # 集成启动脚本（自检 + 进程管理 + 浏览器）
│
├── ⚡ 流处理引擎 (M2)
│   ├── streaming_producer.py      # 实时数据生成器（10-50 QPS）
│   ├── streaming_consumer.py      # 基础消费者（tail -f 模式）
│   ├── enhanced_consumer.py       # 增强消费者（死信降级 + 多线程）
│   └── model_inference_consumer.py # 模型推理消费者（RandomForest）
│
├── 🧠 LLM 特征工程
│   ├── llm_feature_extractor.py   # 异步 LLM 特征提取（Qwen3.5 API）
│   ├── llm_batch_extractor.py     # 批量特征提取
│   ├── llm_feature_persist.py     # 特征持久化
│   └── llm_model_comparison.py    # 模型对比测试
│
├── 📊 批处理 ETL (M1)
│   ├── m1_data_pipeline.py        # 主流水线（ETL 三段式）
│   ├── m1_final_clean.py          # 最终数据导出（带漏斗标记）
│   ├── run_m1_pipeline.py         # M1 一键运行入口
│   ├── dedup_and_funnel.py        # 去重 + 漏斗分析
│   ├── session_split.py           # 30 分钟超时会话分割
│   └── bot_detection.py           # 5 维度异常账号检测
│
├── 📈 可视化看板
│   ├── dashboard/
│   │   ├── server.py              # FastAPI 后端（4 个 REST 接口）
│   │   └── frontend/
│   │       └── index.html         # ECharts 前端（双向联动 + 防抖）
│
├── 🧪 模型训练与分析
│   ├── train_model.py             # RandomForest 模型训练
│   ├── model.pkl                  # 训练好的模型文件
│   ├── ablation_study.py          # 消融实验
│   ├── shap_analysis.py           # SHAP 特征解释
│   └── benchmark.py               # 性能基准测试
│
├── 🔧 工具脚本
│   ├── data_cleaning_pipeline.py  # 数据清洗
│   ├── clean_large_dataset.py     # 大文件清洗
│   ├── funnel_analysis.py         # 漏斗分析
│   ├── sparse_dense_fusion.py     # 稀疏 - 稠密特征融合
│   └── generate_test_data.py      # 测试数据生成
│
├── 📁 数据文件（部分由 .gitignore 忽略）
│   ├── user_behavior_100M.csv     # 原始数据（3.4GB，需自行准备）
│   ├── clean_data.parquet         # 中间清洗数据
│   ├── m1_final_clean.parquet     # 最终输出（1.7GB）
│   ├── batch_1000_features.csv    # LLM 增强宽表
│   └── streaming_logs.jsonl       # 实时日志（运行时生成）
│
└── ⚙️ 配置文件
    ├── .env                       # 环境变量（API Key 等，需手动创建）
    ├── pipeline_config.yaml       # 流水线配置
    └── logging.conf               # 日志配置
```

### 关键文件说明

| 文件 | 一句话解释 |
|------|------------|
| `run_app.py` | **一键启动脚本**，整合后端、前端、模拟器、消费者 |
| `dashboard/server.py` | **FastAPI 后端**，提供 4 个数据接口和静态文件服务 |
| `dashboard/frontend/index.html` | **ECharts 前端**，单文件实现完整可视化看板 |
| `streaming_producer.py` | **数据模拟器**，生成符合电商行为模式的实时日志 |
| `enhanced_consumer.py` | **增强消费者**，支持多线程、死信降级、异常分类 |
| `llm_feature_extractor.py` | **LLM 特征提取**，异步调用 Qwen3.5 API 生成情感/关键词 |
| `m1_data_pipeline.py` | **批处理 ETL**，基于 Polars 处理 1 亿 + 行数据 |

---

## 📄 详细文档

| 文档 | 描述 | 链接 |
|------|------|------|
| **M2 流处理引擎** | Producer-Consumer 架构、背压机制、死信降级详解 | [📖 README_M2.md](README_M2.md) |
| **系统架构图解** | 实时数据流向、多线程拓扑、状态机图 | [📖 ARCHITECTURE.md](ARCHITECTURE.md) |
| **知识蒸馏部署** | 离线蒸馏方案，零 LLM 成本逼近 Fused C 性能 | [📖 memory/project/knowledge_distillation_strategy.md](memory/project/knowledge_distillation_strategy.md) |
| **生产部署决策** | LLM API 成本/延迟权衡框架 | [📖 memory/project/production_deployment_criteria.md](memory/project/production_deployment_criteria.md) |

---

## 🛠️ 故障排查

### 常见问题

#### Q1: 端口 8000 被占用

```bash
# Windows: 查找占用进程
netstat -ano | findstr :8000
taskkill /F /PID <进程 PID>

# 或修改 run_app.py 中的 API_PORT 为其他端口
```

#### Q2: 数据文件不存在

```
FileNotFoundError: [Errno 2] No such file or directory: 'batch_1000_features.csv'
```

**解决方案：**
1. 确保 `batch_1000_features.csv` 或 `data/online_shopping_10_cats.csv` 至少存在一个
2. 运行 `llm_feature_extractor.py` 生成 LLM 增强数据

#### Q3: LLM API 调用失败

```
openai.APIError: 401 Unauthorized
```

**解决方案：**
1. 检查 `.env` 文件中 `SILICONFLOW_API_KEY` 是否正确
2. 确认使用免费模型 `Qwen/Qwen3.5-4B`
3. 检查网络连接是否正常

#### Q4: 前端页面空白

**解决方案：**
1. 检查浏览器控制台是否有 CORS 错误
2. 确认 FastAPI 服务已正常启动（访问 http://127.0.0.1:8000/api/health）
3. 清除浏览器缓存后重试

---

## 📊 性能基准

| 场景 | 数据规模 | 处理时间 | 内存占用 |
|------|----------|----------|----------|
| **M1 ETL 流水线** | 1 亿行 CSV (3.4GB) | ~3 分钟 | <2GB |
| **M2 流处理** | 100 QPS 持续流 | 实时 | <500MB |
| **LLM 特征提取** | 1000 条评论 | ~30 秒 (20 并发) | <200MB |
| **API 响应** | 1000 条筛选查询 | <200ms | - |

---

## 📝 版本历史

| 版本 | 日期 | 更新内容 |
|------|------|----------|
| v1.0 | 2026-04-06 | M1 批处理 ETL 流水线初始版本 |
| v2.0 | 2026-04-29 | M2 流处理引擎 + 背压机制 + 死信降级 |
| v3.0 | 2026-05-15 | LLM 特征提取 + 异步并发控制 |
| v4.0 | 2026-06-01 | FastAPI 可视化看板 + 一键启动脚本 |
| v4.1 | 2026-06-16 | 依赖规范化 + 文档完善 |

---

## 📄 许可证

MIT License

---

## 👥 联系方式

- **项目维护者**：大数据课程实验团队
- **问题反馈**：提交 GitHub Issue 或联系开发团队

---

> 📌 **最后更新**：2026-06-16 | **Python**: 3.10+ | **License**: MIT
