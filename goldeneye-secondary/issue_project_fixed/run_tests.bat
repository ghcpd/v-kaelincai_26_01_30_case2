@echo off
setlocal
pushd %~dp0
python -m pytest tests -v --cov=src
popd
endlocal
