.PHONY: setup install test
PY := .venv/bin/python
# Skill 测试使用不含本仓库依赖的解释器，并在各 Skill 目录内运行，确保 Skill 自包含。
SKILL_PY ?= python3

setup:
	uv venv --quiet --allow-existing .venv
	uv pip install --quiet --python $(PY) -e .

# 以可编辑方式把 sn-experience 装到 PATH（uv tool）；各工具适配层统一调用 PATH 上的 sn-experience。
install:
	uv tool install --force --editable .

# 测试不读取终端输入；stdin 置空，避免个别用例在无 TTY 环境中等待输入。
test:
	PYTHONPATH=. $(PY) -m unittest discover -s sn_experience/tests -t . </dev/null
	for d in skills/*/; do (cd $$d && env -u PYTHONPATH $(SKILL_PY) -m unittest discover -s tests -t tests </dev/null) || exit 1; done
	PYTHONPATH=. $(PY) -m sn_experience methods-index --check >/dev/null
	PYTHONPATH=. $(PY) -m sn_experience privacy-check
