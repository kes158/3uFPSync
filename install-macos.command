#!/bin/zsh
set -u
cd "${0:A:h}" || exit 1

finish() {
  echo
  echo "Press Return to close this window."
  read -r answer
}
trap finish EXIT

find_brew() {
  if command -v brew >/dev/null 2>&1; then
    command -v brew
  elif [[ -x /opt/homebrew/bin/brew ]]; then
    echo /opt/homebrew/bin/brew
  elif [[ -x /usr/local/bin/brew ]]; then
    echo /usr/local/bin/brew
  fi
}

if [[ ! -f run.py || ! -f requirements.txt || ! -f apps/LocalDevVPN_1.3.0.c1f2.ipa ]]; then
  echo "Required files are missing. Extract the entire repository ZIP first."
  exit 1
fi

echo "3uFPSync - macOS installer"
echo "Connect and unlock your iPhone, then accept its Trust prompt."

brew_bin="$(find_brew)"
if [[ -z "$brew_bin" ]]; then
  echo "Homebrew가 설치되어 있지 않습니다. 먼저 Homebrew를 설치합니다..."
  brew_installer="$(mktemp)" || exit 1
  if ! /usr/bin/curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh -o "$brew_installer"; then
    rm -f "$brew_installer"
    echo "Could not download the official Homebrew installer."
    exit 1
  fi
  /bin/bash "$brew_installer"
  install_result=$?
  rm -f "$brew_installer"
  if (( install_result != 0 )); then
    echo "Homebrew installation failed."
    exit 1
  fi
  brew_bin="$(find_brew)"
  if [[ -z "$brew_bin" ]]; then
    echo "Homebrew installation finished, but brew could not be found."
    exit 1
  fi
  echo "Homebrew 설치가 완료되었습니다. 다음 단계로 진행합니다..."
fi

brew_env="$("$brew_bin" shellenv)" || exit 1
eval "$brew_env" || exit 1

python_bin="$(command -v python3.13 || true)"
if [[ -z "$python_bin" ]]; then
  echo "Python 3.13이 설치되어 있지 않습니다. 지금 Python 3.13을 설치합니다..."
  "$brew_bin" install python@3.13 || exit 1
  python_bin="$(command -v python3.13 || true)"
  if [[ -z "$python_bin" ]]; then
    python_bin="$("$brew_bin" --prefix python@3.13)/bin/python3.13"
  fi
  if [[ ! -x "$python_bin" ]]; then
    echo "Python installation finished, but python3.13 could not be found."
    exit 1
  fi
  echo "Python 3.13 설치가 완료되었습니다. 스크립트를 계속 진행합니다..."
fi

if [[ ! -x .venv313/bin/python ]]; then
  echo "Creating Python 3.13 environment..."
  "$python_bin" -m venv .venv313 || exit 1
fi

echo "Installing dependencies..."
.venv313/bin/python -m pip install -r requirements.txt || exit 1

echo "Checking the connected iPhone..."
.venv313/bin/pymobiledevice3 usbmux list || exit 1
.venv313/bin/pymobiledevice3 apps list || exit 1

echo "Running FairPlay sync and LocalDevVPN installation..."
.venv313/bin/python run.py "$@" || exit 1
echo "Script finished. Check the iPhone for LocalDevVPN."
