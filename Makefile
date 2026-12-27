
test_classify:
	python -m evaluations.email_classification.test_runner

run_ui:
	cd ui && npm run dev

run_api:
	python -m uvicorn api.api:app --reload

.PHONY: test_classify run_ui run_api
