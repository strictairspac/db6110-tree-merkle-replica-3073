"""恢复工作台测试的共享夹具。

每个测试模块通过 build_harness() 拿到独立的临时文件 SQLite 库（内存库的
连接隔离会让跨连接看不到表），并把引擎引用同步到所有在导入时绑定 engine
的模块。装好项目依赖后可直接运行：

    python -m tests.test_recovery_state
    python -m tests.test_recovery_seed
    python -m tests.test_recovery_http
"""
import os
import sys
import tempfile
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

os.environ.setdefault("JWT_SECRET", "test-secret")
os.environ.setdefault("DEMO_PASSWORD", "test-pass")
# settings 在导入时读取该变量；实际引擎由 build_harness() 替换为独立临时库。
# 用内存库作占位，避免导入期在工作目录落盘文件。
os.environ.setdefault("DATABASE_URL", "sqlite://")

from sqlalchemy import create_engine  # noqa: E402

import src.config.resources as resources  # noqa: E402
from migrations.v001_workbench import upgrade  # noqa: E402
from src.controllers import recovery as recovery_controller  # noqa: E402
from src.routes import recovery as recovery_route  # noqa: E402
from src.routes import system as system_route  # noqa: E402
import scripts.seed_demo as seed_demo  # noqa: E402


def build_harness():
    """创建一个全新、彼此隔离的数据库，并返回它的引擎。"""
    db_file = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    db_file.close()
    url = f"sqlite:///{db_file.name}"
    engine = create_engine(url, connect_args={"check_same_thread": False})
    resources.engine = engine
    recovery_controller.engine = engine
    recovery_route.engine = engine
    system_route.engine = engine
    seed_demo.engine = engine
    with engine.begin() as connection:
        upgrade(connection)
    return engine


class Checker:
    def __init__(self):
        self.failures = []

    def check(self, name, condition, detail=""):
        if condition:
            print(f"[PASS] {name}")
        else:
            print(f"[FAIL] {name} :: {detail}")
            self.failures.append(name)

    def summary(self):
        if self.failures:
            print(f"\n{len(self.failures)} 项失败：{self.failures}")
            raise SystemExit(1)
        print("\n全部断言通过")
