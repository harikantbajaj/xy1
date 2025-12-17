"""Test if all imports work"""
import sys
from pathlib import Path
from app.utils import something
import sys, os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.utils import something

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

print(f"Testing imports from: {project_root}")
print(f"Python path: {sys.path[0]}")

try:
    from app.utils.config import config
    print("✅ Config imported successfully")
except Exception as e:
    print(f"❌ Config import failed: {e}")
    sys.exit(1)

try:
    from app.utils.logger import get_logger
    print("✅ Logger imported successfully")
except Exception as e:
    print(f"❌ Logger import failed: {e}")
    sys.exit(1)

try:
    from app.core.data_ops import DataOpsLayer
    print("✅ DataOps imported successfully")
except Exception as e:
    print(f"❌ DataOps import failed: {e}")
    sys.exit(1)

try:
    from app.core.environment import EnvironmentLayer
    print("✅ Environment imported successfully")
except Exception as e:
    print(f"❌ Environment import failed: {e}")
    sys.exit(1)

try:
    from app.core.agents import AnalystAgent
    print("✅ Agents imported successfully")
except Exception as e:
    print(f"❌ Agents import failed: {e}")
    sys.exit(1)

try:
    from app.utils.metrics import metrics_calculator
    print("✅ Metrics imported successfully")
except Exception as e:
    print(f"❌ Metrics import failed: {e}")
    sys.exit(1)

print("\n✅ ALL IMPORTS SUCCESSFUL! You can start FastAPI now.")
