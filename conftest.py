"""Run the tests against their own database so experiment data is never touched."""
import os
os.environ.setdefault("SAFEHISTORY_DB", "safehistory_test")
