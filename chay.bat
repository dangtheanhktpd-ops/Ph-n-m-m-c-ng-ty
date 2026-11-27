@echo off
REM Chạy LĐ-CAD trên Windows (cần cài Python 3.11+ trước)
cd /d %~dp0
if not exist .venv (
  python -m venv .venv
  .venv\Scripts\pip install -r requirements.txt
)
.venv\Scripts\python -m ldcad samples\mau_10_cot.xlsx
