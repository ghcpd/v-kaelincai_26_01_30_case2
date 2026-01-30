@echo off
cd /d %~dp0
pytest tests -v --cov=src %*
