"""
大数据分析看板 API 服务 - 防御性编程增强版

健壮性优化：
1. DuckDB 只读连接，避免并发锁冲突
2. 数据文件缺失自动降级，提供样本数据
3. LLM API Key 缺失显式告警，前端状态透传
4. 完整的异常处理和友好的错误提示
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
import pandas as pd
import os
import logging
import sys
from pathlib import Path
from typing import Optional, Dict, Any
from dataclasses import dataclass, field

# ============================================================
# 日志配置
# ============================================================

# 配置根日志记录器
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    stream=sys.stdout
)
logger = logging.getLogger("DashboardServer")

# 颜色输出（Windows 10+ 支持 ANSI）
class ColorFormatter(logging.Formatter):
    """带颜色的日志格式器"""
    
    COLORS = {
        'DEBUG': '\033[36m',      # 青色
        'INFO': '\033[32m',       # 绿色
        'WARNING': '\033[33m',    # 黄色
        'ERROR': '\033[31m',      # 红色
        'CRITICAL': '\033[35m',   # 紫色
    }
    RESET = '\033[0m'
    
    def format(self, record):
        color = self.COLORS.get(record.levelname, self.RESET)
        record.levelname = f"{color}{record.levelname}{self.RESET}"
        return super().format(record)

# 应用颜色格式器
for handler in logging.getLogger().handlers:
    handler.setFormatter(ColorFormatter('%(asctime)s | %(levelname)-8s | %(message)s', '%H:%M:%S'))

# ============================================================
# 系统状态配置
# ============================================================

@dataclass
class SystemStatus:
    """系统运行状态配置"""
    llm_active: bool = False
    llm_reason: str = ""
    data_fallback: bool = False
    data_source: str = ""
    duckdb_available: bool = False
    warnings: list = field(default_factory=list)

# 全局系统状态
system_status = SystemStatus()

# ============================================================
# FastAPI 应用初始化
# ============================================================

app = FastAPI(
    title="大数据分析看板 API",
    description="基于轻量级高性能数据栈 + 大语言模型的数据分析平台",
    version="4.1.0"
)

# CORS 中间件配置（允许前端跨域访问）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 开发环境允许所有来源
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================================
# 路径与环境配置
# ============================================================

# 获取项目根目录（server.py 所在目录的父目录）
PROJECT_ROOT = Path(__file__).parent.parent.resolve()

# 数据文件路径
FEATURES_PATH = PROJECT_ROOT / "batch_1000_features.csv"
RAW_PATH = PROJECT_ROOT / "data" / "online_shopping_10_cats.csv"
SAMPLE_PATH = PROJECT_ROOT / "augmented_reviews_sample.csv"

# DuckDB 数据库路径（如果存在）
DUCKDB_PATH = PROJECT_ROOT / "analytics.db"

# ============================================================
# 数据加载与降级处理
# ============================================================

def load_sample_data() -> pd.DataFrame:
    """
    加载样本数据作为降级方案
    
    Returns:
        pd.DataFrame: 样本数据 DataFrame
    """
    logger.info("正在加载样本数据...")
    
    # 创建模拟数据（确保系统永远有数据可展示）
    sample_data = {
        'cat': ['书籍', '手机', '电脑', '书籍', '手机'],
        'review': [
            '这本书非常好，内容丰富，值得一读',
            '手机运行流畅，拍照效果不错',
            '电脑性能强劲，办公游戏都能胜任',
            '包装很好，物流也快，满意',
            '性价比高，推荐购买'
        ],
        'sentiment': ['正面', '正面', '正面', '正面', '正面'],
        'label': [1, 1, 1, 1, 1]
    }
    
    df_sample = pd.DataFrame(sample_data)
    logger.warning(f"已加载样本数据：{len(df_sample)} 条（降级模式）")
    
    return df_sample


def check_llm_config() -> tuple[bool, str]:
    """
    检查 LLM API 配置是否完整
    
    Returns:
        tuple[bool, str]: (是否配置，原因)
    """
    # 检查常见的 LLM API 环境变量
    api_keys = {
        'SILICONFLOW_API_KEY': os.getenv('SILICONFLOW_API_KEY'),
        'DASHSCOPE_API_KEY': os.getenv('DASHSCOPE_API_KEY'),
        'OPENAI_API_KEY': os.getenv('OPENAI_API_KEY'),
    }
    
    for key_name, key_value in api_keys.items():
        if key_value and key_value != 'your_api_key_here':
            return True, ""
    
    return False, "API_KEY_MISSING"


def check_duckdb_available() -> bool:
    """
    检查 DuckDB 是否可用（只读模式）
    
    Returns:
        bool: DuckDB 是否可用
    """
    try:
        import duckdb
        if DUCKDB_PATH.exists():
            # 尝试以只读模式连接
            conn = duckdb.connect(database=str(DUCKDB_PATH), read_only=True)
            conn.close()
            return True
    except Exception:
        pass
    return False


def initialize_data() -> pd.DataFrame:
    """
    初始化数据加载，带完整的降级处理
    
    Returns:
        pd.DataFrame: 加载的数据
    """
    global system_status
    
    # 1. 优先加载 LLM 增强宽表
    if FEATURES_PATH.exists():
        try:
            logger.info(f"加载 LLM 增强数据：{FEATURES_PATH}")
            df = pd.read_csv(FEATURES_PATH)
            system_status.data_source = "batch_1000_features.csv"
            system_status.data_fallback = False
            
            # 标准化情感标签
            sentiment_map = {
                '中正面': '正面', '正面 ': '正面', '正面': '正面',
                '中负面': '负面', '负面 ': '负面', '负面': '负面',
                '中中性': '中性', '中性': '中性', '中中 ': '中性',
                '综合': '中性'
            }
            df['sentiment'] = df['sentiment'].map(
                lambda x: sentiment_map.get(x, x) if pd.notna(x) else ''
            )
            
            logger.info(f"OK: Loaded LLM enhanced data: {len(df)} records")
            logger.info(f"OK: Sentiment labels standardized, unique values: {df['sentiment'].unique().tolist()}")
            return df
            
        except Exception as e:
            logger.error(f"加载 LLM 增强数据失败：{e}")
            system_status.warnings.append(f"LLM 增强数据加载失败：{str(e)}")
    
    # 2. 回退到原始数据集
    if RAW_PATH.exists():
        try:
            logger.info(f"回退加载原始数据：{RAW_PATH}")
            df = pd.read_csv(RAW_PATH)
            df["sentiment"] = df["label"].map({1: "正面", 0: "负面"})
            system_status.data_source = "online_shopping_10_cats.csv"
            system_status.data_fallback = True
            
            logger.info(f"OK: Loaded raw data (fallback mode): {len(df)} records")
            return df
            
        except Exception as e:
            logger.error(f"加载原始数据失败：{e}")
            system_status.warnings.append(f"原始数据加载失败：{str(e)}")

    # 3. 最终降级：样本数据
    logger.warning("WARNING: No data files found, using sample data (degraded mode)")
    system_status.data_source = "sample_data"
    system_status.data_fallback = True
    system_status.warnings.append("No data files found, using sample data")

    return load_sample_data()


# ============================================================
# 系统初始化
# ============================================================

# 检查 LLM 配置
llm_configured, llm_reason = check_llm_config()
system_status.llm_active = llm_configured
system_status.llm_reason = llm_reason

if not llm_configured:
    logger.warning(
        "WARNING: LLM API Key not configured. LLM features degraded to rule-based library.\n"
        "   Set one of these environment variables to enable full features:\n"
        "   - SILICONFLOW_API_KEY\n"
        "   - DASHSCOPE_API_KEY\n"
        "   - OPENAI_API_KEY"
    )
else:
    logger.info("OK: LLM API configured, full features available")

# 检查 DuckDB 可用性
system_status.duckdb_available = check_duckdb_available()
if system_status.duckdb_available:
    logger.info("OK: DuckDB available (read-only mode)")
else:
    logger.info("INFO: DuckDB not available, using Pandas as query engine")

# 加载数据
logger.info("=" * 60)
logger.info("Loading data...")
df = initialize_data()
logger.info("=" * 60)
logger.info("OK: Data loaded, system ready")

# ============================================================
# API 路由
# ============================================================

@app.get("/api/health")
def health_check():
    """健康检查接口"""
    return {
        "status": "ok",
        "message": "服务运行正常",
        "data_loaded": len(df) > 0
    }


@app.get("/api/system-status")
def get_system_status():
    """
    系统状态接口 - 向前端返回当前系统的运行状态及降级标记
    
    Returns:
        dict: 系统状态信息
    """
    status_response = {
        "llm_active": system_status.llm_active,
        "llm_reason": system_status.llm_reason if not system_status.llm_active else "",
        "data_fallback": system_status.data_fallback,
        "data_source": system_status.data_source,
        "duckdb_available": system_status.duckdb_available,
        "warnings": system_status.warnings,
        "data_count": len(df)
    }
    
    # 如果有警告，记录日志
    if system_status.warnings:
        logger.warning(f"系统状态警告：{system_status.warnings}")
    
    return status_response


@app.get("/api/category-distribution")
def get_category_distribution(cat: str = None, sentiment: str = None):
    """
    返回各品类的样本数量，支持按情感和品类筛选
    
    Args:
        cat: 品类筛选
        sentiment: 情感筛选
    
    Returns:
        dict: 品类分布统计
    """
    try:
        filtered = df
        
        if cat:
            filtered = filtered[filtered["cat"] == cat]
        if sentiment:
            filtered = filtered[filtered["sentiment"] == sentiment]

        stats = filtered["cat"].value_counts()
        
        return {
            "categories": stats.index.tolist(),
            "counts": stats.values.tolist()
        }
        
    except Exception as e:
        logger.error(f"品类分布查询失败：{e}")
        raise HTTPException(status_code=500, detail=f"查询失败：{str(e)}")


@app.get("/api/sentiment-overview")
def get_sentiment_overview(cat: str = None, sentiment: str = None):
    """
    返回各品类的情感分布，支持按品类和情感筛选
    
    Args:
        cat: 品类筛选
        sentiment: 情感筛选
    
    Returns:
        dict: 情感分布数据
    """
    try:
        filtered = df
        
        if cat:
            filtered = filtered[filtered["cat"] == cat]
        if sentiment:
            filtered = filtered[filtered["sentiment"] == sentiment]

        pivot = filtered.groupby(["cat", "sentiment"]).size().unstack(fill_value=0)
        result = []
        for cat in pivot.index:
            result.append({
                "category": cat,
                **{col: int(pivot.loc[cat, col]) for col in pivot.columns}
            })
        return {"data": result}
        
    except Exception as e:
        logger.error(f"情感分布查询失败：{e}")
        raise HTTPException(status_code=500, detail=f"查询失败：{str(e)}")


@app.get("/api/reviews")
def get_reviews(cat: str = None, sentiment: str = None, query: str = None, limit: int = 20):
    """
    按品类、情感和关键词筛选评论列表，支持正则表达式检索
    
    Args:
        cat: 品类筛选
        sentiment: 情感筛选
        query: 关键词/正则表达式
        limit: 返回数量限制
    
    Returns:
        dict: 评论列表
    """
    try:
        filtered = df

        # 品类筛选
        if cat:
            filtered = filtered[filtered["cat"] == cat]

        # 情感筛选
        if sentiment:
            filtered = filtered[filtered["sentiment"] == sentiment]

        # 关键词检索（支持正则）
        if query:
            try:
                # 启用 regex=True 进行正则匹配，忽略大小写，处理 NaN 值
                mask = filtered["review"].str.contains(query, case=False, na=False, regex=True)
                filtered = filtered[mask]
            except Exception as e:
                # 若正则语法错误，降级为普通字符串包含匹配
                logger.warning(f"正则匹配失败，降级为普通匹配：{e}")
                mask = filtered["review"].str.contains(query, case=False, na=False, regex=False)
                filtered = filtered[mask]

        # 转换为记录并处理 NaN 值
        records = filtered.head(limit).to_dict(orient="records")
        # 将所有 NaN/None 值转换为空字符串，确保 JSON 可序列化
        for record in records:
            for key in record:
                if pd.isna(record[key]):
                    record[key] = ""

        return {"total": len(filtered), "data": records}
        
    except Exception as e:
        logger.error(f"评论查询失败：{e}")
        raise HTTPException(status_code=500, detail=f"查询失败：{str(e)}")


@app.get("/api/wordcloud")
def get_wordcloud(cat: str = None, sentiment: str = None, query: str = None, top_k: int = 50):
    """
    生成词云数据：从 review 字段提取 2-3 字高频词，支持筛选条件
    
    Args:
        cat: 品类筛选
        sentiment: 情感筛选
        query: 关键词筛选
        top_k: 返回词数量
    
    Returns:
        dict: 词云数据
    """
    try:
        filtered = df

        # 品类筛选
        if cat:
            filtered = filtered[filtered["cat"] == cat]

        # 情感筛选
        if sentiment:
            filtered = filtered[filtered["sentiment"] == sentiment]

        # 关键词检索
        if query:
            try:
                mask = filtered["review"].str.contains(query, case=False, na=False, regex=True)
                filtered = filtered[mask]
            except Exception:
                mask = filtered["review"].str.contains(query, case=False, na=False, regex=False)
                filtered = filtered[mask]

        # 从 review 字段提取 2-3 字中文词语并统计词频
        from collections import Counter
        import re
        word_counter = Counter()

        for review in filtered["review"].dropna():
            # 提取 2-3 字的中文词语
            chinese_words = re.findall(r'[\u4e00-\u9fa5]{2,3}', review)
            for word in chinese_words:
                word_counter[word] += 1

        # 返回 top_k 个高频词，按词频排序
        result = [{"name": word, "value": count} for word, count in word_counter.most_common(top_k)]
        return {"data": result}
        
    except Exception as e:
        logger.error(f"词云生成失败：{e}")
        raise HTTPException(status_code=500, detail=f"生成失败：{str(e)}")


# ============================================================
# 静态文件挂载
# ============================================================

# 挂载静态文件服务（必须写在所有路由之后）
# 使用绝对路径确保从任何目录启动都能找到前端文件
FRONTEND_DIR = Path(__file__).parent / "frontend"

if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
    logger.info(f"OK: Frontend static files mounted: {FRONTEND_DIR}")
else:
    logger.warning(f"WARNING: Frontend directory not found: {FRONTEND_DIR}")

# ============================================================
# 异常处理
# ============================================================

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """
    全局异常处理器 - 捕获所有未处理的异常
    
    Args:
        request: 请求对象
        exc: 异常对象
    
    Returns:
        JSONResponse: 友好的错误响应
    """
    logger.error(f"未处理异常：{type(exc).__name__} - {exc}", exc_info=True)
    
    return JSONResponse(
        status_code=500,
        content={
            "error": "服务器内部错误",
            "detail": str(exc),
            "type": type(exc).__name__
        }
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """
    HTTP 异常处理器
    
    Args:
        request: 请求对象
        exc: HTTP 异常对象
    
    Returns:
        JSONResponse: 错误响应
    """
    logger.warning(f"HTTP 异常：{exc.status_code} - {exc.detail}")
    
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": "请求失败",
            "detail": exc.detail
        }
    )
