#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

python3 -m venv venv
./venv/bin/pip install --upgrade pip
./venv/bin/pip install -r requirements.txt

if ! command -v speedtest >/dev/null && [ ! -x ./speedtest ]; then
    echo "Ookla speedtest CLI not found."
    echo "Install via apt or place the 'speedtest' binary in $(pwd)"
fi

echo
echo "Done. Start the API with:"
echo "  export API_KEY='change-me'   # optional"
echo "  ./venv/bin/uvicorn api:app --host 0.0.0.0 --port 8000"
