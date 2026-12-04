"""Run filesystem integration cases with the Unity process boundary stubbed."""
import runpy
import sys
from unittest.mock import patch


if __name__ == "__main__":
    sys.argv.pop(0)
    installer = runpy.run_path(sys.argv[0])
    with patch.object(installer["pipeline_install"], "windows_client", return_value=None), \
            patch.object(installer["install_compile"], "verify") as verify:
        result = installer["main"]()
        if result == 0:
            expected = 0 if "--doctor" in sys.argv or "--dry-run" in sys.argv else 1
            assert verify.call_count == expected
        sys.exit(result)
