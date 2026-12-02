.PHONY: test test-api test-ml

test: test-api test-ml

test-api:
	cd services/api && python3 -m pytest

test-ml:
	cd services/ml && python3 -m pytest
