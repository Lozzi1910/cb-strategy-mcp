"""python -m cb_mcp 入口"""

import asyncio

from .server import main

asyncio.run(main())
