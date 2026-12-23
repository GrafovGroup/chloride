#!/bin/zsh
# Build from the editable sources and open a fresh local-only site.
set -eu
cd "$(dirname "$0")"
python3 -B - <<'PY'
from pathlib import Path
import os, tempfile, subprocess, sys
with tempfile.TemporaryDirectory(prefix="chloride-local-") as temp:
    output=Path(temp)/'preview'
    subprocess.run([sys.executable,'-B','build.py',str(output)],check=True)
    with subprocess.Popen([sys.executable,'-B','serve.py',str(output),'0'],stdout=subprocess.PIPE,text=True) as server:
        try:
            message=server.stdout.readline().strip()
            print(message,"\nKeep this window open. Press Control+C to close the preview.")
            address=message.split()[-1]
            if address.startswith('http://127.0.0.1:'):
                subprocess.run(['open',address],check=True)
            server.wait()
        except KeyboardInterrupt:
            pass
        finally:
            server.terminate()
PY
