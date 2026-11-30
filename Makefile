.PHONY: install test lint api ui demo seed clean
install:
	pip install -e ".[dev,rag,ui]"
test:
	pytest --cov=agentchem --cov-report=term-missing
lint:
	ruff check src tests
api:
	uvicorn agentchem.backend.app:app --reload --port 8000
ui:
	streamlit run frontend/app.py
seed:
	python -m agentchem.cli seed
demo:
	python -m agentchem.cli ask "Which experiment has the best IC50?"
clean:
	rm -rf .pytest_cache .ruff_cache **/__pycache__ *.db data/index
