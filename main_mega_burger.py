
name: Gerar Mega Burger EXE

on:
  workflow_dispatch:
  push:
    branches: [main]

jobs:
  build:
    runs-on: windows-latest

    steps:
      - name: Baixar codigo
        uses: actions/checkout@v4

      - name: Instalar Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'

      - name: Instalar PyInstaller
        run: |
          python -m pip install --upgrade pip
          pip install pyinstaller

      - name: Verificar arquivo
        run: |
          dir
          if (!(Test-Path "main_mega_burger.py")) {
            Write-Error "Arquivo main_mega_burger.py nao encontrado!"
            exit 1
          }

      - name: Gerar EXE
        run: |
          pyinstaller --clean --onefile --windowed --name "Mega Burger" main_mega_burger.py

      - name: Disponibilizar EXE
        uses: actions/upload-artifact@v4
        with:
          name: Mega-Burger-Windows
          path: dist/Mega Burger.exe
