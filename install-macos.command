#!/bin/zsh
set -u
cd "${0:A:h}" || exit 1

finish() {
  echo
  echo "Press Return to close this window."
  read -r _
}
trap finish EXIT

if [[ ! -f run.py || ! -f requirements.txt || ! -f apps/LocalDevVPN_1.3.0.c1f2.ipa ]]; then
  echo "Required files are missing. Extract the entire repository ZIP first."
  exit 1
fi

echo "3uFPSync - macOS installer"
echo "Connect and unlock your iPhone, then accept its Trust prompt."

if ! command -v python3.13 >/dev/null 2>&1; then
  echo "Python 3.13 is not installed. Preparing to install it..."
  if command -v brew >/dev/null 2>&1; then
    echo "Installing Python 3.13 with Homebrew..."
    brew install python@3.13 || exit 1
  else
    echo "Python 3.13 is missing. Install it from https://www.python.org/downloads/ and rerun this file."
    exit 1
  fi
  echo "Python 3.13 is ready. Continuing installation..."
fi

if [[ ! -x .venv313/bin/python ]]; then
  echo "Creating Python 3.13 environment..."
  python3.13 -m venv .venv313 || exit 1
fi

echo "Installing dependencies..."
.venv313/bin/python -m pip install -r requirements.txt || exit 1

echo "Checking the connected iPhone..."
.venv313/bin/pymobiledevice3 usbmux list || exit 1
.venv313/bin/pymobiledevice3 apps list || exit 1

echo "Running FairPlay sync and LocalDevVPN installation..."
.venv313/bin/python run.py "$@" || exit 1
echo "Script finished. Check the iPhone for LocalDevVPN."
