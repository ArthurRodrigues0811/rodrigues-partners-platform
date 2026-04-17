#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

echo "Rodrigues & Partners | Supply Intelligence — setup"

if ! command -v python3 >/dev/null 2>&1; then
  echo "python3 não encontrado. Instale Python 3.11+."
  exit 1
fi

if [[ ! -d ".venv" ]]; then
  echo "Criando ambiente virtual .venv ..."
  python3 -m venv .venv
fi

# shellcheck disable=SC1091
source ".venv/bin/activate"
python -m pip install --upgrade pip
pip install -r requirements.txt

export PYTHONPATH="$(pwd)"
echo "PYTHONPATH=${PYTHONPATH}"
echo "Iniciando Streamlit..."
exec streamlit run app.py
