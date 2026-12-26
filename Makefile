
test_classify:
	python -m evaluations.email_classification.test_runner

run_ui:
	cd ui && npm run dev

.PHONY: test_classify run_ui
