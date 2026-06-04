"""可转债高级策略 MCP Server

Tools:
- cb_market_overview — 市场总览
- cb_dual_low — 双低策略 TOP20
- cb_triple_low — 三低策略 TOP20
- cb_ytm_ranking — 到期收益率排名
- cb_redemption_monitor — 强赎监控
- cb_revision_analysis — 下修博弈分析
"""

from __future__ import annotations

import json
from typing import Any

import mcp.server.stdio
import mcp.types as types
from mcp.server.lowlevel import Server
from mcp.server.models import InitializationOptions

from . import strategies

app = Server("cb-strategy-mcp")


def _text(content: str) -> list[types.TextContent]:
    return [types.TextContent(type="text", text=content)]


def _json(data: Any) -> list[types.TextContent]:
    return [types.TextContent(type="text", text=json.dumps(data, ensure_ascii=False, indent=2))]


def _table(rows: list[dict[str, Any]], title: str) -> list[types.TextContent]:
    if not rows:
        return _text(f"{title}\n\n暂无数据")
    headers = list(rows[0].keys())
    col_widths = {h: max(len(h), max((len(str(r[h])) for r in rows), default=0)) for h in headers}
    sep = "─" * (sum(col_widths.values()) + len(headers) * 3 + 1)
    lines = [f"📊 {title}", "", sep]
    hdr = "│ " + " │ ".join(h.ljust(col_widths[h]) for h in headers) + " │"
    lines.append(hdr)
    lines.append(sep)
    for r in rows:
        row = "│ " + " │ ".join(str(r[h]).ljust(col_widths[h]) for h in headers) + " │"
        lines.append(row)
    lines.append(sep)
    lines.append(f"共 {len(rows)} 条")
    return _text("\n".join(lines))


@app.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="cb_market_overview",
            description="可转债市场总览 — 平均价格/溢价率/价格区间分布",
            inputSchema={
                "type": "object",
                "properties": {
                    "force_refresh": {
                        "type": "boolean",
                        "description": "强制刷新数据（默认使用缓存）",
                        "default": False,
                    }
                },
            },
        ),
        types.Tool(
            name="cb_dual_low",
            description="📉 双低策略 — 转股溢价率+价格双低排序，适合稳健型投资者",
            inputSchema={
                "type": "object",
                "properties": {
                    "top_n": {"type": "integer", "description": "返回数量", "default": 20},
                    "min_price": {"type": "number", "description": "最低价格", "default": 90},
                    "max_price": {"type": "number", "description": "最高价格", "default": 130},
                    "max_premium": {"type": "number", "description": "最高转股溢价率(%)", "default": 50},
                    "force_refresh": {"type": "boolean", "description": "强制刷新", "default": False},
                },
            },
        ),
        types.Tool(
            name="cb_triple_low",
            description="📊 三低策略 — 双低+剩余规模小，适合追求弹性的投资者",
            inputSchema={
                "type": "object",
                "properties": {
                    "top_n": {"type": "integer", "description": "返回数量", "default": 20},
                    "min_price": {"type": "number", "description": "最低价格", "default": 90},
                    "max_price": {"type": "number", "description": "最高价格", "default": 130},
                    "max_premium": {"type": "number", "description": "最高转股溢价率(%)", "default": 50},
                    "max_balance": {"type": "number", "description": "最大剩余规模(亿)", "default": 10},
                    "force_refresh": {"type": "boolean", "description": "强制刷新", "default": False},
                },
            },
        ),
        types.Tool(
            name="cb_ytm_ranking",
            description="💰 到期收益率排名 — 纯债溢价率最低的转债（YTM最高）",
            inputSchema={
                "type": "object",
                "properties": {
                    "top_n": {"type": "integer", "description": "返回数量", "default": 30},
                    "min_ytm": {"type": "number", "description": "最低YTM(%)", "default": 0},
                    "force_refresh": {"type": "boolean", "description": "强制刷新", "default": False},
                },
            },
        ),
        types.Tool(
            name="cb_redemption_monitor",
            description="🔥 强赎监控 — 筛选接近或已触发强制赎回的转债",
            inputSchema={
                "type": "object",
                "properties": {
                    "force_refresh": {"type": "boolean", "description": "强制刷新", "default": False},
                },
            },
        ),
        types.Tool(
            name="cb_revision_analysis",
            description="🔍 下修博弈分析 — 寻找可能触发回售/下修的转债博弈机会",
            inputSchema={
                "type": "object",
                "properties": {
                    "force_refresh": {"type": "boolean", "description": "强制刷新", "default": False},
                },
            },
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> list[types.TextContent]:
    force = arguments.get("force_refresh", False)

    if name == "cb_market_overview":
        ov = strategies.market_overview(force_refresh=force)
        return _json(ov)

    elif name == "cb_dual_low":
        rows = strategies.dual_low_strategy(
            top_n=arguments.get("top_n", 20),
            min_price=arguments.get("min_price", 90.0),
            max_price=arguments.get("max_price", 130.0),
            max_premium=arguments.get("max_premium", 50.0),
            force_refresh=force,
        )
        return _table(rows, "双低策略 TOP")

    elif name == "cb_triple_low":
        rows = strategies.triple_low_strategy(
            top_n=arguments.get("top_n", 20),
            min_price=arguments.get("min_price", 90.0),
            max_price=arguments.get("max_price", 130.0),
            max_premium=arguments.get("max_premium", 50.0),
            max_balance=arguments.get("max_balance", 10.0),
            force_refresh=force,
        )
        return _table(rows, "三低策略 TOP")

    elif name == "cb_ytm_ranking":
        rows = strategies.ytm_ranking(
            top_n=arguments.get("top_n", 30),
            min_ytm=arguments.get("min_ytm", 0.0),
            force_refresh=force,
        )
        return _table(rows, "YTM 排名")

    elif name == "cb_redemption_monitor":
        rows = strategies.early_redemption_monitor(force_refresh=force)
        return _table(rows, "🔥 强赎监控")

    elif name == "cb_revision_analysis":
        rows = strategies.revision_arbitrage_analysis(force_refresh=force)
        return _table(rows, "🔍 下修博弈分析")

    else:
        return _text(f"未知工具: {name}")


async def main() -> None:
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="cb-strategy-mcp",
                server_version="0.1.0",
            ),
        )
