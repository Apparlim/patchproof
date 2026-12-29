"""Time the parser in a child process, so a hang can be stopped."""

import subprocess
import sys

LIMIT_S = 4


def finishes(header):
    code = "import sys; from multipart.multipart import parse_options_header as p; p(sys.stdin.read())"
    try:
        subprocess.run(
            [sys.executable, "-c", code],
            input=header,
            text=True,
            timeout=LIMIT_S,
            check=True,
            capture_output=True,
        )
    except subprocess.TimeoutExpired:
        return False
    return True
