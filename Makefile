.PHONY: setup test
PY := .venv/bin/python

setup:
	uv venv --quiet --allow-existing .venv
	uv pip install --quiet --python $(PY) -e .

# 测试不读取终端输入；stdin 置空，避免个别用例在无 TTY 环境中等待输入。
test:
	PYTHONPATH=. $(PY) -m unittest discover -s sn_experience/tests -t . </dev/null
	for d in skills/*/tests; do PYTHONPATH=. $(PY) -m unittest discover -s $$d -t $$d </dev/null || exit 1; done
	PYTHONPATH=. $(PY) -m sn_experience methods-index --check >/dev/null
